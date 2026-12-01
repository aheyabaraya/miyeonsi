"""Nodes of the line graph (graph.py). Plain Python: no LangGraph import, so the nodes run and test on any Python.

The graph gives an event of the event table and asks for every heroine reaction line of it: every beat she is in, every
option (rule delta +5, 0 and -5), every present heroine. Each node wraps one existing piece of engineering and owns one
verifiable responsibility; none of them re-implements a check:

  context        deterministic   the event's beats, options, rule plan, present roles, relations, voice and persona,
                                 pinned by hash; with `require_cards` (generation frame) it first holds until the
                                 event's cards are approved, and leaves out options whose card fit is not ok
  generate       model           ONE draft per heroine and beat by default (beatgen.py, heroine_reaction.v5, scene packet
                                 v3, one call each, side by side); `drafts=N` asks for N independent drafts (the draft
                                 index is in the input hash, the prompt is the template). Options without a rule score
                                 are not in the packet
  checks         deterministic   format (F-codes), voice check, score against the rule, tag against the score
                                 (`output.validate_parsed`, `ingest.insert_reactions`): the code a one-beat run always had
  retry_format   model           at most one retry per draft whose reply failed the format, with the error
  review         model           the event's candidates, ONE call (`gate.cmd_review`, manuscript_gate.v3: the `tone` axis
                                 has its own criteria for +5, 0 and -5); with several drafts, one call per heroine.
                                 The review is a FILTER: it never chooses between drafts by score
  review_second  model (Claude)  one call, only for -5 candidates that wait for their second route (F127)
  select         deterministic   with one draft per cell it only names the lines the review failed (they are written
                                 again once, regen_line); with `drafts>1` (an option) it also keeps the best draft of
                                 each cell by review status, then score, and supersedes the others (review_log)
  read           model           ONE call per kept candidate (`gate.read_candidates`, editor_reading.v7 = the wording of
                                 editor_reading.v1, a revised line per speech tier), side by side
  regen_line     model           one regeneration per cell no draft of which passed the checks, and per kept line the
                                 reading rejected (one call per heroine and beat that has such cells), then back to checks
  export         deterministic   `gate.cmd_export`: the candidates whose current reading passes
  human          interrupt       waits for the site decisions (`collab pull --accept-reviews`)
  promote        deterministic   `gate.cmd_promote` (the DB-06 job), then seed-scenes, yeardb export, the data checks

Generation and reading are not batched: they are the model-judgment steps, and batching them (the first version of this
graph: heroine_reaction.v7 and editor_reading.v4, kept as options in batch.py and readbatch.py) read worse. By default
there is one draft per cell and the review only filters it (a failed line is written again once); `select` keeps the
best draft of a cell only when `drafts>1` is asked for. Only the kept drafts are read and go to the site. The controller (this module and graph.py) owns the state and the acceptance: a model reply is
parsed and checked by the existing code before anything is kept, an input hash that already has a result is not run
again, and nothing is approved, promoted or decided here except by the human node's decisions.
"""
import concurrent.futures, dataclasses, json, os, pathlib, subprocess, sys, time, uuid
from .hashing import AgentqError, canonical, sha256_bytes, sha256_text, utc_now
from . import batch, beatgen, contracts, gate, graphdb, packet as packetmod, runner, store
from .seedwrite import effective_lines

SECOND_ROUTE = 'claude:claude-opus-5-5:xhigh'
TWO_ROUTE_DELTA = gate.TWO_ROUTE_DELTA
DEFAULT_FINISH = (
    ('seed-scenes', ['-m', 'db.tools.eventsys', 'seed-scenes']),
    ('yeardb export', ['db/tools/yeardb.py', 'export']),
    ('verify', ['-m', 'db.tools.verify', '--skip-tests']),
)


class GraphHold(Exception):
    """A node cannot go on and says why. The run is kept and resumes at this node."""


@dataclasses.dataclass
class Config:
    canned: str | None = None
    record: str | None = None
    timeout: int | None = None
    workers: int = 4
    second_route: str = SECOND_ROUTE
    heroines: list | None = None
    export_dir: pathlib.Path | None = None
    finish_steps: tuple = DEFAULT_FINISH
    refresh: bool = True
    drafts: int = 1          # independent drafts per heroine and beat; 1 = the v5-era chain (best of N is an option)
    draft_base: int = 0      # the first draft number (agent_run.sample_index); a fresh base asks for new drafts
    require_cards: bool = False   # generation frame (PR 3): hold until the event's cards are approved (cards.gate)


# ------------------------------------------------------------------ small helpers

def _cands(conn, ids):
    ids = sorted(set(ids))
    if not ids:
        return []
    return conn.execute(f'SELECT * FROM candidate WHERE candidate_id IN ({",".join("?" for _ in ids)}) '
                        'ORDER BY candidate_id', ids).fetchall()


def slot_key(c):
    return f'{c["beat_id"]}|{c["option_id"]}|{c["cast_id"]}'


def call_key(cast, beat, draft=None):
    """The key of a model call: `cast|beat` (a regeneration) or `cast|beat|dN` (the N-th independent draft)."""
    return f'{cast}|{beat}' + ('' if draft is None else f'|d{draft}')


def parse_key(key):
    """(cast, beat, draft or None) of a call key."""
    parts = key.split('|')
    return parts[0], parts[1], (int(parts[2][1:]) if len(parts) > 2 else None)


def draft_of(conn, c):
    """The draft number (agent_run.sample_index) a candidate was written as."""
    row = conn.execute('SELECT sample_index FROM agent_run WHERE run_id=?', (c['run_id'],)).fetchone()
    return row[0] if row else 0


def check_failed(c):
    """A line a deterministic check refuses: the voice check fails, the model's score is not the rule's, the tag
    does not fit the rule's score."""
    return c['voice_status'] == 'fail' or c['score_status'] == 'mismatch' or c['tag_status'] == 'conflict'


def check_reasons(c):
    why = []
    if c['voice_status'] == 'fail':
        findings = json.loads(c['voice_findings_json'] or '{}')
        codes = sorted({i.get('code') for v in (findings.values() if isinstance(findings, dict) else [])
                        for i in (v if isinstance(v, list) else []) if isinstance(i, dict) and i.get('code')})
        why.append('the voice check failed: ' + (', '.join(codes) or 'see the voice profile'))
    if c['score_status'] == 'mismatch':
        why.append(f'affectionDelta was {c["agent_delta"]} but the rule delta of this option is {c["rule_delta"]}')
    if c['tag_status'] == 'conflict':
        why.append(f'emotionTag {c["emotion_tag"]} does not fit the rule delta {c["rule_delta"]}')
    return why


TOKEN_KEYS = ('input_tokens', 'output_tokens', 'cache_read_input_tokens', 'cache_creation_input_tokens', 'reasoning_tokens')


def measure(calls):
    """What the model calls of a step cost, as the routes report it: `modelSeconds` (the sum of the call times = the time
    the same calls take one after another), `tokens` (summed over the calls that report usage, null when none does) with
    `tokensReportedFor` ('reported/live'), `costUsd` (where reported), and `callDetail` (run, route, seconds, usage per
    call). Nothing is estimated: a call without usage adds nothing to `tokens` and shows in `tokensReportedFor`."""
    live = [c for c in calls if c['mode'] == 'live']
    if not live:
        return {}
    got = [c for c in live if c.get('usage')]
    tokens = {k: sum(c['usage'].get(k, 0) for c in got) for k in TOKEN_KEYS
              if any(k in c['usage'] for c in got)} if got else None
    costs = [c['cost_usd'] for c in live if isinstance(c.get('cost_usd'), (int, float))]
    return {'modelSeconds': round(sum(c.get('elapsed') or 0 for c in live), 1), 'tokens': tokens,
            'tokensReportedFor': f'{len(got)}/{len(live)}', 'costUsd': round(sum(costs), 4) if costs else None,
            'callDetail': [{'runID': c['run_id'], 'route': f'{c["provider"]}/{c["model"]}/{c["effort"]}',
                            'seconds': c.get('elapsed'), 'usage': c.get('usage'), 'status': c.get('status')} for c in live]}


def _sha_file(path):
    return sha256_bytes(pathlib.Path(path).read_bytes())


def _resolve_event(event):
    table = contracts.eventsys_module('event_table')
    for row in table.entries():
        if event in (row['eventID'], row['gameEventID']):
            return row
    raise AgentqError('G020', f'not an event of the event table: {event}')


def heroines_of(ctx, game_event, wanted=None):
    conn = packetmod.open_content(ctx.content_db)
    try:
        cast = [r['cast_id'] for r in conn.execute(
            "SELECT cast_id FROM event_cast_binding WHERE event_id=? AND role='active' ORDER BY seq, cast_id",
            (game_event,))]
    finally:
        conn.close()
    cast = list(dict.fromkeys(cast))
    if wanted:
        unknown = [c for c in wanted if c not in cast]
        if unknown:
            raise AgentqError('G010', f'cast {",".join(unknown)} is not active in {game_event}')
        cast = [c for c in cast if c in wanted]
    return cast


def build_context(ctx, cfg, event):
    """Everything the graph reads to plan an event, deterministic and pinned: the event-table row, the beats, options,
    rule plan, present roles, relations, voice and persona. Returns {'designEvent', 'gameEvent', 'heroines', 'pins',
    'hash', 'plan'}; no model runs and nothing is written."""
    row = _resolve_event(event)
    game_event = row['gameEventID']
    cards_state = card_gate(ctx, game_event) if cfg.require_cards else None
    if cfg.refresh:
        batch.driver.refresh_inputs(ctx)
    heroines = heroines_of(ctx, game_event, cfg.heroines)
    pins = {'eventTable': sha256_text(canonical(row)), 'beats': {}, 'packets': {}, 'present': {}, 'persona': {},
            'voice': {}, 'relation': {}}
    if cards_state is not None:
        pins['cards'] = {'event': cards_state['eventCard'], 'options': cards_state['optionCards']}
    held = {h['optionID']: h for h in (cards_state or {}).get('held', ())}
    plan, skipped = [], {}
    conn = packetmod.open_content(ctx.content_db)
    try:
        for cast in heroines:
            beats, skipped[cast] = beatgen.plan(ctx, game_event, cast, with_skipped=True)
            pins['beats'][cast] = beats
            pins['packets'][cast], pins['present'][cast] = {}, {}
            for beat in beats:
                rng = packetmod.stage_range_row(ctx, game_event, beat, cast)
                packet, _speaker = packetmod.build_packet_object(conn, game_event, beat, cast, stage_range=rng)
                pins['packets'][cast][beat] = sha256_text(canonical(packet))
                scene = packet.get('sceneContext') or {}
                pins['present'][cast][beat] = sorted(p.get('castID') for p in scene.get('present', []))
                pins['relation'].setdefault(cast, scene.get('relation'))
                for o in packet['options']:
                    if o['ruleDelta'] is None:
                        skipped[cast][o['optionID']] = 'no rule score for this option'
                        continue
                    if o['optionID'] in held:
                        skipped[cast][o['optionID']] = (f'option card fit {held[o["optionID"]]["fit"]}: held until a '
                                                        'person fixes the option or the event (GraphHold)')
                        continue
                    plan.append({'cast': cast, 'beat': beat, 'option': o['optionID'], 'ruleDelta': o['ruleDelta'],
                                 'ruleTag': o['ruleTag']})
            assets = packetmod.load_cast_assets(ctx, cast)
            pins['persona'][cast] = assets['persona']['sha256']
            pins['voice'][cast] = assets['voice']['sha256']
    finally:
        conn.close()
    pins['drafts'] = cfg.drafts
    pins['draftBase'] = cfg.draft_base
    pins['rulePlan'] = sha256_text(canonical(plan))
    pins['relationsSource'] = _sha_file(pathlib.Path(ctx.repo_root) / 'db/voice/relations.json')
    prompts = pathlib.Path(ctx.prompt_path).parent
    pins['prompts'] = {pid: _sha_file(prompts / f'{pid}.md') for pid in (
        packetmod.SCENE_PROMPT_TEMPLATE_ID, gate.PROMPT_ID, gate.DEFAULT_READING_PROMPT)}
    exe = gate._execution(ctx)
    pins['routes'] = {'generate': exe, 'review': exe, 'read': exe, 'second': cfg.second_route}
    by_delta = {}
    for p in plan:
        by_delta[str(p['ruleDelta'])] = by_delta.get(str(p['ruleDelta']), 0) + 1
    return {'designEvent': row['eventID'], 'gameEvent': game_event, 'heroines': heroines, 'pins': pins,
            'hash': sha256_text(canonical(pins)),
            'plan': {'lines': len(plan), 'byDelta': by_delta, 'drafts': cfg.drafts,
                     'calls': sum(len(b) for b in pins['beats'].values()) * cfg.drafts,
                     'beats': {c: len(pins['beats'][c]) for c in heroines},
                     'notGenerated': {c: v for c, v in skipped.items() if v}}}


def card_gate(ctx, game_event):
    """Generation frame (PR 3): the line graph does not write lines for an event before its event card and every
    option card are approved by a person (`agentq.py card decide`). Raises GraphHold naming what is missing; returns
    the gate state (card hashes, pinned into the context, and the options whose fit is not ok, which hold)."""
    from . import cards
    conn = store.open_agent_db(ctx.agent_db)
    try:
        state = cards.gate(conn, game_event)
    finally:
        conn.close()
    if not state['ready']:
        raise GraphHold('cards: not approved yet: ' + '; '.join(state['missing'])
                        + ' (run `agentq.py card gen`, then a person approves with `card decide`)')
    return state


# ------------------------------------------------------------------ the nodes

class Nodes:
    def __init__(self, ctx, cfg=None):
        self.ctx = ctx
        self.cfg = cfg or Config()

    # -- records ---------------------------------------------------------------------------------------------------
    def _conn(self):
        conn = store.open_agent_db(self.ctx.agent_db)
        gate.ensure_tables(conn)       # the reviews, readings and decisions the nodes look at (idempotent)
        return conn

    def _step(self, state, node, status, t0, mark, *, scope='', attempt=1, execution=None, input_hash=None,
              output_hash=None, model_run_id=None, counts=None, note=None):
        new = runner.CALLS[mark:]
        live = [c for c in new if c['mode'] == 'live']
        counts = dict(counts or {}, **measure(new))
        conn = self._conn()
        try:
            graphdb.add_step(conn, state['graph_run_id'], node, status, scope=scope, attempt=attempt,
                             execution=execution, calls=len(live), replays=len(new) - len(live),
                             input_hash=input_hash, output_hash=output_hash, model_run_id=model_run_id,
                             counts=counts, seconds=time.monotonic() - t0, note=note)
        finally:
            conn.close()
        return len(live), len(new) - len(live)

    def _fail(self, state, node, t0, mark, reason, **kw):
        self._step(state, node, 'failed', t0, mark, note=reason, **kw)
        conn = self._conn()
        try:
            graphdb.set_status(conn, state['graph_run_id'], 'failed')
        finally:
            conn.close()
        raise GraphHold(f'{node}: {reason}')

    def _link(self, state, ids, origin):
        conn = self._conn()
        try:
            graphdb.link_candidates(conn, state['graph_run_id'], ids, origin)
        finally:
            conn.close()

    # -- context ---------------------------------------------------------------------------------------------------
    def context(self, state):
        t0, mark = time.monotonic(), len(runner.CALLS)
        info = build_context(self.ctx, self.cfg, state['event'])
        run_id = state.get('graph_run_id')
        conn = self._conn()
        try:
            if not run_id:
                run_id = str(uuid.uuid4())
                graphdb.start_run(conn, run_id, state['thread_id'], info['gameEvent'], info['designEvent'],
                                  info['heroines'], info['hash'])
        finally:
            conn.close()
        state = dict(state, graph_run_id=run_id)
        self._step(state, 'context', 'ok', t0, mark, input_hash=info['pins']['eventTable'], output_hash=info['hash'],
                   counts={'heroines': len(info['heroines']), 'workers': self.cfg.workers, **info['plan']})
        print(f'NODE context event={info["designEvent"]} heroines={",".join(info["heroines"])} '
              f'lines={info["plan"]["lines"]} calls={info["plan"]["calls"]} byDelta={info["plan"]["byDelta"]} '
              f'hash={info["hash"][:16]}')
        return {'graph_run_id': run_id, 'game_event': info['gameEvent'], 'design_event': info['designEvent'],
                'heroines': info['heroines'], 'context_hash': info['hash'], 'plan': info['plan'],
                'beats': info['pins']['beats'], 'pending': [], 'candidates': [], 'errors': {}, 'retry_done': [],
                'regen_used': [], 'second_ids': [], 'rejected': [], 'check_failed': [], 'call_errors': {},
                'drafts': self.cfg.drafts, 'draft_base': self.cfg.draft_base, 'drafts_done': [], 'review_failed': []}

    # -- generate / retry_format / regen_line: one call per heroine and beat -----------------------------------------
    def _calls(self, jobs, label):
        """jobs: [(key, prep)] -> {key: (run_id, receipt, packet path) | AgentqError}; side by side, `workers` at a time."""
        def one(job):
            key, prep = job
            try:
                return key, beatgen.call(self.ctx, prep, f'{label}.{key.replace("|", ".")}', self.cfg.canned,
                                         self.cfg.record, self.cfg.timeout)
            except AgentqError as e:      # a route that gave no run: the other calls are kept
                return key, e
        if not jobs:
            return {}
        if self.cfg.workers <= 1 or len(jobs) == 1:
            return dict(one(j) for j in jobs)
        with concurrent.futures.ThreadPoolExecutor(max_workers=min(self.cfg.workers, len(jobs))) as pool:
            return dict(pool.map(one, jobs))

    def _adopt_cached(self, state, node, key, prep, origin):
        """An input that already has a successful run costs no call: its candidates join this graph run."""
        conn = self._conn()
        try:
            ids = [r[0] for r in conn.execute('SELECT candidate_id FROM candidate WHERE run_id=?', (prep['runID'],))]
        finally:
            conn.close()
        self._link(state, ids, origin)
        self._step(state, node, 'cached', time.monotonic(), len(runner.CALLS), scope=key,
                   input_hash=prep['inputHash'], model_run_id=prep['runID'], counts={'candidates': len(ids)})
        print(f'NODE {node} {key} cached run={prep["runID"]} candidates={len(ids)}')
        return ids

    def _record_calls(self, state, node, jobs, done, t0, mark, pending, call_errors, reasons=None):
        """One step row per call (the node's calls are counted once, on the first row). A route failure (no run, a
        non-zero exit, a run that did not complete: the network, a retry deadline) is not a reply: it is recorded as a
        route failure and asked again with the identical input, no correction paragraph. `reasons` ({key: 'route' |
        'format'}) says why a retry was made."""
        reasons = reasons or {}
        for key, prep in jobs:
            got = done[key]
            route_fail = isinstance(got, AgentqError) or (
                got[1].get('status') != 'provider_completed' or got[1].get('exit_code') != 0)
            if route_fail:
                code, message = (got.code, got.message) if isinstance(got, AgentqError) else (
                    'ROUTE', f'the route gave no completed run (status {got[1].get("status")}, exit {got[1].get("exit_code")})')
                call_errors[key] = {'code': code, 'message': message, 'kind': node, 'route': True}
                self._step(state, node, 'failed', t0, mark, scope=key, execution=prep['execution'],
                           input_hash=prep['inputHash'], model_run_id=None if isinstance(got, AgentqError) else got[0],
                           counts={'failure': 'route', 'reason': reasons.get(key)}, note=f'route failure {code}: {message}')
                print(f'NODE {node} {key} route failure {code}: {message}')
            else:
                run_id, receipt, path = got
                pending.append({'key': key, 'cast': prep['castID'], 'beat': prep['beatID'], 'kind': node,
                                'draft': prep.get('draft'), 'runID': run_id, 'packetPath': str(path),
                                'inputHash': prep['inputHash'], 'only': prep['only']})
                self._step(state, node, 'ok', t0, mark, scope=key, execution=prep['execution'],
                           input_hash=prep['inputHash'], model_run_id=run_id,
                           counts={'options': len(prep['only']), 'elapsed': receipt.get('elapsed_seconds'),
                                   'reason': reasons.get(key)})
            mark, t0 = len(runner.CALLS), time.monotonic()   # the calls of the node are counted on the first row

    def generate(self, state):
        t0, mark = time.monotonic(), len(runner.CALLS)
        event, pending, candidates, jobs = state['game_event'], [], list(state.get('candidates', [])), []
        drafts_done = list(state.get('drafts_done', []))
        for cast in state['heroines']:
            for beat in state['beats'][cast]:
                for n in range(state.get('drafts', self.cfg.drafts)):
                    n += state.get('draft_base', self.cfg.draft_base)
                    key = call_key(cast, beat, n)
                    prep = beatgen.prepare(self.ctx, event, beat, cast, draft=n)
                    if prep['cached']:
                        candidates += self._adopt_cached(state, 'generate', key, prep, 'generate')
                        drafts_done.append(key)
                    else:
                        jobs.append((key, prep))
        done = self._calls(jobs, 'beat')
        call_errors = {}
        self._record_calls(state, 'generate', jobs, done, t0, mark, pending, call_errors)
        return {'pending': pending, 'candidates': sorted(set(candidates)), 'call_errors': call_errors,
                'drafts_done': sorted(set(drafts_done))}

    def retry_format(self, state):
        t0, mark = time.monotonic(), len(runner.CALLS)
        event, pending, retry_done = state['game_event'], [], list(state.get('retry_done', []))
        candidates, jobs, drafts_done = list(state.get('candidates', [])), [], list(state.get('drafts_done', []))
        reasons = {}
        for key, err in sorted(state.get('errors', {}).items()):
            if key in retry_done:
                continue
            cast, beat, draft = parse_key(key)
            # a reply that failed the format check goes back with its error; a call that gave no reply (a route failure)
            # is asked again with the identical input and no correction
            correction = None if err.get('call') else {'kind': 'format',
                                                       'errors': [{'code': err['code'], 'message': err['message']}]}
            reasons[key] = 'route' if err.get('call') else 'format'
            prep = beatgen.prepare(self.ctx, event, beat, cast, correction=correction, draft=draft)
            retry_done.append(key)
            if prep['cached']:
                candidates += self._adopt_cached(state, 'retry_format', key, prep, 'retry_format')
                drafts_done.append(key)
            else:
                jobs.append((key, prep))
        done = self._calls(jobs, 'beat-retry')
        call_errors = {}
        self._record_calls(state, 'retry_format', jobs, done, t0, mark, pending, call_errors, reasons)
        return {'pending': pending, 'retry_done': retry_done, 'errors': {}, 'candidates': sorted(set(candidates)),
                'call_errors': call_errors, 'drafts_done': sorted(set(drafts_done))}

    def regen_line(self, state):
        t0, mark = time.monotonic(), len(runner.CALLS)
        event, used = state['game_event'], list(state.get('regen_used', []))
        conn = self._conn()
        try:
            rows = _cands(conn, list(state.get('check_failed', [])) + list(state.get('rejected', []))
                          + list(state.get('review_failed', [])))
            review_note = {}
            for c in rows:
                if c['candidate_id'] in state.get('review_failed', []):
                    st = gate.review_state(conn, c)
                    bits = []
                    for r in (st['reviews'] if st else []):
                        if r['verdict'] == 'fail' or r['score'] <= 2:
                            flags = [f'{f["axis"]}/{f["fit"]}: {f["reason"]}' for f in json.loads(r['flags_json'])]
                            bits.append(f'{r["note"]}' + (' (' + '; '.join(flags) + ')' if flags else ''))
                    review_note[c['candidate_id']] = ' / '.join(bits)
            reading_note = {}
            for c in rows:
                rd = gate._latest_reading(conn, c['candidate_id'], gate.lines_sha(effective_lines(c)))
                if rd is not None and rd['verdict'] == 'reject':
                    reading_note[c['candidate_id']] = rd['reading']
            cells = {}
            for c in rows:
                if slot_key(c) in used or c['review_status'] != 'pending':
                    continue
                why = check_reasons(c) + ([f'the editor rejected it: {reading_note[c["candidate_id"]]}']
                                          if c['candidate_id'] in reading_note else []) + (
                    [f'the reviewer failed it: {review_note[c["candidate_id"]]}'] if review_note.get(c['candidate_id']) else [])
                cells.setdefault(slot_key(c), []).append((c, why))
            by_call = {}
            for cell, items in cells.items():
                by_call.setdefault(call_key(items[0][0]['cast_id'], items[0][0]['beat_id']), []).append((cell, items))
            jobs, replaced, cached_ids = [], {}, []
            for key, cells_ in sorted(by_call.items()):
                cast, beat, _draft = parse_key(key)
                correction = {'kind': 'regen', 'items': []}
                for cell, items in sorted(cells_, key=lambda x: x[0]):
                    c0, why0 = items[0]
                    reason = ' | '.join(why0)
                    if len(items) > 1:
                        reason += f' (the other {len(items) - 1} draft(s) of this line failed a check too)'
                    correction['items'].append({'optionID': c0['option_id'], 'draft': effective_lines(c0), 'why': reason})
                    used.append(cell)
                    for c, ws in items:
                        replaced[c['candidate_id']] = ' | '.join(ws)[:300]
                prep = beatgen.prepare(self.ctx, event, beat, cast, correction=correction,
                                       only=[i['optionID'] for i in correction['items']])
                if prep['cached']:
                    cached_ids += self._adopt_cached(state, 'regen_line', key, prep, 'regen_line')
                else:
                    jobs.append((key, prep))
            # The rejected drafts leave the queue (a machine reject, logged); each line has one regeneration.
            with store.transaction(conn):
                for cid, why in replaced.items():
                    conn.execute("UPDATE candidate SET review_status='rejected' WHERE candidate_id=? AND "
                                 "review_status='pending'", (cid,))
                    store.append_log(conn, cid, 'reject', 'line-graph', utc_now(), f'line graph: regenerated ({why})')
        finally:
            conn.close()
        done = self._calls(jobs, 'beat-regen')
        pending, call_errors = [], {}
        self._record_calls(state, 'regen_line', jobs, done, t0, mark, pending, call_errors)
        return {'pending': pending, 'regen_used': used, 'check_failed': [], 'rejected': [], 'review_failed': [],
                'call_errors': call_errors,
                'candidates': sorted(set(state.get('candidates', [])) | set(cached_ids))}

    # -- checks ----------------------------------------------------------------------------------------------------
    def checks(self, state):
        t0, mark = time.monotonic(), len(runner.CALLS)
        candidates, errors = list(state.get('candidates', [])), {}
        origin_of, drafts_done = {}, set(state.get('drafts_done', []))
        # A call that gave no reply at all (the route failed) is asked once more, like a format error; a retry or a
        # regeneration that gives no reply is not asked again (its step row says failed, the report says which lines
        # are missing, and `graph run --fresh` fills them: every other result is cached).
        for key, e in sorted(state.get('call_errors', {}).items()):
            if e.get('kind') == 'generate':
                errors[key] = {'code': e['code'], 'message': e['message'], 'call': True}
        for p in state.get('pending', []):
            res = beatgen.ingest(self.ctx, p['runID'], p['packetPath'], p['only'])
            candidates += res['candidateIDs']
            origin_of.update({cid: p['kind'] for cid in res['candidateIDs']})
            if res['status'] == 'format_failed':
                errors[p['key']] = {'code': res['error']['code'], 'message': res['error']['message'], 'call': False}
            elif p['kind'] in ('generate', 'retry_format'):
                drafts_done.add(p['key'])
            print(f'NODE checks {p["key"]} {p["kind"]} run={p["runID"]} {res["status"]} '
                  f'candidates={len(res["candidateIDs"])}'
                  + (f' error={res["error"]["code"]}' if res['error'] else ''))
        candidates = sorted(set(candidates))
        for kind in ('generate', 'retry_format', 'regen_line'):
            self._link(state, [c for c, k in origin_of.items() if k == kind], kind)
        conn = self._conn()
        try:
            all_rows = _cands(conn, candidates)
        finally:
            conn.close()
        rows = [c for c in all_rows if c['review_status'] == 'pending']
        used = set(state.get('regen_used', []))
        # A cell (beat, option, heroine) needs a regeneration when none of its drafts passed the checks.
        cells = {}
        for c in rows:
            cells.setdefault(slot_key(c), []).append(c)
        failed = [c['candidate_id'] for cell, cs in cells.items() if cell not in used and all(check_failed(c) for c in cs)
                  for c in cs]
        # A draft counts as written when its reply was ingested; a retry covers the rest.
        missing = {}
        for cast, beats in state['beats'].items():
            for beat in beats:
                for n in range(state.get('drafts', 1)):
                    key = call_key(cast, beat, n + state.get('draft_base', 0))
                    if key not in drafts_done:
                        missing[key] = errors.get(key) or {'code': 'F001', 'message': 'no reaction was queued for this draft',
                                                           'call': False}
        tally = {'voice': {}, 'score': {}, 'tag': {}}
        for c in rows:
            tally['voice'][c['voice_status']] = tally['voice'].get(c['voice_status'], 0) + 1
            tally['score'][c['score_status']] = tally['score'].get(c['score_status'], 0) + 1
            tally['tag'][c['tag_status']] = tally['tag'].get(c['tag_status'], 0) + 1
        counts = {'candidates': len(candidates), 'pending': len(rows), 'checkFailed': len(failed),
                  'draftsCheckFailed': sum(check_failed(c) for c in rows), 'missingCalls': len(missing), **tally}
        self._step(state, 'checks', 'ok', t0, mark, counts=counts,
                   output_hash=sha256_text(canonical([r['candidate_id'] for r in rows])))
        print(f'NODE checks voice={tally["voice"]} score={tally["score"]} tag={tally["tag"]} '
              f'checkFailed={len(failed)} missingCalls={len(missing)}')
        return {'pending': [], 'candidates': candidates, 'check_failed': failed, 'errors': missing,
                'call_errors': {}, 'drafts_done': sorted(drafts_done)}

    # -- review / review_second -------------------------------------------------------------------------------------
    def _eligible(self, state, conn):
        """The candidates that go to the models: pending and not refused by a deterministic check."""
        return [c for c in _cands(conn, state.get('candidates', []))
                if c['review_status'] == 'pending' and not check_failed(c)]

    def _auto_counts(self, conn, ids):
        counts = {}
        for c in _cands(conn, ids):
            st = gate.review_state(conn, c)
            key = st['status'] if st else 'unreviewed'
            counts[key] = counts.get(key, 0) + 1
        return counts

    def review(self, state):
        t0, mark = time.monotonic(), len(runner.CALLS)
        execution = gate._execution(self.ctx)
        conn = self._conn()
        try:
            ids = [c['candidate_id'] for c in self._eligible(state, conn)]
        finally:
            conn.close()
        if not ids:
            self._step(state, 'review', 'skipped', t0, mark, note='no candidate to review')
            return {'second_ids': []}
        conn = self._conn()
        try:
            cached = conn.execute(
                f'SELECT count(DISTINCT candidate_id) FROM gate_review WHERE candidate_id IN ({",".join("?" for _ in ids)}) '
                'AND provider=? AND model=? AND effort=? AND coalesce(prompt_id, ?)=?',
                (*ids, execution['provider'], execution['model'], execution['effort'], gate.LEGACY_PROMPT_ID,
                 gate.PROMPT_ID)).fetchone()[0]
        finally:
            conn.close()
        code = gate.cmd_review(self.ctx, ids, state['game_event'], self.cfg.canned, self.cfg.record, self.cfg.timeout,
                               split_by_cast=state.get('drafts', 1) > 1, workers=self.cfg.workers)
        conn = self._conn()
        try:
            rows = conn.execute(
                f'SELECT * FROM gate_review WHERE candidate_id IN ({",".join("?" for _ in ids)}) AND provider=? '
                'AND model=? AND effort=? AND coalesce(prompt_id, ?)=?',
                (*ids, execution['provider'], execution['model'], execution['effort'], gate.LEGACY_PROMPT_ID,
                 gate.PROMPT_ID)).fetchall()
            cands = {c['candidate_id']: c for c in _cands(conn, ids)}
            second = []
            for cid in ids:
                c = cands[cid]
                if c['rule_delta'] == TWO_ROUTE_DELTA:
                    st = gate.review_state(conn, c)
                    if st is not None and st['status'] == gate.NEEDS_SECOND and 'claude' in st['missing']:
                        second.append(cid)
            auto = self._auto_counts(conn, ids)
        finally:
            conn.close()
        if code != 0 and not rows:
            self._fail(state, 'review', t0, mark, 'the review run failed (nothing was reviewed)', execution=execution)
        last = max(rows, key=lambda r: r['review_id']) if rows else None
        counts = {'reviewed': len(rows), 'modelPass': sum(r['verdict'] == 'pass' for r in rows),
                  'modelFail': sum(r['verdict'] == 'fail' for r in rows),
                  'scoreLE3': sum(r['score'] <= gate.HUMAN_CHECK_SCORE for r in rows),
                  'minus5': sum(cands[r['candidate_id']]['rule_delta'] == TWO_ROUTE_DELTA for r in rows),
                  'needsSecond': len(second), 'auto': auto, 'cacheHits': cached}
        status = 'ok' if len(rows) == len(ids) and code == 0 else 'failed'
        self._step(state, 'review', status, t0, mark, execution=execution, input_hash=last and last['input_hash'],
                   output_hash=last and last['output_sha256'], model_run_id=last and last['run_id'], counts=counts)
        if status == 'failed':
            conn = self._conn()
            try:
                graphdb.set_status(conn, state['graph_run_id'], 'failed')
            finally:
                conn.close()
            raise GraphHold(f'review: {len(ids) - len(rows)} candidate(s) not reviewed (format or route failure)')
        print(f'NODE review reviewed={counts["reviewed"]} modelPass={counts["modelPass"]} '
              f'modelFail={counts["modelFail"]} scoreLE3={counts["scoreLE3"]} needsSecond={len(second)}')
        return {'second_ids': second}

    def review_second(self, state):
        t0, mark = time.monotonic(), len(runner.CALLS)
        second = state.get('second_ids', [])
        execution = runner.parse_route(self.cfg.second_route)
        ctx2 = dataclasses.replace(self.ctx, execution=execution)
        code = gate.cmd_review(ctx2, second, state['game_event'], self.cfg.canned, self.cfg.record, self.cfg.timeout,
                               needs_second=True, split_by_cast=state.get('drafts', 1) > 1, workers=self.cfg.workers)
        conn = self._conn()
        try:
            rows = conn.execute(
                f'SELECT * FROM gate_review WHERE candidate_id IN ({",".join("?" for _ in second)}) AND provider=? '
                'AND model=? AND effort=? AND coalesce(prompt_id, ?)=?',
                (*second, execution['provider'], execution['model'], execution['effort'], gate.LEGACY_PROMPT_ID,
                 gate.PROMPT_ID)).fetchall()
            states = {}
            for c in _cands(conn, second):
                st = gate.review_state(conn, c)
                states[c['candidate_id']] = st['status'] if st else None
        finally:
            conn.close()
        last = max(rows, key=lambda r: r['review_id']) if rows else None
        counts = {'lines': len(second), 'reviewed': len(rows), 'modelPass': sum(r['verdict'] == 'pass' for r in rows),
                  'modelFail': sum(r['verdict'] == 'fail' for r in rows),
                  'autoPass': sum(s == 'pass' for s in states.values()),
                  'autoFail': sum(s == 'fail' for s in states.values()),
                  'needsHuman': sum(s == gate.NEEDS_HUMAN for s in states.values()),
                  'stillWaiting': sum(s == gate.NEEDS_SECOND for s in states.values())}
        status = 'ok' if code == 0 else 'failed'
        self._step(state, 'review_second', status, t0, mark, execution=execution,
                   input_hash=last and last['input_hash'], output_hash=last and last['output_sha256'],
                   model_run_id=last and last['run_id'], counts=counts)
        if status == 'failed':
            conn = self._conn()
            try:
                graphdb.set_status(conn, state['graph_run_id'], 'failed')
            finally:
                conn.close()
            raise GraphHold('review_second: the Claude review failed; nothing is substituted (route hold)')
        print(f'NODE review_second lines={len(second)} autoPass={counts["autoPass"]} autoFail={counts["autoFail"]} '
              f'needsHuman={counts["needsHuman"]}')
        return {'second_ids': []}

    # -- select ----------------------------------------------------------------------------------------------------
    def select(self, state):
        """Best of the drafts: per cell (beat, option, heroine) keep the draft with the best review status, then the best
        score (for -5 the lower of the two routes), then the better grok score, then the lower draft number. The other
        drafts are superseded with the reason in review_log; a draft that failed a check while another passed is a machine
        reject. Only the kept draft is read and goes to the site. No model call; the choice is a graph_step."""
        t0, mark = time.monotonic(), len(runner.CALLS)
        conn = self._conn()
        try:
            rows = [c for c in _cands(conn, state.get('candidates', [])) if c['review_status'] == 'pending']
            cells = {}
            for c in rows:
                cells.setdefault(slot_key(c), []).append(c)
            choices, changes = [], []
            several = state.get('drafts', 1) > 1
            for cell, cs in sorted(cells.items()):
                drafts = []
                for c in cs:
                    st = gate.review_state(conn, c)
                    reviews = {r['provider']: r['score'] for r in (st['reviews'] if st else [])}
                    drafts.append({'candidateID': c['candidate_id'], 'draft': draft_of(conn, c),
                                   'status': st['status'] if st else 'unreviewed', 'scores': reviews,
                                   'checkFailed': check_failed(c), 'row': c})
                eligible = [d for d in drafts if not d['checkFailed'] and d['status'] in ('pass', gate.NEEDS_HUMAN, 'fail')]
                best = max(eligible, key=select_key) if eligible and several else None
                choices.append({'cell': cell, 'chosen': best and best['candidateID'],
                                'drafts': [{k: v for k, v in d.items() if k != 'row'} for d in drafts]})
                if best is None:
                    continue
                for d in drafts:
                    if d is best:
                        continue
                    if d['checkFailed']:
                        changes.append((d['candidateID'], 'reject',
                                        'line graph: not kept (a check refused it: ' + '; '.join(check_reasons(d['row'])) + ')'))
                    elif d['status'] in ('pass', gate.NEEDS_HUMAN, 'fail'):
                        changes.append((d['candidateID'], 'supersede',
                                        f'line graph: best of {len(drafts)} drafts kept #{best["candidateID"]} '
                                        f'({select_label(best)}); this draft: {select_label(d)}'))
            with store.transaction(conn):
                for cid, action, note in changes:
                    conn.execute("UPDATE candidate SET review_status=? WHERE candidate_id=? AND review_status='pending'",
                                 ('rejected' if action == 'reject' else 'superseded', cid))
                    store.append_log(conn, cid, action, 'line-graph', utc_now(), note)
            # The review is a filter: a line it failed (one draft, or the best of several) is written again once.
            used = set(state.get('regen_used', []))
            dropped = {cid for cid, _a, _n in changes}
            failed = []
            for c in _cands(conn, state.get('candidates', [])):
                if c['review_status'] != 'pending' or c['candidate_id'] in dropped or slot_key(c) in used or check_failed(c):
                    continue
                st = gate.review_state(conn, c)
                if st is not None and st['status'] == 'fail':
                    failed.append(c['candidate_id'])
        finally:
            conn.close()
        kept = sum(1 for c in choices if c['chosen'])
        self._step(state, 'select', 'ok', t0, mark,
                   output_hash=sha256_text(canonical([(c['cell'], c['chosen']) for c in choices])),
                   counts={'mode': 'best of N' if several else 'filter', 'cells': len(choices),
                           'kept': kept if several else len(choices), 'superseded': sum(a == 'supersede' for _i, a, _n in changes),
                           'rejectedByChecks': sum(a == 'reject' for _i, a, _n in changes), 'reviewFailed': len(failed),
                           'choices': choices if several else []})
        print(f'NODE select mode={"best of N" if several else "filter"} cells={len(choices)} kept={kept if several else len(choices)} '
              f'superseded={sum(a == "supersede" for _i, a, _n in changes)} '
              f'rejectedByChecks={sum(a == "reject" for _i, a, _n in changes)} reviewFailed={len(failed)}')
        return {'review_failed': failed}

    # -- read ------------------------------------------------------------------------------------------------------
    def read(self, state):
        t0, mark = time.monotonic(), len(runner.CALLS)
        execution = gate._execution(self.ctx)
        conn = self._conn()
        try:
            ids = [c['candidate_id'] for c in self._eligible(state, conn)]
        finally:
            conn.close()
        if not ids:
            self._step(state, 'read', 'skipped', t0, mark, note='no candidate to read')
            return {'rejected': []}
        result = gate.read_candidates(self.ctx, ids, state['game_event'], self.cfg.canned, self.cfg.record,
                                      self.cfg.timeout, gate.DEFAULT_READING_PROMPT, self.cfg.workers)
        retried = 0
        if result['unread']:
            # A reading whose call or reply failed: one more call for those candidates only.
            retried = len(result['unread'])
            again = gate.read_candidates(self.ctx, result['unread'], state['game_event'], self.cfg.canned,
                                         self.cfg.record, self.cfg.timeout, gate.DEFAULT_READING_PROMPT,
                                         self.cfg.workers)
            result['runs'] += again['runs']
            result['unread'] = again['unread']
        conn = self._conn()
        try:
            rows = {}
            for c in _cands(conn, ids):
                rd = gate._latest_reading(conn, c['candidate_id'], gate.lines_sha(effective_lines(c)), current=True)
                if rd is not None:
                    rows[c['candidate_id']] = rd
            by_id = {c['candidate_id']: c for c in _cands(conn, ids)}
        finally:
            conn.close()
        verdicts = {}
        for rd in rows.values():
            verdicts[rd['verdict']] = verdicts.get(rd['verdict'], 0) + 1
        counts = {'candidates': len(ids), 'read': len(rows), 'unread': len(ids) - len(rows), 'verdicts': verdicts,
                  'reReadCalls': retried, 'cacheHits': len(result.get('cached') or []),
                  'revisionChecks': {k: sum(1 for r in rows.values() if r['revision_check'] == k)
                                     for k in ('pass', 'warn', 'fail')}}
        status = 'ok' if not result['unread'] else 'failed'
        self._step(state, 'read', status, t0, mark, execution=execution, counts=counts,
                   output_hash=sha256_text(canonical({str(k): v['verdict'] for k, v in sorted(rows.items())})))
        if status == 'failed':
            conn = self._conn()
            try:
                graphdb.set_status(conn, state['graph_run_id'], 'failed')
            finally:
                conn.close()
            raise GraphHold(f'read: {len(result["unread"])} candidate(s) have no reading after a second call '
                            '(route or format failure); run again to read them')
        used = set(state.get('regen_used', []))
        rejected = [cid for cid, rd in rows.items() if rd['verdict'] == 'reject' and slot_key(by_id[cid]) not in used]
        print(f'NODE read verdicts={verdicts} rejected={len(rejected)} reReadCalls={retried}')
        return {'rejected': rejected}

    # -- export / human / promote ----------------------------------------------------------------------------------
    def export(self, state):
        t0, mark = time.monotonic(), len(runner.CALLS)
        out_dir = pathlib.Path(self.cfg.export_dir or (pathlib.Path(self.ctx.agent_db).resolve().parent / 'graph-exports'))
        path = out_dir / state['graph_run_id'] / 'review-queue.json'
        gate.cmd_export(self.ctx, str(path))
        items = json.loads(path.read_text(encoding='utf-8'))['items']
        mine = set(state.get('candidates', []))
        exported = sorted(i['candidateID'] for i in items if i['candidateID'] in mine)
        conn = self._conn()
        try:
            summary = event_summary(conn, state['candidates'], exported)
        finally:
            conn.close()
        self._step(state, 'export', 'ok', t0, mark, output_hash=sha256_bytes(path.read_bytes()),
                   counts={'queueItems': len(items), 'exportedFromThisRun': len(exported), **summary})
        print(f'NODE export items={len(items)} fromThisRun={len(exported)} auto={summary["auto"]} file={path}')
        return {'export': {'path': str(path), 'ids': exported, 'summary': summary}}

    def human(self, state):
        from langgraph.types import interrupt
        t0, mark = time.monotonic(), len(runner.CALLS)
        conn = self._conn()
        try:
            last = conn.execute("SELECT status FROM graph_step WHERE graph_run_id=? AND node='human' "
                                'ORDER BY step_id DESC LIMIT 1', (state['graph_run_id'],)).fetchone()
            if last is None or last['status'] != 'waiting':
                graphdb.add_step(conn, state['graph_run_id'], 'human', 'waiting', calls=0,
                                 counts={'candidates': len(state['export']['ids'])}, note='waiting for site decisions')
                graphdb.set_status(conn, state['graph_run_id'], 'waiting_human')
        finally:
            conn.close()
        payload = {'waitingFor': 'collab decisions', 'exportFile': state['export']['path'],
                   'candidateIDs': state['export']['ids'], 'graphRunID': state['graph_run_id'],
                   'next': ['deploy the site: bash tools/collab-site/deploy.sh (from the checkout that holds .env.local)',
                            'the reviewer decides on the site',
                            'MIYEONSI_SEED_AUTHORITY=db-seed python3 -m db.tools.collab pull --accept-reviews',
                            'python3.14 -m db.tools.agentq.graph resume --event ' + state['design_event']]}
        answer = interrupt(payload)
        allow_partial = bool(isinstance(answer, dict) and answer.get('allowPartial'))
        conn = self._conn()
        try:
            decided = {}
            for cid in state['export']['ids']:
                d = gate._latest_decision(conn, cid)
                if d is not None:
                    decided[cid] = d['decision']
            promoted = [cid for cid in decided if (gate._latest_decision(conn, cid)['promoted_job'] is not None)]
        finally:
            conn.close()
        undecided = [cid for cid in state['export']['ids'] if cid not in decided]
        ready = (not undecided) or allow_partial
        conn = self._conn()
        try:
            graphdb.add_step(conn, state['graph_run_id'], 'human', 'ok' if ready else 'waiting', calls=0,
                             counts={'decided': len(decided), 'undecided': len(undecided), 'promoted': len(promoted),
                                     'decisions': {k: list(decided.values()).count(k) for k in set(decided.values())}},
                             note=None if ready else f'{len(undecided)} candidate(s) still undecided')
            graphdb.set_status(conn, state['graph_run_id'], 'running' if ready else 'waiting_human')
        finally:
            conn.close()
        print(f'NODE human decided={len(decided)} undecided={len(undecided)} promoted={len(promoted)} ready={ready}')
        return {'human': {'ready': ready, 'decided': {str(k): v for k, v in decided.items()}, 'undecided': undecided}}

    def promote(self, state):
        t0, mark = time.monotonic(), len(runner.CALLS)
        conn = self._conn()
        try:
            todo, promoted, jobs = [], [], []
            for cid in state['export']['ids']:
                d = gate._latest_decision(conn, cid)
                if d is None or d['decision'] == 'reject':
                    continue
                if d['promoted_job'] is not None and d['reverted_job'] is None:
                    promoted.append(cid)
                    jobs.append(d['promoted_job'])
                else:
                    todo.append(cid)
        finally:
            conn.close()
        if todo:
            try:
                code = gate.cmd_promote(self.ctx, todo, write_manuscript=True)
            except AgentqError as e:
                self._fail(state, 'promote', t0, mark, f'{e.code}: {e.message}')
            if code != 0:
                self._fail(state, 'promote', t0, mark, 'gate promote failed')
            conn = self._conn()
            try:
                for cid in todo:
                    d = gate._latest_decision(conn, cid)
                    if d is not None and d['promoted_job'] is not None:
                        promoted.append(cid)
                        jobs.append(d['promoted_job'])
            finally:
                conn.close()
        finish = {}
        if promoted:
            repo = pathlib.Path(self.ctx.repo_root)
            env = dict(os.environ, PYTHONPATH=str(repo), PYTHONDONTWRITEBYTECODE='1')
            for name, argv in self.cfg.finish_steps:
                done = subprocess.run([sys.executable, *argv], cwd=str(repo), env=env, capture_output=True, text=True)
                finish[name] = 'PASS' if done.returncode == 0 else 'FAIL'
                print(f'NODE promote {name}: {finish[name]}')
                if done.returncode != 0:
                    tail = (done.stderr or done.stdout).strip().splitlines()[-3:]
                    self._fail(state, 'promote', t0, mark, f'{name} failed: {" / ".join(tail)}',
                               counts={'promoted': len(promoted), 'finish': finish})
        job = jobs[-1] if jobs else None
        self._step(state, 'promote', 'ok' if promoted else 'skipped', t0, mark, output_hash=job,
                   counts={'promoted': len(promoted), 'jobs': sorted(set(jobs)), 'finish': finish})
        conn = self._conn()
        try:
            graphdb.set_status(conn, state['graph_run_id'], 'done', approval_job_id=job)
        finally:
            conn.close()
        print(f'NODE promote promoted={len(promoted)} job={job}')
        return {'promote': {'promoted': promoted, 'jobs': sorted(set(jobs)), 'finish': finish}}


# ------------------------------------------------------------------ routing (pure functions of the state)

def route_after_checks(state):
    if state.get('errors') and any(k not in state.get('retry_done', []) for k in state['errors']):
        return 'retry_format'
    if state.get('check_failed'):
        return 'regen_line'
    return 'review'


def route_after_review(state):
    return 'review_second' if state.get('second_ids') else 'select'


def route_after_select(state):
    """The review filters: a line it failed goes back for one rewrite (regen_line), the others go to the reading."""
    return 'regen_line' if state.get('review_failed') else 'read'


STATUS_RANK = {'pass': 2, gate.NEEDS_HUMAN: 1, 'fail': 0}


def select_key(d):
    """Order of the drafts of a cell, best first when maximised: review status, then the review score (for -5 the lower
    of the two routes), then the grok score, then the lower draft number."""
    scores = d['scores']
    return (STATUS_RANK.get(d['status'], -1), min(scores.values()) if scores else 0, scores.get('grok', 0), -d['draft'])


def select_label(d):
    scores = '/'.join(f'{k[0].upper()}{v}' for k, v in sorted(d['scores'].items(), key=lambda kv: kv[0] != 'grok'))
    return f'{d["status"]} {scores}'


def route_after_read(state):
    """`rejected` holds only lines the reading rejected whose slot has not been regenerated (the read node filters)."""
    return 'regen_line' if state.get('rejected') else 'export'


def route_after_human(state):
    return 'promote' if state.get('human', {}).get('ready') else 'human'


# ------------------------------------------------------------------ report

def event_summary(conn, candidate_ids, exported_ids=()):
    """Counts of this run's lines for the report: by reading verdict, rejected, exported, and by automatic review
    status (pass, fail, needs_human = the human-check label for a review score of 3 or lower)."""
    out = {'lines': 0, 'rejectedByChecks': 0, 'regenerated': 0, 'read': {}, 'auto': {},
           'exported': len(list(exported_ids))}
    cands = _cands(conn, candidate_ids)
    for c in cands:
        out['lines'] += 1
        log = conn.execute("SELECT note FROM review_log WHERE candidate_id=? AND actor='line-graph' ORDER BY log_id DESC "
                           'LIMIT 1', (c['candidate_id'],)).fetchone()
        if c['review_status'] == 'superseded' and log is not None:
            out['draftsSuperseded'] = out.get('draftsSuperseded', 0) + 1
            out['lines'] -= 1
            continue
        if c['review_status'] == 'rejected' and log is not None:
            replaced = any(o['cast_id'] == c['cast_id'] and o['option_id'] == c['option_id']
                           and o['beat_id'] == c['beat_id'] and o['candidate_id'] > c['candidate_id'] for o in cands)
            out['regenerated' if replaced else 'rejectedByChecks'] += 1
            continue
        rd = gate._latest_reading(conn, c['candidate_id'], gate.lines_sha(effective_lines(c)), current=True)
        if rd is None:
            key = 'checkFailed' if check_failed(c) else 'unread'
        elif rd['verdict'] == 'revise':
            key = 'revise_accepted' if rd['revision_check'] in ('pass', 'warn') else 'revise_voice_fail'
        else:
            key = rd['verdict']
        out['read'][key] = out['read'].get(key, 0) + 1
        st = gate.review_state(conn, c)
        akey = st['status'] if st else 'unreviewed'
        out['auto'][akey] = out['auto'].get(akey, 0) + 1
    return out

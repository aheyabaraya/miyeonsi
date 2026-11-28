"""Nodes of the line graph (graph.py). Plain Python: no LangGraph import, so the nodes run and test on any Python.

The graph gives an event of the event table and asks for every heroine reaction line of it: every beat she is in, every
option (rule delta +5, 0 and -5), every present heroine. Each node wraps one existing piece of engineering and owns one
verifiable responsibility; none of them re-implements a check:

  context        deterministic   the event's beats, options, rule plan, present roles, relations, voice, persona and
                                 editing rules, pinned by hash
  generate       model           ONE call per heroine for all her beats and options (batch.py, heroine_reaction.v7)
  checks         deterministic   format (F-codes), voice check, score against the rule, tag against the score
                                 (`output.validate_batch`, `ingest.insert_reactions`); the same code a one-beat run uses
  retry_format   model           at most one retry per heroine, over the beats whose reply failed the format, with the error
  review         model           ONE call for the event's candidates (`gate.cmd_review`, manuscript_gate.v1)
  review_second  model (Claude)  ONE call, only when -5 lines wait for their second route (F127, `--needs-second`)
  read           model           ONE call for the event (`readbatch.read_batch`, editor_reading.v4, local-edit validator)
  regen_line     model           one regeneration per line a check or the reading rejected, then back to checks
  export         deterministic   `gate.cmd_export`: the candidates whose current reading passes
  human          interrupt       waits for the site decisions (`collab pull --accept-reviews`)
  promote        deterministic   `gate.cmd_promote` (the DB-06 job), then seed-scenes, yeardb export, the data checks

The controller (this module and graph.py) owns the state and the acceptance: a model reply is parsed and checked by the
existing code before anything is kept, an input hash that already has a result is not run again, and nothing is
approved, promoted or decided here except by the human node's decisions.
"""
import concurrent.futures, dataclasses, json, os, pathlib, subprocess, sys, time, uuid
from .hashing import AgentqError, canonical, sha256_bytes, sha256_text, utc_now
from . import batch, contracts, gate, graphdb, packet as packetmod, readbatch, runner, store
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
    workers: int = 3
    second_route: str = SECOND_ROUTE
    heroines: list | None = None
    export_dir: pathlib.Path | None = None
    finish_steps: tuple = DEFAULT_FINISH
    refresh: bool = True


# ------------------------------------------------------------------ small helpers

def _cands(conn, ids):
    ids = sorted(set(ids))
    if not ids:
        return []
    return conn.execute(f'SELECT * FROM candidate WHERE candidate_id IN ({",".join("?" for _ in ids)}) '
                        'ORDER BY candidate_id', ids).fetchall()


def slot_key(c):
    return f'{c["beat_id"]}|{c["option_id"]}|{c["cast_id"]}'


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
    rule plan, present roles, relations, voice, persona and editing rules. Returns {'designEvent', 'gameEvent',
    'heroines', 'pins', 'hash', 'plan'}; no model runs and nothing is written."""
    row = _resolve_event(event)
    game_event = row['gameEventID']
    if cfg.refresh:
        batch.driver.refresh_inputs(ctx)
    heroines = heroines_of(ctx, game_event, cfg.heroines)
    pins = {'eventTable': sha256_text(canonical(row)), 'beats': {}, 'packets': {}, 'present': {}, 'persona': {},
            'voice': {}, 'relation': {}}
    plan, skipped = [], {}
    for cast in heroines:
        packet = batch.build_batch_packet(ctx, game_event, cast)
        beats = packet['beats']
        skipped[cast] = batch.beat_ids_for(ctx, game_event, cast, with_skipped=True)[1]
        write = packet.get('write') or {}
        pins['beats'][cast] = [b['beatID'] for b in beats]
        pins['packets'][cast] = sha256_text(canonical(packet))
        pins['present'][cast] = {b['beatID']: sorted(p.get('castID') for p in b['sceneContext']['present'])
                                 for b in beats if b.get('sceneContext')}
        pins['relation'][cast] = beats[0].get('sceneContext', {}).get('relation')
        assets = packetmod.load_cast_assets(ctx, cast)
        pins['persona'][cast] = assets['persona']['sha256']
        pins['voice'][cast] = assets['voice']['sha256']
        for b in beats:
            for o in b['options']:
                if b['beatID'] in write and o['optionID'] not in write[b['beatID']]:
                    skipped[cast][o['optionID']] = 'no rule score for this option'
                    continue
                plan.append({'cast': cast, 'beat': b['beatID'], 'option': o['optionID'], 'ruleDelta': o['ruleDelta'],
                             'ruleTag': o['ruleTag']})
    modelctx = contracts.tools_module('modelctx')
    pins['rulePlan'] = sha256_text(canonical(plan))
    pins['relationsSource'] = _sha_file(pathlib.Path(ctx.repo_root) / 'db/voice/relations.json')
    pins['editingRules'] = gate.current_rules_hash()
    pins['modelContextPack'] = modelctx.block(gate.READING_RULE_GROUPS)['packHash']
    prompts = pathlib.Path(ctx.prompt_path).parent
    pins['prompts'] = {pid: _sha_file(prompts / f'{pid}.md') for pid in (
        packetmod.BATCH_PROMPT_TEMPLATE_ID, gate.PROMPT_ID, gate.BATCH_READING_PROMPT_ID)}
    exe = gate._execution(ctx)
    pins['routes'] = {'generate': exe, 'review': exe, 'read': exe, 'second': cfg.second_route}
    by_delta = {}
    for p in plan:
        by_delta[str(p['ruleDelta'])] = by_delta.get(str(p['ruleDelta']), 0) + 1
    return {'designEvent': row['eventID'], 'gameEvent': game_event, 'heroines': heroines, 'pins': pins,
            'hash': sha256_text(canonical(pins)),
            'plan': {'lines': len(plan), 'byDelta': by_delta,
                     'beats': {c: len(pins['beats'][c]) for c in heroines},
                     'notGenerated': {c: v for c, v in skipped.items() if v}}}


# ------------------------------------------------------------------ the nodes

class Nodes:
    def __init__(self, ctx, cfg=None):
        self.ctx = ctx
        self.cfg = cfg or Config()

    # -- records ---------------------------------------------------------------------------------------------------
    def _conn(self):
        conn = store.open_agent_db(self.ctx.agent_db)
        gate.ensure_tables(conn)       # the readings and decisions the nodes look at (idempotent)
        return conn

    def _step(self, state, node, status, t0, mark, *, scope='', attempt=1, execution=None, input_hash=None,
              output_hash=None, model_run_id=None, counts=None, note=None):
        new = runner.CALLS[mark:]
        live = [c for c in new if c['mode'] == 'live']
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
                   counts={'heroines': len(info['heroines']), **info['plan']})
        print(f'NODE context event={info["designEvent"]} heroines={",".join(info["heroines"])} '
              f'lines={info["plan"]["lines"]} byDelta={info["plan"]["byDelta"]} hash={info["hash"][:16]}')
        return {'graph_run_id': run_id, 'game_event': info['gameEvent'], 'design_event': info['designEvent'],
                'heroines': info['heroines'], 'context_hash': info['hash'], 'plan': info['plan'],
                'pending': [], 'candidates': [], 'errors': {}, 'retry_done': [], 'regen_used': [],
                'second_ids': [], 'rejected': []}

    # -- generate / retry_format / regen_line: one batch call per heroine -------------------------------------------
    def _calls(self, jobs, label):
        """jobs: [(cast, prep)] -> {cast: (run_id, receipt, packet path)}; the calls run side by side, one per heroine."""
        def one(job):
            cast, prep = job
            try:
                return cast, batch.call(self.ctx, prep, f'{label}.{cast}', self.cfg.canned, self.cfg.record,
                                        self.cfg.timeout)
            except AgentqError as e:      # a route that gave no run: the other heroines' calls are kept
                return cast, e
        if not jobs:
            return {}
        if self.cfg.workers <= 1 or len(jobs) == 1:
            return dict(one(j) for j in jobs)
        with concurrent.futures.ThreadPoolExecutor(max_workers=min(self.cfg.workers, len(jobs))) as pool:
            return dict(pool.map(one, jobs))

    def _adopt_cached(self, state, node, cast, prep, origin):
        """An input that already has a successful run costs no call: its candidates join this graph run."""
        conn = self._conn()
        try:
            ids = [r[0] for r in conn.execute('SELECT candidate_id FROM candidate WHERE run_id=?', (prep['runID'],))]
        finally:
            conn.close()
        self._link(state, ids, origin)
        self._step(state, node, 'cached', time.monotonic(), len(runner.CALLS), scope=cast,
                   input_hash=prep['inputHash'], model_run_id=prep['runID'],
                   counts={'candidates': len(ids), 'beats': len(prep['beatIDs'])})
        print(f'NODE {node} {cast} cached run={prep["runID"]} candidates={len(ids)}')
        return ids

    def _record_calls(self, state, node, jobs, done, t0, mark, pending, call_errors, count_key):
        """One step row per heroine call (the node's calls are counted once, on the first row)."""
        for cast, prep in jobs:
            got = done[cast]
            if isinstance(got, AgentqError):
                call_errors[cast] = {'code': got.code, 'message': got.message, 'kind': node}
                self._step(state, node, 'failed', t0, mark, scope=cast, execution=prep['execution'],
                           input_hash=prep['inputHash'], note=f'{got.code}: {got.message}')
                print(f'NODE {node} {cast} failed {got.code}: {got.message}')
            else:
                run_id, receipt, path = got
                pending.append({'cast': cast, 'kind': node, 'runID': run_id, 'packetPath': str(path),
                                'inputHash': prep['inputHash'], 'beats': prep['beatIDs']})
                size = len(prep['beatIDs']) if count_key == 'beats' else \
                    sum(len(v) for v in prep['packet']['write'].values())
                self._step(state, node, 'ok', t0, mark, scope=cast, execution=prep['execution'],
                           input_hash=prep['inputHash'], model_run_id=run_id,
                           counts={count_key: size, 'elapsed': receipt.get('elapsed_seconds')})
            mark, t0 = len(runner.CALLS), time.monotonic()   # the calls of the node are counted on the first row

    def generate(self, state):
        t0, mark = time.monotonic(), len(runner.CALLS)
        event, pending, candidates, jobs = state['game_event'], [], list(state.get('candidates', [])), []
        for cast in state['heroines']:
            prep = batch.prepare(self.ctx, event, cast)
            if prep['cached']:
                candidates += self._adopt_cached(state, 'generate', cast, prep, 'generate')
            else:
                jobs.append((cast, prep))
        done = self._calls(jobs, 'batch')
        call_errors = {}
        self._record_calls(state, 'generate', jobs, done, t0, mark, pending, call_errors, 'beats')
        return {'pending': pending, 'candidates': sorted(set(candidates)), 'call_errors': call_errors}

    def retry_format(self, state):
        t0, mark = time.monotonic(), len(runner.CALLS)
        event, pending, retry_done = state['game_event'], [], list(state.get('retry_done', []))
        candidates, jobs = list(state.get('candidates', [])), []
        for cast, errors in sorted(state.get('errors', {}).items()):
            if cast in retry_done or not errors:
                continue
            beats = sorted({e['beatID'] for e in errors if e.get('beatID')}) or None
            # a reply that failed the format check goes back with its error; a call that gave no reply is just asked again
            told = [{k: e[k] for k in ('beatID', 'code', 'message')} for e in errors if not e.get('call')]
            prep = batch.prepare(self.ctx, event, cast, beat_ids=beats, retry_errors=told or None)
            retry_done.append(cast)
            if prep['cached']:
                candidates += self._adopt_cached(state, 'retry_format', cast, prep, 'retry_format')
            else:
                jobs.append((cast, prep))
        done = self._calls(jobs, 'batch-retry')
        call_errors = {}
        self._record_calls(state, 'retry_format', jobs, done, t0, mark, pending, call_errors, 'beats')
        return {'pending': pending, 'retry_done': retry_done, 'errors': {}, 'candidates': sorted(set(candidates)),
                'call_errors': call_errors}

    def regen_line(self, state):
        t0, mark = time.monotonic(), len(runner.CALLS)
        event, used = state['game_event'], list(state.get('regen_used', []))
        conn = self._conn()
        try:
            rows = _cands(conn, state.get('check_failed', []) + state.get('rejected', []))
            reading_note = {}
            for c in rows:
                rd = gate._latest_reading(conn, c['candidate_id'], gate.lines_sha(effective_lines(c)))
                if rd is not None and rd['verdict'] == 'reject':
                    reading_note[c['candidate_id']] = rd['reading']
            by_cast = {}
            for c in rows:
                if slot_key(c) in used or c['review_status'] != 'pending':
                    continue
                why = check_reasons(c) + ([f'the editor rejected it: {reading_note[c["candidate_id"]]}']
                                          if c['candidate_id'] in reading_note else [])
                by_cast.setdefault(c['cast_id'], []).append((c, why))
            jobs, replaced, cached_ids = [], {}, []
            for cast, items in sorted(by_cast.items()):
                write, feedback = {}, {}
                for c, why in items:
                    write.setdefault(c['beat_id'], []).append(c['option_id'])
                    feedback.setdefault(c['beat_id'], {})[c['option_id']] = {'draft': effective_lines(c), 'why': why}
                    used.append(slot_key(c))
                    replaced[c['candidate_id']] = (cast, ' | '.join(why)[:300])
                beats = [b for b in batch.beat_ids_for(self.ctx, event, cast) if b in write]
                prep = batch.prepare(self.ctx, event, cast, beat_ids=beats, write=write, feedback=feedback)
                if prep['cached']:
                    cached_ids += self._adopt_cached(state, 'regen_line', cast, prep, 'regen_line')
                else:
                    jobs.append((cast, prep))
            # The rejected drafts leave the queue (a machine reject, logged); each line has one regeneration.
            with store.transaction(conn):
                for cid, (cast, why) in replaced.items():
                    conn.execute("UPDATE candidate SET review_status='rejected' WHERE candidate_id=? AND "
                                 "review_status='pending'", (cid,))
                    store.append_log(conn, cid, 'reject', 'line-graph', utc_now(), f'line graph: regenerated ({why})')
        finally:
            conn.close()
        done = self._calls(jobs, 'batch-regen')
        pending, call_errors = [], {}
        self._record_calls(state, 'regen_line', jobs, done, t0, mark, pending, call_errors, 'lines')
        return {'pending': pending, 'regen_used': used, 'check_failed': [], 'rejected': [], 'call_errors': call_errors,
                'candidates': sorted(set(state.get('candidates', [])) | set(cached_ids))}

    # -- checks ----------------------------------------------------------------------------------------------------
    def checks(self, state):
        t0, mark = time.monotonic(), len(runner.CALLS)
        candidates, errors = list(state.get('candidates', [])), {}
        origin_of, all_beats = {}, self._beats(state)
        # A heroine whose first call gave no reply at all (the route failed) is asked once more, like a format error;
        # a retry or a regeneration that gives no reply is not asked again (its step row says failed, the report says
        # which lines are missing, and `graph run --fresh` fills them: every other result is cached).
        for cast, e in sorted(state.get('call_errors', {}).items()):
            if e.get('kind') == 'generate':
                errors.setdefault(cast, []).extend(
                    {'beatID': b, 'code': e['code'], 'message': e['message'], 'call': True} for b in all_beats[cast])
        for p in state.get('pending', []):
            res = batch.ingest(self.ctx, p['runID'], p['packetPath'])
            candidates += res['candidateIDs']
            origin_of.update({cid: p['kind'] for cid in res['candidateIDs']})
            errs = []
            if res['rootError']:
                errs = [{'code': res['rootError']['code'], 'message': res['rootError']['message'], 'beatID': b}
                        for b in p['beats']]
            errs += [{'beatID': b, **e} for b, e in res['beatErrors'].items()]
            if errs:
                errors.setdefault(p['cast'], []).extend(errs)
            print(f'NODE checks {p["cast"]} {p["kind"]} run={p["runID"]} {res["status"]} '
                  f'candidates={len(res["candidateIDs"])}' + (f' errors={[e["code"] for e in errs]}' if errs else ''))
        candidates = sorted(set(candidates))
        for kind in ('generate', 'retry_format', 'regen_line'):
            self._link(state, [c for c, k in origin_of.items() if k == kind], kind)
        conn = self._conn()
        try:
            rows = [c for c in _cands(conn, candidates) if c['review_status'] == 'pending']
        finally:
            conn.close()
        used = set(state.get('regen_used', []))
        failed = [c['candidate_id'] for c in rows if check_failed(c) and slot_key(c) not in used]
        # A beat counts as written when some candidate of this graph run holds it; a retry covers the rest.
        conn = self._conn()
        try:
            have = {(c['cast_id'], c['beat_id']) for c in _cands(conn, candidates)}
        finally:
            conn.close()
        missing = {}
        for cast, beats in all_beats.items():
            gone = [b for b in beats if (cast, b) not in have]
            if gone:
                errs = [e for e in errors.get(cast, []) if e.get('beatID') in gone] or \
                       [{'beatID': b, 'code': 'F001', 'message': 'no reaction was queued for this beat'} for b in gone]
                missing[cast] = errs
        tally = {'voice': {}, 'score': {}, 'tag': {}}
        for c in rows:
            tally['voice'][c['voice_status']] = tally['voice'].get(c['voice_status'], 0) + 1
            tally['score'][c['score_status']] = tally['score'].get(c['score_status'], 0) + 1
            tally['tag'][c['tag_status']] = tally['tag'].get(c['tag_status'], 0) + 1
        counts = {'candidates': len(candidates), 'pending': len(rows), 'checkFailed': len(failed),
                  'missingBeats': sum(len(v) for v in missing.values()), **tally}
        self._step(state, 'checks', 'ok', t0, mark, counts=counts,
                   output_hash=sha256_text(canonical([r['candidate_id'] for r in rows])))
        print(f'NODE checks voice={tally["voice"]} score={tally["score"]} tag={tally["tag"]} '
              f'checkFailed={len(failed)} missingBeats={counts["missingBeats"]}')
        return {'pending': [], 'candidates': candidates, 'check_failed': failed, 'errors': missing,
                'call_errors': {}}

    def _beats(self, state):
        return {cast: batch.beat_ids_for(self.ctx, state['game_event'], cast) for cast in state['heroines']}

    # -- review / review_second -------------------------------------------------------------------------------------
    def _eligible(self, state, conn):
        """The candidates that go to the models: pending and not refused by a deterministic check."""
        return [c for c in _cands(conn, state.get('candidates', []))
                if c['review_status'] == 'pending' and not check_failed(c)]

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
        code = gate.cmd_review(self.ctx, ids, state['game_event'], self.cfg.canned, self.cfg.record, self.cfg.timeout)
        conn = self._conn()
        try:
            rows = conn.execute(
                f'SELECT * FROM gate_review WHERE candidate_id IN ({",".join("?" for _ in ids)}) AND provider=? '
                'AND model=? AND effort=?', (*ids, execution['provider'], execution['model'],
                                             execution['effort'])).fetchall()
            cands = {c['candidate_id']: c for c in _cands(conn, ids)}
            second = []
            for cid in ids:
                c = cands[cid]
                if c['rule_delta'] == TWO_ROUTE_DELTA:
                    st = gate.review_state(conn, c)
                    if st is not None and st['status'] == gate.NEEDS_SECOND and 'claude' in st['missing']:
                        second.append(cid)
        finally:
            conn.close()
        if code != 0 and not rows:
            self._fail(state, 'review', t0, mark, 'the review run failed (nothing was reviewed)', execution=execution)
        last = max(rows, key=lambda r: r['review_id']) if rows else None
        counts = {'reviewed': len(rows), 'modelPass': sum(r['verdict'] == 'pass' for r in rows),
                  'modelFail': sum(r['verdict'] == 'fail' for r in rows),
                  'autoPass': sum(r['auto_status'] == 'pass' for r in rows), 'minus5': sum(
                      cands[r['candidate_id']]['rule_delta'] == TWO_ROUTE_DELTA for r in rows),
                  'needsSecond': len(second)}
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
              f'modelFail={counts["modelFail"]} needsSecond={len(second)}')
        return {'second_ids': second}

    def review_second(self, state):
        t0, mark = time.monotonic(), len(runner.CALLS)
        second = state.get('second_ids', [])
        execution = runner.parse_route(self.cfg.second_route)
        ctx2 = dataclasses.replace(self.ctx, execution=execution)
        code = gate.cmd_review(ctx2, second, state['game_event'], self.cfg.canned, self.cfg.record, self.cfg.timeout,
                               needs_second=True)
        conn = self._conn()
        try:
            rows = conn.execute(
                f'SELECT * FROM gate_review WHERE candidate_id IN ({",".join("?" for _ in second)}) AND provider=? '
                'AND model=? AND effort=?', (*second, execution['provider'], execution['model'],
                                             execution['effort'])).fetchall()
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
        print(f'NODE review_second lines={len(second)} autoPass={counts["autoPass"]} autoFail={counts["autoFail"]}')
        return {'second_ids': []}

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
        result = readbatch.read_batch(self.ctx, ids, state['game_event'], self.cfg.canned, self.cfg.record,
                                      self.cfg.timeout)
        retried = 0
        if result['unread'] and not result['failures']:
            # A reply that read most candidates but not all: one more call for the unread ones only.
            retried = len(result['unread'])
            again = readbatch.read_batch(self.ctx, result['unread'], state['game_event'], self.cfg.canned,
                                         self.cfg.record, self.cfg.timeout)
            result['runs'] += again['runs']
            result['failures'] += again['failures']
            result['unread'] = again['unread']
        conn = self._conn()
        try:
            rows = {}
            for c in _cands(conn, ids):
                rd = gate._latest_reading(conn, c['candidate_id'], gate.lines_sha(effective_lines(c)),
                                          gate.current_rules_hash())
                if rd is not None:
                    rows[c['candidate_id']] = rd
        finally:
            conn.close()
        verdicts = {}
        for rd in rows.values():
            verdicts[rd['verdict']] = verdicts.get(rd['verdict'], 0) + 1
        run = result['runs'][-1] if result['runs'] else None
        counts = {'candidates': len(ids), 'read': len(rows), 'unread': len(ids) - len(rows), 'verdicts': verdicts,
                  'reReadCalls': 1 if retried else 0,
                  'revisionChecks': {k: sum(1 for r in rows.values() if r['revision_check'] == k)
                                     for k in ('pass', 'warn', 'fail')}}
        status = 'ok' if not result['failures'] else 'failed'
        self._step(state, 'read', status, t0, mark, execution=execution, input_hash=run and run['inputHash'],
                   model_run_id=run and run['runID'], counts=counts,
                   output_hash=sha256_text(canonical({str(k): v['verdict'] for k, v in sorted(rows.items())})))
        if status == 'failed':
            conn = self._conn()
            try:
                graphdb.set_status(conn, state['graph_run_id'], 'failed')
            finally:
                conn.close()
            raise GraphHold(f'read: a reading call failed ({len(ids) - len(rows)} candidate(s) have no reading)')
        used = set(state.get('regen_used', []))
        conn = self._conn()
        try:
            by_id = {c['candidate_id']: c for c in _cands(conn, ids)}
        finally:
            conn.close()
        rejected = [cid for cid, rd in rows.items() if rd['verdict'] == 'reject' and slot_key(by_id[cid]) not in used]
        print(f'NODE read verdicts={verdicts} rejected={len(rejected)}')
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
        print(f'NODE export items={len(items)} fromThisRun={len(exported)} file={path}')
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
    if state.get('errors') and any(c not in state.get('retry_done', []) for c in state['errors']):
        return 'retry_format'
    if state.get('check_failed'):
        return 'regen_line'
    return 'review'


def route_after_review(state):
    return 'review_second' if state.get('second_ids') else 'read'


def route_after_read(state):
    """`rejected` holds only lines the reading rejected whose slot has not been regenerated (the read node filters)."""
    return 'regen_line' if state.get('rejected') else 'export'


def route_after_human(state):
    return 'promote' if state.get('human', {}).get('ready') else 'human'


# ------------------------------------------------------------------ report

def event_summary(conn, candidate_ids, exported_ids=()):
    """Counts of this run's lines for the report: by reading verdict, rejected, exported."""
    out = {'lines': 0, 'rejectedByChecks': 0, 'regenerated': 0, 'read': {}, 'exported': len(list(exported_ids))}
    rules = gate.current_rules_hash()
    cands = _cands(conn, candidate_ids)
    for c in cands:
        out['lines'] += 1
        log = conn.execute("SELECT note FROM review_log WHERE candidate_id=? AND actor='line-graph' ORDER BY log_id DESC "
                           'LIMIT 1', (c['candidate_id'],)).fetchone()
        if c['review_status'] == 'rejected' and log is not None:
            replaced = any(o['cast_id'] == c['cast_id'] and o['option_id'] == c['option_id']
                           and o['beat_id'] == c['beat_id'] and o['candidate_id'] > c['candidate_id'] for o in cands)
            out['regenerated' if replaced else 'rejectedByChecks'] += 1
            continue
        rd = gate._latest_reading(conn, c['candidate_id'], gate.lines_sha(effective_lines(c)), rules)
        if rd is None:
            key = 'checkFailed' if check_failed(c) else 'unread'
        elif rd['verdict'] == 'revise':
            key = 'revise_accepted' if rd['revision_check'] in ('pass', 'warn') else 'revise_voice_fail'
        else:
            key = rd['verdict']
        out['read'][key] = out['read'].get(key, 0) + 1
    return out

"""Gates on the same context (generation-frame PR 5; docs/design/generation-frame/README.md 10, F135, F141, F151).

The review (`manuscript_gate.v4`) and the reading (`editor_reading.v8`) of a line written by `heroine_reaction.v10`
(linegen.py) read the blocks its generation read, built by the same code (`linegen.build_blocks`):

  1-5  contract (reaction forms), personality, relation, event card, option cards: rebuilt now from the approved cards
       and the cast assets; their hash with the generation prompt is the candidate's contextHash. It must equal the
       hash stored on the candidate at generation (`candidate.context_hash`), else the gate stops for that heroine x
       event (CONTEXT_MISMATCH): the cards or the persona changed since the line was written.
  6    the script as it is NOW: the earlier heroines' current drafts (the latest pending or approved candidate of each of
       their cells in the queue, the edited lines if a human edited them), else the manuscript, the turns not written
       yet as the plan's gist. A script hash that differs from the generation's does not stop the gate; the queue item
       carries both (`scriptHash`, `currentScriptHash`) and the site marks 「대본 바뀜」 (README 5.4).

Each review and reading row stores the context and script hashes it read. The candidate's relationRead (its generation
run's line) goes into the packet; it is the generation's answer, so it is not part of the contextHash.

Units: the review is one call per heroine x event (the generation's unit: one heroine's candidates against her own
context). The reading is one call per heroine x event too (F174, Founder 2026-12-01: never one model call per line):
every selected candidate of one heroine in one event, with the same prompt and the same context. `unit='candidate'` is
the explicit way to read one disputed line again. Both are stored (gate_reading.read_unit); the latest reading of the
lines is the current one, whichever unit made it.
"""
import concurrent.futures, json, pathlib, re
from .hashing import AgentqError, FormatError, canonical, input_hash, sha256_bytes, sha256_text, utc_now
from . import asidegen, contracts, linegen, linereview, output, packet as packetmod, runner, store, variants
from .seedwrite import effective_lines

GATE_ID = 'manuscript_gate.v7'     # F176 one review that also edits; v7 reads the word-choice rule (Founder 2026-12-01)
LEGACY_GATE_IDS = {'heroine_reaction.v10': 'manuscript_gate.v6'}   # writer prompt -> the review that counts for its lines
GATE_SCHEMA = 6
EMOTION_VERDICTS = ('keep', 'change')
GATE_AXES = linereview.GATE_AXES + ('situation', 'relation')
READING_ID = 'editor_reading.v8'
READING_SCHEMA = 8
READING_KIND = 'editor_reading'
READ_UNITS = ('candidate', 'event')
CONTEXT_MISMATCH = 'CONTEXT_MISMATCH'
UNIT_KO = {'reaction': '반응', 'beat_line': '본문 줄', 'entry_line': '도입 첫마디', 'conclusion': '결론 줄', 'aside': '한마디'}
# The prompts whose lines the gates read on their own context: the line context (one heroine x one event) and the
# asides of one heroine (PR 8: blocks 1-3, no event, no script).
CONTEXT_PROMPTS = (linegen.PROMPT_ID, *linegen.LEGACY_PROMPT_IDS, asidegen.PROMPT_ID)
ASIDE_EVENT = 'aside'     # what the gate packet and reply carry as eventID for a heroine's asides
_HEADER = re.compile(r'^### (\S+) · ', re.M)


# ------------------------------------------------------------------------------------------------ which lines

def run_of(conn, cand):
    return conn.execute('SELECT * FROM agent_run WHERE run_id=?', (cand['run_id'],)).fetchone()


def is_v10(conn, cand):
    """A candidate written by the line context (heroine_reaction.v10) or the aside call (heroine_aside.v1): the gates
    read its own context, not a scene packet."""
    run = run_of(conn, cand)
    return run is not None and run['prompt_template_id'] in CONTEXT_PROMPTS


def gate_id_for(conn, cand):
    """The review prompt whose reviews count for a line-context candidate: v6 for a heroine_reaction.v10 line (its
    review was made before the word-choice rule), GATE_ID for everything newer."""
    run = run_of(conn, cand)
    return LEGACY_GATE_IDS.get(run['prompt_template_id'] if run is not None else None, GATE_ID)


def split_v10(conn, rows):
    """(line-context and aside candidates, the others), each in the given order."""
    marks = ','.join('?' * len(CONTEXT_PROMPTS))
    v10 = {r[0] for r in conn.execute(f'SELECT run_id FROM agent_run WHERE prompt_template_id IN ({marks})',
                                      CONTEXT_PROMPTS)}
    return [r for r in rows if r['run_id'] in v10], [r for r in rows if r['run_id'] not in v10]


def _request_cell(blocks, cand):
    key = (cand['unit_kind'], cand['beat_id'], cand['slot_id'], cand['variant_key'])
    return next((c for c in blocks['request']['cells']
                 if (c['unitKind'], c['beatID'], c['slot'], c['variantKey']) == key), None)


def _reply_cell(run, cand):
    """The cell of the run's reply (form and lines as the model wrote them)."""
    try:
        reply = linegen.cardgen.parse_reply(run['raw_output_json'] or '')
    except FormatError:
        return {}
    for b in reply.get('beats') or ():
        if b.get('beatID') != cand['beat_id']:
            continue
        for c in b.get('cells') or ():
            if (c.get('unitKind'), c.get('slot'), c.get('variantKey')) == \
                    (cand['unit_kind'], cand['slot_id'], cand['variant_key']):
                return c
    return {}


def script_beats(frame, script):
    """The beats a stored script holds (a per-beat A/B call's script holds one), None when it holds them all."""
    shown = set(_HEADER.findall(script))
    beats = [b['beatID'] for b in frame['eventCard']['beats'] if b['kind'] != 'ending']
    picked = [b for b in beats if b.split('.')[-1] in shown]
    return None if len(picked) == len(beats) else picked


# ------------------------------------------------------------------------------------------------ the context now

def entry_turn(frame, cid):
    slot = frame['ec']['slotOf'].get(cid)
    return next((t['turnID'] for t in frame['eventCard']['speechPlan']
                 if t['speaker'] == slot and t['beatID'].endswith('.entry')), None)


def current_drafts(conn, frame, cid):
    """{(cast, turnID or optionID): text}: the earlier heroines' drafts now in the queue, as linegen.run_event hands
    them on (the default line of each cell, the first speech tier of its request; a human edit wins)."""
    order = frame['order']
    earlier = order[:order.index(cid)]
    if not earlier:
        return {}
    marks = ','.join('?' * len(earlier))
    rows = conn.execute(
        f"SELECT c.*, r.packet_json FROM candidate c JOIN agent_run r ON r.run_id=c.run_id "
        f"WHERE r.prompt_template_id=? AND r.format_status='ok' AND c.event_id=? AND c.cast_id IN ({marks}) "
        f"AND c.variant_key='' AND c.review_status IN ('pending','approved') "
        f"AND c.unit_kind IN ('reaction','beat_line','entry_line') ORDER BY c.candidate_id",
        (linegen.PROMPT_ID, frame['gameEvent'], *earlier)).fetchall()
    out = {}
    for c in rows:
        lines = effective_lines(c)
        cell = _request_cell(json.loads(c['packet_json']), c) or {}
        tiers = [t for t in cell.get('tiers') or () if t in lines] or list(lines)
        turn = c['slot_id'] if c['unit_kind'] != 'entry_line' else entry_turn(frame, c['cast_id'])
        out[(c['cast_id'], turn)] = lines[tiers[0]]          # later candidates of the same cell win
    return out


def context_now(ctx, conn, frame, cid, prompt_sha, beats=None):
    """Blocks 1-6 as they are now for one heroine (no request block), with contextHash and scriptHash."""
    assets = packetmod.load_cast_assets(ctx, cid)
    blocks = linegen.build_blocks(ctx, frame, cid, [], current_drafts(conn, frame, cid), assets, beats)
    blocks.pop('request')
    return blocks, linegen.context_hash(blocks, prompt_sha), linegen.script_hash(blocks)


class Frames:
    """Event frames and per-heroine contexts, built once per gate run."""

    def __init__(self, ctx, conn):
        self.ctx, self.conn, self.frames, self.contexts = ctx, conn, {}, {}

    def frame(self, event):
        if event is None:           # an aside: no event
            return None
        if event not in self.frames:
            self.frames[event] = linegen.event_frame(self.ctx, event)
        return self.frames[event]

    def context(self, event, cid, prompt_sha, beats=None):
        key = (event, cid, prompt_sha, tuple(beats) if beats else None)
        if key not in self.contexts:
            self.contexts[key] = (asidegen.context_now(self.ctx, cid, prompt_sha) if event is None else
                                  context_now(self.ctx, self.conn, self.frame(event), cid, prompt_sha, beats))
        return self.contexts[key]


def manuscript_text(frame, cand):
    """The manuscript line in the candidate's cell (her line), or None for an empty cell."""
    unit, cid = cand['unit_kind'], cand['cast_id']
    if unit == 'reaction':
        sp = linegen._speaker(frame, cid)
        return next((r['text'] for r in frame['lines'] if r['section'] == 'response'
                     and r['option_id'] == cand['option_id'] and r['speaker_id'] == sp), None)
    if unit == 'conclusion':
        for s in frame['ec']['manuscript']['scenes']:
            got = ((s.get('conclusions') or {}).get(cid) or {}).get(cand['slot_id'])
            if got:
                return got
        return None
    turn = cand['slot_id'] if unit == 'beat_line' else entry_turn(frame, cid)
    turns = {t['turnID']: t for ts in linegen.cardgen.manuscript_turns(frame['ec']).values() for t in ts}
    return (turns.get(turn) or {}).get('text')


def item(conn, frame, cand, run):
    """A candidate as the review and the reading see it: its request cell, the lines (first tier = the request's first),
    the form it named, the relationRead of its call, the manuscript line in that cell, the checks."""
    blocks = json.loads(run['packet_json'])
    cell = _request_cell(blocks, cand) or {}
    lines = effective_lines(cand)
    tiers = [t for t in cell.get('tiers') or () if t in lines] + [t for t in lines if t not in (cell.get('tiers') or ())]
    findings = json.loads(cand['voice_findings_json'] or '{}')
    codes = sorted({i.get('code') for v in (findings.values() if isinstance(findings, dict) else [])
                    for i in (v if isinstance(v, list) else []) if isinstance(i, dict) and i.get('code')})
    reply = _reply_cell(run, cand)
    out = {'lineID': f'cand.{cand["candidate_id"]}', 'candidateID': cand['candidate_id'], 'unitKind': cand['unit_kind'],
           'beatID': cand['beat_id'], 'slot': cand['slot_id'], 'variantKey': cand['variant_key'],
           'speaker': '나인기' if cand['unit_kind'] == 'conclusion' else linegen._name(frame, cand['cast_id']),
           'lines': {t: lines[t] for t in tiers}, 'form': reply.get('form'), 'relationRead': run['relation_read'],
           'replacesText': manuscript_text(frame, cand),
           'voice': cand['edited_voice_status'] if cand['edited_lines_json'] is not None else cand['voice_status'],
           'voiceCodes': codes}
    if cand['unit_kind'] in ('beat_line', 'entry_line'):
        out['gist'] = cell.get('gist')
    if cand['unit_kind'] == 'reaction':
        out.update({'optionText': cell.get('optionText'), 'relation': cell.get('relation'),
                    'ruleDelta': cell.get('ruleDelta'), 'given': cand['rule_delta'], 'ruleTag': cell.get('ruleTag'),
                    'emotionTag': cand['emotion_tag']})
        if cell.get('cause'):
            out['cause'] = cell['cause']
    return out


def voice_check(ctx, frame, cand, lines):
    """The voice check of new lines for a v10 cell (a reading's revision, a human edit), with the context its generation
    was checked under (linegen._voice_ctx: one stage for a stage cell; an aside: asidegen.voice_ctx). A conclusion is
    나인기's line: not checked."""
    if cand['unit_kind'] == 'conclusion':
        return 'pass', {}
    if cand['unit_kind'] == 'aside':
        status, findings, _ver = asidegen.voice_check(ctx, cand['cast_id'], cand, lines)
        return status, findings
    assets = packetmod.load_cast_assets(ctx, cand['cast_id'])
    profile = {'id': assets['voice']['id'], 'version': assets['voice']['version'], 'text': assets['voice']['text']}
    asked = {'unitKind': cand['unit_kind'], 'beatID': cand['beat_id'], 'slot': cand['slot_id'],
             'variantKey': cand['variant_key']}
    vctx = linegen._voice_ctx(ctx, frame, cand['cast_id'], asked, {'emotionTag': cand['emotion_tag']}, list(lines))
    voice_fn = contracts.resolve_voice(getattr(ctx, 'voice_fn', None), getattr(ctx, 'voice_stub', False))
    status, findings, _ver = contracts.call_check_variants(voice_fn, lines, profile, vctx)
    return status, findings


def aside_item(cand, run):
    """An aside as the review and the reading see it: its request cell (kind, the moment it is attached to, the
    relationship name, the memory, the reaction's result as `given`), the lines and the checks."""
    blocks = json.loads(run['packet_json'])
    cell = next((c for c in blocks['request']['cells'] if c['slot'] == cand['slot_id']), {})
    lines = effective_lines(cand)
    tiers = [t for t in cell.get('tiers') or () if t in lines] + [t for t in lines if t not in (cell.get('tiers') or ())]
    findings = json.loads(cand['voice_findings_json'] or '{}')
    codes = sorted({i.get('code') for v in (findings.values() if isinstance(findings, dict) else [])
                    for i in (v if isinstance(v, list) else []) if isinstance(i, dict) and i.get('code')})
    kind = cell.get('asideKind')
    when = {'emotion': f'{cell.get("emotionKo")}이(가) 켜져 있고 관계가 「{cell.get("relation")}」일 때 반응에 붙는 한 문장',
            'memory': f'「{(cell.get("memory") or {}).get("event")}」의 그 일을 기억할 때 반응에 붙는 한 문장',
            'stage': f'관계가 「{cell.get("relation")}」이고 반응 결과가 {asidegen.RESULT_KO.get(cell.get("result"))}일 때 '
                     f'반응 끝에 붙는 한 문장'}.get(kind, '')
    out = {'lineID': f'cand.{cand["candidate_id"]}', 'candidateID': cand['candidate_id'], 'unitKind': 'aside',
           'beatID': None, 'slot': cand['slot_id'], 'variantKey': '', 'speaker': blocks['request']['name'],
           'lines': {t: lines[t] for t in tiers}, 'form': _reply_aside(run, cand).get('form'), 'relationRead': None,
           'replacesText': None, 'asideKind': kind,
           'asideKo': f'{asidegen.KIND_KO.get(kind, "한마디")}: {when} (여러 사건에서 다시 나온다)',
           'relation': cell.get('relation'),
           'voice': cand['edited_voice_status'] if cand['edited_lines_json'] is not None else cand['voice_status'],
           'voiceCodes': codes, 'sentences': cell.get('sentences'), 'warnChars': cell.get('warnChars'),
           'failChars': cell.get('failChars')}
    if kind == 'emotion':
        out['emotionKo'] = cell.get('emotionKo')
    if kind == 'memory':
        out['memory'] = cell.get('memory')
    if kind == 'stage':
        out['given'] = cell.get('result')
    return out


def _reply_aside(run, cand):
    try:
        reply = linegen.cardgen.parse_reply(run['raw_output_json'] or '')
    except FormatError:
        return {}
    return next((c for c in reply.get('cells') or () if isinstance(c, dict) and c.get('slot') == cand['slot_id']), {})


# ------------------------------------------------------------------------------------------------ groups

def groups(ctx, conn, frames, cands, by='event'):
    """[(group, error)]: the candidates grouped by heroine x event x script scope ('event') or one by one
    ('candidate'), each group with the context it reads. A group whose rebuilt contextHash differs from the one its
    candidates were written under is returned with error CONTEXT_MISMATCH and is not sent to a model."""
    keyed = {}
    for c in cands:
        run = run_of(conn, c)
        blocks = json.loads(run['packet_json'])
        frame = frames.frame(c['event_id'])
        beats = script_beats(frame, blocks['script']) if frame is not None else None
        key = (c['event_id'], c['cast_id'], run['prompt_template_sha256'], tuple(beats) if beats else None)
        keyed.setdefault(key, []).append((c, run))
    out = []
    for (event, cid, prompt_sha, beats), members in sorted(keyed.items(), key=lambda kv: (kv[0][0], kv[0][1],
                                                                                            str(kv[0][3]))):
        frame = frames.frame(event)
        blocks, ch, sh = frames.context(event, cid, prompt_sha, list(beats) if beats else None)
        bad = sorted({c['candidate_id'] for c, _r in members if c['context_hash'] != ch})
        chunks = [members] if by == 'event' else [[m] for m in members]
        name = linegen._name(frame, cid) if frame is not None else json.loads(members[0][1]['packet_json'])['request']['name']
        for chunk in chunks:
            g = {'event': event or ASIDE_EVENT, 'castID': cid, 'frame': frame, 'blocks': blocks, 'contextHash': ch,
                 'scriptHash': sh, 'cands': [c for c, _r in chunk],
                 'items': [item(conn, frame, c, r) if frame is not None else aside_item(c, r) for c, r in chunk],
                 'name': name, 'label': frame['ec']['row']['eventID'] if frame is not None else ASIDE_EVENT}
            mine = [c['candidate_id'] for c, _r in chunk if c['candidate_id'] in bad]
            out.append((g, f'{CONTEXT_MISMATCH}: candidates {mine} were written under another context '
                           f'(now {ch[:12]})' if mine else None))
    return out


def render(template, g, packet_extra, h):
    dump = lambda v: json.dumps(v, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    b = g['blocks']
    return (template.replace('{{name}}', g['name']).replace('{{castID}}', g['castID'])
            .replace('{{eventID}}', g['event'])
            .replace('{{reactionForms}}', dump(b['contract']['reactionForms']))
            .replace('{{wordChoice}}', (b['contract'].get('wordChoice') or cardgen_word_choice())['text'])
            .replace('{{persona}}', b['personality']['persona']['text'])
            .replace('{{voice}}', b['personality']['voice']['text'])
            .replace('{{relation}}', dump(b['relation'])).replace('{{eventCard}}', dump(b['eventCard']))
            .replace('{{optionCards}}', dump(b['optionCards'])).replace('{{script}}', b['script'])
            .replace('{{emotionCells}}', dump(packet_extra.get('emotionCells', [])))
            .replace('{{emotionDefinitions}}', dump(packet_extra.get('emotionDefinitions', [])))
            .replace('{{candidates}}', dump(packet_extra['candidates'])).replace('{{inputHash}}', h))


def cardgen_word_choice():
    """The rule for a context without it (an aside's blocks): the current pinned word-choice rule."""
    from . import cardgen
    return cardgen.word_choice()


def _bundle(g, prompt_id, prompt_bytes, schema, execution, unit=None):
    packet = {'contextHash': g['contextHash'], 'scriptHash': g['scriptHash'], 'eventID': g['event'],
              'castID': g['castID'], 'blocks': g['blocks'], 'candidates': g['items']}
    if 'emotionCells' in g:      # review v5 (F175)
        packet.update({'emotionCells': g['emotionCells'], 'emotionDefinitions': g['emotionDefinitions']})
    bundle = {'packet': packet, 'prompt': {'templateID': prompt_id, 'sha256': sha256_bytes(prompt_bytes)},
              'outputSchemaVersion': schema, 'execution': execution}
    if not g['blocks']['contract'].get('wordChoice'):    # an aside's context: pin the rule the prompt renders
        rule = cardgen_word_choice()
        bundle['wordChoice'] = {'id': rule['id'], 'sha256': rule['sha256']}
    if unit:
        bundle['unit'] = unit
    return packet, bundle, input_hash(bundle)


def _call(ctx, jobs, workers, kind):
    def one(job):
        try:
            return runner.run(job['prompt'], job['h'], job['label'], job['execution'], ctx.repo_root, ctx.runs_dir,
                              canned=job['canned'], record_dir=job['record'], timeout=job['timeout'],
                              meta={'kind': kind, 'eventID': job['g']['event'], 'castID': job['g']['castID'],
                                    'candidateIDs': [c['candidate_id'] for c in job['g']['cands']]})
        except AgentqError as e:
            return e
    if workers > 1 and len(jobs) > 1:
        with concurrent.futures.ThreadPoolExecutor(max_workers=min(workers, len(jobs))) as pool:
            return list(pool.map(one, jobs))
    return [one(j) for j in jobs]


def _receipt_text(ctx, got, execution):
    """(run_id, receipt, raw text) or raise FormatError for a run that did not complete on the bound route."""
    if isinstance(got, AgentqError):
        raise FormatError(got.code, got.message)
    run_id, receipt = got
    if not (receipt.get('exit_code') == 0 and receipt.get('status') == 'provider_completed'):
        raise FormatError('F017', f'receipt status {receipt.get("status")} exit {receipt.get("exit_code")}')
    if (receipt.get('provider'), receipt.get('model'), receipt.get('effort')) != \
            (execution['provider'], execution['model'], execution['effort']):
        raise FormatError('F018', 'execution binding mismatch (nothing is substituted)')
    return run_id, receipt, runner.agent_text(ctx.runs_dir, run_id, receipt.get('provider'))


# ------------------------------------------------------------------------------------------------ review v4

def validate_review(text, packet, h):
    """manuscript_gate v5 reply: the v2 reply of linereview.validate_review plus castID, the axes `situation`
    (the line answers what the option card asks of her, or says the turn's gist) and `relation` (it fits the
    relationship name of its cell and her relationRead), and `emotions` (F175): one verdict per emotion cell, in
    order. Shape only: keep names the cell's emotion, change names another of the seven or none; whether that emotion
    allows the cell's score is checked when it is applied (emotion_review.apply records a rejection). Same L-codes.
    The reply is read like a generation reply (cardgen.parse_reply: a short line before the object is allowed)."""
    obj = linegen.cardgen.parse_reply(text)
    keys = {'outputSchemaVersion', 'kind', 'packetHash', 'eventID', 'castID', 'flowNote', 'flags', 'verdicts',
            'emotions'}
    if not isinstance(obj, dict) or set(obj) != keys:
        raise FormatError('L002', 'manuscript gate v5 shape mismatch')
    if obj['outputSchemaVersion'] != GATE_SCHEMA or obj['kind'] != linereview.GATE_KIND:
        raise FormatError('L003', 'unsupported manuscript gate version or kind')
    if obj['packetHash'] != h:
        raise FormatError('L004', 'packetHash mismatch')
    if obj['eventID'] != packet['eventID'] or obj['castID'] != packet['castID']:
        raise FormatError('L005', 'eventID or castID mismatch')
    if not isinstance(obj['flowNote'], str) or not obj['flowNote'].strip():
        raise FormatError('L002', 'flowNote must be nonblank text')
    ids = {i['lineID'] for i in packet['candidates']}
    if not isinstance(obj['flags'], list):
        raise FormatError('L002', 'flags must be a list')
    seen = set()
    for f in obj['flags']:
        if not isinstance(f, dict) or set(f) != {'lineID', 'axis', 'fit', 'reason'}:
            raise FormatError('L006', 'flag shape mismatch')
        if f['lineID'] not in ids:
            raise FormatError('L007', f'unknown lineID: {f["lineID"]}')
        if f['axis'] not in GATE_AXES or f['fit'] not in linereview.FITS:
            raise FormatError('L008', f'invalid axis/fit for {f["lineID"]}')
        if not isinstance(f['reason'], str) or not f['reason'].strip() or len(f['reason']) > 300:
            raise FormatError('L009', f'reason must be 1-300 characters for {f["lineID"]}')
        if (f['lineID'], f['axis']) in seen:
            raise FormatError('L010', f'duplicate flag {f["lineID"]} {f["axis"]}')
        seen.add((f['lineID'], f['axis']))
    revisions = {}
    for v in obj['verdicts'] if isinstance(obj['verdicts'], list) else ():
        if not isinstance(v, dict) or 'revision' not in v:
            raise FormatError('L014', 'every verdict carries revision (null or the revised line per tier)')
        rev = v.pop('revision')
        if rev is not None:
            revisions[v.get('lineID')] = rev
    linereview._validate_verdicts(obj, ids)
    _validate_emotions(obj['emotions'], packet.get('emotionCells', []))
    obj['revisions'] = revisions      # shape checked per line when stored: a bad revision keeps the original
    return obj


def revision_problem(rev, drafts):
    """Why a review revision cannot be used (None if it can): one nonblank line of at most 200 characters for every
    tier of the draft, no slot token, not the draft itself (the editor-reading rules E009-E011)."""
    if not isinstance(rev, dict) or set(rev) != set(drafts):
        return f'E009 a revision needs exactly the tiers {sorted(drafts)}'
    for tier, line in rev.items():
        if not isinstance(line, str) or not line.strip() or len(line) > 200:
            return f'E009 tier {tier} must be a nonblank line of at most 200 characters'
        if '{slot:' in line:
            return f'E011 slot token in tier {tier}'
    if all(rev[t].strip() == drafts[t].strip() for t in drafts):
        return 'E010 the revision equals the draft'
    return None


def _validate_emotions(got, cells):
    from . import emotion_review
    names = set(emotion_review._rules().data()[1]) | {emotion_review.NONE}
    if not isinstance(got, list) or [e.get('optionID') if isinstance(e, dict) else None for e in got] != \
            [c['optionID'] for c in cells]:
        raise FormatError('L011', 'emotions must list every emotionCells optionID once, in order')
    for e, c in zip(got, cells):
        if set(e) != {'optionID', 'verdict', 'emotion', 'reason'} or e['verdict'] not in EMOTION_VERDICTS:
            raise FormatError('L012', f'{c["optionID"]}: emotion verdict keys or verdict')
        if e['emotion'] not in names or (e['verdict'] == 'keep') != (e['emotion'] == c['emotion']):
            raise FormatError('L013', f'{c["optionID"]}: keep names the cell emotion, change another emotion or none')
        if not isinstance(e['reason'], str) or not e['reason'].strip() or len(e['reason']) > 300:
            raise FormatError('L009', f'{c["optionID"]}: reason must be 1-300 characters')


def review(ctx, rows, canned=None, record_dir=None, timeout=None, workers=1, execution=None, round_=1):
    """manuscript_gate.v5 over v10 candidates without a v5 review of their current lines on this route: one call per
    heroine x event, with the emotion verdict of every option cell of hers (F175). `change` verdicts are applied and
    recorded at once (emotion_review.apply); `round_` 2 is the second review of a correction round (emotion_review.redo).
    Returns {'runs', 'failures', 'held': [{castID, event, error}], 'reviewed': {id: verdict}, 'corrections': [...]}."""
    from . import gate
    execution = execution or gate._execution(ctx)
    prompt_bytes = pathlib.Path(ctx.prompt_path).with_name(GATE_ID + '.md').read_bytes()
    from . import cardgen, emotion_review
    out = {'runs': 0, 'failures': 0, 'held': [], 'reviewed': {}, 'corrections': []}
    conn = store.open_agent_db(ctx.agent_db)
    try:
        gate.ensure_tables(conn)
        emotion_review.ensure_tables(conn)
        definitions = cardgen.emotion_definitions()
        todo = []
        for r in rows:
            have = conn.execute('SELECT 1 FROM gate_review WHERE candidate_id=? AND lines_sha256=? AND provider=? AND '
                                'model=? AND effort=? AND prompt_id=?',
                                (r['candidate_id'], gate.lines_sha(effective_lines(r)), execution['provider'],
                                 execution['model'], execution['effort'], gate_id_for(conn, r))).fetchone()
            if have is None:
                todo.append(r)
            else:
                print(f'GATE_CACHED {r["candidate_id"]}')
        frames = Frames(ctx, conn)
        jobs = []
        for g, err in groups(ctx, conn, frames, todo, by='event'):
            if err:
                print(f'GATE_HOLD {g["event"]} {g["castID"]} {err}')
                out['held'].append({'castID': g['castID'], 'event': g['event'], 'error': err})
                out['failures'] += 1
                continue
            g['emotionCells'] = emotion_review.cells(conn, g['frame'], g['castID']) if g['frame'] is not None else []
            g['emotionDefinitions'] = definitions
            packet, _bundle_, h = _bundle(g, GATE_ID, prompt_bytes, GATE_SCHEMA, execution)
            jobs.append({'g': g, 'packet': packet, 'h': h, 'prompt': render(prompt_bytes.decode('utf-8'), g, packet, h),
                         'label': f'gate4.{g["label"]}.{g["castID"]}', 'execution': execution,
                         'canned': canned, 'record': record_dir, 'timeout': timeout})
        for job, got in zip(jobs, _call(ctx, jobs, workers, 'manuscript_gate')):
            g, label = job['g'], job['label']
            try:
                run_id, receipt, raw = _receipt_text(ctx, got, execution)
                obj = validate_review(raw, job['packet'], job['h'])
            except FormatError as e:
                print(f'GATE_REVIEW {label} failed {e.code}: {e.message}')
                out['failures'] += 1
                continue
            now = utc_now()
            with store.transaction(conn):
                for c, it in zip(g['cands'], g['items']):
                    v = next(x for x in obj['verdicts'] if x['lineID'] == it['lineID'])
                    flags = [f for f in obj['flags'] if f['lineID'] == it['lineID']]
                    auto = 'pass' if (v['verdict'] == 'pass' and it['voice'] != 'fail'
                                      and (c['tag_status'] or 'ok') == 'ok') else 'fail'
                    conn.execute(
                        'INSERT OR REPLACE INTO gate_review (candidate_id, lines_sha256, host, provider, model, effort, '
                        'run_id, input_hash, output_sha256, reported_model, verdict, auto_status, score, flags_json, '
                        'note, reviewed_at, prompt_id, context_hash, script_hash) '
                        'VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                        (c['candidate_id'], gate.lines_sha(effective_lines(c)), execution['host'],
                         execution['provider'], execution['model'], execution['effort'], run_id, job['h'],
                         sha256_text(raw), ','.join(receipt.get('reported_model_ids') or []) or None, v['verdict'],
                         auto, v['score'], canonical(flags), v['note'], now, GATE_ID, g['contextHash'],
                         g['scriptHash']))
                    out['reviewed'][c['candidate_id']] = v['verdict']
                    state = gate.review_state(conn, c)
                    print(f'GATE_REVIEW {c["candidate_id"]} model={v["verdict"]} auto={auto} score={v["score"]} '
                          f'flags={",".join(f["axis"] + ":" + f["fit"] for f in flags) or "-"} '
                          f'status={state["status"]} note={v["note"]}')
                    rev = obj['revisions'].get(it['lineID'])          # F176: the editor's revision, with the original
                    problem = revision_problem(rev, effective_lines(c)) if rev is not None else None
                    check = None
                    if rev is not None and problem is None:
                        rev = {t: x.strip() for t, x in rev.items()}
                        check, _f = voice_check(ctx, g['frame'], c, rev) if g['frame'] is not None else ('skipped', [])
                    elif problem:
                        check, rev = 'rejected: ' + problem, None
                    edit = 'revise' if rev is not None else ('pass' if v['verdict'] == 'pass' else 'reject')
                    conn.execute('INSERT OR REPLACE INTO gate_reading (candidate_id, lines_sha256, provider, model, '
                                 'effort, prompt_id, run_id, input_hash, output_sha256, reported_model, verdict, reading, '
                                 'revision_json, revision_check, proposal_json, read_at, rules_hash, context_hash, '
                                 'script_hash, read_unit) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                                 (c['candidate_id'], gate.lines_sha(effective_lines(c)), execution['provider'],
                                  execution['model'], execution['effort'], GATE_ID, run_id, job['h'], sha256_text(raw),
                                  ','.join(receipt.get('reported_model_ids') or []) or None, edit, v['note'],
                                  canonical(rev) if rev is not None else None, check, None, now, None,
                                  g['contextHash'], g['scriptHash'], 'event'))
                    if rev is not None or problem:
                        print(f'GATE_EDIT {c["candidate_id"]} {edit} check={check} '
                              f'from={json.dumps(effective_lines(c), ensure_ascii=False)} '
                              f'to={json.dumps(rev, ensure_ascii=False) if rev else "-"}')
                fixed = emotion_review.apply(ctx, conn, g['event'], g['castID'], job['packet'].get('emotionCells', []),
                                             obj['emotions'], run_id, round_)
                out['corrections'] += fixed
                for r in fixed:
                    print(emotion_review.line(r))
                kept = sum(1 for e in obj['emotions'] if e['verdict'] == 'keep')
                print(f'GATE_EMOTIONS {label} cells={len(obj["emotions"])} keep={kept} change={len(fixed)}')
            out['runs'] += 1
            print(f'GATE_RUN {label} run={run_id} candidates={len(g["cands"])} context={g["contextHash"][:12]} '
                  f'script={g["scriptHash"][:12]} route={runner.route_label(execution)} '
                  f'elapsed={receipt.get("elapsed_seconds")}')
        return out
    finally:
        conn.close()


# ------------------------------------------------------------------------------------------------ reading v8

def _check_one(r, item):
    if not isinstance(r, dict) or set(r) != {'candidateID', 'reading', 'verdict', 'revision'}:
        raise FormatError('E002', 'each reading is {candidateID, reading, verdict, revision}')
    if not isinstance(r['reading'], str) or not r['reading'].strip() or len(r['reading']) > 600:
        raise FormatError('E006', f'reading must be 1-600 characters ({r["candidateID"]})')
    from .gate import READING_VERDICTS
    if r['verdict'] not in READING_VERDICTS:
        raise FormatError('E007', 'verdict must be pass, revise or reject')
    out = dict(r, status=r['verdict'], revision=None, edits=None, findings=[])
    if r['verdict'] != 'revise':
        if r['revision'] is not None:
            raise FormatError('E008', 'revision must be null unless the verdict is revise')
        return out
    drafts = item['lines']
    rev = r['revision']
    if not isinstance(rev, dict) or set(rev) != set(drafts):
        raise FormatError('E009', f'a revise verdict needs a revision for every tier: {sorted(drafts)}')
    for tier, line in rev.items():
        if not isinstance(line, str) or not line.strip() or len(line) > 200:
            raise FormatError('E009', f'the revision of tier {tier} must be a nonblank line of at most 200 characters')
        if '{slot:' in line:
            raise FormatError('E011', f'slot token in the revision of tier {tier}')
    if all(rev[t].strip() == drafts[t].strip() for t in drafts):
        raise FormatError('E010', 'the revision equals the draft')
    return dict(out, revision={t: rev[t].strip() for t in drafts})


def validate_reading(text, packet, h):
    """editor_reading v8 reply: {outputSchemaVersion 8, kind, packetHash, readings: [one per candidate, in order]}; each
    reading is judged like editor_reading.v7's (E-codes). Returns {candidateID: parsed reading}. The reply is read like a
    generation reply (cardgen.parse_reply: a short line before the object is allowed)."""
    obj = linegen.cardgen.parse_reply(text)
    if not isinstance(obj, dict) or set(obj) != {'outputSchemaVersion', 'kind', 'packetHash', 'readings'}:
        raise FormatError('E002', 'editor reading v8 shape mismatch')
    if obj['outputSchemaVersion'] != READING_SCHEMA or obj['kind'] != READING_KIND:
        raise FormatError('E003', 'unsupported editor reading version or kind')
    if obj['packetHash'] != h:
        raise FormatError('E004', 'packetHash mismatch')
    items = packet['candidates']
    got = obj['readings']
    if not isinstance(got, list) or [r.get('candidateID') if isinstance(r, dict) else None for r in got] != \
            [i['candidateID'] for i in items]:
        raise FormatError('E005', 'readings must name every candidate once, in the packet order')
    return {i['candidateID']: _check_one(r, i) for r, i in zip(got, items)}


def read(ctx, rows, unit='event', canned=None, record_dir=None, timeout=None, workers=1, execution=None):
    """editor_reading.v8 over v10 candidates without a v8 reading of this unit on this route. Returns
    {'runs', 'failures', 'held', 'cached', 'unread', 'verdicts'} like gate.read_candidates."""
    from . import gate
    if unit not in READ_UNITS:
        raise AgentqError('G040', f'reading unit must be one of {READ_UNITS}')
    if unit == 'event':     # F176: review v6 is the editor for v10 lines; no separate reading step
        print(f'READ_SKIPPED {len(rows)} v10 candidate(s): the review (manuscript_gate.v6/v7) already wrote the editor\'s revision '
              '(F176); `--unit candidate` re-reads one disputed line')
        return {'runs': 0, 'failures': 0, 'held': [], 'cached': [], 'unread': [], 'verdicts': {}}
    execution = execution or gate._execution(ctx)
    prompt_bytes = pathlib.Path(ctx.prompt_path).with_name(READING_ID + '.md').read_bytes()
    out = {'runs': 0, 'failures': 0, 'held': [], 'cached': [], 'unread': [], 'verdicts': {}}
    conn = store.open_agent_db(ctx.agent_db)
    try:
        gate.ensure_tables(conn)
        todo = []
        for r in rows:
            have = conn.execute('SELECT 1 FROM gate_reading WHERE candidate_id=? AND lines_sha256=? AND provider=? AND '
                                "model=? AND effort=? AND prompt_id=? AND coalesce(read_unit, 'candidate')=?",
                                (r['candidate_id'], gate.lines_sha(effective_lines(r)), execution['provider'],
                                 execution['model'], execution['effort'], READING_ID, unit)).fetchone()
            if have is None:
                todo.append(r)
            else:
                out['cached'].append(r['candidate_id'])
                print(f'READ_CACHED {r["candidate_id"]}')
        frames = Frames(ctx, conn)
        jobs = []
        for g, err in groups(ctx, conn, frames, todo, by=unit):
            if err:
                print(f'READ_HOLD {g["event"]} {g["castID"]} {err}')
                out['held'].append({'castID': g['castID'], 'event': g['event'], 'error': err})
                out['unread'] += [c['candidate_id'] for c in g['cands']]
                out['failures'] += 1
                continue
            packet, _b, h = _bundle(g, READING_ID, prompt_bytes, READING_SCHEMA, execution, unit)
            tail = f'{g["castID"]}' if unit == 'event' else f'{g["cands"][0]["candidate_id"]}'
            jobs.append({'g': g, 'packet': packet, 'h': h, 'prompt': render(prompt_bytes.decode('utf-8'), g, packet, h),
                         'label': f'read8.{unit}.{g["label"]}.{tail}', 'execution': execution,
                         'canned': canned, 'record': record_dir, 'timeout': timeout})
        for job, got in zip(jobs, _call(ctx, jobs, workers, READING_KIND)):
            g, label = job['g'], job['label']
            ids = [c['candidate_id'] for c in g['cands']]
            try:
                run_id, receipt, raw = _receipt_text(ctx, got, execution)
                parsed = validate_reading(raw, job['packet'], job['h'])
            except FormatError as e:
                print(f'READ {label} failed {e.code}: {e.message}')
                out['failures'] += 1
                out['unread'] += ids
                continue
            checks = {}
            for c in g['cands']:
                p = parsed[c['candidate_id']]
                if p['status'] == 'revise':
                    checks[c['candidate_id']], _f = voice_check(ctx, g['frame'], c, p['revision'])
            with store.transaction(conn):
                for c in g['cands']:
                    p, cid = parsed[c['candidate_id']], c['candidate_id']
                    conn.execute('INSERT OR REPLACE INTO gate_reading (candidate_id, lines_sha256, provider, model, '
                                 'effort, prompt_id, run_id, input_hash, output_sha256, reported_model, verdict, reading, '
                                 'revision_json, revision_check, proposal_json, read_at, rules_hash, context_hash, '
                                 'script_hash, read_unit) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                                 (cid, gate.lines_sha(effective_lines(c)), execution['provider'], execution['model'],
                                  execution['effort'], READING_ID, run_id, job['h'], sha256_text(raw),
                                  ','.join(receipt.get('reported_model_ids') or []) or None, p['status'],
                                  p['reading'].strip(), canonical(p['revision']) if p['revision'] else None,
                                  checks.get(cid), None, utc_now(), None, g['contextHash'], g['scriptHash'], unit))
                    out['verdicts'][cid] = p['status']
                    print(f'READ {cid} unit={unit} verdict={p["status"]} revision_check={checks.get(cid) or "-"} '
                          f'run={run_id}')
            out['runs'] += 1
            print(f'READ_RUN {label} run={run_id} candidates={len(ids)} context={g["contextHash"][:12]} '
                  f'script={g["scriptHash"][:12]} elapsed={receipt.get("elapsed_seconds")}')
        return out
    finally:
        conn.close()


# ------------------------------------------------------------------------------------------------ queue items

def queue_item(conn, frames, cand, state, reading, decision):
    """A v10 candidate as a review-queue item (`gate list`, `gate export`, the collab site): the fields of a v5 item
    plus unitKind, slot, variantKey, relationRead, scriptHash (at generation) and currentScriptHash (the script it would
    read now; the site marks 「대본 바뀜」 when they differ)."""
    from . import gate
    run = run_of(conn, cand)
    frame = frames.frame(cand['event_id'])
    aside = frame is None
    it = aside_item(cand, run) if aside else item(conn, frame, cand, run)
    blocks = json.loads(run['packet_json'])
    beats = None if aside else script_beats(frame, blocks['script'])
    _b, _ch, current = frames.context(cand['event_id'], cand['cast_id'], run['prompt_template_sha256'], beats)
    base = next(iter(it['lines']))
    review = state['latest']
    stage = variants.stage(cand['variant_key'])
    if aside:
        cell = next((c for c in blocks['request']['cells'] if c['slot'] == cand['slot_id']), {})
        stage = cell.get('stage')
        relation = [it['relation']] if it.get('relation') else None
    else:
        relation = it.get('relation')
    return {
        'candidateID': cand['candidate_id'], 'status': cand['review_status'],
        'gateKey': gate.gate_key(cand['candidate_id'], state),
        'chapter': None if aside else gate._design(cand['event_id']),
        'scene': gate._scene_id(cand['beat_id']) if cand['beat_id'] else None,
        'optionKey': gate._option_key(cand['option_id']) if cand['option_id'] else None,
        'optionText': it.get('optionText'), 'castID': cand['cast_id'], 'speaker': gate._speaker(cand['cast_id']),
        'nameKo': it['speaker'] if aside else linegen._name(frame, cand['cast_id']),
        'manuscriptText': it['replacesText'], 'manuscriptTier': base,
        'lines': [{'tier': t, 'tierKo': gate.TIER_KO.get(t, t), 'text': x} for t, x in it['lines'].items()],
        'ruleDelta': cand['rule_delta'], 'ruleTagKo': gate.TAG_KO.get(it.get('ruleTag')) if it.get('ruleTag') else None,
        'relationKo': ', '.join(relation or ()) or None,
        'speechKo': f'기본 {gate.TIER_KO.get(base, base)}' + (' · 판: ' + ', '.join(gate.TIER_KO.get(t, t)
                                                                               for t in it['lines'])
                                                            if len(it['lines']) > 1 else ''),
        'auto': {'verdict': state['status'], 'model': review['verdict'],
                 'score': min(r['score'] for r in state['reviews']),
                 'note': review['note'] if len(state['reviews']) == 1 else
                 ' | '.join(f'{r["provider"]}: {r["note"]}' for r in state['reviews']),
                 'voice': it['voice'],
                 'flags': [{'axis': f['axis'], 'fit': f['fit'], 'reason': f['reason']}
                           for r in state['reviews'] for f in json.loads(r['flags_json'])],
                 'reviewer': ', '.join(f'{r["provider"]}/{r["model"]}/{r["effort"]}' for r in state['reviews']) +
                 (f' (second review missing: {",".join(state["missing"])})' if state['missing'] else '')},
        'reading': gate._reading_item(reading) if reading is not None else None,
        'decision': ({'decision': decision['decision'], 'by': decision['actor'], 'source': decision['source']}
                     if decision is not None and decision['review_id'] == review['review_id'] else None),
        'unitKind': cand['unit_kind'], 'unitKo': UNIT_KO.get(cand['unit_kind']), 'slot': cand['slot_id'],
        'variantKey': cand['variant_key'], 'stages': [stage] if stage is not None else None,
        'beforeFirstMeeting': False if aside else frame['firstMeeting'][cand['cast_id']],
        'relationRead': run['relation_read'], 'asideKo': it.get('asideKo'),
        'form': it['form'], 'contextHash': cand['context_hash'], 'scriptHash': cand['script_hash'],
        'currentScriptHash': current}

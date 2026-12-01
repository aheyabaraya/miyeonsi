"""The card stage (generation-frame PR 3; F135, F136, F155, F158, F159; docs/design/generation-frame/README.md 5, 13.2).

`agentq.py card gen --event <id> [--event <id> ...]` runs, per event, three model calls in order and one review call:

  1. event_card.v2       the creative fields of the event card: carryIn summary, progression (happens / handsOff per
                         beat), purpose, senses, each heroine's state and wants. The deterministic fields (beats, hashes,
                         carryIn values, relationship names per beat) come from cards.deterministic and the skeleton;
  2. event_body_plan.v2  the speech plan: every manuscript body turn (fixed turn IDs <beat>.t20, .t40, ...) with a gist,
                         plus new turns where the progression needs them (free odd keys t10, t30, ...); narration only
                         for the new narrator turns, option text only for options with no text. No heroine words;
  3. option_card.v3      one option card per decision beat, every present heroine: playerAct, fit (+ reason), and per
                         heroine asks / why. leadIn and the rule facts (ruleDelta, closedByFocus, reachableGiven, and
                         the emotion the rules light for her with the reachable ones, F173) are copied by the script;
                         the packet gives the emotion definitions the game uses (emotions.csv); why explains the fact,
                         it never decides it (v1 had a model-written feel, a three-value copy of ruleDelta);
  4. card_review.v4      the review filters only: a flagged card gets a hold finding (K101) for the person who decides;
                        an emotion-fit issue (kind emotion_fit) is a note (K102) for the batch review after the lines
                        (F175), so it never holds the card.

Every call carries the word-choice rule of the model-context pack (`modelctx.rule('word-choice')`, Founder
2026-12-01): the prompt renders it as `wordChoice` and the bundle pins its sha256, so a changed rule makes a new call.
The prompt versions are counted apart from the card contracts (event_card.v1 and option_card.v2 stay the data shapes).

Every reply is parsed (one narration line before the JSON is allowed, #66 lever 4), checked against its packet, and
each card goes through the contract and repository checks (cards.check_repository) before it is queued as a pending
`card_candidate`. Nothing is approved here: the stage ends at the human stop (`card decide`), and the line graph holds
(GraphHold) until the event's cards are approved (`cards.gate`). The events of one command run side by side (one worker
per event); inside an event the calls are in order, because each one reads the previous one's result.

Model calls go through runner.run with the registry binding (grok-4.6 xhigh) or an explicit --route; an input hash that
already has an ok run in agent_run is not run again (cache). A failed reply is stored as a failed run and stops that
event (rerun the command to try again).
"""
import concurrent.futures, json, pathlib, time
from .hashing import AgentqError, FormatError, canonical, input_hash, sha256_bytes, sha256_text, utc_now
from . import cards, contracts, output, runner, store
from .cards import contract

PROMPTS = {'event_card': 'event_card.v2', 'event_body_plan': 'event_body_plan.v2', 'option_cards': 'option_card.v3',
           'card_review': 'card_review.v4'}
# Reply schema per call: option_card.v2 answers without `feel` (schema 2); the other calls keep schema 1.
REPLY_SCHEMA = {'option_cards': 2}
OUTPUT_SCHEMA = 1
PACKET_VERSION = 1
EMOTION_KO = {'sulk': '삐짐', 'jealousy': '질투', 'hurt': '서운함', 'disappointment': '실망', 'wariness': '경계',
              'flutter': '설렘', 'moved': '감동', None: '없음'}
CONCLUSION_KO = {'good': '좋음', 'same': '보통', 'bad': '나쁨'}
RELATION_KO = {'peer': '동기', 'senior': '선배', 'ta': '조교'}
TURN_STEP = 20            # manuscript turns take t20, t40, ...; the odd tens are free for new turns


def _eventsys(name):
    return contracts.eventsys_module(name)


# ------------------------------------------------------------------------------------------------ packet

def event_context(ctx, game_event):
    """Deterministic inputs of one event: the event-table row, the calculator template, the scene document, the
    manuscript, the slot binding, the skeleton beats and the cards.deterministic fields."""
    table = _eventsys('event_table')
    model = _eventsys('model')
    row = table.by_game(game_event)
    if row is None or row['gameEventID'] != game_event:
        raise AgentqError('K007', f'{game_event} is not an event of the event table')
    det = cards.deterministic(game_event)
    event = next(e for e in model.registered_events() if e['eventID'] == row['eventID'])
    casts = model.cast_data(event)
    scenes = table.load_scenes()
    doc = next(e for e in scenes['events'] if e['eventID'] == row['eventID'])
    manuscript = json.loads((pathlib.Path(ctx.repo_root) / row['linesFile']).read_text(encoding='utf-8'))
    seed = {name: [json.loads(x) for x in (pathlib.Path(ctx.seed_dir) / f'{name}.jsonl').read_text(
        encoding='utf-8').splitlines() if x.strip()] for name in ('cast', 'speaker', 'choice', 'choice_option')}
    names = {r['speaker_id']: r['name'] for r in seed['speaker']}
    cast_rows = {r['cast_id']: r for r in seed['cast']}
    slot_of = {cid: slot for slot, cid in casts['slots'].items()}
    speaker_slot = {cast_rows[cid]['speaker_id']: slot for cid, slot in slot_of.items() if cid in cast_rows}
    from .packet import open_content
    conn = open_content(ctx.content_db)
    try:
        skeleton = contract.skeleton(contract.skeleton_rows(conn, game_event))
        hashes = cards.current_hashes(ctx.repo_root, game_event, conn)
    finally:
        conn.close()
    return {'row': row, 'det': det, 'event': event, 'casts': casts, 'scenes': doc, 'manuscript': manuscript,
            'names': names, 'castRows': cast_rows, 'slotOf': slot_of, 'speakerSlot': speaker_slot,
            'skeleton': skeleton, 'hashes': hashes,
            'options': {r['option_id']: r for r in seed['choice_option'] if r['event_id'] == game_event},
            'choices': {r['beat_id']: r for r in seed['choice'] if r['event_id'] == game_event}}


def _beat_kind(beat_id):
    return 'entry' if beat_id.endswith('.entry') else 'ending' if beat_id.endswith('.end') else 'beat'


def card_beats(ec):
    """The event card's `beats` (read-only skeleton): every seed beat in order."""
    out = []
    for b in ec['skeleton']['beats']:
        out.append({'beatID': b['beatID'], 'order': b['orderKey'], 'kind': _beat_kind(b['beatID']),
                    'choiceID': b['choice']['choiceID'] if b['choice'] else None,
                    'optionIDs': [o['option_id'] for o in b['options']]})
    return out


def _scene_by_beat(ec):
    table = _eventsys('event_table')
    return {table.game_beat_id(ec['row'], s['sceneID'], s['kind']): s for s in ec['scenes']['scenes']}


def _manuscript_by_beat(ec):
    table = _eventsys('event_table')
    kinds = {s['sceneID']: s['kind'] for s in ec['scenes']['scenes']}
    out = {}
    for s in ec['manuscript']['scenes']:
        kind = kinds.get(s['sceneID'], 'entry' if s['sceneID'].endswith('.entry') else
                         'ending' if s['sceneID'].endswith('.ending') else 'beat')
        out[table.game_beat_id(ec['row'], s['sceneID'], kind)] = s
    return out


def manuscript_turns(ec):
    """{beatID: [{turnID, speaker, text}]}: the manuscript body lines of the entry and the decision beats, in order,
    with fixed turn IDs (<beat>.t20, .t40, ...). A line's speaker is the heroine's slot, or narrator."""
    out = {}
    for beat_id, scene in _manuscript_by_beat(ec).items():
        if _beat_kind(beat_id) == 'ending':
            continue
        turns = []
        for n, line in enumerate(scene.get('lines') or (), 1):
            who = line.get('speaker')
            speaker = 'narrator' if who == 'narrator' else ec['speakerSlot'].get(who)
            if speaker is None:
                raise AgentqError('K201', f'{beat_id}: manuscript speaker {who!r} is not a heroine of the event')
            turns.append({'turnID': f'{beat_id}.t{n * TURN_STEP}', 'speaker': speaker, 'text': line.get('text', '')})
        out[beat_id] = turns
    return out


def heroine_rows(ec):
    det = ec['det']
    out = []
    for cid in sorted(det['carryIn'], key=lambda c: (contract.SLOT_SPEAKERS.index(ec['slotOf'][c])
                                                     if ec['slotOf'].get(c) in contract.SLOT_SPEAKERS else 9, c)):
        row = ec['castRows'][cid]
        out.append({'castID': cid, 'name': ec['names'].get(row['speaker_id'], cid), 'slot': ec['slotOf'].get(cid),
                    'relationKind': RELATION_KO.get(row.get('relation'), row.get('relation'))})
    return out


def _carry_in_ko(det):
    """carryIn values in Korean labels for the model (the card itself keeps the IDs)."""
    out = {}
    for cid, c in det['carryIn'].items():
        out[cid] = {'previousEvent': c['previousEventID'],
                    'previousPresent': ['있었음' if p else '없었을 수 있음' for p in c['previousPresent']],
                    'conclusions': [CONCLUSION_KO[x] for x in c['conclusions']],
                    'endEmotions': [EMOTION_KO.get(x, x) for x in c['endEmotions']],
                    'recall': c['recall'], 'relationRange': c['relationRange']}
    return {'previousEvent': det['previousEvent'], 'heroines': out}


def event_packet(ec):
    """Packet of the event-card call: the situation only (no personality, no scores)."""
    scenes = _scene_by_beat(ec)
    turns = manuscript_turns(ec)
    beats = []
    for b in card_beats(ec):
        s = scenes.get(b['beatID'], {})
        choice = ec['choices'].get(b['beatID'])
        beats.append({'beatID': b['beatID'], 'kind': b['kind'],
                      'place': (s.get('location') or {}).get('nameKo'), 'spot': (s.get('location') or {}).get('spot'),
                      'clock': s.get('clock'), 'weather': s.get('weather'), 'situationKo': s.get('situationKo'),
                      'moodKo': s.get('moodKo'), 'slotRoles': s.get('slotRoles'),
                      'prompt': choice['prompt'] if choice else None,
                      'options': [{'optionID': o, 'text': ec['options'][o]['text']} for o in b['optionIDs']],
                      'manuscript': [{'speaker': t['speaker'], 'text': t['text']} for t in turns.get(b['beatID'], ())]})
    return {'packetVersion': PACKET_VERSION, 'eventID': ec['row']['eventID'], 'gameEventID': ec['row']['gameEventID'],
            'title': ec['scenes'].get('title'), 'date': ec['scenes'].get('date'), 'heroines': heroine_rows(ec),
            'beats': beats, 'carryIn': _carry_in_ko(ec['det']), 'relationByBeat': ec['det']['relationByBeat']}


# ------------------------------------------------------------------------------------------------ calls

def parse_reply(text):
    """One JSON object; a short narration line before it is allowed (#66 lever 4). After it only whitespace, a closing
    code fence or stray closing braces may follow (grok sometimes repeats the last brace after a complete object; the
    object itself is whole and gets every check)."""
    try:
        return output.extract_json_object(text)
    except FormatError:
        start = text.find('{')
        if start < 0:
            raise
        try:
            obj, end = json.JSONDecoder().raw_decode(text[start:])
        except json.JSONDecodeError as e:
            raise FormatError('F002', f'expected one JSON object: {e}') from e
        if not isinstance(obj, dict) or text[start + end:].replace('}', '').replace('`', '').strip():
            raise FormatError('F002', 'expected exactly one JSON object')
        return obj


def word_choice():
    """The word-choice rule every card call reads (model-context source `word-choice`): {id, sha256, text}."""
    return contracts.tools_module('modelctx').rule(contracts.tools_module('modelctx').WORD_CHOICE)


def bundle_for(kind, packet, prompt_bytes, execution, rule=None):
    rule = rule or word_choice()
    bundle = {'packet': packet, 'prompt': {'templateID': PROMPTS[kind], 'sha256': sha256_bytes(prompt_bytes)},
              'wordChoice': {'id': rule['id'], 'sha256': rule['sha256']},
              'outputSchemaVersion': REPLY_SCHEMA.get(kind, OUTPUT_SCHEMA), 'execution': execution}
    return bundle, input_hash(bundle)


def _run_row(run_id, h, bundle, raw, receipt, status, errors):
    exe = bundle['execution']
    return {'run_id': run_id, 'input_hash': h, 'sample_index': bundle.get('_sample', 0),
            'packet_json': canonical(bundle['packet']),
            'packet_schema_version': PACKET_VERSION, 'prompt_template_id': bundle['prompt']['templateID'],
            'prompt_template_sha256': bundle['prompt']['sha256'], 'persona_id': '-', 'persona_version': '-',
            'persona_sha256': '-', 'voice_profile_id': '-', 'voice_profile_version': '-', 'voice_profile_sha256': '-',
            'host': exe['host'], 'provider': exe['provider'], 'model': exe['model'], 'effort': exe['effort'],
            'exact_model_match': output.exact_model_match_value(receipt),
            'native_session_id': receipt.get('native_session_id') if isinstance(receipt.get('native_session_id'), str) else None,
            'started_at': receipt.get('started_at'), 'ended_at': receipt.get('ended_at'),
            'exit_code': receipt.get('exit_code') if type(receipt.get('exit_code')) is int else None,
            'raw_output_json': raw, 'raw_output_sha256': sha256_text(raw),
            'output_schema_version': bundle['outputSchemaVersion'],
            'format_status': status, 'format_errors_json': errors, 'ingested_at': utc_now()}


RETRY_NOTE = ('\n\nThe previous reply to this request failed its check: {error}. Return the whole answer again as exactly one '
              'JSON object that passes it.\n')


def call(ctx, opts, kind, packet, validate, label, retry=True):
    """One checked model call (or its cached result). A reply that fails its check is asked again once with the error
    (the line graph's retry_format lever; the error is in the bundle, so the input hash pins it). Returns (run_id,
    reply object, cached)."""
    try:
        return _call(ctx, opts, kind, packet, validate, label)
    except _ReplyFailed as e:
        if not retry:
            raise AgentqError('K200', str(e)) from None
        print(f'CARD_RETRY {label}: {e.error}')
        try:
            return _call(ctx, opts, kind, packet, validate, label + '.retry', correction=e.error)
        except _ReplyFailed as e2:
            raise AgentqError('K200', str(e2)) from None


class _ReplyFailed(Exception):
    def __init__(self, label, error, run_id):
        super().__init__(f'{label}: reply failed its check ({error}); run {run_id}')
        self.error = error


def _call(ctx, opts, kind, packet, validate, label, correction=None):
    prompt_path = pathlib.Path(ctx.prompt_path).with_name(PROMPTS[kind] + '.md')
    prompt_bytes = prompt_path.read_bytes()
    rule = word_choice()
    bundle, h = bundle_for(kind, packet, prompt_bytes, opts['execution'], rule)
    if correction:
        bundle['correction'] = correction
        h = input_hash(bundle)
    conn = store.open_agent_db(ctx.agent_db)
    sample = 0
    try:
        if opts.get('fresh'):
            # --fresh: call the model again with the same input; the cached run stays as history (a new sample index)
            sample = 1 + (conn.execute('SELECT max(sample_index) FROM agent_run WHERE input_hash=?', (h,)).fetchone()[0]
                          if conn.execute('SELECT 1 FROM agent_run WHERE input_hash=?', (h,)).fetchone() else -1)
        hit = None if sample else store.cached_ok_run(conn, h, 0)
        if hit is not None:
            raw = conn.execute('SELECT raw_output_json FROM agent_run WHERE run_id=?', (hit['run_id'],)).fetchone()[0]
            print(f'CACHED {label} run={hit["run_id"]}')
            return hit['run_id'], validate(parse_reply(raw), h), True
        # A stored reply of the same input that failed an earlier, stricter check is checked again before a new call:
        # if it passes now, it is that run's answer (marked ok; no model call).
        for prev in ([] if sample else conn.execute(
                "SELECT run_id, raw_output_json FROM agent_run WHERE input_hash=? AND sample_index=0 "
                "AND format_status='failed' ORDER BY ingested_at DESC", (h,)).fetchall()):
            try:
                obj = validate(parse_reply(prev['raw_output_json'] or ''), h)
            except FormatError:
                continue
            with store.transaction(conn):
                conn.execute("UPDATE agent_run SET format_status='ok', format_errors_json='[]' WHERE run_id=?",
                             (prev['run_id'],))
            print(f'RECHECKED {label} run={prev["run_id"]} (a stored reply passes the current check)')
            return prev['run_id'], obj, True
    finally:
        conn.close()
    prompt_text = (prompt_bytes.decode('utf-8')
                   .replace('{{packet}}', json.dumps(packet, ensure_ascii=False, sort_keys=True, separators=(',', ':')))
                   .replace('{{wordChoice}}', rule['text'])
                   .replace('{{inputHash}}', h)) + (RETRY_NOTE.format(error=correction) if correction else '')
    bundle['_sample'] = sample                       # not hashed: the run row's sample index
    key = h if not sample else f'{h}.s{sample}'
    run_id, receipt = runner.run(prompt_text, key, label, opts['execution'], ctx.repo_root, ctx.runs_dir,
                                 canned=opts.get('canned'), record_dir=opts.get('record'), timeout=opts.get('timeout'),
                                 meta={'kind': kind, 'label': label})
    if opts.get('record') and not opts.get('canned') and (pathlib.Path(opts['record']) / key).is_dir():
        (pathlib.Path(opts['record']) / key / 'packet.json').write_text(canonical(bundle) + '\n', encoding='utf-8')
    raw = runner.agent_text(ctx.runs_dir, run_id, receipt.get('provider')) if receipt.get('provider') else ''
    conn = store.open_agent_db(ctx.agent_db)
    try:
        try:
            if not (receipt.get('exit_code') == 0 and receipt.get('status') == 'provider_completed'):
                raise FormatError('F017', f'receipt status {receipt.get("status")} exit {receipt.get("exit_code")}')
            exe = opts['execution']
            if (receipt.get('provider'), receipt.get('model'), receipt.get('effort')) != \
                    (exe['provider'], exe['model'], exe['effort']):
                raise FormatError('F018', 'execution binding mismatch (nothing is substituted)')
            obj = validate(parse_reply(raw), h)
        except FormatError as e:
            with store.transaction(conn):
                if not store.run_exists(conn, run_id):
                    store.insert_run(conn, _run_row(run_id, h, bundle, raw, receipt, 'failed',
                                                    canonical([{'code': e.code, 'message': e.message}])))
            raise _ReplyFailed(label, f'{e.code}: {e.message}', run_id) from e
        with store.transaction(conn):
            if not store.run_exists(conn, run_id):
                store.insert_run(conn, _run_row(run_id, h, bundle, raw, receipt, 'ok', '[]'))
        return run_id, obj, False
    finally:
        conn.close()


def _head(obj, kind, h):
    want = REPLY_SCHEMA.get(kind, OUTPUT_SCHEMA)
    if obj.get('outputSchemaVersion') != want or obj.get('kind') != kind:
        raise FormatError('K210', f'expected outputSchemaVersion {want} and kind {kind}')
    if obj.get('packetHash') != h:
        raise FormatError('K211', 'packetHash mismatch')


def _text(value, where):
    if not isinstance(value, str) or not value.strip():
        raise FormatError('K212', f'{where}: needs non-empty text')
    return value.strip()


# ------------------------------------------------------------------------------------------------ 1 event card

def check_event_card_reply(packet):
    beat_ids = [b['beatID'] for b in packet['beats']]
    heroine_ids = [h['castID'] for h in packet['heroines']]

    def validate(obj, h):
        _head(obj, 'event_card', h)
        want = {'outputSchemaVersion', 'kind', 'packetHash', 'carryInSummary', 'progression', 'purpose', 'senses',
                'heroines'}
        if set(obj) != want:
            raise FormatError('K213', 'keys differ: ' + ','.join(sorted(set(obj) ^ want)))
        _text(obj['carryInSummary'], 'carryInSummary')
        _text(obj['purpose'], 'purpose')
        prog = obj['progression']
        if not isinstance(prog, list) or [p.get('beatID') for p in prog if isinstance(p, dict)] != beat_ids:
            raise FormatError('K214', 'progression must have one entry per packet beat, in order: ' + ','.join(beat_ids))
        for n, p in enumerate(prog):
            if set(p) != {'beatID', 'happens', 'handsOff'}:
                raise FormatError('K213', f'progression[{n}] keys')
            _text(p['happens'], f'progression[{n}].happens')
            if not isinstance(p['handsOff'], str) or (n < len(prog) - 1 and not p['handsOff'].strip()):
                raise FormatError('K212', f'progression[{n}].handsOff: needs text')
        if not isinstance(obj['senses'], list) or not obj['senses']:
            raise FormatError('K212', 'senses: needs a non-empty list')
        for n, s in enumerate(obj['senses']):
            _text(s, f'senses[{n}]')
        hs = obj['heroines']
        if not isinstance(hs, list) or sorted(x.get('castID') for x in hs if isinstance(x, dict)) != sorted(heroine_ids):
            raise FormatError('K215', 'heroines must list every packet heroine once: ' + ','.join(heroine_ids))
        for x in hs:
            if set(x) != {'castID', 'state', 'wants'}:
                raise FormatError('K213', f'heroines.{x.get("castID")} keys')
            _text(x['state'], f'{x["castID"]}.state')
            _text(x['wants'], f'{x["castID"]}.wants')
        return obj
    return validate


# ------------------------------------------------------------------------------------------------ 2 body plan

def body_plan_packet(ec, packet, partial_card):
    turns = manuscript_turns(ec)
    blank = [o for o, r in ec['options'].items() if not (r.get('text') or '').strip()]
    return {'packetVersion': PACKET_VERSION, 'event': {k: packet[k] for k in ('eventID', 'gameEventID', 'title', 'date')},
            'heroines': packet['heroines'],
            'eventCard': {k: partial_card[k] for k in ('carryIn', 'progression', 'purpose', 'senses', 'heroines')},
            'beats': [{k: b[k] for k in ('beatID', 'kind', 'place', 'situationKo', 'moodKo', 'slotRoles', 'prompt',
                                         'options')} for b in packet['beats']],
            # a list, not an object: the packet is sent with sorted keys, and the turn order is the beat order
            'manuscriptTurns': [{'beatID': b['beatID'], 'turns': [{'turnID': t['turnID'], 'speaker': t['speaker'],
                                                                   'text': t['text']} for t in turns[b['beatID']]]}
                                for b in packet['beats'] if b['beatID'] in turns],
            'blankOptions': sorted(blank)}


def check_body_plan_reply(ec, packet, plan_packet):
    turns = manuscript_turns(ec)
    order = [b['beatID'] for b in packet['beats'] if b['kind'] != 'ending']
    present = {b['beatID']: set(((_scene_by_beat(ec).get(b['beatID']) or {}).get('present') or [])) for b in packet['beats']}

    def validate(obj, h):
        _head(obj, 'event_body_plan', h)
        want = {'outputSchemaVersion', 'kind', 'packetHash', 'speechPlan', 'narration', 'optionText'}
        if set(obj) != want:
            raise FormatError('K213', 'keys differ: ' + ','.join(sorted(set(obj) ^ want)))
        plan = obj['speechPlan']
        if not isinstance(plan, list):
            raise FormatError('K213', 'speechPlan must be a list')
        seen, new = [], []
        for n, t in enumerate(plan):
            if not isinstance(t, dict) or set(t) != {'turnID', 'beatID', 'speaker', 'gist'}:
                raise FormatError('K213', f'speechPlan[{n}] keys')
            parsed = contract.turn_beat(t['turnID'])
            if parsed is None or parsed[1] != 'body' or parsed[0] != t['beatID'] or t['beatID'] not in order:
                raise FormatError('K220', f'speechPlan[{n}]: {t["turnID"]} is not a body turn of a planned beat')
            _text(t['gist'], f'speechPlan[{n}].gist')
            seen.append(t['turnID'])
        fixed = {t['turnID']: (beat, t['speaker']) for beat, ts in turns.items() for t in ts}
        got = {t['turnID']: (t['beatID'], t['speaker']) for t in plan}
        for tid, value in fixed.items():
            if got.get(tid) != value:
                raise FormatError('K221', f'manuscript turn {tid} ({value[1]}) is missing or changed')
        if [t for t in seen if t in fixed] != [t['turnID'] for beat in order for t in turns.get(beat, ())]:
            raise FormatError('K221', 'manuscript turns must keep their order')
        for t in plan:
            if t['turnID'] in fixed:
                continue
            new.append(t)
            if t['speaker'] != 'narrator' and t['speaker'] not in present.get(t['beatID'], set()):
                raise FormatError('K222', f'{t["turnID"]}: {t["speaker"]} is not present in {t["beatID"]}')
        narr = {x.get('turnID'): x for x in obj['narration'] if isinstance(x, dict)} if isinstance(obj['narration'], list) else None
        want_narr = {t['turnID'] for t in new if t['speaker'] == 'narrator'}
        if narr is None or set(narr) != want_narr:
            raise FormatError('K223', 'narration must have one entry per new narrator turn')
        for tid, x in narr.items():
            _text(x.get('text'), f'narration.{tid}')
        opts = obj['optionText']
        if not isinstance(opts, list) or sorted(x.get('optionID') for x in opts if isinstance(x, dict)) != plan_packet['blankOptions']:
            raise FormatError('K224', 'optionText must have one entry per blank option')
        return obj
    return validate


def assemble_event_card(ec, card_reply, plan_reply=None):
    det = ec['det']
    card = {'contract': contract.EVENT_CARD, 'eventID': det['eventID'], 'gameEventID': det['gameEventID'],
            'beats': card_beats(ec), 'sceneIDs': [s['sceneID'] for s in ec['scenes']['scenes']], **ec['hashes'],
            'carryIn': {'previousEvent': det['previousEvent'], 'heroines': det['carryIn'],
                        'summary': card_reply['carryInSummary']},
            'progression': card_reply['progression'], 'purpose': card_reply['purpose'], 'senses': card_reply['senses'],
            'heroines': [{'castID': x['castID'], 'state': x['state'], 'wants': x['wants'],
                          'relationByBeat': det['relationByBeat'][x['castID']]}
                         for x in sorted(card_reply['heroines'], key=lambda x: x['castID'])],
            'speechPlan': plan_reply['speechPlan'] if plan_reply else []}
    return card


# ------------------------------------------------------------------------------------------------ 3 option cards

def option_packet(ec, packet, event_card):
    det = ec['det']
    scenes = _scene_by_beat(ec)
    beats = []
    for b in event_card['beats']:
        if b['kind'] != 'beat' or not b['choiceID']:
            continue
        casts = sorted({cid for (beat, _o, cid) in det['facts'] if beat == b['beatID']},
                       key=lambda c: (contract.SLOT_SPEAKERS.index(ec['slotOf'][c])
                                      if ec['slotOf'].get(c) in contract.SLOT_SPEAKERS else 9, c))
        s = scenes.get(b['beatID'], {})
        beats.append({'beatID': b['beatID'], 'choiceID': b['choiceID'], 'prompt': ec['choices'][b['beatID']]['prompt'],
                      'situationKo': s.get('situationKo'), 'moodKo': s.get('moodKo'),
                      'leadIn': contract.lead_in(event_card, b['beatID']),
                      'heroines': [{'castID': cid, 'relation': det['relationByBeat'].get(cid, {}).get(b['beatID'])}
                                   for cid in casts],
                      'options': [{'optionID': o, 'text': ec['options'][o]['text'],
                                   'rule': {cid: det['facts'][(b['beatID'], o, cid)] for cid in casts}}
                                  for o in b['optionIDs']]})
    return {'packetVersion': PACKET_VERSION, 'event': {k: packet[k] for k in ('eventID', 'gameEventID', 'title', 'date')},
            'emotionDefinitions': emotion_definitions(),
            'heroines': packet['heroines'], 'eventCardHash': contract.card_hash(event_card),
            'eventCard': {k: event_card[k] for k in ('carryIn', 'progression', 'purpose', 'senses', 'heroines',
                                                      'speechPlan')},
            'beats': beats}


def emotion_definitions():
    """The seven emotions as the game defines them (docs/design/event-system/data/emotions.csv: Korean name, when the
    game lights it, the score it allows), and `none`: what the option card packet gives so `why` can explain the
    emotion fact by the game's own criteria (F173). Only the emotions that are on (emotion.enabled, 2026-12-01: hurt
    and flutter): a definition of an emotion the rules never light would only invite the model to reach for it."""
    import csv
    on = _eventsys('rules').enabled_emotions()
    path = pathlib.Path(__file__).resolve().parents[3] / 'docs/design/event-system/data/emotions.csv'
    with path.open(encoding='utf-8-sig') as f:
        rows = [{'id': r['emotion_id'], 'ko': r['ko'], 'litWhen': r['tag_on'], 'allowedScore': r['allowed_score']}
                for r in csv.DictReader(f) if r['emotion_id'] in on]
    return rows + [{'id': contract.NO_EMOTION, 'ko': '없음', 'litWhen': '위 어느 것에도 해당하지 않음', 'allowedScore': None}]


def check_option_reply(opacket):
    def validate(obj, h):
        _head(obj, 'option_cards', h)
        if set(obj) != {'outputSchemaVersion', 'kind', 'packetHash', 'beats'}:
            raise FormatError('K213', 'keys differ')
        want = [b['beatID'] for b in opacket['beats']]
        got = obj['beats']
        if not isinstance(got, list) or [b.get('beatID') for b in got if isinstance(b, dict)] != want:
            raise FormatError('K230', 'beats must be the packet decision beats in order: ' + ','.join(want))
        for pb, b in zip(opacket['beats'], got):
            if set(b) != {'beatID', 'options'}:
                raise FormatError('K213', f'{pb["beatID"]} keys')
            ids = [o['optionID'] for o in pb['options']]
            if [o.get('optionID') for o in b['options'] if isinstance(o, dict)] != ids:
                raise FormatError('K231', f'{pb["beatID"]}: options must be {",".join(ids)} in order')
            casts = sorted(x['castID'] for x in pb['heroines'])
            for o in b['options']:
                if set(o) != {'optionID', 'playerAct', 'fit', 'fitReason', 'heroines'}:
                    raise FormatError('K213', f'{o["optionID"]} keys')
                if not isinstance(o['heroines'], dict) or sorted(o['heroines']) != casts:
                    raise FormatError('K232', f'{o["optionID"]}: heroines must be {",".join(casts)}')
                for cid, part in o['heroines'].items():
                    if not isinstance(part, dict) or set(part) != {'asks', 'why'}:
                        raise FormatError('K213', f'{o["optionID"]}.{cid} keys (asks, why)')
        return obj
    return validate


def assemble_option_cards(ec, event_card, opacket, reply):
    det = ec['det']
    out = []
    for pb, b in zip(opacket['beats'], reply['beats']):
        options = []
        for o in b['options']:
            options.append({'optionID': o['optionID'], 'playerAct': o['playerAct'], 'fit': o['fit'],
                            'fitReason': o['fitReason'] if o['fit'] != 'ok' else (o['fitReason'] or None),
                            'heroines': {cid: {'asks': part['asks'], 'why': part['why'],
                                               **det['facts'][(pb['beatID'], o['optionID'], cid)]}
                                         for cid, part in o['heroines'].items()}})
        out.append({'contract': contract.OPTION_CARD, 'gameEventID': det['gameEventID'], 'beatID': pb['beatID'],
                    'choiceID': pb['choiceID'], 'optionIDs': [o['optionID'] for o in pb['options']],
                    'eventCardHash': contract.card_hash(event_card), 'leadIn': pb['leadIn'], 'options': options})
    return out


# ------------------------------------------------------------------------------------------------ 4 review

def review_finding(issue):
    """A card reviewer's issue as a finding: emotion_fit -> K102 note (F175: the batch review after the lines judges and
    may correct the emotion; the card is not held), anything else -> K101 hold."""
    if issue['kind'] == 'emotion_fit':
        return contract.finding('K102', contract.NOTE, issue['where'], 'card review (emotion fit): ' + issue['issue'])
    return contract.finding('K101', contract.HOLD, issue['where'], 'card review: ' + issue['issue'])


def check_review_reply(card_keys):
    def validate(obj, h):
        _head(obj, 'card_review', h)
        if set(obj) != {'outputSchemaVersion', 'kind', 'packetHash', 'cards'}:
            raise FormatError('K213', 'keys differ')
        got = obj['cards']
        if not isinstance(got, list) or [c.get('card') for c in got if isinstance(c, dict)] != card_keys:
            raise FormatError('K240', 'cards must be ' + ','.join(card_keys) + ' in order')
        for c in got:
            if set(c) != {'card', 'verdict', 'issues'} or c['verdict'] not in ('pass', 'flag'):
                raise FormatError('K241', f'{c.get("card")}: verdict pass or flag with issues')
            if not isinstance(c['issues'], list) or (c['verdict'] == 'flag') != bool(c['issues']):
                raise FormatError('K241', f'{c["card"]}: a flag lists its issues, a pass lists none')
            for i in c['issues']:
                if not isinstance(i, dict) or set(i) != {'where', 'kind', 'issue'} or \
                        i['kind'] not in ('emotion_fit', 'other'):
                    raise FormatError('K241', f'{c["card"]}: issue keys (where, kind emotion_fit|other, issue)')
        return obj
    return validate


# ------------------------------------------------------------------------------------------------ one event

def _store(ctx, card, findings, author, run_id, h, context_hash):
    conn = store.open_agent_db(ctx.agent_db)
    try:
        with store.transaction(conn):
            return cards.insert_draft(conn, card, findings, author, run_id=run_id, input_hash=h, context_hash=context_hash,
                                      replace_pending=True)
    finally:
        conn.close()


def run_event(ctx, opts, game_event):
    """The card stage of one event. Returns a summary dict (cards, held options, leadIn, calls)."""
    t0 = time.monotonic()
    mark = len(runner.CALLS)
    ec = event_context(ctx, game_event)
    packet = event_packet(ec)
    label = ec['row']['eventID']
    if opts.get('beats'):
        return _redraft_beats(ctx, opts, ec, packet, label, t0, mark)
    run1, reply1, c1 = call(ctx, opts, 'event_card', packet, check_event_card_reply(packet), f'card.{label}.event')
    partial = assemble_event_card(ec, reply1)
    ppacket = body_plan_packet(ec, packet, partial)
    run2, reply2, c2 = call(ctx, opts, 'event_body_plan', ppacket, check_body_plan_reply(ec, packet, ppacket),
                            f'card.{label}.plan')
    event_card = assemble_event_card(ec, reply1, reply2)
    fixed = {t['turnID'] for ts in manuscript_turns(ec).values() for t in ts}
    event_card['provenance'] = {
        'stage': 'card.v1', 'execution': opts['execution'],
        'runs': {'eventCard': run1, 'bodyPlan': run2},
        'prompts': {k: PROMPTS[k] for k in ('event_card', 'event_body_plan')},
        'turnSources': {t['turnID']: ('manuscript' if t['turnID'] in fixed else 'new') for t in event_card['speechPlan']},
        'narration': reply2['narration'], 'optionText': reply2['optionText']}
    from .packet import open_content
    content = open_content(ctx.content_db)
    try:
        findings = cards.check_repository(event_card, None, ctx.repo_root, content, ec['det'])
        opacket = option_packet(ec, packet, event_card)
        run3, reply3, c3 = call(ctx, opts, 'option_cards', opacket, check_option_reply(opacket), f'card.{label}.options')
        option_cards = assemble_option_cards(ec, event_card, opacket, reply3)
        option_findings = []
        for oc in option_cards:
            oc['provenance'] = {'stage': 'card.v1', 'execution': opts['execution'], 'runs': {'optionCards': run3},
                                'prompts': {'option_cards': PROMPTS['option_cards']}}
            option_findings.append(cards.check_repository(oc, event_card, ctx.repo_root, content, ec['det']))
    finally:
        content.close()
    review = None
    if opts.get('review', True):
        keys = ['event'] + [oc['beatID'] for oc in option_cards]
        rpacket = {'packetVersion': PACKET_VERSION, 'eventPacket': packet, 'eventCard': event_card,
                   'optionCards': option_cards, 'emotionDefinitions': opacket['emotionDefinitions']}
        run4, reply4, c4 = call(ctx, opts, 'card_review', rpacket, check_review_reply(keys), f'card.{label}.review')
        review = {'run': run4, 'cards': reply4['cards']}
        flags = {c['card']: c['issues'] for c in reply4['cards'] if c['verdict'] == 'flag'}
        if 'event' in flags:
            findings += [review_finding(i) for i in flags['event']]
        for oc, f in zip(option_cards, option_findings):
            f += [review_finding(i) for i in flags.get(oc['beatID'], ())]
        event_card['provenance']['runs']['review'] = run4
    event_id = _store(ctx, event_card, findings, 'model', run2, None, contract.sha256_of(ec['det']['carryIn']))
    ids = [event_id]
    for oc, f in zip(option_cards, option_findings):
        if review:
            oc['provenance']['runs']['review'] = review['run']
        ids.append(_store(ctx, oc, f, 'model', run3, None, oc['eventCardHash']))
    # runner.CALLS is shared by the events running side by side: keep this event's calls only
    calls = [c for c in runner.CALLS[mark:] if str(c.get('label', '')).startswith(f'card.{label}.')]
    summary = {'event': label, 'gameEvent': game_event, 'cardIDs': ids, 'eventCardID': event_id,
               'eventCardHash': contract.card_hash(event_card), 'status': contract.status(findings),
               'findings': findings, 'optionStatus': {oc['beatID']: contract.status(f)
                                                      for oc, f in zip(option_cards, option_findings)},
               'held': [{'beatID': oc['beatID'], 'optionID': o['optionID'], 'fit': o['fit'], 'fitReason': o['fitReason']}
                        for oc in option_cards for o in oc['options'] if o['fit'] != 'ok'],
               'leadIn': {oc['beatID']: oc['leadIn'] for oc in option_cards},
               'newTurns': [t for t, s in event_card['provenance']['turnSources'].items() if s == 'new'],
               'review': review, 'cached': [c1, c2, c3] + ([c4] if review else []),
               'calls': [{k: c.get(k) for k in ('label', 'mode', 'provider', 'model', 'effort', 'run_id', 'elapsed',
                                                 'usage', 'status')} for c in calls],
               'seconds': round(time.monotonic() - t0, 1)}
    return summary, event_card, option_cards


def _execution(ctx):
    if getattr(ctx, 'execution', None):
        return dict(ctx.execution)
    from .packet import load_registry
    return {k: load_registry(ctx.registry_path)['execution'][k] for k in ('host', 'provider', 'model', 'effort')}


def _redraft_beats(ctx, opts, ec, packet, label, t0, mark):
    """`--beats`: only the option cards of these decision beats, drafted against the event's APPROVED event card (no
    event card or body plan call, no new event card draft), then the card review of those cards with that event card."""
    conn = store.open_agent_db(ctx.agent_db)
    try:
        row = cards.approved(conn, 'event_card', ec['row']['gameEventID'])
    finally:
        conn.close()
    if row is None:
        raise AgentqError('K260', f'{ec["row"]["gameEventID"]}: --beats needs an approved event card (decide it first)')
    event_card = cards.card_of(row)
    from .packet import open_content
    content = open_content(ctx.content_db)
    try:
        opacket = option_packet(ec, packet, event_card)
        want = set(opts['beats'])
        opacket['beats'] = [b for b in opacket['beats'] if b['beatID'].split('.')[-1] in want or b['beatID'] in want]
        if len(opacket['beats']) != len(want):
            raise AgentqError('K261', f'--beats {sorted(want)}: not all are decision beats of {label}')
        run3, reply3, _c = call(ctx, opts, 'option_cards', opacket, check_option_reply(opacket), f'card.{label}.options')
        option_cards = assemble_option_cards(ec, event_card, opacket, reply3)
        option_findings = []
        for oc in option_cards:
            oc['provenance'] = {'stage': 'card.v1', 'execution': opts['execution'], 'runs': {'optionCards': run3},
                                'prompts': {'option_cards': PROMPTS['option_cards']}, 'beats': sorted(want)}
            option_findings.append(cards.check_repository(oc, event_card, ctx.repo_root, content, ec['det']))
    finally:
        content.close()
    if opts.get('review', True):
        keys = ['event'] + [oc['beatID'] for oc in option_cards]
        rpacket = {'packetVersion': PACKET_VERSION, 'eventPacket': packet, 'eventCard': event_card,
                   'optionCards': option_cards, 'emotionDefinitions': opacket['emotionDefinitions']}
        run4, reply4, _c = call(ctx, opts, 'card_review', rpacket, check_review_reply(keys), f'card.{label}.review')
        flags = {c['card']: c['issues'] for c in reply4['cards'] if c['verdict'] == 'flag'}
        for oc, f in zip(option_cards, option_findings):
            f += [review_finding(i) for i in flags.get(oc['beatID'], ())]
    ids = [_store(ctx, oc, f, 'model', run3, None, oc['eventCardHash']) for oc, f in zip(option_cards, option_findings)]
    calls = [c for c in runner.CALLS[mark:] if str(c.get('label', '')).startswith(f'card.{label}.')]
    return ({'event': label, 'gameEvent': ec['row']['gameEventID'], 'cardIDs': ids, 'eventCardID': row['card_id'],
             'eventCardHash': contract.card_hash(event_card), 'status': 'approved, kept', 'findings': [],
             'optionStatus': {oc['beatID']: contract.status(f) for oc, f in zip(option_cards, option_findings)},
             'held': [{'beatID': oc['beatID'], 'optionID': o['optionID'], 'fit': o['fit'], 'fitReason': o['fitReason']}
                      for oc in option_cards for o in oc['options'] if o['fit'] != 'ok'],
             'leadIn': {oc['beatID']: oc['leadIn'] for oc in option_cards}, 'newTurns': [], 'beats': sorted(opts['beats']),
             'calls': [{k: c.get(k) for k in ('label', 'mode', 'provider', 'model', 'effort', 'run_id', 'elapsed',
                                               'usage', 'status')} for c in calls],
             'seconds': round(time.monotonic() - t0, 1)}, event_card, option_cards)


def cmd_card_gen(ctx, events, canned=None, record=None, timeout=None, workers=4, review=True, report=None,
                 beats=None, fresh=False):
    """`beats`: only these decision beats' option cards (against the approved event card); `fresh`: call the model even
    when the input is unchanged (the earlier run stays as history)."""
    opts = {'execution': _execution(ctx), 'canned': canned, 'record': record, 'timeout': timeout, 'review': review,
            'beats': beats, 'fresh': fresh}
    from . import driver
    driver.refresh_inputs(ctx)        # content.db and the calculator ranges, when the tool defaults are in use
    store.open_agent_db(ctx.agent_db).close()   # schema and upgrades once, before the workers open it side by side
    print(f'CARD_GEN events={",".join(events)} route={runner.route_label(opts["execution"])} workers={workers}')
    results, errors = {}, {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, min(workers, len(events)))) as pool:
        futures = {pool.submit(run_event, ctx, opts, e): e for e in events}
        for fut in concurrent.futures.as_completed(futures):
            e = futures[fut]
            try:
                results[e] = fut.result()[0]
            except AgentqError as err:
                errors[e] = f'{err.code}: {err.message}'
                print(f'CARD_GEN_FAILED {e} {err.code}: {err.message}')
    for e in events:
        if e not in results:
            continue
        s = results[e]
        print(f'CARDS {s["event"]} event_card={s["eventCardID"]} ({s["status"]}) option_cards='
              + ','.join(f'{b.split(".")[-1]}:{st}' for b, st in s['optionStatus'].items())
              + f' held={len(s["held"])} new_turns={len(s["newTurns"])} seconds={s["seconds"]}')
        for h in s['held']:
            print(f'  HOLD {h["optionID"]} fit={h["fit"]}: {h["fitReason"]}')
        for f in s['findings']:
            print(f'  {f["severity"].upper()} {f["code"]} {f["where"]}: {f["message"]}')
    print('CARD_WAITING human: approve or reject with `agentq.py card decide <id> approve|reject`; '
          'the line graph holds until the event and option cards are approved')
    if report:
        pathlib.Path(report).write_text(json.dumps({'results': results, 'errors': errors}, ensure_ascii=False,
                                                   indent=1) + '\n', encoding='utf-8')
        print(f'REPORT {report}')
    return 1 if errors else 0

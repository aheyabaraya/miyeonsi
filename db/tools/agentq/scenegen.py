"""`agentq.py scene-gen`: event template -> scene draft (model) -> validation -> calculator -> scene review queue.

Input packet (sceneDraft v1), all from existing single sources:
  - the event template the calculator uses (eventsys model.registered_events(): beats, places, slots, options,
    flow, score-focus plan; the common events from rules.annotate, a heroine event's from model.heroine_events())
    and each beat's choiceAxis derived from it (choice_axis below);
  - calendar date/weekday, slot -> cast binding (fixture slot candidates, names from the seed speaker table);
  - the location registry (every location scenes.json already uses: id, Korean name, planning-doc page) and the
    extracted planning-document text of those pages (docs/sources/derived/*.extracted.txt, PAGE markers);
  - scene enums, the previous event's ending situation, writer rules.
The model writes only the creative scene fields. choiceAxis is copied from the template by the script.

Validation: output shape (D-codes) -> `eventsys scenes` checks S001-S009 on scenes.json with the draft in place of
the event (compiled=False: year.json still holds the approved scenes) -> calculator `budget` R1-R12 (scores come
from the template, so a draft cannot move them; the run shows they still pass) -> presence roles (beat `present`
= template slots, S003). The draft is queued (`scene_candidate`, review_status pending).

Approval (`scenes approve ID --write-source`) replaces the event in scenes.json (with `generatedBy` provenance),
runs `seed-scenes` on a staged seed, validates it, and replaces the files under a DB-06 job.
"""
import datetime, json, pathlib, re, shutil, tempfile
from .hashing import AgentqError, FormatError, canonical, input_hash, sha256_bytes, sha256_text, utc_now
from . import contracts, jobs, output, runner, store

PROMPT_ID = 'scene_draft.v1'
PACKET_VERSION = 1
WEEKDAY = '월화수목금토일'
SOURCE_TEXT = pathlib.Path('docs/sources/derived/임유진_창작게임_기획서_두근두근새내기.extracted.txt')
SCENE_KEYS = ('sceneID', 'kind', 'clock', 'season', 'weather', 'timeOfDay', 'location', 'present', 'situationKo',
              'slotRoles', 'moodKo', 'adaptation', 'sourceNote')
OPTIONAL_SCENE_KEYS = ('speaker', 'dialogueChannel')
ROOT_KEYS = ('outputSchemaVersion', 'kind', 'packetHash', 'eventID', 'title', 'flowBasis', 'scenes')
CLOCK = re.compile(r'^([01][0-9]|2[0-3]):[0-5][0-9]$')
SLOT_TOKEN = re.compile(r'\{slot:(@[a-z]+)')
WRITER_RULES = [
    'R1 template: beats, slots, places, choice kinds, options and flow are fixed; write scenes around them.',
    'R2 places: every location is one registry entry; a beat scene sits at the beat place.',
    'R3 presence: a beat scene presents exactly the beat slots; the ending is the dorm with naingi only.',
    'R4 persona (F14): slot roles are stage actions, never personality; no heroine names in scene text.',
    'R5 single track (F16): do not state memories, conclusions or scores as facts.',
    'R6 adaptation: list anything not in the planning pages under adaptation; invent no canon.',
]
HEROINE_RULES = [
    'H1 first meeting (F39): this event is the heroine\'s first meeting with the player. Write nothing that assumes they have met; '
    'she speaks polite (해요체) until the event ends.',
    'H2 one heroine: {slot:@main} is the only heroine on stage, so the entry and every beat present @main alone; '
    'the ending presents nobody (the ghost 나인기 wraps up the day).',
    'H3 persona (F14): the heroine block (persona digest, relation) and the model context explain who she is; scene text and '
    'slotRoles stay stage actions and place details, and never name her traits or quote the rules.',
    'H4 calendar: the event runs on the packet date in its month; keep season, weather and the day\'s light consistent with it.',
]
HEROINE_CONTEXT_GROUPS = ('rules.events', 'rules.relations', 'rules.calendar')
SCENE_DDL = """
CREATE TABLE IF NOT EXISTS scene_candidate (
  candidate_id    INTEGER PRIMARY KEY,
  run_id          TEXT NOT NULL UNIQUE,
  input_hash      TEXT NOT NULL,
  event_id        TEXT NOT NULL,
  provider        TEXT NOT NULL,
  model           TEXT NOT NULL,
  effort          TEXT NOT NULL,
  raw_output_sha256 TEXT NOT NULL,
  draft_json      TEXT CHECK (draft_json IS NULL OR json_valid(draft_json)),
  format_errors_json TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(format_errors_json)),
  problems_json   TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(problems_json)),
  calculator_json TEXT NOT NULL DEFAULT '{}' CHECK (json_valid(calculator_json)),
  check_status    TEXT NOT NULL CHECK (check_status IN ('pass','fail','format_failed')),
  review_status   TEXT NOT NULL DEFAULT 'pending' CHECK (review_status IN ('pending','approved','rejected','superseded')),
  created_at      TEXT NOT NULL,
  CHECK (review_status IS NOT 'approved' OR check_status = 'pass')
);
"""


def _eventsys(name):
    return contracts.eventsys_module(name)


def ensure_table(conn):
    conn.executescript(SCENE_DDL)


def choice_axis(beat, binding_mbti):
    """The beat's choiceAxis from the template (what scenes.json S004 compares), derived, never generated."""
    kind, pair = _eventsys('scenes')._axis(beat)
    if kind == 'personality':
        axis = {'kind': 'personality', 'axis': pair}
        if beat.get('stageBeat'):
            axis['stageBeat'] = True
        positive = [w for o in beat['options'] for w in o.get('writesOnPositive', [])]
        if positive:
            axis['flow'] = 'next_if_positive'
            axis['writes'] = positive[0]
        return axis
    if kind == 'relationship':
        slots = beat.get('trapSlots') or (beat['slots'] if beat.get('trapBeat') else [])
        return {'kind': 'relationship', 'situationTag': beat.get('situation'),
                'trapFor': binding_mbti.get(slots[0]) if slots else None}
    if kind == 'memory':
        return {'kind': 'memory', 'recall': beat['options'][0].get('recall')}
    writes = beat.get('memoryWrite') or next((w for o in beat['options'] for w in o.get('writes', [])), None)
    return {'kind': 'favor', 'stageBeat': bool(beat.get('stageBeat')), 'writes': writes}


def location_registry(scenes_doc):
    seen = {}
    for e in scenes_doc['events']:
        for s in e['scenes']:
            loc = s['location']
            seen.setdefault(loc['id'], {'id': loc['id'], 'nameKo': loc['nameKo'], 'sourcePage': loc.get('sourcePage')})
    return [seen[k] for k in sorted(seen)]


def page_text(repo_root, pages):
    text = (pathlib.Path(repo_root) / SOURCE_TEXT).read_text(encoding='utf-8')
    out = {}
    for page in sorted({p for p in pages if isinstance(p, int)}):
        m = re.search(rf'===== PAGE {page} =====\n(.*?)(?=\n===== PAGE |\Z)', text, re.S)
        if m:
            out[str(page)] = m.group(1).strip()
    return out


def previous_event(event_id, date, scenes_doc=None):
    """How the event before this one ended (date order, then event-table order): its end scene's situationKo and
    moodKo. The scene draft and the event card's carryIn.previousEvent (generation frame, F158) read the same value."""
    table = _eventsys('event_table')
    scenes_doc = scenes_doc or table.load_scenes()
    place = {row['eventID']: i for i, row in enumerate(table.entries())}
    mine = (date, place[event_id])
    events_sorted = sorted(scenes_doc['events'], key=lambda e: (e['date'], place[e['eventID']]))
    previous = [e for e in events_sorted if (e['date'], place[e['eventID']]) < mine]
    if not previous:
        return None
    p = previous[-1]
    ending = next(s for s in p['scenes'] if s['kind'] == 'ending')
    return {'eventID': p['eventID'], 'title': p['title'], 'date': p['date'],
            'endingSituationKo': ending['situationKo'], 'endingMoodKo': ending['moodKo']}


def build_packet(repo_root, event_id):
    model = _eventsys('model')
    rules = _eventsys('rules')
    fixture = model.events()
    rules.annotate(fixture)
    fixture = fixture + model.heroine_events()
    event = next((e for e in fixture if e['eventID'] == event_id), None)
    if event is None:
        raise AgentqError('P030', f'unknown design event: {event_id}')
    casts = model.cast_data(event)
    speakers = {r['speaker_id']: r['name'] for r in model.jsonl('speaker')}
    cast_rows = {r['cast_id']: r for r in model.jsonl('cast')}
    binding = {slot: {'castID': cid, 'name': speakers.get(cast_rows[cid]['speaker_id']), 'roleMBTI': casts['mbti'][cid]}
               for slot, cid in sorted(casts['slots'].items())}
    mbti_of = {slot: v['roleMBTI'] for slot, v in binding.items()}
    scenes_doc = _eventsys('event_table').load_scenes()
    registry = location_registry(scenes_doc)
    prev = previous_event(event_id, event['date'], scenes_doc)
    date = datetime.date.fromisoformat(event['date'])
    beats = []
    for b in sorted(event['beats'], key=lambda b: b['order']):
        beats.append({'beatID': b['beatID'], 'order': b['order'], 'place': b.get('place'), 'slots': b['slots'],
                      'choiceKind': b.get('choiceKind'), 'flow': b.get('flow'), 'situationTag': b.get('situation'),
                      'scoreFocus': b.get('focus'), 'stageBeat': bool(b.get('stageBeat')),
                      'options': [{k: o.get(k) for k in ('key', 'family', 'appeal', 'intent', 'recall', 'favors')}
                                  for o in b['options']],
                      'choiceAxis': choice_axis(b, mbti_of)})
    packet = {
        'sceneDraftPacketVersion': PACKET_VERSION,
        'eventID': event_id, 'templateID': event.get('templateID'), 'monthKey': event.get('monthKey'),
        'date': event['date'], 'weekday': WEEKDAY[date.weekday()], 'insertAfter': event.get('insertAfter'),
        'pacing': event.get('pacing'), 'memoryFlags': event.get('memoryFlags', []),
        'castBinding': binding,
        'template': {'beats': beats},
        'locations': registry,
        'sourcePages': page_text(repo_root, [loc['sourcePage'] for loc in registry]),
        'enums': scenes_doc['enums'],
        'previousEvent': prev,
        'writerRules': WRITER_RULES,
    }
    row = table.entry(event_id)
    if row['kind'] == 'heroine_short':
        packet['heroine'] = heroine_context(repo_root, row, event, casts)
        packet['writerRules'] = WRITER_RULES + HEROINE_RULES
    return packet


def heroine_context(repo_root, row, event, casts):
    """What the model reads about a heroine_short event's heroine: persona digest, relation block (first meeting),
    and the pinned model-context bundle (rule texts of the groups below, with every pinned source's sha256)."""
    import sys
    root = str(pathlib.Path(repo_root).resolve())
    if root not in sys.path:
        sys.path.insert(0, root)
    from db.tools import modelctx
    from . import persona as personamod
    relations = contracts.tools_module('voice.relations')
    cid = casts['slots']['@main']
    mbti = casts['mbti'][cid]
    pack = json.loads(modelctx.INDEX.read_text(encoding='utf-8'))
    return {'castID': cid, 'mbti': mbti, 'firstMeetingEvent': row['eventID'],
            'relation': relations.without_relation_table(relations.spec(cid, event['monthKey'], True)),
            'persona': personamod.build_digest(repo_root, mbti),
            'modelContext': {'packHash': pack['packHash'],
                             'pinned': [{'id': e['id'], 'sha256': e['sha256']} for e in pack['sources']],
                             'groups': list(HEROINE_CONTEXT_GROUPS),
                             'rules': modelctx.load(set(HEROINE_CONTEXT_GROUPS))}}


def bundle_for(repo_root, packet, prompt_bytes, execution):
    bundle = {'packet': packet, 'prompt': {'templateID': PROMPT_ID, 'sha256': sha256_bytes(prompt_bytes)},
              'outputSchemaVersion': 1, 'execution': execution}
    return bundle, input_hash(bundle)


def validate_draft(text, packet, h):
    obj = output.extract_json_object(text)
    if set(obj) != set(ROOT_KEYS):
        raise FormatError('D002', 'scene draft shape mismatch: ' + ','.join(sorted(set(obj) ^ set(ROOT_KEYS))))
    if obj['outputSchemaVersion'] != 1 or obj['kind'] != 'scene_draft':
        raise FormatError('D003', 'unsupported scene draft version or kind')
    if obj['packetHash'] != h:
        raise FormatError('D004', 'packetHash mismatch')
    if obj['eventID'] != packet['eventID']:
        raise FormatError('D005', 'eventID mismatch')
    if not isinstance(obj['title'], str) or not obj['title'].strip():
        raise FormatError('D002', 'title must be a nonblank string')
    if not isinstance(obj['flowBasis'], list) or not obj['flowBasis'] or not all(isinstance(x, str) and x.strip() for x in obj['flowBasis']):
        raise FormatError('D002', 'flowBasis must be a nonempty list of strings')
    beats = packet['template']['beats']
    want = [packet['eventID'] + '.entry'] + [b['beatID'] for b in beats] + [packet['eventID'] + '.ending']
    scenes = obj['scenes']
    if not isinstance(scenes, list) or [s.get('sceneID') if isinstance(s, dict) else None for s in scenes] != want:
        raise FormatError('D006', 'scene IDs or order differ from the template: want ' + ','.join(want))
    registry = {loc['id']: loc for loc in packet['locations']}
    all_slots = sorted({slot for b in beats for slot in b['slots'] if slot.startswith('@') and slot != '@focus'})
    for s, b in zip(scenes, [None] + beats + [None]):
        sid = s['sceneID']
        keys = set(s)
        if not set(SCENE_KEYS) <= keys or keys - set(SCENE_KEYS) - set(OPTIONAL_SCENE_KEYS):
            raise FormatError('D007', f'{sid}: scene keys differ: ' + ','.join(sorted(keys ^ set(SCENE_KEYS))))
        kind = 'entry' if b is None and sid.endswith('.entry') else 'ending' if b is None else 'beat'
        if s['kind'] != kind:
            raise FormatError('D007', f'{sid}: kind must be {kind}')
        if not isinstance(s['clock'], str) or not CLOCK.match(s['clock']):
            raise FormatError('D008', f'{sid}: clock must be HH:MM')
        loc = s['location']
        if not isinstance(loc, dict) or set(loc) != {'id', 'nameKo', 'spot', 'sourcePage'}:
            raise FormatError('D009', f'{sid}: location shape')
        reg = registry.get(loc['id'])
        if reg is None or reg['nameKo'] != loc['nameKo'] or reg['sourcePage'] != loc['sourcePage']:
            raise FormatError('D009', f'{sid}: location {loc.get("id")} is not a registry entry')
        if not isinstance(s['present'], list) or not all(isinstance(x, str) for x in s['present']):
            raise FormatError('D010', f'{sid}: present must be a list of slots')
        if b is not None and s['present'] != b['slots']:
            raise FormatError('D010', f'{sid}: present must equal the beat slots {b["slots"]}')
        if kind == 'ending' and s['present']:
            raise FormatError('D010', f'{sid}: the ending presents nobody')
        if kind == 'entry' and not set(s['present']) <= set(all_slots):
            raise FormatError('D010', f'{sid}: entry present outside the event slots')
        for field in ('situationKo', 'moodKo', 'sourceNote'):
            if not isinstance(s[field], str) or not s[field].strip():
                raise FormatError('D011', f'{sid}: {field} must be nonblank text')
        if not isinstance(s['slotRoles'], dict) or not all(isinstance(v, str) for v in s['slotRoles'].values()):
            raise FormatError('D011', f'{sid}: slotRoles must map slots to text')
        if not isinstance(s['adaptation'], list) or not all(isinstance(x, str) for x in s['adaptation']):
            raise FormatError('D011', f'{sid}: adaptation must be a list of text')
        for slot in SLOT_TOKEN.findall(s['situationKo']):
            if slot not in all_slots:
                raise FormatError('D012', f'{sid}: slot token {slot} is not an event slot')
        if '{cast:' in s['situationKo']:
            raise FormatError('D012', f'{sid}: scene text is slot-neutral ({{slot:@x}} tokens, never cast tokens)')
    return obj


def draft_to_event(obj, packet, existing_event):
    """The scenes.json event for a draft: template choiceAxis injected; other event keys kept."""
    axes = {b['beatID']: b['choiceAxis'] for b in packet['template']['beats']}
    event = dict(existing_event or {'eventID': packet['eventID'], 'date': packet['date'], 'weekday': packet['weekday'],
                                    'insertAfter': packet['insertAfter']})
    event['title'] = obj['title']
    event['flowBasis'] = list(obj['flowBasis'])
    scenes = []
    for s in obj['scenes']:
        scene = {k: s[k] for k in ('sceneID', 'kind', 'clock', 'season', 'weather', 'timeOfDay', 'location', 'present')}
        scene['choiceAxis'] = axes.get(s['sceneID'])
        for k in ('situationKo', 'slotRoles', 'moodKo', 'adaptation', 'sourceNote'):
            scene[k] = s[k]
        for k in OPTIONAL_SCENE_KEYS:
            if k in s:
                scene[k] = s[k]
        scenes.append(scene)
    event['scenes'] = scenes
    return event


def with_event(scenes_doc, event):
    doc = json.loads(json.dumps(scenes_doc))
    doc['events'] = [event if e['eventID'] == event['eventID'] else e for e in doc['events']]
    if not any(e['eventID'] == event['eventID'] for e in doc['events']):
        doc['events'].append(event)
    return doc


def check_draft(event, scenes_doc):
    """eventsys scenes S-codes for this event (draft in place) + calculator R1-R12 statuses."""
    doc = with_event(scenes_doc, event)
    problems, _summary = _eventsys('scenes').check(compiled=False, data=doc)
    sids = {s['sceneID'] for s in event['scenes']} | {event['eventID']}
    mine = [p for p in problems if any(sid in p for sid in sids)]
    budget = _eventsys('budget').calculate()
    calc = {k: v.get('status') for k, v in budget.items() if re.fullmatch(r'R\d+', k) and isinstance(v, dict)}
    return mine, calc


def cmd_scene_gen(ctx, event_id, canned=None, record_dir=None, timeout=None):
    repo = pathlib.Path(ctx.repo_root)
    prompt_path = pathlib.Path(ctx.prompt_path).with_name(PROMPT_ID + '.md')
    prompt_bytes = prompt_path.read_bytes()
    from .packet import load_registry
    execution = {k: load_registry(ctx.registry_path)['execution'][k] for k in ('host', 'provider', 'model', 'effort')}
    packet = build_packet(repo, event_id)
    bundle, h = bundle_for(repo, packet, prompt_bytes, execution)
    prompt_text = (prompt_bytes.decode('utf-8')
                   .replace('{{packet}}', json.dumps(packet, ensure_ascii=False, sort_keys=True, separators=(',', ':')))
                   .replace('{{inputHash}}', h))
    print(f'SCENE_PACKET {event_id} hash={h}')
    conn = store.open_agent_db(ctx.agent_db)
    ensure_table(conn)
    try:
        run_id, receipt = runner.run(prompt_text, h, f'scene.{event_id}', execution, repo, ctx.runs_dir,
                                     canned=canned, record_dir=record_dir, timeout=timeout,
                                     meta={'kind': 'scene_draft', 'eventID': event_id})
        if record_dir and not canned and (pathlib.Path(record_dir) / h).is_dir():
            (pathlib.Path(record_dir) / h / 'packet.json').write_text(canonical(bundle) + '\n', encoding='utf-8')
        if conn.execute('SELECT 1 FROM scene_candidate WHERE run_id=?', (run_id,)).fetchone():
            print(f'ALREADY_QUEUED {run_id}')
            return 0
        raw = runner.agent_text(ctx.runs_dir, run_id, receipt.get('provider'))
        row = {'run_id': run_id, 'input_hash': h, 'event_id': event_id, 'provider': receipt.get('provider') or '-',
               'model': receipt.get('model') or '-', 'effort': receipt.get('effort') or '-',
               'raw_output_sha256': sha256_text(raw), 'draft_json': None, 'format_errors_json': '[]',
               'problems_json': '[]', 'calculator_json': '{}', 'check_status': 'format_failed',
               'created_at': utc_now()}
        code = 0
        try:
            if not (receipt.get('exit_code') == 0 and receipt.get('status') == 'provider_completed'):
                raise FormatError('F017', f'receipt status {receipt.get("status")} exit {receipt.get("exit_code")}')
            if (receipt.get('provider'), receipt.get('model'), receipt.get('effort')) != \
                    (execution['provider'], execution['model'], execution['effort']):
                raise FormatError('F018', 'execution binding mismatch')
            obj = validate_draft(raw, packet, h)
            scenes_doc = _eventsys('event_table').load_scenes()
            existing = next((e for e in scenes_doc['events'] if e['eventID'] == event_id), None)
            event = draft_to_event(obj, packet, existing)
            problems, calc = check_draft(event, scenes_doc)
            row.update(draft_json=canonical(event), problems_json=canonical(problems),
                       calculator_json=canonical(calc),
                       check_status='pass' if not problems and all(v == 'PASS' for v in calc.values()) else 'fail')
            for p in problems:
                print('SCENE_PROBLEM ' + p)
            print('CALCULATOR ' + ' '.join(f'{k}={v}' for k, v in sorted(calc.items(), key=lambda kv: int(kv[0][1:]))))
        except FormatError as e:
            row['format_errors_json'] = canonical([{'code': e.code, 'message': e.message}])
            print(f'FORMAT_FAILED {run_id} {e.code}: {e.message}')
            code = 2
        cols = list(row)
        with store.transaction(conn):
            cur = conn.execute(f'INSERT INTO scene_candidate ({",".join(cols)}) VALUES ({",".join("?" * len(cols))})',
                               [row[c] for c in cols])
        print(f'SCENE_CANDIDATE {cur.lastrowid} event={event_id} check={row["check_status"]}')
        return code
    finally:
        conn.close()


def cmd_scenes(ctx, action, candidate_id=None, write_source=False):
    conn = store.open_agent_db(ctx.agent_db)
    ensure_table(conn)
    try:
        if action == 'list':
            print('ID\tEVENT\tCHECK\tSTATUS\tRUN\tMODEL')
            for r in conn.execute('SELECT * FROM scene_candidate ORDER BY candidate_id'):
                print(f'{r["candidate_id"]}\t{r["event_id"]}\t{r["check_status"]}\t{r["review_status"]}\t'
                      f'{r["run_id"]}\t{r["provider"]}/{r["model"]}/{r["effort"]}')
            return 0
        row = conn.execute('SELECT * FROM scene_candidate WHERE candidate_id=?', (candidate_id,)).fetchone()
        if row is None:
            raise AgentqError('R001', f'candidate not found: {candidate_id}')
        if action == 'show':
            print(json.dumps({k: (json.loads(row[k]) if k.endswith('_json') and row[k] else row[k]) for k in row.keys()},
                             ensure_ascii=False, indent=1))
            return 0
        if action == 'reject':
            with store.transaction(conn):
                conn.execute("UPDATE scene_candidate SET review_status='rejected' WHERE candidate_id=?", (candidate_id,))
            print(f'REJECTED {candidate_id}')
            return 0
        # approve
        if row['check_status'] != 'pass' or row['review_status'] != 'pending':
            raise AgentqError('R002', f'approval refused for scene candidate {candidate_id}: '
                                      f'check={row["check_status"]} status={row["review_status"]}')
        return _approve_scene(ctx, conn, row, write_source)
    finally:
        conn.close()


def _approve_scene(ctx, conn, row, write_source):
    from .seedwrite import AUTHORITY_ENV, SEED_WARNING, refuse_repo_authority
    import os, sys
    from . import linesonly
    scene_file = _eventsys('event_table').entry(row['event_id'])['sceneFile']   # the event's own scene file
    scenes_path = pathlib.Path(ctx.repo_root) / scene_file
    event = json.loads(row['draft_json'])
    event['generatedBy'] = {'sceneCandidateID': row['candidate_id'], 'runID': row['run_id'], 'inputHash': row['input_hash']}
    doc = with_event(json.loads(scenes_path.read_text(encoding='utf-8')), event)
    new_scenes = (json.dumps(doc, ensure_ascii=False, indent=1) + '\n').encode('utf-8')
    work = pathlib.Path(tempfile.mkdtemp(prefix='agentq-scene-', dir=str(pathlib.Path(ctx.seed_dir).resolve().parent)))
    try:
        staged_seed = work / 'seed'
        shutil.copytree(ctx.seed_dir, staged_seed)
        staged_scenes = work / 'scenes.json'
        staged_scenes.write_bytes(new_scenes)
        try:
            linesonly.scene_seed().build(seed_dir=staged_seed, overrides_path=ctx.overrides_path,
                                         scenes_staged={scene_file: staged_scenes})
        except (ValueError, KeyError, StopIteration) as e:
            raise AgentqError('R002', f'approval refused: seed-scenes refused the scene draft: {e}') from e
        linesonly._validate(staged_seed)
        after = {}
        if scenes_path.read_bytes() != new_scenes:
            after[scenes_path.resolve()] = new_scenes
        for p in sorted(staged_seed.glob('*.jsonl')):
            old = pathlib.Path(ctx.seed_dir, p.name)
            if not old.exists() or old.read_bytes() != p.read_bytes():
                after[old.resolve()] = p.read_bytes()
    finally:
        shutil.rmtree(work, ignore_errors=True)
    print(f'SCENE_PREVIEW files={len(after)} ' + ' '.join(sorted(pathlib.Path(p).name for p in after)))
    if not write_source:
        return 0
    print(SEED_WARNING, end='', file=sys.stderr)
    refuse_repo_authority(ctx.seed_dir)
    jobs.recover(conn)

    def commit(c):
        c.execute("UPDATE scene_candidate SET review_status='superseded' WHERE event_id=? AND review_status='approved'",
                  (row['event_id'],))
        c.execute("UPDATE scene_candidate SET review_status='approved' WHERE candidate_id=?", (row['candidate_id'],))
    job = jobs.begin(conn, ctx.agent_db, 'scene_draft', [row['candidate_id']], after)
    jobs.apply(conn, job, inject_fail=ctx.inject_fail)
    with store.transaction(conn):
        commit(conn)
        jobs.finish(conn, job['jobID'])
    print(f'APPROVED_SCENE {row["candidate_id"]} job={job["jobID"]}')
    return 0

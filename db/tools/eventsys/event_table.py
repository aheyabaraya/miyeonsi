"""Event table: the one registry of the design events the generation pipeline handles.

Data: docs/design/scene-fill/event-table.json (schema miyeonsi.event_table.v1). One row per design event:
event ID, game (seed) event ID, beat prefix, template kind, scene file, lines file, owned seed prefixes and
the calendar slot. Every tool reads the table through this module instead of keeping its own list of
`p3.common.m03|m05|m07|m10`: seed-scenes, packet v3 (scene context, rule cells), the manuscript gate, line-review,
scene-gen and its approval, the voice scene report, the relation source, the collab site export and collab pull.

Adding an event is a data change: a row here, its scene file, its lines file and its template (the calculator
template for `common_slots`, the heroine template for `heroine_short`). No tool carries event IDs.
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[3]
PATH = ROOT / 'docs/design/scene-fill/event-table.json'
SCHEMA = 'miyeonsi.event_table.v1'
KINDS = ('common_slots', 'heroine_short')
ENTRY_KEYS = ('eventID', 'gameEventID', 'prefix', 'kind', 'monthKey', 'sceneFile', 'linesFile', 'ownedPrefixes',
              'calendar')
HEROINE_KEYS = ('castID', 'castSlots', 'templateFile')

_CACHE = {}


class EventTableError(ValueError):
    """The registry is malformed, or an event is not in it."""


def load(path=None):
    path = pathlib.Path(path or PATH)
    key = (str(path), path.stat().st_mtime_ns)
    if key not in _CACHE:
        data = json.loads(path.read_text(encoding='utf-8'))
        _validate(data, path)
        _CACHE.clear()
        _CACHE[key] = data
    return _CACHE[key]


def _validate(data, path):
    if data.get('schema') != SCHEMA:
        raise EventTableError(f'{path.name}: schema must be {SCHEMA}')
    seen = {'eventID': set(), 'gameEventID': set(), 'prefix': set()}
    for row in data['events']:
        missing = [k for k in ENTRY_KEYS if k not in row]
        if row.get('kind') not in KINDS:
            raise EventTableError(f"{row.get('eventID')}: kind must be one of {KINDS}")
        if row['kind'] == 'heroine_short':
            missing += [k for k in HEROINE_KEYS if k not in row]
        if missing:
            raise EventTableError(f"{row.get('eventID')}: missing {', '.join(missing)}")
        for key, values in seen.items():
            if row[key] in values:
                raise EventTableError(f'duplicate {key} {row[key]}')
            values.add(row[key])
        if not any(row['gameEventID'].startswith(p) for p in row['ownedPrefixes']):
            raise EventTableError(f"{row['eventID']}: gameEventID is not under its ownedPrefixes")


def entries(kind=None, path=None):
    rows = load(path)['events']
    return [r for r in rows if kind is None or r['kind'] == kind]


def entry(design_id, path=None):
    for row in load(path)['events']:
        if row['eventID'] == design_id:
            return row
    raise EventTableError(f'event not in the event table: {design_id}')


def by_game(game_event_id, path=None):
    """The row whose game event owns `game_event_id` (an event, beat, option or line ID), or None."""
    for row in load(path)['events']:
        if game_event_id == row['gameEventID'] or str(game_event_id).startswith(row['gameEventID'] + '.'):
            return row
    return None


def design_of(game_event_id, path=None):
    """Design event ID of a seed event/beat/option/line ID, or None when the table does not own it."""
    row = by_game(game_event_id, path)
    return row['eventID'] if row else None


def design_event_by_game(path=None):
    """{game event ID: design event ID}."""
    return {r['gameEventID']: r['eventID'] for r in load(path)['events']}


def owned_prefixes(path=None):
    """Seed ID prefixes seed-scenes owns (rows under them are rewritten), in table order."""
    data = load(path)
    out = []
    for row in data['events']:
        out.extend(row['ownedPrefixes'])
    out.extend(data.get('extraOwnedPrefixes', []))
    return tuple(out)


def month_table(path=None):
    """{design event ID: (prefix, calendar entry ID, where)}: the calendar slot of each event."""
    return {r['eventID']: (r['prefix'], r['calendar']['entryID'], r['calendar']['where'])
            for r in load(path)['events']}


def slot_cast(row, path=None):
    """{slot: castID} an event binds: the three route slots for `common_slots`, @main alone for `heroine_short`."""
    return dict(row['castSlots']) if row['kind'] == 'heroine_short' else dict(load(path)['commonSlots'])


def speaker_casts():
    """{speaker ID: castID} of every seed cast (the speaker that stands for a heroine)."""
    rows = [json.loads(l) for l in (ROOT / 'db/seed/cast.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
    return {r['speaker_id']: r['cast_id'] for r in rows}


def game_beat_id(row, scene_id, kind):
    """Seed beat ID of a scene: entry/end by kind, a decision beat by the part after the dot (m05.b3 -> .b3)."""
    return row['gameEventID'] + '.' + ('entry' if kind == 'entry' else 'end' if kind == 'ending'
                                       else scene_id.split('.')[1])


def scene_path(row):
    return ROOT / row['sceneFile']


def lines_name(row):
    """File name inside the lines folder (the folder itself can be a staged copy)."""
    return pathlib.PurePosixPath(row['linesFile']).name


def lines_path(row, lines_dir=None):
    return pathlib.Path(lines_dir) / lines_name(row) if lines_dir else ROOT / row['linesFile']


def scene_files(path=None):
    """Distinct scene files in table order (repository-relative paths)."""
    out = []
    for row in load(path)['events']:
        if row['sceneFile'] not in out:
            out.append(row['sceneFile'])
    return out


def load_scenes(staged=None, path=None):
    """One scenes document from every registered scene file: schema, enums and notes of the first file,
    `events` in table order. `staged` maps a repository-relative scene file to a replacement (a path, or an
    already parsed document), the way a draft is validated before it replaces the source."""
    staged = dict(staged or {})
    docs = {}
    for rel in scene_files(path):
        src = staged.get(rel)
        if src is None:
            docs[rel] = json.loads((ROOT / rel).read_text(encoding='utf-8'))
        elif isinstance(src, dict):
            docs[rel] = json.loads(json.dumps(src))
        else:
            docs[rel] = json.loads(pathlib.Path(src).read_text(encoding='utf-8'))
    first = docs[scene_files(path)[0]]
    merged = {k: v for k, v in first.items() if k != 'events'}
    by_id = {e['eventID']: e for doc in docs.values() for e in doc['events']}
    registered = {r['eventID'] for r in load(path)['events']}
    stray = sorted(set(by_id) - registered)
    if stray:
        raise EventTableError('scene file has events missing from the event table: ' + ', '.join(stray))
    merged['events'] = [by_id[r['eventID']] for r in load(path)['events'] if r['eventID'] in by_id]
    return merged


EVENT_ID = re.compile(r'^ev\.[0-9]{4}-[0-9]{2}(\.[a-z0-9]+)+$')
DATE = re.compile(r'^[0-9]{4}-[0-9]{2}-[0-9]{2}$')


def _jsonl(name):
    path = ROOT / 'db/seed' / (name + '.jsonl')
    return [json.loads(l) for l in path.read_text(encoding='utf-8').splitlines() if l.strip()]


def status(path=None):
    """{design event ID: 'registered' | 'scenes' | 'seeded'}: how far each event is through the chain.

    registered = table row, template, lines stub, relation source (no scene draft yet); scenes = the scene file has it;
    seeded = the seed has its game event (the game plays it)."""
    scene_ids = {e['eventID'] for rel in scene_files(path) for e in json.loads((ROOT / rel).read_text(encoding='utf-8'))['events']}
    seeded = {r['event_id'] for r in _jsonl('event')}
    return {row['eventID']: 'seeded' if row['gameEventID'] in seeded else 'scenes' if row['eventID'] in scene_ids
            else 'registered' for row in load(path)['events']}


def drafted_entries(path=None):
    """Rows whose scene draft exists (state `scenes` or `seeded`): the events the scene tools, the voice report and the
    collab site show. A registered skeleton has no scene draft yet and is left out."""
    state = status(path)
    return [row for row in load(path)['events'] if state[row['eventID']] != 'registered']


def check(path=None):
    """Consistency of the registry with every file it names (the event-table step of the pre-merge command).

    Returns a list of problems; [] means the table, its templates, lines files, scene files, calendar, relation
    source and agent registry agree. Checks the contract, not the creative content."""
    from . import model
    problems = []
    data = load(path)
    seed_casts = {r['cast_id']: r for r in _jsonl('cast')}
    calendar = {r['entry_id']: r['date'] for r in _jsonl('calendar_entry')}
    relations = {r['castID']: r for r in json.loads((ROOT / 'db/voice/relations.json').read_text(encoding='utf-8'))['casts']}
    registry = json.loads((ROOT / 'db/agent_registry.json').read_text(encoding='utf-8'))
    registered = {kind: {r['castID'] for r in registry[kind]} for kind in ('persona', 'voice')}
    templates = {e['eventID']: e for e in model.registered_events()}
    for slot, cid in data['commonSlots'].items():
        if cid not in seed_casts:
            problems.append(f'commonSlots {slot}: {cid} is not a seed cast')
    owned = [(p, r['eventID']) for r in data['events'] for p in r['ownedPrefixes']]
    owned += [(p, 'extraOwnedPrefixes') for p in data.get('extraOwnedPrefixes', [])]
    for i, (a, who_a) in enumerate(owned):
        for b, who_b in owned[i + 1:]:
            if a == b or a.startswith(b + '.') or b.startswith(a + '.'):
                problems.append(f'owned prefixes overlap: {a} ({who_a}) and {b} ({who_b})')
    new_days, scene_ids = {}, {}
    for rel in scene_files(path):
        for e in json.loads((ROOT / rel).read_text(encoding='utf-8'))['events']:
            scene_ids[e['eventID']] = e
    for row in data['events']:
        eid = row['eventID']
        if not EVENT_ID.match(eid) or eid[3:10] != row['monthKey']:
            problems.append(f'{eid}: eventID must be ev.<YYYY-MM>.<name> and start with its monthKey {row["monthKey"]}')
        if not re.fullmatch(r'm[0-9]{2}', row['prefix']):
            problems.append(f'{eid}: prefix {row["prefix"]} must be m<NN>')
        for key in ('sceneFile', 'linesFile') + (('templateFile',) if row['kind'] == 'heroine_short' else ()):
            if not (ROOT / row[key]).is_file():
                problems.append(f'{eid}: {key} {row[key]} does not exist')
        cal = row['calendar']
        if not DATE.match(cal['date']) or not cal['entryID'].endswith(cal['date']):
            problems.append(f'{eid}: calendar date {cal["date"]} does not match entry {cal["entryID"]}')
        if cal['where'] not in ('after', 'before'):
            problems.append(f'{eid}: calendar.where must be after or before')
        new = cal.get('newEntry')
        if new:
            if new['entry_id'] != cal['entryID'] or new['date'] != cal['date']:
                problems.append(f'{eid}: calendar.newEntry differs from the calendar slot')
            if cal['entryID'] in new_days:
                problems.append(f'{eid}: calendar day {cal["entryID"]} is also created by {new_days[cal["entryID"]]}')
            new_days[cal['entryID']] = eid
        elif cal['entryID'] not in calendar:
            problems.append(f'{eid}: calendar entry {cal["entryID"]} is not in the seed and the row creates none (newEntry)')
        if row['monthKey'] != cal['date'][:7]:
            problems.append(f'{eid}: monthKey {row["monthKey"]} differs from the calendar date {cal["date"]}')
        lines = ROOT / row['linesFile']
        if lines.is_file():
            doc = json.loads(lines.read_text(encoding='utf-8'))
            bound = set(slot_cast(row, path).values())
            if doc.get('eventID') != eid:
                problems.append(f'{eid}: lines file names {doc.get("eventID")}')
            if not set(doc.get('registers', {})) <= bound:
                problems.append(f'{eid}: lines file registers {sorted(set(doc["registers"]) - bound)} are not cast in this event')
        template = templates.get(eid)
        if template is None:
            problems.append(f'{eid}: no calculator template (db/tools/eventsys model.registered_events)')
        else:
            if template['monthKey'] != row['monthKey']:
                problems.append(f'{eid}: template monthKey {template["monthKey"]} differs')
            beat_ids = [b['beatID'] for b in template['beats']]
            if row['kind'] == 'heroine_short' and (template.get('date') != cal['date'] or
                                                    any(not b.startswith(row['prefix'] + '.b') for b in beat_ids)):
                problems.append(f'{eid}: template date or beat IDs do not match the table row ({row["prefix"]}.b<K>)')
            if eid in scene_ids:
                drafted = [s['sceneID'] for s in scene_ids[eid]['scenes'] if s['kind'] == 'beat']
                if sorted(drafted) != sorted(beat_ids):
                    problems.append(f'{eid}: scene beats {sorted(drafted)} differ from template beats {sorted(beat_ids)}')
        if row['kind'] != 'heroine_short':
            continue
        cid = row['castID']
        if cid not in seed_casts:
            problems.append(f'{eid}: {cid} is not a seed cast')
        elif row['prefix'] != 'm' + cid.split('.')[1]:
            problems.append(f'{eid}: prefix {row["prefix"]} must be m{cid.split(".")[1]} for {cid}')
        if row['castSlots'] != {'@main': cid}:
            problems.append(f'{eid}: castSlots must be {{"@main": "{cid}"}}')
        rel_row = relations.get(cid)
        if rel_row is None:
            problems.append(f'{eid}: db/voice/relations.json has no row for {cid}')
        else:
            meeting = rel_row['firstMeeting']
            if meeting.get('event') != row['gameEventID'] or meeting.get('date') != cal['date']:
                problems.append(f'{eid}: relation source first meeting {meeting.get("event")} {meeting.get("date")} '
                                f'differs from {row["gameEventID"]} {cal["date"]}')
        for kind, ids in registered.items():
            if cid not in ids:
                problems.append(f'{eid}: db/agent_registry.json has no {kind} entry for {cid}')
    return problems


def split_scenes(merged, path=None):
    """Inverse of load_scenes for one document: {scene file: document} with its events in table order."""
    out = {}
    for rel in scene_files(path):
        base = {k: v for k, v in merged.items() if k != 'events'}
        base['events'] = [e for e in merged['events'] if entry(e['eventID'], path)['sceneFile'] == rel]
        out[rel] = base
    return out

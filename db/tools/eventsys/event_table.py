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


def split_scenes(merged, path=None):
    """Inverse of load_scenes for one document: {scene file: document} with its events in table order."""
    out = {}
    for rel in scene_files(path):
        base = {k: v for k, v in merged.items() if k != 'events'}
        base['events'] = [e for e in merged['events'] if entry(e['eventID'], path)['sceneFile'] == rel]
        out[rel] = base
    return out

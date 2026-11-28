"""Check scene-fill data (docs/design/scene-fill) against the event fixtures and the background registry."""
import hashlib
import json
from pathlib import Path
from . import event_table
from .model import ROOT, registered_events

SCENE_DIR = ROOT / 'docs/design/scene-fill'
SEASON_BY_MONTH = {3: 'spring', 4: 'spring', 5: 'spring', 6: 'summer', 7: 'summer', 8: 'summer',
                   9: 'autumn', 10: 'autumn', 11: 'autumn', 12: 'winter', 1: 'winter', 2: 'winter'}
WEATHER_KO = {'clear': '맑음', 'cloudy': '흐림', 'windy': '바람', 'rain': '비', 'after_rain': '비 갠 뒤', 'snow': '눈'}
AXIS_BY_KIND = {'E/I': 'E/I', 'S/N': 'S/N', 'T/F': 'T/F', 'J/P': 'J/P'}


def load(data=None):
    """The registered scene files merged (or an injected scenes document, e.g. a generated draft) with art backgrounds attached."""
    scenes = json.loads(json.dumps(data)) if data is not None else event_table.load_scenes()
    registry = json.loads((SCENE_DIR / 'backgrounds.json').read_text())
    art = json.loads((SCENE_DIR / 'art.json').read_text())['scenes']
    for event in scenes['events']:
        for scene in event['scenes']:
            scene['background'] = art.get(scene['sceneID'], {}).get('background')
    return scenes, registry


def _axis(beat):
    appeals = {o.get('appeal') for o in beat['options'] if o.get('family') == 'personality'} - {None}
    for pair in ('E/I', 'S/N', 'T/F', 'J/P'):
        if appeals == set(pair.split('/')):
            return 'personality', pair
    families = {o.get('family') for o in beat['options']}
    if 'memory' in families:
        return 'memory', None
    if any(o.get('favors') for o in beat['options']):
        return 'favor', None
    return 'relationship', None


def check(storage=False, compiled=True, data=None):
    """Return a list of 'Sxxx: detail' problems (empty = OK) and a summary dict.

    data: check this scenes document instead of scenes.json (generated scene drafts, agentq scene-gen)."""
    scenes, registry = load(data)
    problems = []
    enums = scenes['enums']
    fixture = {e['eventID']: e for e in registered_events()}
    bg_ids = {b['backgroundID'] for b in registry['backgrounds']}
    total = 0
    for event in scenes['events']:
        source = fixture.get(event['eventID'])
        if source is None:
            problems.append(f"S002: unknown event {event['eventID']}")
            continue
        beats = {b['beatID']: b for b in source['beats']}
        month = int(event['date'][5:7])
        kinds = [s['kind'] for s in event['scenes']]
        if kinds.count('entry') != 1 or kinds.count('ending') != 1:
            problems.append(f"S002: {event['eventID']} needs one entry and one ending")
        seen = [s['sceneID'] for s in event['scenes'] if s['kind'] == 'beat']
        if seen != [b['beatID'] for b in sorted(source['beats'], key=lambda b: b['order'])]:
            problems.append(f"S002: {event['eventID']} beat scenes {seen} do not match fixture beats")
        all_slots = {slot for b in source['beats'] for slot in b.get('slots', [])}
        for scene in event['scenes']:
            total += 1
            sid = scene['sceneID']
            for field, values in (('season', 'season'), ('weather', 'weather'), ('timeOfDay', 'timeOfDay'), ('kind', 'sceneKind')):
                if scene.get(field) not in enums[values]:
                    problems.append(f"S001: {sid} {field}={scene.get(field)!r}")
            if 'dialogueChannel' in scene and scene['dialogueChannel'] not in enums.get('dialogueChannel', ()):
                problems.append(f"S001: {sid} dialogueChannel={scene.get('dialogueChannel')!r}")
            if scene.get('season') != SEASON_BY_MONTH[month]:
                problems.append(f"S009: {sid} season {scene.get('season')} does not fit month {month}")
            if not str(scene.get('situationKo', '')).strip() or not str(scene.get('moodKo', '')).strip():
                problems.append(f"S008: {sid} blank situation or mood")
            if not set(scene.get('slotRoles', {})) <= set(scene.get('present', [])):
                problems.append(f"S008: {sid} slotRoles outside present")
            if not scene.get('location', {}).get('id', '').startswith('loc.'):
                problems.append(f"S005: {sid} location id")
            if scene.get('background') not in bg_ids:
                problems.append(f"S006: {sid} background {scene.get('background')} not in registry")
            if scene['kind'] == 'beat':
                beat = beats[sid]
                if scene['present'] != beat.get('slots'):
                    problems.append(f"S003: {sid} present {scene['present']} != beat slots {beat.get('slots')}")
                place = beat.get('place')
                name = scene['location']['nameKo']
                if place and not place.startswith('loc.') and place not in name and name not in place:
                    problems.append(f"S005: {sid} place {place} != {scene['location']['nameKo']}")
                if place and place.startswith('loc.') and place != scene['location']['id']:
                    problems.append(f"S005: {sid} place {place} != {scene['location']['id']}")
                kind, pair = _axis(beat)
                axis = scene.get('choiceAxis') or {}
                if axis.get('kind') != kind or (pair and axis.get('axis') != pair):
                    problems.append(f"S004: {sid} choiceAxis {axis.get('kind')}/{axis.get('axis')} != fixture {kind}/{pair}")
                if kind == 'relationship' and axis.get('situationTag') != beat.get('situation'):
                    problems.append(f"S004: {sid} situationTag {axis.get('situationTag')} != fixture {beat.get('situation')}")
                if kind == 'memory' and axis.get('recall') != beat['options'][0].get('recall'):
                    problems.append(f"S004: {sid} recall differs from fixture")
            elif not set(scene.get('present', [])) <= all_slots:
                problems.append(f"S003: {sid} present outside event slots")
    # S010/S011: what the game ships must match the scene data (scene-fill in game, Founder 2026-11-26).
    year = json.loads((ROOT / 'renpy/phase3-year-runtime/game/data/year.json').read_text())
    by_scene = {s['sceneID']: s for e in scenes['events'] for s in e['scenes']}
    for ev in year['events'] if compiled else []:
        info = ev.get('sceneInfo')
        if not info:
            continue
        scene = by_scene.get(info.get('sceneID'))
        if scene is None:
            problems.append(f"S010: {ev['id']} sceneInfo.sceneID {info.get('sceneID')} not in scenes.json")
            continue
        event_date = next(e['date'] for e in scenes['events'] if any(x['sceneID'] == scene['sceneID'] for x in e['scenes']))
        expect = {'date': scene.get('date', event_date), 'weather': WEATHER_KO.get(scene['weather']), 'clock': scene['clock'],
                  'place': scene['location']['nameKo'] + (' 앞' if scene['location']['nameKo'] == '정문' else '')}
        if any(info.get(k) != v for k, v in expect.items()) or ev.get('scene') != scene['background']:
            problems.append(f"S010: {ev['id']} sceneInfo/scene differ from scenes.json {scene['sceneID']}")
    for bg in registry['backgrounds']:
        copy = bg.get('gameCopy')
        if not copy:
            problems.append(f"S011: no game copy recorded for {bg['backgroundID']}")
            continue
        path = ROOT / copy['path']
        if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest() != copy['sha256']:
            problems.append(f"S011: game copy missing or changed for {bg['backgroundID']}")
        if compiled and year['scenes'].get(bg['backgroundID']) != copy['path'].split('game/', 1)[1]:
            problems.append(f"S011: year.json scene {bg['backgroundID']} does not map to its game copy")
    # Registered backgrounds may remain unused after an art reassignment.
    # S006 still rejects references to IDs absent from the registry.
    if storage:
        root = Path(registry['storageRoot'])
        for bg in registry['backgrounds']:
            if bg.get('source') == 'collab upload':
                continue   # uploaded through the collaboration tool: the game copy is the original
            path = root / bg['file']
            if not path.exists():
                problems.append(f"S007: missing file {bg['file']}")
                continue
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if bg.get('sha256') and bg['sha256'] != digest:
                problems.append(f"S007: sha256 differs for {bg['file']}")
            if not bg.get('sha256'):
                problems.append(f"S007: no sha256 recorded for {bg['file']}")
    return problems, {'events': len(scenes['events']), 'scenes': total, 'backgrounds': len(bg_ids)}


WRITER_RULES = [
    'R1 place/time/weather: write nothing that contradicts location, clock, season, weather or timeOfDay.',
    'R2 presence: speak only for heroines in present; slotRoles apply only when that slot is present.',
    'R3 persona (F14): personality and voice come only from the role MBTI type doc and voice profile; slotRoles are stage actions, not personality.',
    'R4 single track (F16): do not state memories, earlier conclusions or scores as facts in the body or reactions; memory/emotion show only through insert lines.',
    'R5 adaptation: items in adaptation are revisable game adaptation; do not extend them into new canon (names, relations, past events).',
    'R6 choice: reactions follow choiceAxis and the packet options; do not invent a fourth option or change flow.',
]


def scene_block(scene_id):
    """Scene context for the line-generation agent (sceneContext v1). Authored context only; no run state."""
    scenes, registry = load()
    for event in scenes['events']:
        for index, scene in enumerate(event['scenes']):
            if scene['sceneID'] != scene_id:
                continue
            earlier = [{'sceneID': s['sceneID'], 'situationKo': s['situationKo']} for s in event['scenes'][:index]]
            return {
                'sceneContextVersion': 1,
                'eventID': event['eventID'], 'eventTitle': event['title'],
                'sceneID': scene_id, 'sceneKind': scene['kind'],
                'date': event['date'], 'weekday': event['weekday'], 'clock': scene['clock'],
                'season': scene['season'], 'weather': scene['weather'], 'timeOfDay': scene['timeOfDay'],
                'location': {k: scene['location'][k] for k in ('id', 'nameKo', 'spot')},
                'situationKo': scene['situationKo'], 'moodKo': scene['moodKo'],
                'present': [{'slot': slot, 'role': scene['slotRoles'].get(slot)} for slot in scene['present']],
                'choiceAxis': scene['choiceAxis'],
                'earlierInEvent': earlier,
                'eventFlowBasis': event['flowBasis'],
                'adaptation': scene['adaptation'],
                'background': scene['background'],
                'writerRules': WRITER_RULES,
            }
    raise KeyError(scene_id)

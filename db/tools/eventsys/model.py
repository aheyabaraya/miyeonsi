"""Load and check event design fixtures."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DESIGN = ROOT / 'docs/design/event-system'
SEED = ROOT / 'db/seed'


class ModelError(ValueError):
    def __init__(self, code, detail):
        super().__init__(f'{code}: {detail}')
        self.code = code


def jsonl(name):
    return [json.loads(line) for line in (SEED / (name + '.jsonl')).read_text().splitlines() if line.strip()]


def csv_rows(name):
    with (DESIGN / 'data' / name).open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def prototype_data():
    return json.loads((Path(__file__).parent / 'fixtures/prototype.events.json').read_text())


def cast_data(event=None):
    """Resolve prototype slots and MBTI from fixture, checked against seed rows."""
    fixture = prototype_data()
    event = event or fixture['events'][0]
    slots = {slot: rows[0]['cast'] for slot, rows in event['slotCandidates'].items()}
    seed_types = {row['cast_id']: row['role_mbti'] for row in jsonl('cast')}
    fixture_types = {row['cast']: row.get('mbti') for source in fixture['events']
                     for rows in source['slotCandidates'].values() for row in rows if row.get('mbti')}
    types = {}
    for rows in event['slotCandidates'].values():
        for row in rows:
            cid = row['cast']
            specified = row.get('mbti') or fixture_types.get(cid)
            seeded = seed_types.get(cid)
            if specified and seeded and specified != seeded:
                raise ModelError('E_CAST_MBTI', cid)
            types[cid] = seeded or specified
            if not types[cid]:
                raise ModelError('E_CAST_MBTI', cid)
    return {'slots': slots, 'mbti': types}


def trap_caps():
    rules = json.loads((DESIGN / 'first-month.event.json').read_text())['rules']
    caps = rules['trapCaps']
    return {'perBeat': caps['perBeat'], 'perEventPerHeroine': caps['perEventPerHeroine'],
            'beforeOctoberPerHeroine': caps['perHeroineBeforeBoundary']}


def events(check_trap_caps=True):
    march = json.loads((DESIGN / 'first-month.event.json').read_text())['event']
    others = prototype_data()
    for beat in march['beats']:
        beat.update(others.get('beatFlags', {}).get(beat['beatID'], {}))
    result = [march] + others['events']
    validate(result, check_trap_caps=check_trap_caps)
    from . import rules
    rules.annotate(result)   # score focus: one rule, no per-beat slot lists in data
    from . import emotion_override
    emotion_override.annotate(result)   # F175: the batch review's emotion corrections
    return result


def heroine_events():
    """Calculator-style templates of the `heroine_short` events in the event table (one heroine in @main).

    Each beat carries its score-focus plan the way rules.annotate sets it for the common events: a heroine's
    own event is always shown and shared, so the one slot she binds may gain at every decision beat."""
    from . import event_table
    result = []
    for row in event_table.entries('heroine_short'):
        data = json.loads((ROOT / row['templateFile']).read_text(encoding='utf-8'))
        event = next(e for e in data['events'] if e['eventID'] == row['eventID'])
        result.append(event)
    validate(result)
    for event in result:
        for beat in event['beats']:
            beat['focus'] = {'mode': 'shared', 'open': ['@main']}
    from . import emotion_override
    emotion_override.annotate(result)   # F175
    return result


def registered_events():
    """Every event the event table lists: the calculator's common events, then the heroine templates."""
    return events() + heroine_events()


def validate(events_to_check, check_trap_caps=True):
    trap_counts = {}
    caps = trap_caps()
    allowed_tags = {row['emotion_id']: set(json.loads(row['allowed_deltas'])) for row in jsonl('emotion')}
    allowed_tags.update(flustered={-5, 0, 5}, anger={-5})
    for event in events_to_check:
        candidates = event.get('slotCandidates', {})
        allowed = set(candidates) | set(event.get('derivedSlots', {})) | {'@focus'}
        if len({x['cast'] for rows in candidates.values() for x in rows}) > 5 or event.get('maxPresent', 5) > 5:
            raise ModelError('E_PRESENT', event['eventID'])
        writes = set()
        event_traps = {}
        for beat in event['beats']:
            slots = beat.get('slots', [])
            if not set(slots) <= allowed:
                raise ModelError('E_SLOT', beat['beatID'])
            if 'capSlots' in beat:
                # PR #50 review: per-beat slot lists are not data. The score-focus rule decides (rules.plan).
                raise ModelError('E_CAP_SLOTS', beat['beatID'])
            focus = beat.get('scoreFocus')
            if focus not in (None, 'shared', 'rotate'):
                raise ModelError('E_SCORE_FOCUS', beat['beatID'])
            if focus == 'rotate' and (slots == ['@focus'] or any(o.get('family') == 'memory' for o in beat.get('options', []))):
                raise ModelError('E_SCORE_FOCUS', beat['beatID'])   # a memory or @focus beat must stay shared
            options = beat.get('options', [])
            if beat.get('kind', 'decision') == 'decision' and len(options) != 3:
                raise ModelError('E_OPTIONS', beat['beatID'])
            appeals = [o.get('appeal') for o in options if o.get('family') == 'personality']
            if appeals and (len(appeals) != 3 or appeals.count(None) != 1 or len(set(appeals) - {None}) != 2 or
                            not any(set(appeals) == {a, b, None} for a, b in [('E','I'),('S','N'),('T','F'),('J','P')])):
                raise ModelError('E_PERSONALITY', beat['beatID'])
            for option in options:
                if not set(option.get('authored', {})) <= allowed or (option.get('favors') and option['favors'] not in allowed):
                    raise ModelError('E_SLOT', beat['beatID'])
                if len(option.get('recall', [])) > 2:
                    raise ModelError('E_MEMORY_READ', beat['beatID'])
                tag = option.get('emotionTag')
                if tag:
                    if tag not in allowed_tags:
                        raise ModelError('E_EMOTION_TAG', beat['beatID'])
                    authored = [value for value in option.get('authored', {}).values() if value is not None]
                    if authored and any(value not in allowed_tags[tag] for value in authored):
                        raise ModelError('E_EMOTION_DELTA', beat['beatID'])
                writes.update(option.get('writes', []))
                writes.update(option.get('writesOnPositive', []))
            if beat.get('trapBeat') and check_trap_caps:
                trap_slots = set(beat.get('trapSlots', slots))
                if len(trap_slots) > caps['perBeat']:
                    raise ModelError('E_TRAP_BEAT', beat['beatID'])
                for slot in trap_slots:
                    for row in candidates.get(slot, []):
                        cast = row['cast']
                        event_traps[cast] = event_traps.get(cast, 0) + 1
                        if event_traps[cast] > caps['perEventPerHeroine']:
                            raise ModelError('E_TRAP_EVENT', cast)
                        if event['monthKey'] < '2024-10':
                            trap_counts[cast] = trap_counts.get(cast, 0) + 1
                            if trap_counts[cast] > caps['beforeOctoberPerHeroine']:
                                raise ModelError('E_TRAP_BOUNDARY', cast)
        if len(writes) > 3:
            raise ModelError('E_MEMORY_WRITE', event['eventID'])
        chances = (event.get('pacing') or {}).get('mainChances')
        if chances is not None and (type(chances) is not int or chances < 0):
            raise ModelError('E_PACING', event['eventID'])
        if 'choiceMade' in json.dumps([event.get('opens', []), event.get('openCondition'),
                                       event.get('availability')], ensure_ascii=False):
            raise ModelError('E_OPEN_CHOICE', event['eventID'])
    return True


def unresolved(events_to_check):
    gaps = []
    for event in events_to_check:
        for beat in event['beats']:
            if any(option.get('family') == 'authored' and any(value is None for value in option.get('authored', {}).values())
                   for option in beat['options']):
                gaps.append({'event': event['eventID'], 'beat': beat['beatID'],
                             'reason': beat.get('trapPending') or 'choice values undecided'})
            if beat.get('unresolvedMemoryRead'):
                gaps.append({'event': event['eventID'], 'beat': beat['beatID'],
                             'reason': beat['unresolvedMemoryRead']})
    return gaps

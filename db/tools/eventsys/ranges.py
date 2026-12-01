"""Reachable affection range and stages per scene x heroine (formulas 5.2½, stage-matching 2, F43).

One row per common-event scene where a heroine speaks (the entry scene and every beat she can stand
in, keyed by the scene-fill IDs, with the seed game event/beat IDs alongside). The range is the
affection she can have just before the player's choice (entry: at event entry), over all 16 player
MBTI types:

- event entry, upper end: the calculator's `opt` calendar run aimed at that heroine from her highest
  starting value in the affinity table (simulate.run_between_events, optimistic bound);
- event entry, lower end: the `min` run from her lowest starting value (pessimistic bound), raised to
  the month's presence floor (checkpoints.csv), because below it she does not appear;
- inside the event: interval steps. Each beat she reacts to moves the ends by the smallest/largest
  amount rules.score can give her there (every option, active emotion, memory state, D focus);
  a focus beat she may not hold also allows 0. Clamped to 0..100.

The heroine is listed for an event only if she appears in the upper run. No year-wide path
expansion. Speech tiers: relation null -> both (5.2½); a set relation is decided by the voice
checker's own rule (speech_rule below), so speech rules keep one owner.

Usage (repo root):
  python3 -m db.tools.eventsys ranges          # write build/eventsys/stage_ranges.jsonl and the CSV
  python3 -m db.tools.eventsys ranges --check  # exit 1 if the CSV (or an existing jsonl) is stale
  python3 -m db.tools.eventsys ranges --json   # print the jsonl to stdout, write nothing
"""
import csv
import hashlib
import io
import json
from . import event_table, reach, rules, simulate
from . import open as availability
from .model import DESIGN, ROOT, cast_data, csv_rows, events, jsonl, prototype_data

CALC_VERSION = 'eventsys.ranges.v1'
JSONL_PATH = ROOT / 'build/eventsys/stage_ranges.jsonl'
CSV_PATH = DESIGN / 'data/stage_ranges_prototype.csv'
YEAR_PATH = ROOT / 'renpy/phase3-year-runtime/game/data/year.json'
PROFILES_DIR = ROOT / 'db/voice/profiles'
SPEECH_TIERS = ('polite', 'casual')
STAGES = (0, 20, 40, 60, 80)
MONTH_LABEL = {'2024-03': '3월', '2024-05': '5월', '2024-07': '7월', '2024-10': '10월'}
CSV_FIELDS = ('event_id', 'beat_id', 'game_event_id', 'game_cast_id', 'heroine', 'event_month', 'relation',
              'min_affection', 'max_affection', 'stages', 'stage_count', 'stage_split', 'cells', 'speech_tiers')


def stage(affection):
    """Face stage of an affection value (100 shows the 80 face, stage-matching 1)."""
    return min(STAGES[-1], affection // 20 * 20)


def stages_between(low, high):
    return list(range(stage(low), stage(high) + 1, 20))


def _relations(cast_ids):
    """{castID: relation} from the relation source (db/voice/relations.json, review gate PR 2026-11-28).
    `voice relations --check` proves the seed cast.relation mirrors it; a cast it does not list is null
    (both tiers), as before."""
    try:
        from ..voice import relations as relation_source
        known = relation_source.relations_map()
    except ImportError:
        known = {}
    return {cid: known.get(cid) for cid in cast_ids}


def _year_projection():
    """Only the year.json parts the calendar run reads, so line edits do not stale the ranges."""
    year = json.loads(YEAR_PATH.read_text())
    keep_day = ('date', 'mandatoryEvents', 'allowActivities', 'activityBudget')
    keep_event = ('id', 'type', 'gameCastID', 'availability', 'onComplete', 'effectTargets')
    def choice(event):
        options = (event.get('choice') or {}).get('options', [])
        return [{'id': o.get('id'), 'requires': o.get('requires'), 'effects': o.get('effects')} for o in options]
    return {'calendar': [{key: day.get(key) for key in keep_day} for day in year['calendarEntries']],
            'events': [dict({key: event.get(key) for key in keep_event}, choice=choice(event))
                       for event in year['events']]}


def input_hash(event_data):
    cast = cast_data(event_data[0])
    affinity = json.loads((ROOT / 'renpy/phase3-year-runtime/game/data/narrative/approved-rules.json')
                          .read_text())['affinity']
    types = sorted(set(cast['mbti'].values()))
    payload = {
        'calcVersion': CALC_VERSION,
        'events': event_data,
        'firstMonthRules': json.loads((DESIGN / 'first-month.event.json').read_text())['rules'],
        'ladder': prototype_data()['ladder'],
        'checkpoints': csv_rows('checkpoints.csv'),
        'affinity': {'types': affinity['types'], 'values': affinity['values']},
        'cast': cast,
        'scoreTables': {name: jsonl(name) for name in
                        ('rule_pole_affection', 'emotion', 'type_trap', 'rule_dropout', 'rule_event_outcome')},
        'typeTags': {mbti: [rules.type_tags(mbti), rules.relationship_tags(mbti)] for mbti in types},
        'year': _year_projection(),
        'relations': _relations([row['cast_id'] for row in jsonl('cast') if row['cast_id'] in cast['mbti']]),
        'scenes': {event: [scene for scene, _ in rows] for event, rows in _scenes().items()},
        'gameIDs': _game_ids(),
        'voiceProfiles': {path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                          for path in sorted(PROFILES_DIR.glob('*.json'))} if PROFILES_DIR.is_dir() else None,
    }
    text = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return 'sha256:' + hashlib.sha256(text.encode('utf-8')).hexdigest()


def beat_deltas(beat, slot, mbti, gaps):
    """Smallest and largest amount rules.score can give one heroine at one beat."""
    options = beat.get('options', [])
    if beat.get('kind', 'decision') != 'decision' or not options:
        return 0, 0
    recalled = sorted({key for option in options for key in option.get('recall', []) if key is not None})
    emotions = [None] + sorted(rules.data()[1])
    values = set()
    for option in options:
        for emotion in emotions:
            for memories in ([], recalled):
                for drift in ('@a', '@b'):
                    # Everyone present, or only this heroine (the stage passed to the score-focus rule).
                    for present in (None, {slot}):
                        for bound in ('pessimistic', 'optimistic'):
                            state = {'affection': 50, 'emotion': emotion, 'memories': list(memories),
                                     'firstReaction': False, 'driftSlot': drift, 'present': present}
                            values.add(simulate.score_bound(option, beat, slot, mbti, state, bound, gaps)['given'])
    return min(values), max(values)


def _entries(policy, target, band, bound, event_data):
    seen = {}
    def observe(event, date, affection, present):
        seen[event['eventID']] = {'affection': affection[target], 'present': target in present, 'date': date}
    simulate.run_between_events(policy, target, band, bound, event_data, observe=observe)
    return seen


def _common(game_event_id):
    """True for the seed events of the common-slot design events (the calculator's own events)."""
    row = event_table.by_game(game_event_id)
    return row is not None and row['kind'] == 'common_slots'


def _game_ids():
    """Design scene ID -> (seed event ID, seed beat ID), for the common-slot events (the calculator's)."""
    out = {}
    for row in jsonl('template_beat'):
        info = (row.get('extra_json') or {}).get('sceneInfo') or {}
        if info.get('sceneID') and _common(row['event_id']):
            out[info['sceneID']] = (row['event_id'], row['beat_id'])
    for row in jsonl('event'):
        if row['event_id'] in {eid for eid, _ in out.values()} or not _common(row['event_id']):
            continue
        for source in (row.get('extra_json') or {}).get('sourceIDs') or ():
            if 'scenes.json#' in source:
                out[source.split('#', 1)[1]] = (row['event_id'], row['event_id'] + '.b0')
    return out


def _scenes():
    """{design event ID: [(scene ID, kind)]} for the scenes where heroines speak (entry, beats)."""
    scenes = event_table.load_scenes()
    common = {row['eventID'] for row in event_table.entries('common_slots')}
    return {event['eventID']: [(scene['sceneID'], scene['kind']) for scene in event['scenes']
                               if scene['kind'] in ('entry', 'beat')]
            for event in scenes['events'] if event['eventID'] in common}


def speech_rule(relations):
    """Speech tiers reachable at one scene (formulas 5.2½, stage-matching 8, F20/F22/F39/F42).

    relation null -> both tiers (nothing can be left out). Otherwise the voice checker owns the rule
    (db/tools/voice: profiles + tier_for + first meeting); it is imported only then, so the calculator
    never carries a second copy of the speech rules.
    """
    if not any(relations.values()):
        return lambda cid, mbti, relation, stages, month, game_event: list(SPEECH_TIERS)
    try:
        from ..voice.check import tier_for
        from ..voice.profile import PROFILES_DIR as voice_profiles, load_profile
        from ..voice.scene_report import first_meetings
    except ImportError as error:
        raise ValueError('E_SPEECH_RULES: cast.relation is set but the voice checker (db/tools/voice) '
                         'is not available to decide speech tiers') from error
    meetings, order = first_meetings()
    profiles = {}
    def tiers(cid, mbti, relation, stages, month, game_event):
        if relation is None:
            return list(SPEECH_TIERS)
        if cid not in profiles:
            own = voice_profiles / f'cast.{cid}.voice.json'
            profiles[cid] = load_profile(own if own.is_file() else voice_profiles / f'type.{mbti}.voice.json')
        meet = meetings.get(cid)
        before = bool(meet) and order.get(game_event, ('9999', 0)) <= order[meet['last']]
        found = {tier_for(profiles[cid], relation, value, month, before_meeting=before) for value in stages}
        if None in found:
            raise ValueError(f'E_SPEECH_RULES: no speech rule for {cid} relation {relation}')
        return [tier for tier in SPEECH_TIERS if tier in found]
    return tiers


def heroine_digest(event, cast, relation, scene_ids):
    """Input hash of one heroine event's rows: her template, binding, start values, relation and voice profile."""
    from ..voice.relations import profile_path
    affinity = json.loads((ROOT / 'renpy/phase3-year-runtime/game/data/narrative/approved-rules.json')
                          .read_text())['affinity']
    mbti = cast['mbti'][next(iter(cast['mbti']))]
    column = affinity['types'].index(mbti)
    payload = {'calcVersion': CALC_VERSION, 'kind': 'heroine_short', 'event': event, 'cast': cast,
               'affinity': sorted({row[column] for row in affinity['values']}),
               'relation': relation, 'scenes': scene_ids,
               'voiceProfile': hashlib.sha256(profile_path(next(iter(cast['mbti'])), mbti).read_bytes()).hexdigest(),
               'scoreTables': {name: jsonl(name) for name in ('rule_pole_affection', 'emotion', 'type_trap')}}
    text = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return 'sha256:' + hashlib.sha256(text.encode('utf-8')).hexdigest()


def heroine_rows(tier_rule=None):
    """Rows of the heroine_short events: one per scene where she speaks (entry and decision beats).

    She is always present and the event is her first meeting, so her affection before the entry is only her start
    value: the lowest and highest affinity the 16 player types give her (the affinity table, F43). Each decision
    beat then moves the ends by the smallest and largest amount rules.score can give her there."""
    from . import event_table
    from .model import heroine_events
    scenes = event_table.load_scenes()
    scene_docs = {e['eventID']: e for e in scenes['events']}
    seed_cast = {row['cast_id']: row for row in jsonl('cast')}
    rows = []
    for event in heroine_events():
        table_row = event_table.entry(event['eventID'])
        doc = scene_docs.get(event['eventID'])
        if doc is None:
            continue     # scenes not drafted yet: no rows, and no packets
        casts = cast_data(event)
        cid = casts['slots']['@main']
        mbti = casts['mbti'][cid]
        relations = _relations([cid])
        tier_rule_for = tier_rule or speech_rule(relations)
        affinity = json.loads((ROOT / 'renpy/phase3-year-runtime/game/data/narrative/approved-rules.json')
                              .read_text())['affinity']
        column = affinity['types'].index(mbti)
        starts = sorted({row[column] for row in affinity['values']})
        low, high = starts[0], starts[-1]
        digest = heroine_digest(event, casts, relations[cid], [s['sceneID'] for s in doc['scenes']])
        beats = {beat['beatID']: beat for beat in event['beats']}
        gaps = set()
        for scene in doc['scenes']:
            if scene['kind'] == 'ending':
                continue
            beat = beats.get(scene['sceneID'])
            game_beat = event_table.game_beat_id(table_row, scene['sceneID'], scene['kind'])
            reached = stages_between(low, high)
            rows.append({'event_id': event['eventID'], 'beat_id': scene['sceneID'], 'game_cast_id': cid,
                         'game_event_id': table_row['gameEventID'], 'game_beat_id': game_beat,
                         'scene_kind': scene['kind'], 'min_affection': low, 'max_affection': high,
                         'stages': reached, 'stage_split': False, 'cells': 3 if beat else 1,
                         'event_month': event['monthKey'],
                         'speech_tiers': tier_rule_for(cid, mbti, relations.get(cid), reached,
                                                       event['monthKey'], table_row['gameEventID']),
                         'relation': relations.get(cid), 'input_hash': digest, 'calc_version': CALC_VERSION})
            if scene['kind'] == 'entry':
                # Her first meeting (heroine_short): nothing is carried in from an earlier event of hers.
                rows[-1]['carry_in'] = reach.carry_in(None, '@main', mbti, (), ())
            if beat:
                smallest, largest = beat_deltas(beat, '@main', mbti, gaps)
                low, high = max(0, low + smallest), min(100, high + largest)
    return rows


def calculate(event_data=None, tier_rule=None):
    """Return {'rows': [...], 'summary': {...}}; one row per heroine-speaking scene x heroine (5.2½)."""
    event_data = event_data or events()
    cast = cast_data(event_data[0])
    slots, mbti = cast['slots'], cast['mbti']
    inverse = {cid: slot for slot, cid in slots.items()}
    relations = _relations([row['cast_id'] for row in jsonl('cast') if row['cast_id'] in inverse])
    tier_rule = tier_rule or speech_rule(relations)
    bands = simulate.starting_bands()
    digest = input_hash(event_data)
    game_ids, scenes = _game_ids(), _scenes()
    seed_split = {row['beat_id']: bool(row['stage_split']) for row in jsonl('template_beat')}
    gaps, split_mismatch, entry = set(), [], {}
    for cid in sorted(slots.values()):
        starts = sorted(int(band) for band, players in bands[cid].items() if players)
        entry[cid] = {'start': starts,
                      'high': _entries('opt', cid, starts[-1], 'optimistic', event_data),
                      'low': _entries('min', cid, starts[0], 'pessimistic', event_data)}
    rows, entry_state = [], {}
    for event in event_data:
        floor = availability.checkpoint(MONTH_LABEL[event['monthKey']])['presenceFloor'] or 0
        beats = {beat['beatID']: beat for beat in event['beats']}
        if {scene for scene, kind in scenes[event['eventID']] if kind == 'beat'} != set(beats):
            raise ValueError(f'{event["eventID"]}: scene-fill beats differ from calculator beats')
        for cid in sorted(slots.values()):
            high_run = entry[cid]['high'].get(event['eventID'])
            if not high_run or not high_run['present']:
                continue
            low_run = entry[cid]['low'].get(event['eventID'])
            low = max(floor, low_run['affection'] if low_run else floor)
            high = high_run['affection']
            if low > high:
                raise ValueError(f'{event["eventID"]} {cid}: lower end {low} above upper end {high}')
            entry_state[(event['eventID'], cid)] = {
                'low': low, 'high': high, 'present': {True, bool(low_run and low_run['present'])}}
            for scene, kind in scenes[event['eventID']]:
                beat = beats.get(scene)
                focus = bool(beat) and beat.get('slots') == ['@focus']
                if beat and not focus and inverse[cid] not in beat.get('slots', []):
                    continue
                if scene not in game_ids:
                    raise ValueError(f'{scene}: no seed event (run python3 -m db.tools.eventsys seed-scenes)')
                game_event, game_beat = game_ids[scene]
                split = bool(beat and beat.get('stageBeat'))
                if seed_split.get(game_beat, split) != split:
                    split_mismatch.append(game_beat)
                reached = stages_between(low, high)
                per_stage = len(reached) if split else 1
                rows.append({'event_id': event['eventID'], 'beat_id': scene, 'game_cast_id': cid,
                             'game_event_id': game_event, 'game_beat_id': game_beat, 'scene_kind': kind,
                             'min_affection': low, 'max_affection': high, 'stages': reached,
                             'stage_split': split, 'cells': (3 if beat else 1) * per_stage,
                             'event_month': event['monthKey'],
                             'speech_tiers': tier_rule(cid, mbti[cid], relations.get(cid), reached,
                                                       event['monthKey'], game_event),
                             'relation': relations.get(cid), 'input_hash': digest, 'calc_version': CALC_VERSION})
                if beat:
                    smallest, largest = beat_deltas(beat, '@focus' if focus else inverse[cid], mbti[cid], gaps)
                    if focus:
                        smallest, largest = min(smallest, 0), max(largest, 0)
                    low, high = max(0, low + smallest), min(100, high + largest)
    add_carry_in(rows, event_data, entry_state, inverse, mbti)
    rows.extend(heroine_rows(tier_rule))   # heroine_short events of the event table: their own start values and digest
    rows.sort(key=lambda row: (row['event_id'], row['beat_id'], row['game_cast_id']))
    summary = {'rows': len(rows), 'inputHash': digest, 'gaps': sorted(gaps), 'relations': relations,
               'seedStageSplitMismatch': sorted(set(split_mismatch)),
               'entry': {cid: {'start': value['start'],
                               'events': {eid: {'low': value['low'].get(eid), 'high': run}
                                          for eid, run in value['high'].items()}}
                         for cid, value in entry.items()}}
    return {'rows': rows, 'summary': summary}


def add_carry_in(result_rows, event_data, entry_state, inverse, mbti):
    """Entry rows gain `carry_in` (generation-frame PR 2, F158): what the heroine can bring into this event from her
    previous common event, the latest earlier one she can be present at (reach.carry_in: previous presence,
    reachable conclusions and end emotions, from her entry range there). The event card's carryIn reads it. Packets
    read only stages, tiers and the input hash of a row, so this field changes no packet or input hash."""
    order = sorted(event_data, key=lambda event: event['date'])
    ids = [event['eventID'] for event in order]
    for row in result_rows:
        if row['scene_kind'] != 'entry':
            continue
        cid = row['game_cast_id']
        earlier = order[:ids.index(row['event_id'])]
        previous = next((event for event in reversed(earlier) if (event['eventID'], cid) in entry_state), None)
        state = entry_state.get((previous['eventID'], cid)) if previous else None
        row['carry_in'] = reach.carry_in(previous, inverse[cid], mbti[cid],
                                         (state['low'], state['high']) if state else (),
                                         state['present'] if state else ())


def rows():
    """In-process reader for other tools (the voice checker): same rows as the jsonl."""
    return calculate()['rows']


def render_jsonl(result_rows):
    return ''.join(json.dumps(row, ensure_ascii=False, separators=(',', ':')) + '\n' for row in result_rows)


def render_csv(result_rows):
    speakers = {row['speaker_id']: row['name'] for row in jsonl('speaker')}
    names = {row['cast_id']: speakers.get(row['speaker_id'], row['cast_id']) for row in jsonl('cast')}
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator='\n')
    writer.writerow(CSV_FIELDS)
    for row in result_rows:
        writer.writerow([row['event_id'], row['beat_id'], row['game_event_id'], row['game_cast_id'],
                         names.get(row['game_cast_id'], row['game_cast_id']), row['event_month'],
                         row['relation'] or '', row['min_affection'], row['max_affection'],
                         ';'.join(map(str, row['stages'])), len(row['stages']), 'Y' if row['stage_split'] else '',
                         row['cells'], ';'.join(row['speech_tiers'])])
    return '﻿' + stream.getvalue()


def write(result):
    JSONL_PATH.parent.mkdir(parents=True, exist_ok=True)
    JSONL_PATH.write_text(render_jsonl(result['rows']), encoding='utf-8')
    CSV_PATH.write_text(render_csv(result['rows']), encoding='utf-8')


def check(result):
    """Problems if the committed CSV, or a jsonl already in build/, differs from a fresh calculation,
    or a seed stage beat does not carry the fixture `stageBeat` (EV30/EV31: a stage beat can't keep 0)."""
    problems = []
    for beat_id in result['summary']['seedStageSplitMismatch']:
        problems.append(f'E_STAGE_SPLIT seed template_beat {beat_id}.stage_split differs from fixture stageBeat '
                        '(run: python3 -m db.tools.eventsys seed-scenes)')
    if not CSV_PATH.exists() or CSV_PATH.read_text(encoding='utf-8') != render_csv(result['rows']):
        problems.append(f'STALE {CSV_PATH.relative_to(ROOT)} (run: python3 -m db.tools.eventsys ranges)')
    if JSONL_PATH.exists() and JSONL_PATH.read_text(encoding='utf-8') != render_jsonl(result['rows']):
        problems.append(f'STALE {JSONL_PATH.relative_to(ROOT)} (run: python3 -m db.tools.eventsys ranges)')
    return problems


def render_summary(result):
    summary = result['summary']
    lines = [f'RANGES {CALC_VERSION}: {summary["rows"]} scene x heroine rows, {summary["inputHash"]}',
             '  relation (seed cast.relation): ' + ', '.join(f'{c}={r}' for c, r in summary['relations'].items())]
    for cid, value in summary['entry'].items():
        parts = []
        for eid, run in value['events'].items():
            low = run['low']['affection'] if run['low'] else None
            parts.append(f'{eid.split(".")[1]} {low}..{run["high"]["affection"]}'
                         + ('' if run['high']['present'] else ' (absent)'))
        lines.append(f'  {cid} start {value["start"]}: entry (min run..opt run) ' + ', '.join(parts))
    lines.append('Undecided inputs bounded by ±5: ' + (', '.join(summary['gaps']) or 'none'))
    lines.append('Seed template_beat.stage_split differs from fixture stageBeat: '
                 + (', '.join(summary['seedStageSplitMismatch']) or 'none'))
    return '\n'.join(lines)

"""Register a heroine first-meeting event (`heroine_short`): event-table row, calculator template, lines stub,
relation source and agent registry. The scene draft (agentq scene-gen) and the lines come after this, so the
registered event is a skeleton: it has structure and no text."""
import datetime
import json
import re

from . import ids
from .core import RegisterError

SCENE_FILE = 'docs/design/scene-fill/scenes/heroine-events.json'
TEMPLATE_FILE = 'db/tools/eventsys/fixtures/heroine.events.json'
TABLE = 'docs/design/scene-fill/event-table.json'
RELATIONS = 'db/voice/relations.json'
AGENT_REGISTRY = 'db/agent_registry.json'
AXES = ('E/I', 'S/N', 'T/F', 'J/P')
DEFAULT_BEATS = ('J/P', 'T/F')
GAP_MUST_NOT_IMPLY = ('no unvisited specific shared activity, romantic decision, evidence acquisition or numeric '
                      'reward occurs offscreen')
TIME_MEANING = ('mandatory sequence (heroine first meeting, event table) then dorm-night; scene lighting does not '
                'rewind clock')


def _date(text):
    try:
        return datetime.date.fromisoformat(text)
    except ValueError:
        raise RegisterError(f'--date must be YYYY-MM-DD: {text}') from None


def template_event(event_id, template_id, month, date, cast_id, mbti, prefix, place, beats):
    """The calculator-style template of one heroine_short event (same shape as fixtures/heroine.events.json)."""
    out = []
    for number, axis in enumerate(beats, 1):
        first, second = axis.split('/')
        out.append({
            'beatID': f'{prefix}.b{number}', 'scoreFocus': 'shared', 'order': 100 * number, 'place': place,
            'slots': ['@main'], 'choiceKind': axis,
            'options': [{'key': 'a', 'family': 'personality', 'appeal': first},
                        {'key': 'b', 'family': 'personality', 'appeal': second},
                        {'key': 'c', 'family': 'personality', 'appeal': None}],
            'flow': 'next_beat' if number < len(beats) else 'end_event', 'situation': None})
    return {'eventID': event_id, 'templateID': template_id, 'monthKey': month, 'date': date,
            'slotCandidates': {'@main': [{'cast': cast_id, 'mbti': mbti}]}, 'memoryFlags': [],
            'ending': {'clears': []}, 'opens': [], 'beats': out}


def register(scratch, args, report):
    """Stage the registration of one heroine's first-meeting event in `scratch`."""
    if args.template != 'heroine_short':
        raise RegisterError('only the heroine_short template is registered by this command')
    reg = ids.Registry(scratch.root)
    cast_id = args.heroine
    cast = reg.cast_rows.get(cast_id)
    if cast is None:
        raise RegisterError(f'{cast_id} is not a seed cast (db/seed/cast.jsonl); register the heroine first')
    relation = reg.relations.get(cast_id)
    if relation is None:
        raise RegisterError(f'{cast_id} has no row in {RELATIONS}; register the heroine first')
    if any(row.get('castID') == cast_id for row in reg.table_rows):
        raise RegisterError(f'{cast_id} already has a first-meeting event in the event table (one heroine_short per heroine)')
    if relation['firstMeeting'].get('event'):
        raise RegisterError(f'{cast_id} already names a first meeting in {RELATIONS}: {relation["firstMeeting"]["event"]}')
    day = _date(args.date)
    month = f'{day.year:04d}-{day.month:02d}'
    number = cast_id.split('.')[1]
    prefix = f'm{number}'
    slug = args.slug
    if not re.fullmatch(r'[a-z0-9]+', slug):
        raise RegisterError('--slug must be lower-case letters and digits')
    event_id, game_id = f'ev.{month}.{prefix}.{slug}', f'p3.{prefix}.{slug}'
    place = args.place or relation['firstMeeting'].get('placeKo')
    if not place:
        raise RegisterError(f'--place is required: {cast_id} has no first-meeting place in {RELATIONS}')
    beats = tuple(args.beats.split(',')) if args.beats else DEFAULT_BEATS
    if not beats or any(b not in AXES for b in beats):
        raise RegisterError(f'--beats must be a comma list of {", ".join(AXES)}')

    # Calendar: an existing day (the event goes after what is there) or a new day of the table.
    year = scratch.read_json('renpy/phase3-year-runtime/game/data/year.json')
    # The Lua development slice is the first three calendar days (lua_loader.py), an ordered prefix of the calendar.
    slice_days = [e['id'] for e in year['calendarEntries'][:3]]
    table_days = {r['calendar']['entryID']: r['calendar']['date'] for r in reg.table_rows}
    days = dict(reg.calendar) | table_days
    entry_id = f'p3.cal.{day.isoformat()}'
    calendar = {'entryID': entry_id, 'date': day.isoformat(), 'where': 'after'}
    if entry_id not in days:
        last_slice = max((reg.calendar[e] for e in slice_days if e in reg.calendar), default='0000-00-00')
        if day.isoformat() <= last_slice:
            raise RegisterError(f'a new calendar day must come after the development slice ({last_slice}): the slice '
                                'is an ordered calendar prefix and a day inside it breaks it')
        if not min(reg.calendar.values()) < day.isoformat() < max(reg.calendar.values()):
            raise RegisterError(f'{day.isoformat()} is outside the game year {min(reg.calendar.values())} .. {max(reg.calendar.values())}')
        calendar['newEntry'] = {
            'entry_id': entry_id, 'date': day.isoformat(), 'title': f'{day.isoformat()} · 연간 개발 검증',
            'scene_id': 'campus_day', 'allow_activities': 0, 'activity_budget': 0, 'time_meaning': TIME_MEANING,
            'gap_text_draft': f'{day.month}월의 어느 날, {place}에서 새로운 하루가 시작된다.',
            'gap_must_not_imply': GAP_MUST_NOT_IMPLY}
        report.todo(f'rewrite calendar_entry gap text draft of {entry_id} when the scene draft is approved '
                    '(it is a neutral placeholder)')
    else:
        report.note(f'calendar day {entry_id} already exists: the event goes after what is on that day')

    row = {'eventID': event_id, 'gameEventID': game_id, 'prefix': prefix, 'kind': 'heroine_short', 'monthKey': month,
           'sceneFile': SCENE_FILE, 'linesFile': f'docs/design/scene-fill/lines/{event_id}.json',
           'ownedPrefixes': [game_id], 'castID': cast_id, 'castSlots': {'@main': cast_id},
           'templateFile': TEMPLATE_FILE, 'calendar': calendar}
    ids.require_free(reg.event_collisions(row))
    if month != relation['firstMeeting'].get('monthMd'):
        report.warn(f'event month {month} differs from the first-meeting month proposed in {RELATIONS} '
                    f'({relation["firstMeeting"].get("monthMd")})')

    table = scratch.read_json(TABLE)
    table['events'].append(row)
    scratch.write_json(TABLE, table, 2)
    templates = scratch.read_json(TEMPLATE_FILE)
    template_id = next((e['templateID'] for e in templates['events']), 'tpl.heroine_meet.v1')
    templates['events'].append(template_event(event_id, template_id, month, day.isoformat(), cast_id, cast['role_mbti'],
                                              prefix, place, beats))
    scratch.write_json(TEMPLATE_FILE, templates, 2)
    tier = relation['firstMeeting'].get('tier', 'polite')
    scratch.write_json(row['linesFile'], {
        'eventID': event_id,
        'status': 'skeleton: registered by db.tools.register; the scene draft (agentq scene-gen) and the lines are written next',
        'writer': 'db.tools.register', 'registers': {cast_id: tier}, 'scenes': []}, 1)
    rel = scratch.read_json(RELATIONS)
    holder = next(c for c in rel['casts'] if c['castID'] == cast_id)
    # event, date, tier and decisions first, the way the first four casts write it (the relation source reads `decisions`)
    old = holder['firstMeeting']
    holder['firstMeeting'] = {'event': game_id, 'date': day.isoformat(), 'tier': old.get('tier', 'polite'),
                              'decisions': old.get('decisions') or list(holder['relationDecisions']),
                              **{k: v for k, v in old.items() if k not in ('event', 'date', 'tier', 'decisions')}}
    scratch.write_json(RELATIONS, rel, 1)

    # Agent registry: the voice profile of the cast (persona digests are written by `agentq persona build`).
    profile_rel = _voice_profile(scratch, cast_id, cast['role_mbti'])
    profile = scratch.read_json(profile_rel)
    registry = scratch.read_json(AGENT_REGISTRY)
    if not any(r['castID'] == cast_id for r in registry['voice']):
        registry['voice'].append({'castID': cast_id, 'id': profile['profileID'], 'version': profile['version'], 'path': profile_rel})
    scratch.write_json(AGENT_REGISTRY, registry, 2)
    if profile.get('status') == 'draft':
        report.todo(f'voice profile {profile["profileID"]} {profile["version"]} is a draft: the generated lines are '
                    'checked against it')
    report.event = {'eventID': event_id, 'gameEventID': game_id, 'castID': cast_id, 'date': day.isoformat(),
                    'beats': [f'{prefix}.b{i}' for i in range(1, len(beats) + 1)], 'registerTier': tier}
    report.note(f'event {event_id} ({game_id}), beats {", ".join(report.event["beats"])}, {day.isoformat()} at {place}; '
                'registered as a skeleton (no scenes, no lines)')
    report.next_steps += [
        f'python3 db/tools/agentq.py scene-gen --event {event_id}   # scene draft (model run)',
        'python3 db/tools/agentq.py scenes approve <id> --write-source   # needs MIYEONSI_SEED_AUTHORITY=db-seed',
        f'write the lines of {event_id} (docs/design/scene-fill/lines/{event_id}.json), then eventsys seed-scenes, '
        'yeardb export, python3 -m db.tools.register compat, python3 -m db.tools.verify',
        f'python3 db/tools/agentq.py generate --event {game_id} --cast {cast_id}   # heroine reactions (model run)']


def _voice_profile(scratch, cast_id, mbti):
    """Repository-relative path of the voice profile the checker uses for this cast (cast override, else the type)."""
    own = f'db/voice/profiles/cast.{cast_id}.voice.json'
    if scratch.path(own).is_file():
        return own
    typed = f'db/voice/profiles/type.{mbti}.voice.json'
    if not scratch.path(typed).is_file():
        raise RegisterError(f'no voice profile for {cast_id} ({mbti}): {typed}')
    return typed

"""Relation source: one reader for each cast's relation to the player and speech-level timeline.

Data: db/voice/relations.json (schema miyeonsi.relations.v1), written by hand from Founder decisions only.
Readers: agentq packets (sceneContext.relation, base tier first in speechTiers), the voice checker context
(relation, beforeFirstMeeting), the scene and quick reports, the calculator ranges (relation), the manuscript
review gate and the collab site. Stage thresholds stay in the voice profiles; `check()` proves that the seed
cast.relation, the seed first meetings, the profile month gates and the manuscript `registers` agree with
this file, so a second copy can never drift silently.
"""
import json, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parents[3]
PATH = ROOT / 'db' / 'voice' / 'relations.json'
SCHEMA = 'miyeonsi.relations.v1'
RELATIONS = ('peer', 'senior', 'ta')
TIERS = ('polite', 'casual')
MONTH_RE = re.compile(r'^[0-9]{4}-(0[1-9]|1[0-2])$')


def _events(kind=None):
    """Event table rows (db/tools/eventsys/event_table.py): the events whose manuscript registers this file checks."""
    from ..eventsys import event_table
    return event_table.entries(kind)


class RelationGap(ValueError):
    """A cast or month the relation source does not specify (generation stops; never guessed)."""


_CACHE = {}


def load(path=None):
    path = pathlib.Path(path or PATH)
    key = (str(path), path.stat().st_mtime_ns if path.exists() else None)
    if key not in _CACHE:
        data = json.loads(path.read_text(encoding='utf-8'))
        if data.get('schema') != SCHEMA:
            raise RelationGap(f'{path.name}: schema must be {SCHEMA}')
        _CACHE.clear()
        _CACHE[key] = data
    return _CACHE[key]


def casts(path=None):
    return {row['castID']: row for row in load(path)['casts']}


def cast(cast_id, path=None):
    row = casts(path).get(cast_id)
    if row is None:
        raise RelationGap(f'relation source has no row for {cast_id} (db/voice/relations.json)')
    return row


def relation_of(cast_id, path=None):
    return cast(cast_id, path)['relation']


def relations_map(path=None):
    return {cid: row['relation'] for cid, row in casts(path).items()}


def segment(cast_id, month, path=None):
    row = cast(cast_id, path)
    found = None
    for seg in sorted(row['timeline'], key=lambda s: s['fromMonth']):
        if seg['fromMonth'] <= month:
            found = seg
    if found is None:
        raise RelationGap(f'relation source has no timeline segment for {cast_id} at {month}')
    return found


def spec(cast_id, month, before_meeting, path=None):
    """The relation block a packet, the voice checker and the reviewer read for one cast at one month."""
    row = cast(cast_id, path)
    seg = segment(cast_id, month, path)
    base = row['firstMeeting']['tier'] if before_meeting else seg['baseTier']
    return {'castID': cast_id, 'relation': row['relation'], 'relationKo': row['relationKo'],
            'month': month, 'beforeFirstMeeting': bool(before_meeting),
            'firstMeetingEvent': row['firstMeeting']['event'], 'baseTier': base,
            'casualFrom': '첫 만남 전: 해요체만' if before_meeting else seg['casualFrom'],
            'decisions': sorted(set(row['relationDecisions']) | set(seg['decisions'])
                                | (set(row['firstMeeting']['decisions']) if before_meeting else set())),
            'noteKo': seg['noteKo']}


def order_tiers(tiers, base):
    """Reachable tiers with the base tier first (the generated row's base_tier is the first packet tier)."""
    tiers = list(tiers)
    if base not in tiers:
        # Base tier unreachable at these stages (for example before the casual gate): keep the reachable order.
        return [t for t in TIERS if t in tiers]
    return [base] + [t for t in TIERS if t in tiers and t != base]


def profile_path(cast_id, mbti):
    from .profile import PROFILES_DIR
    own = PROFILES_DIR / f'cast.{cast_id}.voice.json'
    return own if own.is_file() else PROFILES_DIR / f'type.{mbti}.voice.json'


def before_meeting_for(cast_id, event_id, meetings=None, order=None):
    """True while `event_id` is at or before the event that ends the cast's first meeting (F39)."""
    if meetings is None or order is None:
        from .scene_report import first_meetings
        meetings, order = first_meetings()
    meet = meetings.get(cast_id)
    return bool(meet) and order.get(event_id, ('9999', 0)) <= order[meet['last']]


def pending_meetings():
    """{castID: game event ID} of registered heroine first-meeting events the seed does not have yet.

    `db.tools.register event` adds the event to the event table, its template and this file; the seed rows come
    later, when the scene draft is approved. Until then the first meeting is registered but unseeded: the relation
    source may name the event, and its manuscript register is the first-meeting one."""
    from .scene_report import _jsonl
    seeded = {r['event_id'] for r in _jsonl('event.jsonl')}
    return {row['castID']: row['gameEventID'] for row in _events('heroine_short') if row['gameEventID'] not in seeded}


def check(path=None):
    """Problems (list of strings): this file vs seed cast.relation, seed first meetings, profiles, manuscript."""
    from .check import tier_for
    from .profile import load_profile
    from .scene_report import first_meetings, _jsonl
    problems = []
    pending = pending_meetings()
    data = load(path)
    rows = casts(path)
    seed = {r['cast_id']: r for r in _jsonl('cast.jsonl')}
    meetings, order = first_meetings()
    for cid, row in rows.items():
        generated = row.get('status') == 'generated'
        for key in ('castID', 'speakerID', 'nameKo', 'mbti', 'relation', 'relationKo', 'relationDecisions',
                    'firstMeeting', 'timeline'):
            if key not in row:
                problems.append(f'{cid}: missing {key}')
        if row.get('relation') not in RELATIONS:
            problems.append(f'{cid}: relation must be one of {RELATIONS}')
        s = seed.get(cid)
        if s is None and generated:
            pass   # Generated prototype cast: its seed row waits for an actor layout (see relgen.py).
        elif s is None:
            problems.append(f'{cid}: not in seed cast.jsonl')
        else:
            if s.get('relation') != row['relation']:
                problems.append(f'{cid}: seed cast.relation {s.get("relation")} != relation source {row["relation"]}')
            if s.get('speaker_id') != row['speakerID'] or s.get('role_mbti') != row['mbti']:
                problems.append(f'{cid}: seed speaker/MBTI differ from the relation source')
        meet = meetings.get(cid)
        if generated and meet is None and row['firstMeeting'].get('event') is None:
            pass   # Generated prototype cast (Founder 2026-11-28): its first meeting is placed with its event later.
        elif meet is None and pending.get(cid) == row['firstMeeting'].get('event'):
            pass   # Registered first-meeting event, not seeded yet (db.tools.register event).
        elif meet is None or meet['last'] != row['firstMeeting']['event']:
            problems.append(f'{cid}: first meeting {row["firstMeeting"]["event"]} != seed '
                            f'{meet["last"] if meet else None}')
        months = [seg['fromMonth'] for seg in row['timeline']]
        if months != sorted(months) or len(set(months)) != len(months) or not all(MONTH_RE.match(m) for m in months):
            problems.append(f'{cid}: timeline fromMonth must be unique, ordered YYYY-MM')
        if generated and not profile_path(cid, row['mbti']).is_file():
            # The type's voice profile is not written yet (a gap listed in openQuestions). Timeline checks wait for it.
            continue
        profile = load_profile(profile_path(cid, row['mbti']))
        for seg in row['timeline']:
            if seg['baseTier'] not in TIERS:
                problems.append(f'{cid} {seg["fromMonth"]}: baseTier must be polite or casual')
                continue
            reachable = {tier_for(profile, row['relation'], st, seg['fromMonth']) for st in (0, 20, 40, 60, 80)}
            # A segment whose base is casual must be reachable as casual by the profile at that month; a polite
            # base is always reachable (the polite variant of a mixed month).
            if seg['baseTier'] == 'casual' and 'casual' not in reachable:
                problems.append(f'{cid} {seg["fromMonth"]}: baseTier casual is not reachable by the voice profile')
    for event in _events():
        month, name = event['monthKey'], event['eventID']
        doc = json.loads((ROOT / event['linesFile']).read_text(encoding='utf-8'))
        for cid, tier in doc['registers'].items():
            if cid not in rows:
                problems.append(f'{name}: register for {cid} has no relation row')
                continue
            before = before_meeting_for(cid, event['gameEventID'], meetings, order) or pending.get(cid) == event['gameEventID']
            want = spec(cid, month, before, path)['baseTier']
            if tier != want:
                problems.append(f'{name}: register {cid}={tier} but the relation source says {want}')
    return problems


def table(path=None):
    """Resolved timeline per cast for display (`python3 -m db.tools.voice relations`)."""
    from .scene_report import first_meetings
    meetings, order = first_meetings()
    out = []
    for cid, row in casts(path).items():
        for event in _events('common_slots'):
            sp = spec(cid, event['monthKey'], before_meeting_for(cid, event['gameEventID'], meetings, order), path)
            out.append(sp)
    return out

"""Relation source: one reader for each cast's relation to the player and speech-level timeline.

Data: db/voice/relations.json (schema miyeonsi.relations.v1), written by hand from Founder decisions only.
Readers: agentq packets (sceneContext.relation, base tier first in speechTiers), the voice checker context
(relation, beforeFirstMeeting), the scene and quick reports, the calculator ranges (relation), the manuscript
review gate and the collab site. Stage thresholds stay in the voice profiles; `check()` proves that the seed
cast.relation, the seed first meetings, the profile month gates and the manuscript `registers` agree with
this file, so a second copy can never drift silently.

F134 relationship table (generation-frame PR 1): `spec()` also serves `relationStages`, the five relationship names
of the seed table stage_meaning.relation_ko (the same rows for every heroine), and `currentRelation` (F151: stage 0
before the first meeting, whatever the score). It is a relationship feeling, not a speech-level rule: the speech
tiers above (F33-F43) do not read it. A senior/TA heroine gets no fixed sentence; her relation kind (`relation`) is
the only data, and her heroine x event call writes `relationRead` (a later PR).
"""
import csv, io, json, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parents[3]
PATH = ROOT / 'db' / 'voice' / 'relations.json'
SCHEMA = 'miyeonsi.relations.v1'
RELATIONS = ('peer', 'senior', 'ta')
TIERS = ('polite', 'casual')
MONTH_RE = re.compile(r'^[0-9]{4}-(0[1-9]|1[0-2])$')
SEED_DIR = ROOT / 'db' / 'seed'
STAGE_TABLE = 'stage_meaning.jsonl'          # seed table that holds the F134 names (column relation_ko)
STAGES = (0, 20, 40, 60, 80)
STAGES_CSV = ROOT / 'docs' / 'design' / 'event-system' / 'data' / 'stages.csv'   # design ledger (EV37)
STAGES_CSV_COLUMN = 'relation_ko'
# Keys spec() gained with the F134 table. The packets whose prompts predate it (heroine_reaction v5/v7 generation,
# the manuscript gate and editor reading v7, the scene draft) keep the relation block they had, so their input
# hashes and the line-graph cache do not move; line context v10 (generation-frame PR 4) reads the full spec().
F134_KEYS = ('relationStages', 'currentRelation')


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


_STAGE_CACHE = {}


def relation_stages(seed_dir=None):
    """The F134 relationship table: five rows, the same for every heroine, from the seed stage_meaning.relation_ko.

    [{'stage', 'minAffection', 'maxAffection', 'relationKo'}] in stage order. The seed is the only copy (stages.csv
    is regenerated from it, EV37); a missing or blank row is a RelationGap, never a guessed name."""
    path = pathlib.Path(seed_dir or SEED_DIR) / STAGE_TABLE
    key = (str(path), path.stat().st_mtime_ns if path.exists() else None)
    if key not in _STAGE_CACHE:
        if not path.is_file():
            raise RelationGap(f'relationship table missing: {path.name} (seed format 16, migration 015)')
        rows = {}
        for line in path.read_text(encoding='utf-8').splitlines():
            if line.strip():
                row = json.loads(line)
                rows[row['stage']] = row
        out = []
        for i, stage in enumerate(STAGES):
            name = (rows.get(stage) or {}).get('relation_ko')
            if not isinstance(name, str) or not name.strip():
                raise RelationGap(f'relationship table has no relation_ko for stage {stage} ({path.name})')
            top = STAGES[i + 1] - 1 if i + 1 < len(STAGES) else 100
            out.append({'stage': stage, 'minAffection': stage, 'maxAffection': top, 'relationKo': name})
        _STAGE_CACHE.clear()
        _STAGE_CACHE[key] = out
    return [dict(r) for r in _STAGE_CACHE[key]]


def relation_at(affection, before_meeting=False, seed_dir=None):
    """The F134 row for an affection score (0-100; a stage number is a score too): the highest stage at or below it.

    Before the heroine's first meeting it is the stage-0 row whatever the score (F151): a starting affection of 20-40
    from the affinity table must not make a stranger an 「편한 친구」. Without a score after the meeting there is no
    single current relation (it depends on the beat's stage), so the answer is None."""
    if affection is not None and (type(affection) is not int or not 0 <= affection <= 100):
        raise ValueError(f'affection must be an integer 0-100, got {affection!r}')
    rows = relation_stages(seed_dir)
    if before_meeting:
        return rows[0]
    if affection is None:
        return None
    return [r for r in rows if r['minAffection'] <= affection][-1]


def spec(cast_id, month, before_meeting, path=None, affection=None):
    """The relation block a packet, the voice checker and the reviewer read for one cast at one month.

    `relationStages` is the F134 table (the same for everyone); `currentRelation` is relation_at(affection,
    before_meeting). Neither changes the speech tiers (`baseTier`, `casualFrom`)."""
    row = cast(cast_id, path)
    seg = segment(cast_id, month, path)
    base = row['firstMeeting']['tier'] if before_meeting else seg['baseTier']
    return {'castID': cast_id, 'relation': row['relation'], 'relationKo': row['relationKo'],
            'month': month, 'beforeFirstMeeting': bool(before_meeting),
            'firstMeetingEvent': row['firstMeeting']['event'], 'baseTier': base,
            'casualFrom': '첫 만남 전: 해요체만' if before_meeting else seg['casualFrom'],
            'decisions': sorted(set(row['relationDecisions']) | set(seg['decisions'])
                                | (set(row['firstMeeting']['decisions']) if before_meeting else set())),
            'noteKo': seg['noteKo'],
            'relationStages': relation_stages(),
            'currentRelation': relation_at(affection, before_meeting)}


def without_relation_table(block):
    """spec() as the packets made before the F134 table see it (F134_KEYS left out)."""
    return {k: v for k, v in block.items() if k not in F134_KEYS}


def stages_csv_text(csv_path=None, seed_dir=None):
    """stages.csv with its relation_ko column written from the seed (EV37: values in the seed are canonical there and
    the ledger CSV is regenerated). The other columns are design-ledger notes the seed does not hold yet; they keep
    their bytes. The column goes right after max_affection when it is missing."""
    path = pathlib.Path(csv_path or STAGES_CSV)
    names = {r['stage']: r['relationKo'] for r in relation_stages(seed_dir)}
    rows = list(csv.reader(io.StringIO(path.read_text(encoding='utf-8-sig'), newline='')))
    header, body = rows[0], rows[1:]
    if STAGES_CSV_COLUMN not in header:
        at = header.index('max_affection') + 1
        header.insert(at, STAGES_CSV_COLUMN)
        body = [r[:at] + [''] + r[at:] for r in body]
    col, stage_col = header.index(STAGES_CSV_COLUMN), header.index('stage')
    for r in body:
        stage = int(r[stage_col])
        if stage not in names:
            raise RelationGap(f'stages.csv stage {stage} is not in the relationship table')
        r[col] = names[stage]
    buf = io.StringIO(newline='')
    csv.writer(buf).writerows([header] + body)
    return '\ufeff' + buf.getvalue()


def write_stages_csv(csv_path=None, seed_dir=None):
    path = pathlib.Path(csv_path or STAGES_CSV)
    path.write_bytes(stages_csv_text(path, seed_dir).encode('utf-8'))
    return path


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
    try:
        relation_stages()
        if STAGES_CSV.read_bytes() != stages_csv_text().encode('utf-8'):
            problems.append('stages.csv relation_ko differs from the seed stage_meaning.relation_ko '
                            '(run python3 -m db.tools.voice relations --stages-csv)')
    except RelationGap as e:
        problems.append(str(e))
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

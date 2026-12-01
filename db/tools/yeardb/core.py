"""Seed load/export and year.json round-trip."""
import datetime, json, pathlib, sqlite3, sys
from .errors import CliError, ExportError
from . import assets as assetsmod
from . import names as namesmod
from . import paths
from .tokens import TOKEN_FIELDS, find_leftover_export_token, find_unexpanded_slot, resolve_text
if str(paths.TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(paths.TOOLS_DIR))
from voice.tiers import profile_for_cast, runtime_speech_tiers
from voice.scene_report import RELATION

SCHEMA = paths.SCHEMA
GAME_SCOPE = 'phase3.one-route.annual-development'  # the game's annual catalog (format 5 export, runtime compile)


def format5_ready(year):
    """Format 5 is written for the game's annual catalog once the seed registers the runtime speech-tier
    flags (the 2026-11-26 format-5 seed). Older seeds (frozen migration fixtures) export year + actors only."""
    flags = set(year.get('relationshipFlags') or ())
    return year.get('scope') == GAME_SCOPE and {'tier.casual', 'tier.close'} <= flags
SEED = paths.SEED
PENDING = paths.PENDING
RUNTIME = paths.RUNTIME
YEAR = paths.YEAR
DB_DIR = paths.DB_DIR
REPO = paths.REPO
SEED_FORMAT_CURRENT = paths.SEED_FORMAT_CURRENT

CONTENT_TABLES = [
    'seed_meta',
    'mbti_type', 'personality_pole', 'emotion',
    'registry_import', 'situation_tag', 'option_intent', 'type_trap',
    'scene', 'speaker', 'world_flag', 'relationship_flag', 'clue',
    'catalog_meta', 'ruleset', 'ruleset_identity_clue', 'ruleset_identity_flag', 'rule_pole_affection',
    'rule_event_outcome', 'rule_dropout', 'rule_quick_ending', 'rule_reaction_speaker',
    'mbti_affinity', 'initial_profile', 'initial_profile_affection',
    'member', 'member_name', 'cast', 'cast_member_assignment', 'cast_name_override', 'expression_stage',
    'asset', 'asset_revision', 'cast_asset', 'actor_layout', 'retired_id',
    'cast_info_reveal', 'route', 'route_milestone', 'calendar_entry', 'calendar_slot', 'event',
    'template_beat',
    'event_prerequisite', 'event_cast_binding', 'choice', 'choice_option',
    'beat_option_authored', 'beat_option_memory', 'emotion_override',
    'condition', 'event_line', 'line_variant', 'event_callback', 'effect',
    'event_open_alt', 'event_presence_rule', 'event_slot_candidate',
    'relationship_checkpoint', 'event_outcome_line', 'event_memory_flag',
    'ladder_template', 'ladder_rung',
    'emotion_line', 'memory_line', 'emotion_shift_line', 'stage_tail_line', 'stage_meaning',
    'boundary', 'boundary_route', 'ending',
    'content_provenance', 'event_card', 'option_card',
    'location', 'quest', 'item', 'memory_fragment',
]
STAGES = (0, 20, 40, 60, 80)


def variant_registry():
    """The variant-key registry (db/tools/agentq/variants.py, F157): one list of axes for every reader."""
    try:
        from ..agentq import variants      # imported as db.tools.yeardb
    except ImportError:
        import agentq.variants as variants  # imported as yeardb with db/tools on sys.path
    return variants


def variant_order(key):
    """Sort key of a variant key: fewer axes first, then registry order (stable export order)."""
    axes = variant_registry().parse(key)
    names = variant_registry().AXIS_NAMES
    return (len(axes), [names.index(name) for name in axes], [axes[name] for name in axes])
EMOTION_IDS = ('sulk', 'jealousy', 'hurt', 'disappointment', 'wariness', 'flutter', 'moved')
PENDING_THREE_VIEW = 'v_check_affection_choice_three'

AFFECTION_DELTAS = [-5, 0, 5]
BOND_DELTAS = [-10, -5, 0, 5, 10]
REASON_VARIANTS = ['no_eligible_routes', 'explicit_decline']
POLES = [('E', 'EI', 'I'), ('I', 'EI', 'E'), ('S', 'SN', 'N'), ('N', 'SN', 'S'),
         ('T', 'TF', 'F'), ('F', 'TF', 'T'), ('J', 'JP', 'P'), ('P', 'JP', 'J')]

ORDER = {
    'top': ['scope', 'versions', 'manifest', 'rules', 'initialProfiles', 'mbtiTypes', 'members', 'casts', 'routes',
            'calendarEntries', 'boundaries', 'events', 'endings', 'speakers', 'scenes', 'worldFlags',
            'relationshipFlags', 'clues'],
    'manifest': ['initialStateProfile', 'enabledRoutes', 'enabledEvents', 'contentStatus', 'officialEndingsComplete',
                 'productionActivated', 'developmentRuntimeEnabled', 'productionRuleApproval', 'sourceSHA256',
                 'independentNarrativeQA'],
    'rules': ['candidateThreshold', 'candidateComparison', 'candidateComparisonsUnderReview', 'approvalStatus',
              'endingPolicy', 'activityBudget', 'affectionDeltas', 'bondDeltas', 'identityRequiredClues',
              'identityPrerequisiteFlags', 'commonCloseEndingID', 'eventOutcome', 'dropout', 'quickEnding',
              'reactionSpeakers'],
    'event': ['id', 'title', 'type', 'gameCastID', 'effectTargets', 'activeCastIDs', 'repeatPolicy', 'scene',
              'entryNodeID', 'completionNodeID', 'lines', 'after', 'purpose', 'beatContract', 'reads', 'onComplete',
              'availability', 'activityCost', 'returnPoint', 'saveBoundary', 'completionContract', 'status',
              'sourceIDs', 'knowledgeDisclosure', 'callbacks', 'endingID', 'minimumDialogueLines', 'reasonVariants',
              'bindingContract', 'choice', 'beatChain', 'presentationContract', 'requiredReasonVariants', 'reasonVariantLines',
              'entryVariantContract', 'displayOrder', 'stageBinding', 'activity'],
    'option': ['id', 'text', 'displayOrder', 'requires', 'effects', 'responseContract', 'response', 'nextContract',
               'visibleWhen', 'enabledWhen', 'effectApplication', 'authoredDialogueStatus', 'textKey'],
    'condition': ['kind', 'scope', 'characterConfigID', 'parameter', 'gameCastID', 'id', 'value', 'condition',
                  'conditions'],
}
EVENT_TYPED = {'id', 'title', 'type', 'gameCastID', 'effectTargets', 'activeCastIDs', 'repeatPolicy', 'scene',
               'lines', 'after', 'purpose', 'onComplete', 'availability', 'callbacks', 'choice', 'displayOrder',
               'activity', 'reasonVariantLines'}
OPTION_TYPED = {'id', 'text', 'displayOrder', 'requires', 'effects', 'responseContract', 'response',
                'visibleWhen', 'enabledWhen', 'textKey'}

TOKEN_PK = {
    'event_line': 'line_id',
    'line_variant': 'line_id',
    'choice_option': 'option_id',
    'choice': 'choice_id',
    'event': 'event_id',
    'event_callback': 'callback_id',
}
ALLOWED_DELTA_SET = {-5, 0, 5}
PUBLISHED_ALLOWED_DELTAS = {
    'sulk': [-5],
    'jealousy': [0],
    'hurt': [-5],
    'disappointment': [0],
    'wariness': [-5, 0, 5],
    'flutter': [5],
    'moved': [5],
}


def ordered(obj, template):
    out = {k: obj[k] for k in template if k in obj}
    out.update((k, v) for k, v in obj.items() if k not in out)
    return out


def b(v):
    return None if v is None else int(bool(v))


def jtext(v):
    return json.dumps(v, ensure_ascii=False, separators=(',', ':'))


def _days(a, b_):
    return (datetime.date.fromisoformat(b_) - datetime.date.fromisoformat(a)).days


def schema_format_version(schema_path=None):
    path = pathlib.Path(schema_path) if schema_path else SCHEMA
    first = path.read_text(encoding='utf-8').splitlines()[0]
    prefix = '-- seed_format_version:'
    if not first.startswith(prefix):
        raise CliError('S001', f'seed format 1, schema expects {SEED_FORMAT_CURRENT}; run db/tools/migrate.py')
    return int(first.split(':', 1)[1].strip())


def seed_format_version(seed_dir=SEED):
    path = pathlib.Path(seed_dir) / 'seed_meta.jsonl'
    if not path.exists():
        return 1
    rows = []
    for n, raw in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
        if not raw.strip():
            continue
        rows.append(json.loads(raw))
    if len(rows) != 1 or rows[0].get('id') != 1 or 'seed_format_version' not in rows[0]:
        raise CliError('S001', f'seed format 1, schema expects {SEED_FORMAT_CURRENT}; run db/tools/migrate.py')
    return int(rows[0]['seed_format_version'])


def check_tool_versions():
    py = sys.version_info
    if (py.major, py.minor, py.micro) < paths.PYTHON_MIN:
        raise CliError(
            'V001',
            f'Python 3.12+ required; found {py.major}.{py.minor}.{py.micro}',
        )
    sq = sqlite3.sqlite_version_info
    if sq < paths.SQLITE_MIN:
        raise CliError(
            'V002',
            f'SQLite 3.45+ required; found {sq[0]}.{sq[1]}.{sq[2]}',
        )


def assert_seed_matches_schema(seed_dir=SEED):
    n = seed_format_version(seed_dir)
    m = schema_format_version()
    if n != m:
        raise CliError('S001', f'seed format {n}, schema expects {m}; run db/tools/migrate.py')


def year_to_rows(_d):
    raise ExportError('import is retired after seed format 5; use db/tools/migrate.py')


def _columns(conn, table):
    return [r[1] for r in conn.execute(f'PRAGMA table_info("{table}")')]


def _pk(conn, table):
    cols = sorted((r[5], r[1]) for r in conn.execute(f'PRAGMA table_info("{table}")') if r[5])
    return [c for _, c in cols]


def new_db(path=':memory:', schema_path=None):
    conn = sqlite3.connect(path)
    conn.execute('PRAGMA foreign_keys=ON')
    conn.executescript((schema_path or SCHEMA).read_text())
    return conn


def write_seed(rows, seed_dir=SEED):
    conn = new_db()
    try:
        _write_seed(conn, rows, seed_dir)
    finally:
        conn.close()


def _write_seed(conn, rows, seed_dir):
    seed_dir = pathlib.Path(seed_dir)
    seed_dir.mkdir(parents=True, exist_ok=True)
    for old in seed_dir.glob('*.jsonl'):
        old.unlink()
    for table in CONTENT_TABLES:
        if table not in rows:
            continue
        cols, pk = _columns(conn, table), _pk(conn, table)
        ordered_rows = sorted(rows[table], key=lambda r: tuple((r.get(c) is None, r.get(c)) for c in pk))
        with open(seed_dir / f'{table}.jsonl', 'w', encoding='utf-8') as fh:
            for r in ordered_rows:
                extra = set(r) - set(cols)
                if extra:
                    raise ExportError(f'{table}: unknown columns {extra}')
                fh.write(json.dumps({c: r.get(c) for c in cols}, ensure_ascii=False, separators=(',', ':')) + '\n')


def load_seed(conn, seed_dir=SEED):
    seed_dir = pathlib.Path(seed_dir)
    files = {p.stem: p for p in seed_dir.glob('*.jsonl')}
    unknown = set(files) - set(CONTENT_TABLES)
    if unknown:
        raise ExportError('Seed files for unknown tables: ' + ', '.join(sorted(unknown)))
    conn.execute('PRAGMA defer_foreign_keys=ON')
    conn.execute('BEGIN')
    try:
        for table in CONTENT_TABLES:
            if table not in files:
                continue
            cols = _columns(conn, table)
            token_fields = [field for tname, field in TOKEN_FIELDS if tname == table]
            pk_col = TOKEN_PK.get(table)
            for n, raw in enumerate(files[table].read_text(encoding='utf-8').splitlines(), 1):
                r = json.loads(raw)
                if set(r) != set(cols):
                    raise ExportError(f'{table}.jsonl:{n}: columns differ from schema')
                for field in token_fields:
                    val = r.get(field)
                    if not isinstance(val, str) or not val:
                        continue
                    hit = find_unexpanded_slot(val)
                    if hit:
                        payload, start = hit
                        pk = r.get(pk_col)
                        raise CliError(
                            'T002',
                            f'unexpanded slot token at {table}:{pk}:{field}:{start}: {payload}',
                        )
                vals = [jtext(r[c]) if c.endswith('_json') else r[c] for c in cols]
                try:
                    conn.execute(
                        f'INSERT INTO "{table}" ({",".join(cols)}) VALUES ({",".join("?" * len(cols))})',
                        vals,
                    )
                except sqlite3.Error as e:
                    raise ExportError(f'{table}.jsonl:{n}: {e}') from e
        bad = conn.execute('PRAGMA foreign_key_check').fetchall()
        if bad:
            conn.rollback()
            detail = ', '.join(f'{t} row {rowid} -> {parent}' for t, rowid, parent, _ in bad[:5])
            raise ExportError(f'Foreign key check failed: {detail}')
        check_emotion_allowed_deltas(conn)
        check_line_variants(conn)
        try:
            conn.commit()
        except sqlite3.Error as e:
            raise ExportError(f'Foreign key check failed at commit: {e}') from e
    except (CliError, ExportError):
        conn.rollback()
        raise
    return conn


def build(path=':memory:', seed_dir=SEED):
    check_tool_versions()
    assert_seed_matches_schema(seed_dir)
    if path != ':memory:':
        pathlib.Path(path).unlink(missing_ok=True)
    conn = new_db(path)
    try:
        return load_seed(conn, seed_dir)
    except BaseException:
        conn.close()
        raise


def _rows(conn, sql, *args):
    conn.row_factory = sqlite3.Row
    return [dict(r) for r in conn.execute(sql, args)]


def _pending_three_ids(pending):
    return set((pending.get(PENDING_THREE_VIEW) or {}).get('eventIDs', []))


def check_f16_export(conn, pending=None):
    """F160–F169. First view in code order, then lexicographic ID, raises CliError."""
    pending = pending or {}
    skip_events = _pending_three_ids(pending)

    row = conn.execute(
        'SELECT source, row_id, flag_id FROM v_f160_not_ready_ref ORDER BY source, row_id, flag_id',
    ).fetchone()
    if row:
        raise CliError(
            'F160',
            f'not-ready relationship flag referenced by {row[0]} {row[1]}: {row[2]}',
        )

    for event_id, beat_id, n in conn.execute(
        'SELECT event_id, beat_id, n FROM v_f161_beat_option_count ORDER BY beat_id, event_id',
    ):
        if isinstance(beat_id, str) and beat_id.endswith('.b0'):
            continue
        if event_id in skip_events:
            continue
        raise CliError('F161', f'beat {beat_id} has {n} options (expected 3)')

    row = conn.execute(
        'SELECT event_id, beat_id, n FROM v_f162_memory_reads ORDER BY beat_id, event_id',
    ).fetchone()
    if row:
        raise CliError('F162', f'beat {row[1]} reads {row[2]} memories (maximum 2)')

    row = conn.execute(
        'SELECT event_id, n FROM v_f163_memory_writes ORDER BY event_id',
    ).fetchone()
    if row:
        raise CliError('F163', f'event {row[0]} writes {row[1]} memories (maximum 3)')

    presence_n = conn.execute('SELECT count(*) FROM event_presence_rule').fetchone()[0]
    if presence_n:
        row = conn.execute(
            'SELECT event_id, beat_id, option_id FROM v_f164_positive_without_focus '
            'ORDER BY event_id, beat_id, option_id',
        ).fetchone()
        if row:
            raise CliError(
                'F164',
                f'next_if_positive requires one @focus cast: {row[0]}/{row[1]}/{row[2]}',
            )

    row = conn.execute(
        'SELECT effect_id, relationship_flag_id FROM v_f165_irreversible_flag_write '
        'ORDER BY effect_id, relationship_flag_id',
    ).fetchone()
    if row:
        raise CliError(
            'F165',
            f'irreversible flag cannot be cleared: effect {row[0]} {row[1]}',
        )

    row = conn.execute(
        """
        SELECT relationship_flag_id FROM (
          SELECT relationship_flag_id FROM beat_option_memory
           WHERE relationship_flag_id NOT GLOB 'mem.*'
          UNION
          SELECT relationship_flag_id FROM event_memory_flag
           WHERE relationship_flag_id NOT GLOB 'mem.*'
        ) ORDER BY relationship_flag_id
        """,
    ).fetchone()
    if row:
        raise CliError('F167', f'memory flag is not mem.*: {row[0]}')

    # Variant lines (generation frame PR 6, F157): a valid key, a base reaction line to fold into, and the stage
    # axis only on a stage beat. More than one stage beat per event is allowed (design 17 row 6).
    split_beats = {r[0] for r in conn.execute('SELECT beat_id FROM template_beat WHERE stage_split=1')}
    registry = variant_registry()
    for line_id, option_id, cast_id, key, beat_id in conn.execute(
        "SELECT l.line_id, l.option_id, l.reaction_cast_id, l.variant_key, o.beat_id FROM event_line l "
        "JOIN choice_option o ON o.option_id = l.option_id WHERE l.variant_key <> '' ORDER BY l.line_id",
    ).fetchall():
        try:
            axes = registry.parse(key)
        except Exception as exc:
            raise CliError('F169', f'variant line {line_id}: {getattr(exc, "message", exc)}') from None
        if not conn.execute(
            "SELECT 1 FROM event_line WHERE option_id=? AND reaction_cast_id=? AND variant_key=''",
            (option_id, cast_id),
        ).fetchone():
            raise CliError('F169', f'variant line {line_id}: no base reaction line for {option_id} {cast_id}')
        if 'stage' in axes and beat_id not in split_beats:
            raise CliError('F168', f'stage variant outside a stage beat: {line_id}')

    warnings = []
    for beat_id, event_id in conn.execute(
        'SELECT beat_id, event_id FROM template_beat WHERE stage_split=1 ORDER BY beat_id',
    ).fetchall():
        undrafted = False
        for (option_id,) in conn.execute(
            'SELECT option_id FROM choice_option WHERE event_id=? AND beat_id=? ORDER BY option_id',
            (event_id, beat_id),
        ):
            per_cast = {}
            for cast_id, stage in conn.execute(
                "SELECT reaction_cast_id, stage FROM event_line WHERE event_id=? AND section='response' AND "
                "option_id=? AND reaction_cast_id IS NOT NULL", (event_id, option_id),
            ):
                stages = per_cast.setdefault(cast_id, set())
                if stage is not None:
                    stages.add(stage)
            for cast_id, present in sorted(per_cast.items()):
                if not present:
                    # Stage beat whose stage variants are not written yet (EV30/EV31): the base line plays for every
                    # stage. A content to-do, not a broken split (followups 2026-11-26).
                    undrafted = True
                    continue
                # The base line stands for the lowest stage the cell reaches (design 9.1); the keyed stages above it
                # must not skip a 20-step stage.
                lo, hi = min(present), max(present)
                if any(s not in present for s in STAGES if lo <= s <= hi):
                    raise CliError('F168', f'split response missing interior 20-step stage: {beat_id} {cast_id}')
        if undrafted:
            warnings.append(('F168', beat_id, f'stage beat {beat_id}: stage variants not drafted (stage-neutral responses)'))
    return warnings


def check_emotion_allowed_deltas(conn):
    """allowed_deltas must be a JSON array whose members are a subset of {-5,0,5}."""
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if 'emotion' not in tables:
        return
    cols = {r[1] for r in conn.execute('PRAGMA table_info(emotion)')}
    if 'allowed_deltas' not in cols:
        return
    for emotion_id, raw in conn.execute(
        'SELECT emotion_id, allowed_deltas FROM emotion ORDER BY emotion_id',
    ):
        try:
            arr = json.loads(raw)
        except (TypeError, json.JSONDecodeError) as e:
            raise ExportError(f'emotion {emotion_id}: allowed_deltas is not valid JSON') from e
        if not isinstance(arr, list) or any(type(x) is not int or x not in ALLOWED_DELTA_SET for x in arr):
            raise ExportError(f'emotion {emotion_id}: allowed_deltas is not a subset of [-5,0,5]')


def check_line_variants(conn):
    """V003 then V001 then V002. First error only."""
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    needed = {'event_line', 'stage_tail_line', 'emotion_shift_line', 'line_variant'}
    if not needed.issubset(tables):
        return
    counts = {}
    bases = {}
    for table in ('event_line', 'emotion_shift_line', 'stage_tail_line'):
        for line_id, base_tier in conn.execute(f'SELECT line_id, base_tier FROM "{table}"'):
            counts[line_id] = counts.get(line_id, 0) + 1
            bases[line_id] = base_tier
    for line_id in sorted(lid for lid, n in counts.items() if n > 1):
        raise CliError('L003', f'duplicate line ID across line tables: {line_id}')
    variants = list(conn.execute(
        'SELECT line_id, speech_tier FROM line_variant ORDER BY line_id, speech_tier',
    ))
    for line_id, _tier in variants:
        if counts.get(line_id, 0) != 1:
            raise CliError('L001', f'variant line has no unique parent: {line_id}')
    for line_id, tier in variants:
        base = bases.get(line_id)
        if base is None or base == tier:
            raise CliError('L002', f'invalid variant tier for base line: {line_id}/{tier}')


PENDING_PRESENT_ROLES = 'present_roles_unresolved'
DERIVED_ROLES = ('@focus',)


def resolve_present_roles(conn, event_id, beat_id, roles):
    """Resolve a beat's authored `present` roles (scene-fill `presentRoles`).

    A slot role (`@main`, `@a`, ...) resolves to its event_slot_candidate casts at export time. A derived
    role resolves at run time from an earlier choice: `@focus` is the heroine favored by the option chosen
    at the focus beat (template_beat.focus_from_beat_id, else the previous beat of the event; the same
    rule as the trap-slot check in rules.py). Returns (activeCastByChoice rows, unresolved roles)."""
    slots = {}
    for slot, cid in conn.execute('SELECT slot, cast_id FROM event_slot_candidate WHERE event_id=? '
                                  'ORDER BY priority, cast_id', (event_id,)):
        slots.setdefault(slot, []).append(cid)
    by_choice, unresolved = [], []
    for role in roles:
        if role in slots:
            continue
        if role not in DERIVED_ROLES:
            unresolved.append(role)
            continue
        row = conn.execute('SELECT focus_from_beat_id, order_key FROM template_beat WHERE beat_id=?', (beat_id,)).fetchone()
        source = row[0] if row and row[0] else None
        if source is None and row:
            prev = conn.execute('SELECT beat_id FROM template_beat WHERE event_id=? AND order_key<? '
                                'ORDER BY order_key DESC LIMIT 1', (event_id, row[1])).fetchone()
            source = prev[0] if prev else None
        found = [{'optionID': option_id, 'castIDs': list(slots[favored])}
                 for option_id, favored in conn.execute(
                     'SELECT option_id, favors_slot FROM choice_option WHERE event_id=? AND beat_id=? '
                     'AND favors_slot IS NOT NULL ORDER BY display_order, option_id', (event_id, source or ''))
                 if favored in slots]
        if found:
            by_choice.extend(found)
        else:
            unresolved.append(role)
    return by_choice, unresolved


def check_present_roles(conn, pending):
    """Every authored scene `present` role reaches the stage: a slot cast, or a role the runtime resolves
    from an earlier choice. A deliberate deferral is listed in the pending file with a reason; a listed
    entry that resolves again is stale and fails too (same pattern as the rule views)."""
    listed = {(row['beatID'], row['role']): row for row in (pending.get(PENDING_PRESENT_ROLES) or {}).get('entries', [])}
    problems, found = [], set()
    for beat_id, event_id, extra in conn.execute(
            'SELECT beat_id, event_id, extra_json FROM template_beat ORDER BY event_id, order_key, beat_id'):
        extra = json.loads(extra or 'null')
        if isinstance(extra, str):  # older seed formats store extra_json as an encoded string
            extra = json.loads(extra)
        roles = (extra.get('presentRoles') if isinstance(extra, dict) else None) or []
        for role in resolve_present_roles(conn, event_id, beat_id, roles)[1]:
            found.add((beat_id, role))
            if (beat_id, role) not in listed:
                problems.append(f'{PENDING_PRESENT_ROLES}: {beat_id} present role {role} resolves to no cast')
    for key, row in sorted(listed.items()):
        if not str(row.get('reason') or '').strip():
            problems.append(f'{PENDING_PRESENT_ROLES}: {key[0]} {key[1]} is listed without a reason')
        if key not in found:
            problems.append(f'{PENDING_PRESENT_ROLES}: {key[0]} {key[1]} resolves now; remove it from the pending file')
    return problems


def check_rules(conn):
    """Export gate: FK check, rule views, and the pending-exception list must agree."""
    import yeardb as yd
    pending_path = pathlib.Path(yd.PENDING)
    fk = conn.execute('PRAGMA foreign_key_check').fetchall()
    if fk:
        raise ExportError(f'Foreign key violations: {fk[:5]}')
    quick = conn.execute("SELECT ending_id, cast_id, event_id FROM ending WHERE kind='quick' ORDER BY sort_order").fetchall()
    quick_rule = conn.execute('SELECT min_affection FROM rule_quick_ending WHERE id=1').fetchone()
    if quick and quick_rule is None:
        raise ExportError('Quick endings require rule_quick_ending')
    seen_quick_casts = set()
    for ending_id, cast_id, event_id in quick:
        if cast_id in seen_quick_casts:
            raise ExportError(f'Duplicate quick ending cast: {cast_id}')
        seen_quick_casts.add(cast_id)
        if conn.execute('SELECT 1 FROM route WHERE cast_id=? AND runtime_enabled=1', (cast_id,)).fetchone():
            raise ExportError(f'Quick ending cast owns runtime route: {cast_id}')
        event = conn.execute('SELECT type, cast_id FROM event WHERE event_id=?', (event_id,)).fetchone()
        if event is None or tuple(event) != ('ending', cast_id):
            raise ExportError(f'Quick ending event mismatch: {ending_id}')
    check_emotion_allowed_deltas(conn)
    check_line_variants(conn)
    pending = json.loads(pending_path.read_text(encoding='utf-8')) if pending_path.exists() else {}
    problems = []
    for view in ('v_check_affection_choice_three', 'v_check_personality_choice_shape'):
        found = {r[0] for r in conn.execute(f'SELECT event_id FROM {view}')}
        allowed = set(pending.get(view, {}).get('eventIDs', []))
        for x in sorted(found - allowed):
            problems.append(f'{view}: {x} violates the rule')
        for x in sorted(allowed - found):
            problems.append(f'{view}: {x} is fixed; remove it from {pending_path.name}')
    problems.extend(check_present_roles(conn, pending))
    # Generation-frame cards (F152): approved event/option cards are production-only, but a broken card must not sit
    # in the seed. Contract, values, hash binding and feel/ruleDelta direction fail; a stale skeleton only warns.
    from . import cards as cardsmod
    card_problems, card_warnings = cardsmod.check_seed_cards(conn)
    problems.extend(card_problems)
    if problems:
        raise ExportError('Rule check failed:\n  ' + '\n  '.join(problems))
    f16_warnings = check_f16_export(conn, pending)
    from . import rules as rulesmod
    return f16_warnings + (rulesmod.check_f23_traps(conn) or []) + card_warnings


def _resolve_field(value, names, table, pk, field):
    return resolve_text(value, names, loc=(table, pk, field))


def db_to_year(conn):
    q = lambda sql, *a: _rows(conn, sql, *a)
    one = lambda sql, *a: q(sql, *a)[0]
    meta, rules = one('SELECT * FROM catalog_meta'), one('SELECT * FROM ruleset')
    names, current = namesmod.names_by_cast(conn)
    exported = [r['cast_id'] for r in q('SELECT * FROM "cast" ORDER BY display_order')]
    namesmod.require_exported_cast_names(conn, exported)

    def R(table, row, field):
        pk = row.get(TOKEN_PK.get(table, 'id'))
        return _resolve_field(row.get(field), names, table, pk, field)

    conds = {r['condition_id']: r for r in q('SELECT * FROM condition')}
    kids = {}
    for r in sorted(conds.values(), key=lambda r: r['seq']):
        kids.setdefault(r['parent_id'], []).append(r['condition_id'])

    def cond(cid):
        if cid is None:
            return None
        r = conds[cid]
        k = r['kind']
        o = {'kind': k}
        if k == 'flag':
            o['scope'] = r['scope']
            if r['scope'] == 'relationship':
                o['gameCastID'] = r['cast_id']
            o['id'] = r['world_flag_id'] or r['relationship_flag_id']
        elif k in ('clue', 'completedEvent', 'choiceMade'):
            o['id'] = r['clue_id'] or r['event_id'] or r['option_id']
        elif k == 'affectionAtLeast':
            o['gameCastID'] = r['cast_id']
            o['value'] = r['int_value']
        elif k == 'bondAtLeast':
            o['value'] = r['int_value']
        elif k == 'eventOutcome':
            o.update(gameCastID=r['cast_id'], outcome=r['text_value'])
        elif k in ('endingReason', 'personality'):
            if k == 'personality':
                o.update(characterConfigID=r['config_id'], parameter=r['parameter'])
            o['value'] = r['text_value']
        if r['bool_value'] is not None:
            o['value'] = bool(r['bool_value'])
        if k == 'not':
            o['condition'] = cond(kids[cid][0])
        if k in ('all', 'any'):
            o['conditions'] = [cond(c) for c in kids.get(cid, [])]
        return ordered(o, ORDER['condition'])

    effects = {}
    for f in q('SELECT * FROM effect ORDER BY seq'):
        k = f['kind']
        o = {'kind': k}
        if k == 'affection':
            o.update(gameCastID=f['cast_id'], amount=f['amount'])
        elif k == 'bond':
            o['amount'] = f['amount']
        elif k == 'flag':
            o['scope'] = f['scope']
            if f['scope'] == 'relationship':
                o['gameCastID'] = f['cast_id']
            o.update(id=f['world_flag_id'] or f['relationship_flag_id'], value=bool(f['value']))
        elif k == 'clue':
            o['id'] = f['clue_id']
        if f['when_condition_id'] is not None:
            o['when'] = cond(f['when_condition_id'])
        effects.setdefault(f['option_id'] or ('event', f['on_complete_event_id']), []).append(o)

    lines = {}
    keyed = {}       # (option, heroine) -> her keyed lines of that option (generation frame PR 6, F157)
    reaction = {}    # (option, heroine) -> her base reaction line object
    for l in q("SELECT * FROM event_line ORDER BY seq, variant_key"):
        if l['variant_key'] != '':
            item = {'key': l['variant_key'], 'text': R('event_line', l, 'text')}
            if l['text_key'] is not None:
                item['textKey'] = l['text_key']
            keyed.setdefault((l['option_id'], l['reaction_cast_id']), []).append(item)
            continue
        o = {'id': l['line_id'], 'speaker': l['speaker_id'], 'text': R('event_line', l, 'text')}
        if l['condition_id'] is not None:
            o['condition'] = cond(l['condition_id'])
        if l['text_key'] is not None:
            o['textKey'] = l['text_key']
        if l['reaction_cast_id'] is not None:
            # EV35: the heroine's reaction to this option (the runtime picks at most rules.reactionSpeakers).
            o['reactionOf'] = {'option': l['option_id'], 'gameCastID': l['reaction_cast_id']}
            reaction[(l['option_id'], l['reaction_cast_id'])] = o
        key = l['option_id'] if l['section'] == 'response' else (l['event_id'], l['beat_id'], l['section'], l['reason_variant'])
        lines.setdefault(key, []).append(o)
    for slot, items in sorted(keyed.items()):
        base = reaction.get(slot)
        if base is None:
            raise ExportError(f'keyed lines without a base reaction line: option {slot[0]} heroine {slot[1]}')
        # Folded into the base line (T): its node ID stays, so save cursors do not move (design 9.2).
        base['variants'] = sorted(items, key=lambda item: variant_order(item['key']))

    group = lambda sql, key, val: _group(q(sql), key, val)
    prereq = group('SELECT * FROM event_prerequisite ORDER BY seq', 'event_id', 'required_event_id')
    targets = group("SELECT * FROM event_cast_binding WHERE role='effect_target' ORDER BY seq", 'event_id', 'cast_id')
    active = group("SELECT * FROM event_cast_binding WHERE role='active' ORDER BY seq", 'event_id', 'cast_id')
    callbacks = {}
    for cb in q('SELECT * FROM event_callback ORDER BY seq'):
        callbacks.setdefault(cb['event_id'], []).append({
            'callbackID': cb['callback_id'], 'condition': cond(cb['condition_id']),
            'whenTrue': R('event_callback', cb, 'when_true'),
            'whenFalse': R('event_callback', cb, 'when_false'),
            'runtimeForm': cb['runtime_form'],
        })
    choices = {(c['event_id'], c['beat_id']): c for c in q('SELECT * FROM choice')}
    options = {}
    for o in q('SELECT * FROM choice_option ORDER BY display_order'):
        opt = {
            'id': o['option_id'], 'text': R('choice_option', o, 'text'), 'displayOrder': o['display_order'],
            'requires': cond(o['requires_condition_id']), 'effects': effects.get(o['option_id'], []),
            'responseContract': o['response_contract'], 'response': lines.get(o['option_id'], []),
            'visibleWhen': cond(o['visible_when_condition_id']),
            'enabledWhen': cond(o['enabled_when_condition_id']),
        }
        if o['text_key'] is not None:
            opt['textKey'] = o['text_key']
        opt.update(json.loads(o['extra_json']))
        options.setdefault((o['event_id'], o['beat_id']), []).append(ordered(opt, ORDER['option']))

    events = []
    beat_rows = group('SELECT * FROM template_beat ORDER BY order_key', 'event_id', 'beat_id')
    beat_by_id = {r['beat_id']: r for r in q('SELECT * FROM template_beat')}
    presence_rules = {r['event_id']: r for r in q('SELECT * FROM event_presence_rule')}
    presence_candidates = {}
    for r in q('SELECT * FROM event_slot_candidate ORDER BY priority'):
        presence_candidates.setdefault(r['event_id'], []).append(r)
    checkpoints = {r['event_id']: r for r in q('SELECT * FROM relationship_checkpoint')}
    for e in q('SELECT * FROM event ORDER BY display_order'):
        eid = e['event_id']
        if e['type'] == 'ending':
            av = {'resolvedEndingID': e['resolved_ending_id']}
        else:
            av = {
                'notBefore': e['not_before'], 'notAfter': e['not_after'],
                'requiresIntroduction': bool(e['requires_introduction']),
                'prerequisiteEventIDs': prereq.get(eid, []),
                'requiresSelectedRouteID': e['requires_selected_route_id'],
            }
            if e['requires_world_flag_id'] is not None:
                av['requiresWorldFlag'] = e['requires_world_flag_id']
        ev = {
            'id': eid, 'title': R('event', e, 'title'), 'type': e['type'], 'gameCastID': e['cast_id'],
            'effectTargets': targets.get(eid, []), 'activeCastIDs': active.get(eid, []),
            'repeatPolicy': e['repeat_policy'], 'scene': e['scene_id'],
            'lines': lines.get((eid, None, 'body', None), []), 'after': lines.get((eid, None, 'after', None), []),
            'purpose': R('event', e, 'purpose'), 'onComplete': effects.get(('event', eid), []),
            'availability': av, 'callbacks': callbacks.get(eid, []), 'displayOrder': e['display_order'],
        }
        if (eid, eid + '.b0') in choices:
            ch = choices[eid, eid + '.b0']
            ev['choice'] = {
                'id': ch['choice_id'], 'prompt': R('choice', ch, 'prompt'),
                'options': options.get((eid, eid + '.b0'), []),
            }
        bids = beat_rows.get(eid, [])
        if len(bids) > 1 or any(k[0] == eid and k[1] is not None for k in lines if isinstance(k, tuple)):
            chain = []
            for bid in bids:
                beat = beat_by_id[bid]
                extra_beat = json.loads(beat['extra_json'] or 'null') or {}
                extra_beat.pop('scoreFocus', None)   # design input of the score-focus rule, not runtime data
                show_id = extra_beat.pop('showWhenConditionID', None)
                if show_id is not None:
                    extra_beat['showWhen'] = cond(show_id)   # skipped (no choice, no effects) while false
                roles = extra_beat.pop('presentRoles', None)
                if roles:
                    by_choice = resolve_present_roles(conn, eid, bid, roles)[0]
                    if by_choice:
                        extra_beat['activeCastByChoice'] = by_choice
                item = {'id': bid, 'order': beat['order_key'], 'title': beat['title'],
                        'scene': beat['scene_id'] or e['scene_id'], **extra_beat,
                        'lines': lines.get((eid, bid, 'body', None), []),
                        'after': lines.get((eid, bid, 'after', None), [])}
                if (eid, bid) in choices:
                    ch = choices[eid, bid]
                    item['choice'] = {'id': ch['choice_id'], 'prompt': R('choice', ch, 'prompt'),
                                      'options': options.get((eid, bid), [])}
                chain.append(item)
            ev['beatChain'] = chain
        if eid in presence_rules:
            p = presence_rules[eid]
            ev['presence'] = {'maxPresent': p['max_present'], 'rankBy': [p['rank_by']],
                'candidates': [{'gameCastID': r['cast_id'], 'priority': r['priority'],
                                **({'requires': cond(r['condition_id'])} if r['condition_id'] is not None else {})}
                               for r in presence_candidates[eid]]}
        if eid in checkpoints:
            c = checkpoints[eid]
            ev['checkpoint'] = {'keepMin': c['keep_min'], 'contenderMin': c['contender_min']}
        if e['activity_cost'] is not None:
            ev['activity'] = dict(cost=e['activity_cost'], **av)
        variants = {v: lines[(eid, None, 'reason_variant', v)] for v in REASON_VARIANTS if (eid, None, 'reason_variant', v) in lines}
        if variants:
            ev['reasonVariantLines'] = variants
        extra = json.loads(e['extra_json'])
        extra.pop('pacing', None)   # design input of the score-focus rule (EV16 count), not runtime data
        ev.update(extra)
        events.append(ordered(ev, ORDER['event']))

    routes = []
    for rt in q('SELECT * FROM route ORDER BY display_order'):
        ms = q('SELECT * FROM route_milestone WHERE route_id=? ORDER BY seq', rt['route_id'])
        ends = q('SELECT * FROM ending WHERE route_id=? ORDER BY sort_order', rt['route_id'])
        routes.append({
            'routeID': rt['route_id'], 'gameCastID': rt['cast_id'], 'entryEventID': rt['entry_event_id'],
            'finaleEventID': rt['finale_event_id'],
            'milestones': {m['milestone_key']: m['event_id'] for m in ms},
            'milestoneOrder': [m['milestone_key'] for m in ms],
            'endings': {n['kind']: n['ending_id'] for n in ends},
            'runtimeEnabled': bool(rt['runtime_enabled']), 'contentStatus': rt['content_status'],
            'displayOrder': rt['display_order'],
        })

    calendar, prev = [], None
    for ce in q('SELECT * FROM calendar_entry ORDER BY date'):
        slots = q('SELECT * FROM calendar_slot WHERE entry_id=? ORDER BY seq', ce['entry_id'])
        gap = None if prev is None else {
            'from': prev, 'to': ce['date'], 'omittedCalendarDays': _days(prev, ce['date']) - 1,
            'textDraft': ce['gap_text_draft'], 'mustNotImply': ce['gap_must_not_imply'],
        }
        calendar.append({
            'id': ce['entry_id'], 'date': ce['date'],
            'mandatoryEvents': [s['event_id'] or '@selected.' + s['milestone_key'] for s in slots],
            'allowActivities': bool(ce['allow_activities']), 'activityBudget': ce['activity_budget'],
            'gapFromPrevious': gap, 'timeMeaning': ce['time_meaning'], 'scene': ce['scene_id'],
            'title': ce['title'],
        })
        prev = ce['date']

    boundaries = []
    for bd in q('SELECT * FROM boundary ORDER BY sort_order'):
        o = {'id': bd['boundary_id'], 'kind': bd['kind'], 'afterEventID': bd['after_event_id']}
        for col, key in (
            ('route_id', 'routeID'), ('priority', 'priority'),
            ('zero_candidate_ending_id', 'zeroCandidateEndingID'),
            ('one_candidate', 'oneCandidate'), ('decline_reason', 'declineReason'),
            ('resolution', 'resolution'),
        ):
            if bd[col] is not None:
                o[key] = bd[col]
        if bd['kind'] == 'route':
            o['eligibleRouteIDs'] = [
                r['route_id'] for r in q(
                    'SELECT * FROM boundary_route WHERE boundary_id=? ORDER BY seq', bd['boundary_id'],
                )
            ]
        boundaries.append(o)

    profiles = {}
    for p in q('SELECT * FROM initial_profile ORDER BY sort_order'):
        aff = q(
            'SELECT a.* FROM initial_profile_affection a JOIN "cast" c USING (cast_id) '
            'WHERE profile_id=? ORDER BY c.display_order',
            p['profile_id'],
        )
        profiles[p['profile_id']] = {
            'affection': {a['cast_id']: a['affection'] for a in aff}, 'bond': p['bond'],
            'developmentOnly': bool(p['development_only']), 'sourceMeaning': p['source_meaning'],
        }

    exported_members = {current[cid] for cid in exported if current.get(cid)}
    member_rows = [r for r in q('SELECT * FROM member ORDER BY sort_order') if r['member_id'] in exported_members]

    def member(r):
        o = {'canonicalMemberID': r['member_id']}
        if r['source_version'] is not None:
            o['sourceVersion'] = r['source_version']
        if r['canonical_mbti'] is not None:
            o['canonicalMBTI'] = r['canonical_mbti']
        return o

    # Speech-level data (F20 relation + runtime speechTiers) is exported only once the seed
    # registers the runtime tier flags; older seeds (migration fixtures) export as before.
    tier_flags = {r['flag_id'] for r in q(
        "SELECT flag_id FROM relationship_flag WHERE runtime_ready=1 AND flag_id IN ('tier.casual', 'tier.close')")}
    speech_ready = tier_flags == {'tier.casual', 'tier.close'}

    def cast(r):
        cid = r['cast_id']
        full = (names.get(cid) or {}).get(('full', 'ko'))
        o = {
            'gameCastID': cid, 'canonicalMemberID': current[cid], 'name': full,
            'roleMBTI': r['role_mbti'], 'speakerID': r['speaker_id'], 'actorID': r['actor_id'],
        }
        if speech_ready:
            o['relation'] = r['relation']
            if r['role_mbti'] is not None:
                # Same profiles and default relation as the voice checker (tier_for).
                o['speechTiers'] = runtime_speech_tiers(profile_for_cast(cid, r['role_mbti']), r['relation'] or RELATION)
        if r['assignment_kind'] is not None:
            o['assignmentKind'] = r['assignment_kind']
        o.update(assignmentStatus=r['assignment_status'], displayOrder=r['display_order'])
        return o

    speaker_cast = {r['speaker_id']: r['cast_id'] for r in q('SELECT * FROM "cast"')}
    member_colors = {r['member_id']: r['name_color'] for r in q('SELECT member_id, name_color FROM member')}
    speakers = {}
    for s in q('SELECT * FROM speaker ORDER BY sort_order'):
        cid = speaker_cast.get(s['speaker_id'])
        if cid is not None:
            nm = (names.get(cid) or {}).get(('full', 'ko'))
        else:
            nm = s['name']
        speakers[s['speaker_id']] = {'name': nm, 'actorID': s['actor_id']}
        # seed 13: nameplate colour token; a heroine speaker takes her member's colour.
        color = s['name_color']
        if color is None and cid is not None:
            member_id = current.get(cid)
            color = member_colors.get(member_id)
        if color is not None:
            speakers[s['speaker_id']]['nameColor'] = color

    manifest = {
        'initialStateProfile': meta['initial_state_profile_id'],
        'enabledRoutes': [r['routeID'] for r in routes],
        'enabledEvents': [e['id'] for e in events], 'contentStatus': meta['content_status'],
        'officialEndingsComplete': meta['official_endings_complete'],
        'productionActivated': bool(meta['production_activated']),
        'developmentRuntimeEnabled': bool(meta['development_runtime_enabled']),
    }
    if meta['source_sha256'] is not None:
        manifest['sourceSHA256'] = meta['source_sha256']
    manifest.update(json.loads(meta['extra_json']))
    rule_obj = {
        'candidateThreshold': rules['candidate_threshold'],
        'candidateComparison': rules['candidate_comparison'],
        'approvalStatus': rules['approval_status'], 'endingPolicy': rules['ending_policy'],
        'activityBudget': rules['activity_budget'], 'affectionDeltas': AFFECTION_DELTAS, 'bondDeltas': BOND_DELTAS,
        'identityRequiredClues': [r['clue_id'] for r in q('SELECT * FROM ruleset_identity_clue ORDER BY seq')],
        'identityPrerequisiteFlags': [r['flag_id'] for r in q('SELECT * FROM ruleset_identity_flag ORDER BY seq')],
        'commonCloseEndingID': rules['common_close_ending_id'],
    }
    # F16 flow rules are exported only when the content uses F16 flow (presence or checkpoints),
    # so seeds without such events (frozen migration fixtures) export exactly as before.
    f16_flow = bool(q('SELECT 1 FROM event_presence_rule LIMIT 1') or q('SELECT 1 FROM relationship_checkpoint LIMIT 1'))
    event_outcome = q('SELECT * FROM rule_event_outcome WHERE id=1') if f16_flow else []
    if event_outcome:
        r = event_outcome[0]
        rule_obj['eventOutcome'] = {'goodMinSum': r['good_min_sum'], 'badMaxSum': r['bad_max_sum']}
    dropout = q('SELECT * FROM rule_dropout WHERE id=1') if f16_flow else []
    if dropout:
        r = dropout[0]
        rule_obj['dropout'] = {'consecutiveBad': r['consecutive_bad'],
                               'floorAfterReached': r['floor_after_reached']}
    quick_rule = q('SELECT min_affection FROM rule_quick_ending WHERE id=1')
    if quick_rule and q("SELECT 1 FROM ending WHERE kind='quick' LIMIT 1"):
        rule_obj['quickEnding'] = {'minAffection': quick_rule[0]['min_affection']}
    # EV35 is exported only when the content has reaction lines, so seeds without them export as before.
    reaction_rule = q('SELECT max_speakers FROM rule_reaction_speaker WHERE id=1')
    if q('SELECT 1 FROM event_line WHERE reaction_cast_id IS NOT NULL LIMIT 1'):
        if not reaction_rule:
            raise ExportError('Reaction lines require rule_reaction_speaker')
        rule_obj['reactionSpeakers'] = reaction_rule[0]['max_speakers']
    rule_obj.update(json.loads(rules['extra_json']))
    col = lambda sql, c: [r[c] for r in q(sql)]
    scenes = assetsmod.scene_path_map(conn)
    return ordered({
        'scope': meta['scope'],
        'versions': {
            'schemaVersion': meta['schema_version'], 'contentVersion': meta['content_version'],
            'rulesetVersion': meta['ruleset_version'], 'castMappingVersion': meta['cast_mapping_version'],
            'buildID': meta['build_id'],
        },
        'manifest': ordered(manifest, ORDER['manifest']),
        'rules': ordered(rule_obj, ORDER['rules']),
        'initialProfiles': profiles,
        'mbtiTypes': col('SELECT code FROM mbti_type ORDER BY sort_order', 'code'),
        'members': [member(r) for r in member_rows],
        'casts': [cast(r) for r in q('SELECT * FROM "cast" ORDER BY display_order')],
        'routes': routes, 'calendarEntries': calendar, 'boundaries': boundaries, 'events': events,
        'endings': [{
            'endingID': n['ending_id'], 'routeID': n['route_id'], 'gameCastID': n['cast_id'], 'kind': n['kind'],
            'eventID': n['event_id'], 'contentScope': n['content_scope'], 'official': bool(n['official']),
        } for n in q('SELECT * FROM ending ORDER BY sort_order')],
        'speakers': speakers,
        'scenes': scenes,
        'worldFlags': col('SELECT flag_id FROM world_flag ORDER BY sort_order', 'flag_id'),
        'relationshipFlags': col(
            'SELECT flag_id FROM relationship_flag WHERE runtime_ready=1 ORDER BY sort_order', 'flag_id',
        ),
        'clues': col('SELECT clue_id FROM clue ORDER BY sort_order', 'clue_id'),
    }, ORDER['top'])


def _group(rows, key, val):
    out = {}
    for r in rows:
        out.setdefault(r[key], []).append(r[val])
    return out


def render(year):
    return json.dumps(year, ensure_ascii=False, indent=2) + '\n'


def validate_runtime(year, runtime_root=None):
    if year.get('scope') != GAME_SCOPE:
        return
    root = pathlib.Path(runtime_root or RUNTIME)
    old_path = list(sys.path)
    try:
        sys.path.insert(0, str(root / 'game'))
        from p2_core import compile_catalog
        compile_catalog(year)
    finally:
        sys.path[:] = old_path


EXPORT_TOKEN_FILES = ('year.json', 'saeyan_actor.json', 'lua_actor.json', 'natsu_actor.json', 'actors.json')


def check_export_tokens(year_text, actor_texts):
    """T003: leftover {slot: or {cast: in rendered year/actor files, listed-file order."""
    files = [('year.json', year_text)]
    by_name = {pathlib.Path(rel).name: text for rel, text in (actor_texts or {}).items()}
    for name in EXPORT_TOKEN_FILES[1:]:
        if name in by_name:
            files.append((name, by_name[name]))
    for name, text in files:
        hit = find_leftover_export_token(text)
        if hit:
            payload, _offset = hit
            raise CliError('T003', f'token left in exported file {name}: {payload}')


def export_bundle(seed_dir=SEED, channel='development', runtime_root=None):
    """Build year + actor texts and warning list. Does not write files."""
    runtime_root = pathlib.Path(runtime_root or RUNTIME)
    conn = build(':memory:', seed_dir)
    try:
        rule_warnings = check_rules(conn) or []
        assetsmod.check_tombstones(conn)
        names, current = namesmod.names_by_cast(conn)
        exported = [r['cast_id'] for r in _rows(conn, 'SELECT cast_id FROM "cast" ORDER BY display_order')]
        namesmod.require_exported_cast_names(conn, exported)
        assetsmod.check_cast_asset_owners(conn, current)
        warnings = list(rule_warnings) + assetsmod.collect_asset_warnings(
            conn, channel, runtime_root, exported,
        )
        year = db_to_year(conn)
        actor_texts = assetsmod.export_actor_texts(conn, names, current)
    finally:
        conn.close()
    year_text = render(year)
    check_export_tokens(year_text, actor_texts)
    validate_runtime(year, runtime_root)
    return year_text, actor_texts, warnings


def load_seed_dicts(seed_dir):
    """Parse seed JSONL into {table: [row, ...]} with duplicate-key detection. No schema check."""
    seed_dir = pathlib.Path(seed_dir)
    tables = {}
    for path in sorted(seed_dir.glob('*.jsonl')):
        rows = []
        for n, raw in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
            if not raw.strip():
                continue
            rows.append(_loads_strict(raw, f'{path.name}:{n}'))
        tables[path.stem] = rows
    return tables


def _loads_strict(raw, loc):
    def hook(pairs):
        keys = [k for k, _ in pairs]
        if len(keys) != len(set(keys)):
            raise CliError('M004', f'duplicate JSON key at {loc}')
        return dict(pairs)
    try:
        return json.loads(raw, object_pairs_hook=hook)
    except json.JSONDecodeError as e:
        raise CliError('M004', f'invalid JSON at {loc}: {e}') from e


def tables_sha256(tables):
    import hashlib
    h = hashlib.sha256()
    for table in CONTENT_TABLES:
        if table not in tables:
            continue
        h.update(table.encode('utf-8'))
        h.update(b'\n')
        for r in tables[table]:
            h.update(json.dumps(r, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode('utf-8'))
            h.update(b'\n')
    return h.hexdigest()

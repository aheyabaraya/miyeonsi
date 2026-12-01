"""Shared helpers for change-management tests. Not a test module. Synthetic text only."""
import atexit, contextlib, copy, hashlib, importlib.util, io, json, os, pathlib, shutil, sqlite3, struct, sys, tempfile, zlib

TESTS = pathlib.Path(__file__).resolve().parent
DB_DIR = TESTS.parent
REPO = DB_DIR.parent
TOOLS = DB_DIR / 'tools'
SEED = DB_DIR / 'seed'
MIGRATIONS = DB_DIR / 'migrations'
LIVE_RUNTIME = REPO / 'renpy/phase3-year-runtime'
PHASE1_FROZEN = TESTS / 'fixtures' / 'phase1_runtime'
# The seed format and the migration steps come from the migrations folder, so adding a migration never means editing
# a test that migrates the frozen v1 seed (the three stale `14`/`013` pins failed on main after PR #52 added 014).
MIGRATION_STEPS = sorted(p.name[:3] for p in MIGRATIONS.glob('[0-9][0-9][0-9]_*.py'))
FORMAT = int(MIGRATION_STEPS[-1]) + 1
STEPS_CSV = ','.join(MIGRATION_STEPS)


def _frozen_phase1_runtime():
    """Runtime root for tests that migrate the frozen v1 seed.

    The v1 seed must export to the phase-1 runtime output frozen in fixtures/phase1_runtime (year.json, actor JSON,
    provenance docs), not to the live game files, which content PRs change. Every other runtime file (images, fonts,
    audio, p2_core.py) is hard-linked from the live runtime; frozen files replace their links (never written through).
    Built once per test process and removed at exit.
    """
    root = pathlib.Path(tempfile.mkdtemp(prefix='miyeonsi-phase1-runtime-'))
    atexit.register(shutil.rmtree, root, True)
    for sub in ('game', 'docs'):
        src = LIVE_RUNTIME / sub
        for path in src.rglob('*'):
            if '__pycache__' in path.parts or not path.is_file():
                continue
            dest = root / sub / path.relative_to(src)
            dest.parent.mkdir(parents=True, exist_ok=True)
            try:
                os.link(path, dest)
            except OSError:
                shutil.copy2(path, dest)
    for path in PHASE1_FROZEN.rglob('*'):
        if path.is_file():
            dest = root / path.relative_to(PHASE1_FROZEN)
            dest.parent.mkdir(parents=True, exist_ok=True)
            if dest.exists():
                dest.unlink()
            shutil.copyfile(path, dest)
    return root


RUNTIME = _frozen_phase1_runtime()
YEAR = RUNTIME / 'game/data/year.json'
PENDING = DB_DIR / 'pending_rule_exceptions.json'
HIGHLIGHT_ENV = 'MIYEONSI_HIGHLIGHT_STORAGE'

if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))
import yeardb  # noqa: E402

CAST = 'cast.01'
MEMBER = 'M01'
SPEAKER = 'speaker.synthetic'
ACTOR = 'actor.synthetic'
EVENT = 'ev.synthetic'
CLOSE_EVENT = 'ev.synthetic.close'
CHOICE_ID = 'ev.synthetic.choice'
BEAT = 'ev.synthetic.b0'
OPTIONS = [f'{CHOICE_ID}.a', f'{CHOICE_ID}.b', f'{CHOICE_ID}.c']
LINE = 'line.synthetic.1'
SCENE = 'scene.synthetic'
ASSET_NEUTRAL = 'asset.member.M01.actor.neutral'
ASSET_SCENE = 'asset.scene.synthetic'
PNG_REL = 'images/synthetic.png'


def chunk(tag, data):
    return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)


def make_png(rgb=(0, 0, 0)):
    ihdr = struct.pack('>IIBBBBB', 1, 1, 8, 6, 0, 0, 0)
    raw = b'\x00' + bytes([rgb[0], rgb[1], rgb[2], 255])
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr) + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b'')


PNG_M01 = make_png((0, 0, 0))
PNG_M02 = make_png((1, 2, 3))
PNG_M01_SHA = hashlib.sha256(PNG_M01).hexdigest()
PNG_M02_SHA = hashlib.sha256(PNG_M02).hexdigest()


def sha256_file(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def snapshot_jsonl(directory):
    directory = pathlib.Path(directory)
    out = {}
    if not directory.exists():
        return out
    for p in sorted(directory.glob('*.jsonl')):
        out[p.name] = p.read_bytes()
    return out


# Frozen version-1 seed (the input of the migration chain), copied from commit 82eab82.
# Live db/seed stays at format 11 until the reviewer runs migrate 011; tests start from this fixture.
SEED_V1 = pathlib.Path(__file__).resolve().parent / 'fixtures' / 'seed_v1'


def copy_repo_seed(dest):
    """Copy the frozen version-1 seed (not the live repository seed) into dest."""
    dest = pathlib.Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    for p in sorted(SEED_V1.glob('*.jsonl')):
        shutil.copy2(p, dest / p.name)
    return dest


def copy_migrations(dest):
    dest = pathlib.Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    for p in sorted(MIGRATIONS.glob('[0-9][0-9][0-9]_*.py')):
        shutil.copy2(p, dest / p.name)
    return dest


@contextlib.contextmanager
def highlight_env(path):
    old = os.environ.get(HIGHLIGHT_ENV)
    if path is None:
        os.environ.pop(HIGHLIGHT_ENV, None)
    else:
        os.environ[HIGHLIGHT_ENV] = str(path)
    try:
        yield
    finally:
        if old is None:
            os.environ.pop(HIGHLIGHT_ENV, None)
        else:
            os.environ[HIGHLIGHT_ENV] = old


@contextlib.contextmanager
def pending_file(path):
    old = yeardb.PENDING
    yeardb.PENDING = pathlib.Path(path)
    try:
        yield
    finally:
        yeardb.PENDING = old


def _cli(mod_main, argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = mod_main(list(argv)) or 0
    return code, out.getvalue(), err.getvalue()


def run_yeardb(argv, pending=None):
    if pending is None:
        return _cli(yeardb.main, argv)
    with pending_file(pending):
        return _cli(yeardb.main, argv)


_MIGRATE = None


def load_migrate():
    global _MIGRATE
    if _MIGRATE is None:
        spec = importlib.util.spec_from_file_location('migrate_tool', TOOLS / 'migrate.py')
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _MIGRATE = mod
    return _MIGRATE


def run_migrate(argv):
    return _cli(load_migrate().main, argv)


def finish_migrations(tables, current, mods, dest, highlight, seed_dir_for_ctx, inject_fail=None):
    """Apply remaining migrations from `current` and write a current-format seed into dest."""
    migrate_mod = load_migrate()
    remaining = [(num, name, mod) for num, name, mod in mods if mod.FROM_VERSION >= current]

    def ctx_factory(frm, to, reviews):
        return migrate_mod.MigrationContext(
            REPO, RUNTIME, seed_dir_for_ctx, frm, to, reviews, inject_fail=inject_fail,
        )

    with highlight_env(highlight):
        complete, _steps, _reviews = migrate_mod.apply_in_memory(
            copy.deepcopy(tables), remaining, current, ctx_factory,
        )
    dest = pathlib.Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    yeardb.write_seed(complete, dest)
    return complete


def k1_export(seed_dir, highlight):
    """Return (year_text, actor_texts, warnings) with the production pending list."""
    with pending_file(PENDING), highlight_env(highlight):
        return yeardb.export_bundle(seed_dir, 'development', RUNTIME)


def assert_k1(test, seed_dir, highlight):
    year_text, actor_texts, _warnings = k1_export(seed_dir, highlight)
    test.assertEqual(year_text, YEAR.read_text(encoding='utf-8'))
    for rel, text in actor_texts.items():
        test.assertEqual(text, (RUNTIME / rel).read_text(encoding='utf-8'), rel)


def empty_pending(path):
    pathlib.Path(path).write_text('{}', encoding='utf-8')
    return pathlib.Path(path)


def write_png(path, data=PNG_M01):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def synthetic_rows():
    """Minimal v12 catalog matching CHANGE_MGMT_SPEC §9 fixture plus F16/F23/F20 columns."""
    rows = {t: [] for t in yeardb.CONTENT_TABLES}
    rows['seed_meta'] = [{'id': 1, 'seed_format_version': yeardb.SEED_FORMAT_CURRENT}]
    rows['mbti_type'] = [{'code': 'ENFP', 'sort_order': 0}]
    rows['catalog_meta'] = [{
        'id': 1, 'scope': 'synthetic.change-mgmt', 'schema_version': 4,
        'content_version': 'synthetic.1', 'ruleset_version': 'synthetic.1',
        'cast_mapping_version': 'synthetic.1', 'build_id': 'synthetic',
        'initial_state_profile_id': 'qa.synthetic',
        'content_status': 'synthetic', 'official_endings_complete': 0,
        'production_activated': 0, 'development_runtime_enabled': 1,
        'source_sha256': None, 'extra_json': {},
    }]
    rows['initial_profile'] = [{
        'profile_id': 'qa.synthetic', 'bond': 0, 'development_only': 1,
        'source_meaning': 'Synthetic A', 'sort_order': 0,
    }]
    rows['ruleset'] = [{
        'id': 1, 'candidate_threshold': 80, 'candidate_comparison': 'gt',
        'activity_budget': 2, 'approval_status': 'synthetic',
        'ending_policy': 'synthetic', 'common_close_ending_id': 'end.synthetic',
        'extra_json': {},
    }]
    rows['asset'] = [
        {
            'asset_id': ASSET_NEUTRAL, 'kind': 'standing', 'member_id': MEMBER,
            'current_revision': 1, 'contains_text': 0,
        },
        {
            'asset_id': ASSET_SCENE, 'kind': 'background', 'member_id': None,
            'current_revision': 1, 'contains_text': 0,
        },
    ]
    rev = {
        'revision': 1, 'path': PNG_REL, 'path_root': 'game',
        'sha256': PNG_M01_SHA, 'bytes': len(PNG_M01), 'width': 1, 'height': 1,
        'source_kind': 'generated', 'source_ref': None, 'creator': None,
        'generator_json': {}, 'license_terms': None, 'rights_status': 'unknown',
        'derived_from': None, 'replaced_reason': None, 'created_at': '2026-11-25',
    }
    rows['asset_revision'] = [
        dict(rev, asset_id=ASSET_NEUTRAL),
        dict(rev, asset_id=ASSET_SCENE),
    ]
    rows['scene'] = [{'scene_id': SCENE, 'asset_id': ASSET_SCENE, 'sort_order': 0}]
    rows['speaker'] = [
        {'speaker_id': SPEAKER, 'name': 'Synthetic', 'actor_id': ACTOR, 'sort_order': 0, 'name_color': None},
    ]
    rows['member'] = [{
        'member_id': MEMBER, 'source_version': None, 'canonical_mbti': None,
        'sort_order': 0, 'identity_ref': None, 'idol_member_ref': None, 'name_color': None,
    }]
    rows['member_name'] = [
        {'member_id': MEMBER, 'kind': 'full', 'locale': 'ko', 'text': '민'},
        {'member_id': MEMBER, 'kind': 'short', 'locale': 'ko', 'text': '민민'},
        {'member_id': MEMBER, 'kind': 'nick', 'locale': 'ko', 'text': '민아'},
    ]
    rows['cast'] = [{
        'cast_id': CAST, 'role_mbti': 'ENFP', 'relation': None, 'speaker_id': SPEAKER, 'actor_id': ACTOR,
        'assignment_kind': None, 'assignment_status': 'pilot_provisional', 'display_order': 0,
    }]
    rows['cast_member_assignment'] = [{
        'cast_id': CAST, 'seq': 0, 'member_id': MEMBER,
        'status': 'approved', 'reason': 'initial import', 'decided_on': '2026-11-25',
    }]
    rows['cast_asset'] = [{
        'cast_id': CAST, 'use': 'base', 'affection_stage': -1, 'emotion_id': '',
        'asset_id': ASSET_NEUTRAL,
    }]
    rows['actor_layout'] = [{
        'actor_id': ACTOR, 'cast_id': CAST, 'legacy_cast_id': CAST, 'member_id': MEMBER,
        'speaker_id': SPEAKER, 'base_asset_id': ASSET_NEUTRAL, 'base_revision': 1,
        'canvas_json': [8, 8], 'display_size_json': [8, 8], 'anchor_json': [0.5, 1.0],
        'patches_json': {}, 'animation_json': None, 'geometry_notes': None,
        'frame_order_json': ['neutral'],
        'frame_assets_json': {'frames': {'neutral': ASSET_NEUTRAL}, 'patches': {}},
        'key_order_json': [
            'actorID', 'canonicalMemberID', 'speakerID', 'gameCastID', 'displayNameKo',
            'canvas', 'displaySize', 'anchor', 'frames',
        ],
        'optional_json': {
            '_manifestIndex': 0, '_manifestKey': ACTOR,
            '_manifestPath': 'data/synthetic_actor.json',
        },
    }]
    rows['calendar_entry'] = [{
        'entry_id': 'cal.synthetic', 'date': '2024-01-01', 'title': 'Synthetic day',
        'scene_id': SCENE, 'allow_activities': 0, 'activity_budget': 0,
        'time_meaning': None, 'gap_text_draft': None, 'gap_must_not_imply': None,
    }]
    rows['event'] = [
        {
            'event_id': EVENT, 'title': 'Synthetic title', 'type': 'mandatory', 'cast_id': CAST,
            'repeat_policy': 'mandatory-once', 'scene_id': SCENE, 'purpose': 'Synthetic situation.',
            'display_order': 0, 'not_before': '2024-01-01', 'not_after': '2024-01-01',
            'requires_introduction': 0, 'requires_world_flag_id': None,
            'requires_selected_route_id': None, 'open_condition_id': None,
            'resolved_ending_id': None, 'activity_cost': None, 'extra_json': {},
        },
        {
            'event_id': CLOSE_EVENT, 'title': 'Synthetic close', 'type': 'ending', 'cast_id': None,
            'repeat_policy': 'mandatory-once', 'scene_id': SCENE, 'purpose': 'Synthetic B',
            'display_order': 1, 'not_before': None, 'not_after': None,
            'requires_introduction': None, 'requires_world_flag_id': None,
            'requires_selected_route_id': None, 'open_condition_id': None,
            'resolved_ending_id': 'end.synthetic', 'activity_cost': None, 'extra_json': {},
        },
    ]
    rows['event_cast_binding'] = [
        {'event_id': EVENT, 'cast_id': CAST, 'role': 'active', 'seq': 0},
        {'event_id': EVENT, 'cast_id': CAST, 'role': 'effect_target', 'seq': 0},
    ]
    rows['template_beat'] = [
        {
            'beat_id': EVENT + '.b0', 'event_id': EVENT, 'order_key': 0, 'title': None,
            'stage_split': 0, 'location_id': None, 'season': None, 'weather': None,
            'time_of_day': None, 'situation_tag_id': None, 'note': None, 'source': None,
        },
        {
            'beat_id': CLOSE_EVENT + '.b0', 'event_id': CLOSE_EVENT, 'order_key': 0, 'title': None,
            'stage_split': 0, 'location_id': None, 'season': None, 'weather': None,
            'time_of_day': None, 'situation_tag_id': None, 'note': None, 'source': None,
        },
    ]
    rows['choice'] = [{
        'event_id': EVENT, 'beat_id': BEAT, 'choice_id': CHOICE_ID,
        'prompt': 'Synthetic prompt', 'choice_family': 'authored',
    }]
    for i, oid in enumerate(OPTIONS):
        rows['choice_option'].append({
            'option_id': oid, 'event_id': EVENT, 'beat_id': BEAT, 'display_order': i,
            'appeal': None, 'intent_id': None, 'favors_slot': None, 'soothe_for_emotion': None, 'flow': 'end_event',
            'text': f'Synthetic option {chr(65 + i)}', 'text_key': None,
            'requires_condition_id': None, 'visible_when_condition_id': None,
            'enabled_when_condition_id': None,
            'response_contract': 'Synthetic note 민' if i == 0 else None,
            'extra_json': {},
        })
    rows['event_line'] = [{
        'line_id': LINE, 'event_id': EVENT, 'section': 'body', 'option_id': None,
        'reason_variant': None, 'seq': 0, 'speaker_id': SPEAKER,
        'text': '{cast:cast.01|은} 간다.', 'base_tier': None, 'emotion_tag': None, 'stage': None,
        'text_key': LINE, 'condition_id': None, 'variant_key': '', 'reaction_cast_id': None,   # seed 18
    }]
    rows['ending'] = [{
        'ending_id': 'end.synthetic', 'route_id': None, 'cast_id': None, 'kind': 'early_close',
        'event_id': CLOSE_EVENT, 'content_scope': 'synthetic', 'official': 0, 'sort_order': 0,
    }]
    return rows


class Catalog:
    def __init__(self, tmp):
        self.root = pathlib.Path(tmp)
        self.seed = self.root / 'seed'
        self.runtime = self.root / 'runtime'
        self.data = self.runtime / 'game' / 'data'
        self.images = self.runtime / 'game' / 'images'
        self.pending = self.root / 'pending_rule_exceptions.json'
        self.highlight = self.root / 'highlight'
        self.root.mkdir(parents=True, exist_ok=True)
        empty_pending(self.pending)
        self.highlight.mkdir(parents=True, exist_ok=True)
        self.rows = synthetic_rows()
        write_png(self.images / 'synthetic.png', PNG_M01)
        yeardb.write_seed(self.rows, self.seed)
        self.data.mkdir(parents=True, exist_ok=True)
        self.agent_db = self.root / 'agent.db'
        sqlite3.connect(str(self.agent_db)).close()
        with pending_file(self.pending), highlight_env(self.highlight):
            year_text, actor_texts, _warnings = yeardb.export_bundle(
                self.seed, 'development', self.runtime,
            )
        (self.data / 'year.json').write_text(year_text, encoding='utf-8')
        for rel, text in actor_texts.items():
            dest = self.runtime / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(text, encoding='utf-8')

    def rewrite(self):
        yeardb.write_seed(self.rows, self.seed)

    def argv(self, *args):
        return [
            *args,
            '--seed-dir', str(self.seed),
            '--runtime-root', str(self.runtime),
            '--year', str(self.data / 'year.json'),
            '--agent-db', str(self.agent_db),
        ]

    def run(self, *args):
        with pending_file(self.pending), highlight_env(self.highlight):
            return run_yeardb(self.argv(*args), pending=self.pending)

    def bundle(self, channel='development'):
        with pending_file(self.pending), highlight_env(self.highlight):
            return yeardb.export_bundle(self.seed, channel, self.runtime)

    def year_obj(self, channel='development'):
        text, _actors, _w = self.bundle(channel)
        return json.loads(text)

    def actor_obj(self):
        _year, actors, _w = self.bundle()
        return json.loads(actors['game/data/synthetic_actor.json'])

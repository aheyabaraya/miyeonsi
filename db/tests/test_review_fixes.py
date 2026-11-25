#!/usr/bin/env python3
"""Architecture-review fixes DB-12, DB-07, DB-04, DB-05."""
import contextlib, hashlib, io, json, pathlib, shutil, sqlite3, sys, tempfile, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import agentq_fixture as fx  # noqa: E402
import yeardb  # noqa: E402
from yeardb import cli as yeardb_cli  # noqa: E402
from yeardb.errors import CliError  # noqa: E402
from yeardb.paths import ACTOR_RUNTIME_FILES, RUNTIME, SCHEMA, SEED, YEAR  # noqa: E402
import migrate  # noqa: E402
from agentq import Ctx  # noqa: E402
from agentq import packet as packetmod  # noqa: E402
from agentq.contracts import rule_stub_from_table  # noqa: E402
from agentq.hashing import input_hash  # noqa: E402
from agentq.seedwrite import SEED_WARNING  # noqa: E402

V2_OPTIONS = ['opt.synthetic.a', 'opt.synthetic.b', 'opt.synthetic.c']
TAG = 'tag.synthetic'
LOC = 'loc.synthetic'
INTENTS = ['intent.synthetic.a', 'intent.synthetic.b', 'intent.synthetic.c']
TRAP = 'trap.synthetic'
SHA_A = 'a' * 64
SHA_B = 'b' * 64
R302_LINE = 'ERROR R302: approval refused: current rule or emotion tag differs; re-ingest\n'
I301_LINE = 'ERROR I301: packetSchemaVersion 1 is obsolete; rebuild packet v2\n'


def _sha(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def _seed_hashes(seed_dir):
    return {p.name: _sha(p) for p in sorted(pathlib.Path(seed_dir).glob('*.jsonl'))}


def _run_count(h):
    if not h.agent_db.is_file():
        return 0
    conn = h.conn()
    try:
        return conn.execute('SELECT count(*) FROM agent_run').fetchone()[0]
    finally:
        conn.close()


def _ctx(h, rule_fn=None):
    return Ctx(
        agent_db=h.agent_db,
        content_db=h.content_db,
        seed_dir=h.seed,
        registry_path=h.registry,
        repo_root=h.repo,
        runs_dir=h.runs,
        actor='tester',
        voice_stub=False,
        prompt_path=h.prompt,
        voice_fn=fx.pass_voice,
        rule_fn=rule_fn,
    )


def _bundle_hash(ctx):
    conn = packetmod.open_content(ctx.content_db)
    try:
        rng = packetmod.stage_range_row(ctx, fx.EVENT, fx.BEAT, fx.CAST)
        packet, _speaker = packetmod.build_packet_object(
            conn, fx.EVENT, fx.BEAT, fx.CAST, stage_range=rng,
        )
    finally:
        conn.close()
    assets = packetmod.load_cast_assets(ctx, fx.CAST)
    prompt = packetmod.load_prompt(ctx)
    _bundle, digest = packetmod.build_bundle(packet, assets, prompt)
    return digest, packet


def _patch_jsonl(path, pred, mut):
    path = pathlib.Path(path)
    rows = []
    for line in path.read_text(encoding='utf-8').splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if pred(row):
            mut(row)
        rows.append(row)
    path.write_text(
        ''.join(json.dumps(r, ensure_ascii=False, separators=(',', ':')) + '\n' for r in rows),
        encoding='utf-8',
    )


def install_v2(h):
    data = yeardb.load_seed_dicts(h.seed)
    opt_map = dict(zip(fx.OPTIONS, V2_OPTIONS))
    for row in data.get('choice_option', []):
        if row['option_id'] in opt_map:
            row['option_id'] = opt_map[row['option_id']]
        if row['event_id'] == fx.EVENT:
            row['intent_id'] = INTENTS[row['display_order']]
    for row in data.get('effect', []):
        if row.get('option_id') in opt_map:
            row['option_id'] = opt_map[row['option_id']]
    for row in data.get('event_line', []):
        old = row.get('option_id')
        if old in opt_map:
            new = opt_map[old]
            row['option_id'] = new
            for key in ('line_id', 'text_key'):
                if row.get(key):
                    row[key] = row[key].replace(old, new)
    for beat in data.get('template_beat', []):
        if beat['beat_id'] == fx.BEAT:
            beat['situation_tag_id'] = TAG
            beat['location_id'] = LOC
    data['situation_tag'] = [{
        'situation_tag_id': TAG,
        'label_ko': 'Synthetic tag',
        'description_ko': 'Synthetic description',
        'sort_order': 0,
    }]
    data['option_intent'] = [
        {
            'intent_id': INTENTS[i],
            'situation_tag_id': TAG,
            'label_ko': f'Synthetic intent {chr(65 + i)}',
            'sort_order': i,
        }
        for i in range(3)
    ]
    data['location'] = [{
        'location_id': LOC,
        'name': 'Synthetic location',
        'scene_id': 'scene.synthetic',
    }]
    data['mbti_type'] = [{'code': 'ENFP', 'sort_order': 0}]
    data['type_trap'] = [{
        'trap_id': TRAP,
        'mbti': 'ENFP',
        'situation_tag_id': TAG,
        'intent_id': INTENTS[0],
        'delta': 5,
        'emotion_tag': None,
        'type_doc_ref': 'synthetic-ref',
        'evidence': None,
        'hint_text_key': None,
        'journal_text_key': None,
        'hint_text_draft': None,
        'journal_text_draft': None,
    }]
    data['beat_option_authored'] = [{
        'option_id': V2_OPTIONS[0],
        'slot': 'synthetic',
        'amount': 5,
    }]
    data['cast_asset'] = [{
        'cast_id': fx.CAST,
        'use': 'base',
        'affection_stage': -1,
        'emotion_id': '',
        'asset_id': 'asset.scene.synthetic',
    }]
    yeardb.write_seed(data, h.seed)
    h.rebuild_content()


def rule_from_seed(seed_dir):
    seed = pathlib.Path(seed_dir)

    def rule(option_id, cast_id, beat_id, state):
        trap_path = seed / 'type_trap.jsonl'
        trap_row = None
        if trap_path.is_file():
            for line in trap_path.read_text(encoding='utf-8').splitlines():
                if line.strip():
                    trap_row = json.loads(line)
                    break
        authored_path = seed / 'beat_option_authored.jsonl'
        authored_rows = []
        if authored_path.is_file():
            authored_rows = [
                json.loads(line) for line in authored_path.read_text(encoding='utf-8').splitlines()
                if line.strip()
            ]
        if option_id == V2_OPTIONS[0] and trap_row is not None:
            return (trap_row['delta'], trap_row['trap_id'])
        for row in authored_rows:
            if row.get('option_id') == option_id:
                return (row['amount'], None)
        return fx.default_rule(option_id, cast_id, beat_id, state)

    return rule


def _memory_schema():
    conn = sqlite3.connect(':memory:')
    conn.execute('PRAGMA foreign_keys=ON')
    conn.executescript(SCHEMA.read_text(encoding='utf-8'))
    return conn


def _parents(conn):
    conn.execute(
        "INSERT INTO speaker (speaker_id, name, actor_id, sort_order) "
        "VALUES ('speaker.synthetic', 'Synthetic', 'actor.synthetic', 0)",
    )
    conn.execute(
        "INSERT INTO asset (asset_id, kind, current_revision, contains_text) "
        "VALUES ('asset.scene.synthetic', 'background', 1, 0)",
    )
    conn.execute(
        "INSERT INTO scene (scene_id, asset_id, sort_order) "
        "VALUES ('scene.synthetic', 'asset.scene.synthetic', 0)",
    )
    conn.execute(
        "INSERT INTO calendar_entry "
        "(entry_id, date, title, scene_id, allow_activities, activity_budget) "
        "VALUES ('cal.synthetic', '2024-01-01', 'Synthetic day', 'scene.synthetic', 0, 0)",
    )
    conn.execute(
        "INSERT INTO cast (cast_id, speaker_id, actor_id, assignment_status, display_order) "
        "VALUES ('cast.synthetic', 'speaker.synthetic', 'actor.synthetic', 'unassigned', 0)",
    )
    conn.execute(
        "INSERT INTO event (event_id, title, type, cast_id, repeat_policy, scene_id, purpose, "
        "display_order, not_before, not_after, requires_introduction) "
        "VALUES ('ev.synthetic', 'Synthetic title', 'mandatory', 'cast.synthetic', "
        "'mandatory-once', 'scene.synthetic', 'Synthetic situation.', 0, "
        "'2024-01-01', '2024-01-01', 0)",
    )
    conn.execute(
        "INSERT INTO template_beat (beat_id, event_id, order_key, stage_split) "
        "VALUES ('ev.synthetic.b0', 'ev.synthetic', 0, 0)",
    )
    conn.execute(
        "INSERT INTO choice (event_id, beat_id, choice_id, prompt) "
        "VALUES ('ev.synthetic', 'ev.synthetic.b0', 'ev.synthetic.choice', 'Synthetic prompt')",
    )
    conn.execute(
        "INSERT INTO choice_option (option_id, event_id, beat_id, display_order, flow, text) "
        "VALUES ('opt.synthetic.a', 'ev.synthetic', 'ev.synthetic.b0', 0, 'end_event', "
        "'Synthetic option A')",
    )
    conn.execute(
        "INSERT INTO world_flag (flag_id, sort_order) VALUES ('flag.synthetic', 0)",
    )
    conn.execute(
        "INSERT INTO emotion (emotion_id, read_shift, lifetime, allowed_deltas) "
        "VALUES ('emotion.synthetic', 'none', 'event', '[5]')",
    )


class ByteCheckTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = pathlib.Path(self.tmp.name)
        self.year = self.root / 'year.json'
        shutil.copy2(YEAR, self.year)
        self.orig = {'year.json': self.year.read_bytes()}
        for rel in ACTOR_RUNTIME_FILES:
            dest = self.root / pathlib.Path(rel).name
            shutil.copy2(RUNTIME / rel, dest)
            self.orig[dest.name] = dest.read_bytes()

    def _restore(self):
        for name, data in self.orig.items():
            (self.root / name).write_bytes(data)

    def _check(self):
        out, err = io.StringIO(), io.StringIO()
        argv = [
            'check',
            '--year', str(self.year),
            '--seed-dir', str(SEED),
            '--runtime-root', str(RUNTIME),
            '--channel', 'development',
        ]
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = yeardb_cli.main(argv) or 0
        return code, out.getvalue(), err.getvalue()

    def _assert_check_fail(self, path, kind):
        code, _stdout, err = self._check()
        self.assertEqual(code, 1)
        self.assertEqual(err, f'FAIL: {path} differs from the seed export: {kind}\n')

    def _assert_m004(self, message):
        with self.assertRaises(CliError) as cm:
            migrate._year_and_actor_hashes(SEED, RUNTIME, self.year)
        self.assertEqual(cm.exception.code, 'M004')
        self.assertEqual(cm.exception.message, message)

    def test_crlf_year_then_actor(self):
        self.assertIn(b'\n', self.orig['year.json'])
        self.year.write_bytes(self.orig['year.json'].replace(b'\n', b'\r\n'))
        self._assert_check_fail(self.year, 'byte drift only (same JSON values)')
        self._assert_m004('phase-1 export differs: year.json')

        self._restore()
        actor = self.root / 'saeyan_actor.json'
        self.assertIn(b'\n', self.orig['saeyan_actor.json'])
        actor.write_bytes(self.orig['saeyan_actor.json'].replace(b'\n', b'\r\n'))
        self._assert_check_fail(actor, 'byte drift only (same JSON values)')
        self._assert_m004('phase-1 export differs: game/data/saeyan_actor.json')

    def test_bom_and_extra_lf(self):
        self.year.write_bytes(b'\xef\xbb\xbf' + self.orig['year.json'])
        self._assert_check_fail(self.year, 'content drift')
        self._assert_m004('phase-1 export differs: year.json')

        self._restore()
        self.year.write_bytes(self.orig['year.json'] + b'\n')
        self._assert_check_fail(self.year, 'byte drift only (same JSON values)')
        self._assert_m004('phase-1 export differs: year.json')


class SchemaCheckTests(unittest.TestCase):
    def test_null_checks_reject_and_valid_rows_pass(self):
        conn = _memory_schema()
        try:
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "INSERT INTO condition (kind, int_value) VALUES ('bondAtLeast', NULL)",
                )
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "INSERT INTO condition (kind, text_value) VALUES ('endingReason', NULL)",
                )
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "INSERT INTO condition (kind, int_value) VALUES ('affectionAtLeast', NULL)",
                )
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "INSERT INTO effect (option_id, seq, kind, amount) "
                    "VALUES ('opt.synthetic.a', 0, 'affection', NULL)",
                )
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "INSERT INTO effect (option_id, seq, kind, amount) "
                    "VALUES ('opt.synthetic.a', 0, 'bond', NULL)",
                )
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "INSERT INTO effect (option_id, seq, kind, scope) "
                    "VALUES ('opt.synthetic.a', 0, 'flag', NULL)",
                )
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "INSERT INTO condition (kind, scope) VALUES ('flag', NULL)",
                )
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "INSERT INTO mbti_type (code, sort_order) VALUES (NULL, 0)",
                )
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "INSERT INTO personality_pole (pole, axis, opposite_pole) "
                    "VALUES (NULL, 'EI', 'I')",
                )
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "INSERT INTO member (member_id, sort_order) VALUES (NULL, 0)",
                )

            _parents(conn)
            conn.execute(
                "INSERT INTO condition (kind, int_value) VALUES ('bondAtLeast', 50)",
            )
            conn.execute(
                "INSERT INTO condition (kind, text_value) "
                "VALUES ('endingReason', 'no_eligible_routes')",
            )
            conn.execute(
                "INSERT INTO condition (kind, cast_id, int_value) "
                "VALUES ('affectionAtLeast', 'cast.synthetic', 20)",
            )
            conn.execute(
                "INSERT INTO condition (kind, scope, world_flag_id) "
                "VALUES ('flag', 'world', 'flag.synthetic')",
            )
            conn.execute(
                "INSERT INTO effect (option_id, seq, kind, cast_id, amount) "
                "VALUES ('opt.synthetic.a', 0, 'affection', 'cast.synthetic', 5)",
            )
            conn.execute(
                "INSERT INTO effect (option_id, seq, kind, amount) "
                "VALUES ('opt.synthetic.a', 1, 'bond', 5)",
            )
            conn.execute(
                "INSERT INTO effect (option_id, seq, kind, scope, value, world_flag_id) "
                "VALUES ('opt.synthetic.a', 2, 'flag', 'world', 1, 'flag.synthetic')",
            )
        finally:
            conn.close()

    def test_cast_asset_emotion_guard_and_generated_column(self):
        conn = _memory_schema()
        try:
            _parents(conn)
            cols = [r[1] for r in conn.execute('PRAGMA table_info(cast_asset)')]
            self.assertNotIn('emotion_ref', cols)
            self.assertIn('emotion_id', cols)

            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "INSERT INTO cast_asset "
                    "(cast_id, use, affection_stage, emotion_id, asset_id) "
                    "VALUES ('cast.synthetic', 'emotion', -1, '', 'asset.scene.synthetic')",
                )
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "INSERT INTO cast_asset "
                    "(cast_id, use, affection_stage, emotion_id, asset_id) "
                    "VALUES ('cast.synthetic', 'base', -1, 'emotion.synthetic', "
                    "'asset.scene.synthetic')",
                )
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "INSERT INTO cast_asset "
                    "(cast_id, use, affection_stage, emotion_id, asset_id) "
                    "VALUES ('cast.synthetic', 'emotion', -1, 'emotion.unknown', "
                    "'asset.scene.synthetic')",
                )
            conn.execute(
                "INSERT INTO cast_asset "
                "(cast_id, use, affection_stage, emotion_id, asset_id) "
                "VALUES ('cast.synthetic', 'emotion', -1, 'emotion.synthetic', "
                "'asset.scene.synthetic')",
            )
            self.assertEqual(conn.execute('PRAGMA foreign_key_check').fetchall(), [])
        finally:
            conn.close()

    def test_live_seed_counts(self):
        # Invariant, not today's numbers: the tightened CHECKs and the emotion FK accept every live seed row.
        conn = yeardb.build(':memory:', SEED)
        try:
            for table in ('condition', 'cast_asset'):
                with (SEED / f'{table}.jsonl').open(encoding='utf-8') as fh:
                    expected = sum(1 for line in fh if line.strip())
                self.assertGreater(expected, 0, table)
                self.assertEqual(conn.execute(f'SELECT count(*) FROM {table}').fetchone()[0], expected, table)
            self.assertEqual(conn.execute(
                "SELECT count(*) FROM cast_asset WHERE (use = 'emotion') <> (emotion_id <> '')").fetchone()[0], 0)
        finally:
            conn.close()


class PacketV2Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.h = fx.Harness(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.h.restore)
        install_v2(self.h)
        self.ctx = _ctx(self.h)

    def test_v2_keys_location_intents_and_provenance(self):
        digest, packet = _bundle_hash(self.ctx)
        self.assertEqual(len(digest), 64)
        self.assertEqual(list(packet.keys()), list(packetmod.packet_keys(False)))
        self.assertEqual(packet['packetSchemaVersion'], 2)
        self.assertEqual(packet['situationTag'], TAG)
        self.assertEqual(
            packet['location'],
            {'id': LOC, 'origin': None, 'sourcePage': None},
        )
        self.assertEqual(
            [entry['registry'] for entry in packet['registryProvenance']],
            ['situation_tags', 'type_traps'],
        )
        self.assertEqual(packet['registryProvenance'][0]['sha256'], SHA_A)
        self.assertEqual(packet['registryProvenance'][1]['sha256'], SHA_B)
        self.assertEqual([opt['optionID'] for opt in packet['options']], V2_OPTIONS)
        self.assertEqual([opt['intentID'] for opt in packet['options']], INTENTS)
        for opt in packet['options']:
            self.assertEqual(set(opt), set(packetmod.PACKET_OPTION_KEYS))

        ranges = self.h.root / 'split-ranges.jsonl'
        fx.write_stage_ranges(ranges, fx.SPLIT_EVENT, fx.SPLIT_BEAT, fx.CAST, [20, 40])
        split_ctx = _ctx(self.h)
        split_ctx.stage_ranges_path = ranges
        conn = packetmod.open_content(split_ctx.content_db)
        try:
            rng = packetmod.stage_range_row(split_ctx, fx.SPLIT_EVENT, fx.SPLIT_BEAT, fx.CAST)
            split, _speaker = packetmod.build_packet_object(
                conn, fx.SPLIT_EVENT, fx.SPLIT_BEAT, fx.CAST, stage_range=rng,
            )
        finally:
            conn.close()
        self.assertEqual(list(split.keys()), list(packetmod.packet_keys(True)))
        self.assertEqual(split['stages'], [20, 40])

    def test_content_mutations_change_input_hash(self):
        original, _packet = _bundle_hash(self.ctx)
        conn = sqlite3.connect(str(self.h.content_db))
        conn.execute('PRAGMA foreign_keys=ON')
        try:
            conn.execute(
                "UPDATE template_beat SET situation_tag_id=NULL WHERE beat_id=?",
                (fx.BEAT,),
            )
            conn.commit()
            changed, _ = _bundle_hash(self.ctx)
            self.assertNotEqual(changed, original)
            conn.execute(
                "UPDATE template_beat SET situation_tag_id=? WHERE beat_id=?",
                (TAG, fx.BEAT),
            )
            conn.commit()
            self.assertEqual(_bundle_hash(self.ctx)[0], original)

            conn.execute(
                "UPDATE template_beat SET location_id=NULL WHERE beat_id=?",
                (fx.BEAT,),
            )
            conn.commit()
            changed, _ = _bundle_hash(self.ctx)
            self.assertNotEqual(changed, original)
            conn.execute(
                "UPDATE template_beat SET location_id=? WHERE beat_id=?",
                (LOC, fx.BEAT),
            )
            conn.commit()
            self.assertEqual(_bundle_hash(self.ctx)[0], original)

            conn.execute(
                "UPDATE choice_option SET intent_id=NULL WHERE option_id=?",
                (V2_OPTIONS[0],),
            )
            conn.commit()
            changed, _ = _bundle_hash(self.ctx)
            self.assertNotEqual(changed, original)
            conn.execute(
                "UPDATE choice_option SET intent_id=? WHERE option_id=?",
                (INTENTS[0], V2_OPTIONS[0]),
            )
            conn.commit()
            self.assertEqual(_bundle_hash(self.ctx)[0], original)

            conn.execute(
                "UPDATE registry_import SET file_sha256=? WHERE registry='situation_tags'",
                ('c' * 64,),
            )
            conn.commit()
            changed, _ = _bundle_hash(self.ctx)
            self.assertNotEqual(changed, original)
            conn.execute(
                "UPDATE registry_import SET file_sha256=? WHERE registry='situation_tags'",
                (SHA_A,),
            )
            conn.commit()
            self.assertEqual(_bundle_hash(self.ctx)[0], original)
        finally:
            conn.close()

    def test_v1_ingest_is_i301_and_stale_context_is_i303(self):
        code, stdout, err = self.h.packet()
        self.assertEqual(code, 0, err)
        doc = json.loads((self.h.out / 'packet.json').read_text(encoding='utf-8'))
        self.assertEqual(_run_count(self.h), 0)

        v1 = json.loads(json.dumps(doc))
        v1['bundle']['packet']['packetSchemaVersion'] = 1
        v1['inputHash'] = input_hash(v1['bundle'])
        v1_path = self.h.root / 'packet-v1.json'
        v1_path.write_text(json.dumps(v1), encoding='utf-8')
        code, stdout, err = self.h.run(
            ['ingest', '--run-id', 'run.v1', '--packet', str(v1_path)],
        )
        self.assertEqual(code, 1)
        self.assertEqual(err, I301_LINE)
        self.assertEqual(_run_count(self.h), 0)

        stale = json.loads(json.dumps(doc))
        stale['bundle']['packet']['situationTag'] = 'tag.stale'
        stale['inputHash'] = input_hash(stale['bundle'])
        stale_path = self.h.root / 'packet-stale.json'
        stale_path.write_text(json.dumps(stale), encoding='utf-8')
        code, stdout, err = self.h.run(
            ['ingest', '--run-id', 'run.i303', '--packet', str(stale_path)],
        )
        self.assertEqual(code, 1)
        self.assertEqual(
            err,
            f'ERROR I303: packet context differs from content for beat {fx.BEAT}\n',
        )
        self.assertEqual(_run_count(self.h), 0)


class ReviewRuleTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.h = fx.Harness(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.h.restore)
        install_v2(self.h)
        self.rule = rule_from_seed(self.h.seed)

    def _ingest(self, emotion_tag=None, agent_delta=None, rule_fn=None):
        rule_fn = self.rule if rule_fn is None else rule_fn
        code, stdout, err = self.h.packet()
        self.assertEqual(code, 0, err)
        hashed = stdout.strip().split()[1]
        obj = fx.base_output(hashed, options=V2_OPTIONS)
        if emotion_tag is not None:
            obj['reactions'][0]['emotionTag'] = emotion_tag
        if agent_delta is not None:
            obj['reactions'][0]['affectionDelta'] = agent_delta
        self.h.write_run('run.synthetic.1', output_obj=obj)
        code, stdout, err = self.h.run(
            ['ingest', '--run-id', 'run.synthetic.1', '--packet', str(self.h.out / 'packet.json')],
            rule_fn=rule_fn,
        )
        self.assertEqual(code, 0, err)
        return hashed

    def _changed_line(self, stored_delta, current_delta, stored_trap, current_trap, stored_tag, current_tag):
        return (
            f'RULE_CHANGED 1 stored_delta={stored_delta} current_delta={current_delta} '
            f'stored_trap={stored_trap} current_trap={current_trap} '
            f'stored_tag={stored_tag} current_tag={current_tag}\n'
        )

    def test_trap_delta_change_refuses_approve_and_lists_stale_rule(self):
        self._ingest()
        conn = self.h.conn()
        try:
            row = conn.execute(
                'SELECT * FROM candidate WHERE option_id=?', (V2_OPTIONS[0],),
            ).fetchone()
            self.assertEqual(row['candidate_id'], 1)
            self.assertEqual(row['rule_delta'], 5)
            self.assertEqual(row['rule_trap_id'], TRAP)
            self.assertEqual(row['tag_status'], 'ok')
        finally:
            conn.close()

        _patch_jsonl(
            self.h.seed / 'type_trap.jsonl',
            lambda r: r.get('trap_id') == TRAP,
            lambda r: r.__setitem__('delta', -5),
        )
        self.h.rebuild_content()
        agent_before = _sha(self.h.agent_db)
        seed_before = _seed_hashes(self.h.seed)
        changed = self._changed_line(5, -5, TRAP, TRAP, 'ok', 'ok')

        code, stdout, err = self.h.run(['review', 'approve', '1'], rule_fn=self.rule)
        self.assertEqual(code, 1)
        self.assertEqual(err, changed + R302_LINE)
        self.assertEqual(stdout, '')
        self.assertEqual(_sha(self.h.agent_db), agent_before)
        self.assertEqual(_seed_hashes(self.h.seed), seed_before)

        code, stdout, err = self.h.run(
            ['review', 'approve', '1', '--write-seed'], rule_fn=self.rule,
        )
        self.assertEqual(code, 1)
        self.assertEqual(err, SEED_WARNING + changed + R302_LINE)
        self.assertEqual(stdout, '')
        self.assertEqual(_sha(self.h.agent_db), agent_before)
        self.assertEqual(_seed_hashes(self.h.seed), seed_before)
        conn = self.h.conn()
        try:
            row = conn.execute(
                'SELECT review_status, approved_delta FROM candidate WHERE candidate_id=1',
            ).fetchone()
            self.assertEqual(row['review_status'], 'pending')
            self.assertIsNone(row['approved_delta'])
            self.assertEqual(conn.execute('SELECT count(*) FROM review_log').fetchone()[0], 0)
        finally:
            conn.close()

        _patch_jsonl(
            self.h.seed / 'type_trap.jsonl',
            lambda r: r.get('trap_id') == TRAP,
            lambda r: r.__setitem__('delta', 5),
        )
        self.h.rebuild_content()
        code, stdout, err = self.h.run(['review', 'approve', '1'], rule_fn=self.rule)
        self.assertEqual(code, 0, err)
        self.assertTrue(stdout.startswith('APPROVED 1\n'), stdout)

        _patch_jsonl(
            self.h.seed / 'type_trap.jsonl',
            lambda r: r.get('trap_id') == TRAP,
            lambda r: r.__setitem__('delta', -5),
        )
        self.h.rebuild_content()
        code, stdout, err = self.h.run(['review', 'stale'], rule_fn=self.rule)
        self.assertEqual(code, 0, err)
        self.assertEqual(
            stdout,
            'ID\tEVENT\tBEAT\tOPTION\tCAST\tREASONS\n'
            f'1\t{fx.EVENT}\t{fx.BEAT}\t{V2_OPTIONS[0]}\t{fx.CAST}\trule\n',
        )

    def test_trap_id_and_allowed_deltas_refuse(self):
        self._ingest()
        _patch_jsonl(
            self.h.seed / 'type_trap.jsonl',
            lambda r: r.get('trap_id') == TRAP,
            lambda r: r.__setitem__('trap_id', 'trap.synthetic.other'),
        )
        self.h.rebuild_content()
        code, stdout, err = self.h.run(['review', 'approve', '1'], rule_fn=self.rule)
        self.assertEqual(code, 1)
        self.assertEqual(
            err,
            self._changed_line(5, 5, TRAP, 'trap.synthetic.other', 'ok', 'ok') + R302_LINE,
        )

        _patch_jsonl(
            self.h.seed / 'type_trap.jsonl',
            lambda r: r.get('trap_id') == 'trap.synthetic.other',
            lambda r: r.__setitem__('trap_id', TRAP),
        )
        self.h.rebuild_content()

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        other = fx.Harness(tmp.name)
        self.addCleanup(other.restore)
        install_v2(other)
        other_rule = rule_from_seed(other.seed)
        code, stdout, err = other.packet()
        self.assertEqual(code, 0, err)
        hashed = stdout.strip().split()[1]
        obj = fx.base_output(hashed, options=V2_OPTIONS)
        obj['reactions'][0]['emotionTag'] = 'flutter'
        other.write_run('run.synthetic.1', output_obj=obj)
        code, stdout, err = other.run(
            ['ingest', '--run-id', 'run.synthetic.1', '--packet', str(other.out / 'packet.json')],
            rule_fn=other_rule,
        )
        self.assertEqual(code, 0, err)
        _patch_jsonl(
            other.seed / 'emotion.jsonl',
            lambda r: r.get('emotion_id') == 'flutter',
            lambda r: r.__setitem__('allowed_deltas', '[-5]'),
        )
        other.rebuild_content()
        code, stdout, err = other.run(['review', 'approve', '1'], rule_fn=other_rule)
        self.assertEqual(code, 1)
        self.assertEqual(
            err,
            self._changed_line(5, 5, TRAP, TRAP, 'ok', 'conflict') + R302_LINE,
        )

    def test_unchanged_rule_approves_rule_delta_and_r304_without_adapter(self):
        table = {
            V2_OPTIONS[0]: (5, TRAP),
            V2_OPTIONS[1]: (-5, None),
            V2_OPTIONS[2]: (0, None),
        }
        stub = rule_stub_from_table(table)
        self._ingest(agent_delta=-5, rule_fn=stub)
        conn = self.h.conn()
        try:
            row = conn.execute(
                'SELECT * FROM candidate WHERE candidate_id=1',
            ).fetchone()
            self.assertEqual(row['agent_delta'], -5)
            self.assertEqual(row['rule_delta'], 5)
        finally:
            conn.close()
        code, stdout, err = self.h.run(['review', 'approve', '1'], rule_fn=stub)
        self.assertEqual(code, 0, err)
        conn = self.h.conn()
        try:
            row = conn.execute(
                'SELECT * FROM candidate WHERE candidate_id=1',
            ).fetchone()
            self.assertEqual(row['approved_delta'], 5)
            self.assertNotEqual(row['approved_delta'], row['agent_delta'])
        finally:
            conn.close()

        code, stdout, err = self.h.run(['review', 'stale'], rule_fn=None)
        self.assertEqual(code, 1)
        self.assertEqual(
            err,
            'ERROR R304: approval refused: no current rule result for candidate 1\n',
        )

        fresh = tempfile.TemporaryDirectory()
        self.addCleanup(fresh.cleanup)
        h2 = fx.Harness(fresh.name)
        self.addCleanup(h2.restore)
        install_v2(h2)
        stub2 = rule_stub_from_table(table)
        code, stdout, err = h2.packet()
        hashed = stdout.strip().split()[1]
        obj = fx.base_output(hashed, options=V2_OPTIONS)
        h2.write_run('run.synthetic.1', output_obj=obj)
        h2.run(
            ['ingest', '--run-id', 'run.synthetic.1', '--packet', str(h2.out / 'packet.json')],
            rule_fn=stub2,
        )
        code, stdout, err = h2.run(['review', 'approve', '1'], rule_fn=None)
        self.assertEqual(code, 1)
        self.assertEqual(
            err,
            'ERROR R304: approval refused: no current rule result for candidate 1\n',
        )
        conn = h2.conn()
        try:
            row = conn.execute(
                'SELECT review_status, approved_delta FROM candidate WHERE candidate_id=1',
            ).fetchone()
            self.assertEqual(row['review_status'], 'pending')
            self.assertIsNone(row['approved_delta'])
        finally:
            conn.close()


if __name__ == '__main__':
    unittest.main()

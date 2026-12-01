#!/usr/bin/env python3
"""F23 trap tables: migration 010, F169–F172, sync-registry, CSV, trap_value."""
import copy, datetime, json, pathlib, shutil, sqlite3, sys, tempfile, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import change_fixture as fx  # noqa: E402
import yeardb  # noqa: E402
from yeardb.csv_export import render_csv_files  # noqa: E402
from yeardb.registry import EXPECTED_SHA256, SITUATION_TAGS_FILE, TYPE_TRAPS_FILE  # noqa: E402

EMOTION_ROWS = (
    ('disappointment', 'capPositive', 'event'),
    ('flutter', 'negativeToNeutral', 'event'),
    ('hurt', 'capPositive', 'next_choice'),
    ('jealousy', 'neutralToNegative', 'event'),
    ('moved', 'negativeToNeutral', 'event'),
    ('sulk', 'capPositive', 'event'),
    ('wariness', 'none', 'event'),
)
INTENTS = (
    'after_crowd_peak.join_crowd',
    'after_crowd_peak.quiet_company',
    'after_crowd_peak.part_now',
)
TRAP_CSV_ONE = (
    '\ufeff유형,상황 태그,하는 일,값,감정 꼬리표,근거,힌트 초안,수첩 초안,ID\n'
    'ENFP,Synthetic situation,Synthetic intent,+5,경계심,synthetic-ref,'
    'Synthetic hint,Synthetic journal,trap.synthetic.quiet\n'
)


def _emotions():
    return [
        {
            'emotion_id': eid, 'read_shift': shift, 'lifetime': life, 'enabled': 1,
            'note': None, 'source': None,
            'allowed_deltas': json.dumps(yeardb.PUBLISHED_ALLOWED_DELTAS[eid], separators=(',', ':')),
        }
        for eid, shift, life in EMOTION_ROWS
    ]


def _trap_row(trap_id, mbti, tag, intent, delta, emotion, doc='synthetic-ref'):
    return {
        'trap_id': trap_id, 'mbti': mbti, 'situation_tag_id': tag, 'intent_id': intent,
        'delta': delta, 'emotion_tag': emotion, 'type_doc_ref': doc,
        'evidence': None, 'hint_text_key': None, 'journal_text_key': None,
        'hint_text_draft': None, 'journal_text_draft': None,
    }


def _copy_imports(dest_repo, mutate_traps=None):
    src = fx.REPO / 'db/imports'
    dest = pathlib.Path(dest_repo) / 'db/imports'
    dest.mkdir(parents=True)
    shutil.copy2(src / 'identity-portraits-2026-11-25.json', dest / 'identity-portraits-2026-11-25.json')
    reg = dest / 'mbti-registry'
    reg.mkdir()
    shutil.copy2(src / 'mbti-registry' / SITUATION_TAGS_FILE, reg / SITUATION_TAGS_FILE)
    data = (src / 'mbti-registry' / TYPE_TRAPS_FILE).read_bytes()
    if mutate_traps is not None:
        data = mutate_traps(data)
    (reg / TYPE_TRAPS_FILE).write_bytes(data)
    return dest


def _write_snapshot(dest, tags_obj, traps_obj):
    dest = pathlib.Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    (dest / SITUATION_TAGS_FILE).write_text(
        json.dumps(tags_obj, ensure_ascii=False, indent=1) + '\n', encoding='utf-8',
    )
    (dest / TYPE_TRAPS_FILE).write_text(
        json.dumps(traps_obj, ensure_ascii=False, indent=1) + '\n', encoding='utf-8',
    )
    return dest


def _load_registry_json():
    src = fx.REPO / 'db/imports/mbti-registry'
    tags = json.loads((src / SITUATION_TAGS_FILE).read_text(encoding='utf-8'))
    traps = json.loads((src / TYPE_TRAPS_FILE).read_text(encoding='utf-8'))
    return tags, traps


def _add_synthetic_arrival(tags, traps):
    tags['registryVersion'] = 2
    tags['situation_tags'].append({
        'situation_tag_id': 'synthetic.arrival',
        'label_ko': 'Synthetic situation',
        'description_ko': 'Synthetic description',
    })
    tags['option_intents'].append({
        'intent_id': 'synthetic.arrival.wait',
        'situation_tag_id': 'synthetic.arrival',
        'label_ko': 'Synthetic intent',
    })
    traps['type_traps'].append({
        'trap_id': 'trap.ENFP.synthetic.arrival.wait',
        'mbti': 'ENFP',
        'situation_tag_id': 'synthetic.arrival',
        'intent_id': 'synthetic.arrival.wait',
        'delta': 5,
        'emotion_tag': 'wariness',
        'type_doc_ref': 'synthetic-ref',
        'evidence': None,
        'hint_text_key': None,
        'journal_text_key': None,
        'hint_text_draft': 'Synthetic hint',
        'journal_text_draft': 'Synthetic journal',
    })


class F23MigrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = pathlib.Path(self.tmp.name)
        self.seed = self.root / 'seed'
        self.migrations = self.root / 'migrations'
        self.highlight = self.root / 'highlight'
        self.highlight.mkdir()
        fx.copy_repo_seed(self.seed)
        fx.copy_migrations(self.migrations)

    def _migrate_argv(self, *extra):
        return [
            '--seed-dir', str(self.seed),
            '--migrations-dir', str(self.migrations),
            '--runtime-root', str(fx.RUNTIME),
            '--repo-root', str(fx.REPO),
            '--year', str(fx.YEAR),
            *extra,
        ]

    def _run_migrate(self, *extra):
        with fx.highlight_env(self.highlight):
            return fx.run_migrate(self._migrate_argv(*extra))

    def test_chain_v1_to_11_counts_k1_noop(self):
        before_reg = {
            name: (fx.REPO / 'db/imports/mbti-registry' / name).read_bytes()
            for name in (SITUATION_TAGS_FILE, TYPE_TRAPS_FILE)
        }
        code, stdout, err = self._run_migrate()
        self.assertEqual(code, 0, err)
        self.assertEqual(stdout, f'MIGRATED 1 -> {fx.FORMAT} steps={fx.STEPS_CSV}\n')
        self.assertEqual(yeardb.seed_format_version(self.seed), fx.FORMAT)
        fx.assert_k1(self, self.seed, self.highlight)
        conn = yeardb.build(':memory:', self.seed)
        try:
            self.assertEqual(conn.execute('SELECT count(*) FROM situation_tag').fetchone()[0], 21)
            self.assertEqual(conn.execute('SELECT count(*) FROM option_intent').fetchone()[0], 63)
            self.assertEqual(conn.execute('SELECT count(*) FROM type_trap').fetchone()[0], 44)
            self.assertEqual(conn.execute('SELECT count(*) FROM registry_import').fetchone()[0], 2)
            self.assertEqual(conn.execute('PRAGMA foreign_key_check').fetchall(), [])
            n_intent = conn.execute(
                'SELECT count(*) FROM choice_option WHERE intent_id IS NOT NULL',
            ).fetchone()[0]
            self.assertEqual(n_intent, 0)
        finally:
            conn.close()
        after = fx.snapshot_jsonl(self.seed)
        code, stdout, err = self._run_migrate()
        self.assertEqual(code, 0, err)
        self.assertEqual(stdout, f'NOOP seed_format_version={fx.FORMAT}\n')
        self.assertEqual(fx.snapshot_jsonl(self.seed), after)
        code, stdout, err = self._run_migrate('--check')
        self.assertEqual(code, 0, err)
        self.assertEqual(stdout, f'OK migration: seed_format_version={fx.FORMAT} pending=0\n')
        for name, data in before_reg.items():
            self.assertEqual((fx.REPO / 'db/imports/mbti-registry' / name).read_bytes(), data)

    def test_m005_mutated_hash_leaves_seed(self):
        before = fx.snapshot_jsonl(self.seed)
        repo = self.root / 'repo'
        def _flip(data):
            buf = bytearray(data)
            buf[0] ^= 0x01
            return bytes(buf)

        _copy_imports(repo, mutate_traps=_flip)
        with fx.highlight_env(self.highlight):
            code, stdout, err = fx.run_migrate([
                '--seed-dir', str(self.seed),
                '--migrations-dir', str(self.migrations),
                '--runtime-root', str(fx.RUNTIME),
                '--repo-root', str(repo),
                '--year', str(fx.YEAR),
            ])
        self.assertEqual(code, 1)
        self.assertTrue(err.startswith('ERROR M005: registry sha256 mismatch: type_traps.json expected='))
        self.assertIn(EXPECTED_SHA256[TYPE_TRAPS_FILE], err)
        self.assertEqual(stdout, '')
        self.assertEqual(fx.snapshot_jsonl(self.seed), before)
        self.assertEqual(yeardb.seed_format_version(self.seed), 1)

    def test_check_fk_rejects(self):
        code, stdout, err = self._run_migrate()
        self.assertEqual(code, 0, err)
        conn = yeardb.build(':memory:', self.seed)
        n = conn.execute('SELECT count(*) FROM type_trap').fetchone()[0]
        try:
            cases = [
                _trap_row(
                    'trap.synthetic.bad', 'ENFP', 'after_crowd_peak',
                    'after_crowd_peak.quiet_company', 3, None,
                ),
                _trap_row(
                    'trap.synthetic.bad', 'XXXX', 'after_crowd_peak',
                    'after_crowd_peak.quiet_company', 5, None,
                ),
                _trap_row(
                    'trap.synthetic.bad', 'ENFP', 'own_topic',
                    'after_crowd_peak.join_crowd', 5, None,
                ),
                _trap_row(
                    'trap.synthetic.bad', 'ENFP', 'after_crowd_peak',
                    'after_crowd_peak.quiet_company', 5, None, '',
                ),
            ]
            cols = (
                'trap_id,mbti,situation_tag_id,intent_id,delta,emotion_tag,'
                'type_doc_ref,evidence,hint_text_key,journal_text_key,'
                'hint_text_draft,journal_text_draft'
            )
            for row in cases:
                with self.assertRaises(sqlite3.IntegrityError):
                    conn.execute(
                        f'INSERT INTO type_trap ({cols}) VALUES ('
                        f'{",".join("?" * 12)})',
                        [row[c.strip()] for c in cols.split(',')],
                    )
                conn.rollback()
                self.assertEqual(conn.execute('SELECT count(*) FROM type_trap').fetchone()[0], n)
        finally:
            conn.close()


class F23LookupCsvTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = pathlib.Path(self.tmp.name)
        self.seed = self.root / 'seed'
        self.migrations = self.root / 'migrations'
        self.highlight = self.root / 'highlight'
        self.highlight.mkdir()

    def test_trap_value_hit_miss(self):
        fx.copy_repo_seed(self.seed)
        fx.copy_migrations(self.migrations)
        with fx.highlight_env(self.highlight):
            code, stdout, err = fx.run_migrate([
                '--seed-dir', str(self.seed), '--migrations-dir', str(self.migrations),
                '--runtime-root', str(fx.RUNTIME), '--repo-root', str(fx.REPO),
                '--year', str(fx.YEAR),
            ])
        self.assertEqual(code, 0, err)
        conn = yeardb.build(':memory:', self.seed)
        try:
            self.assertEqual(
                yeardb.trap_value(conn, 'ENFP', 'after_crowd_peak', 'after_crowd_peak.quiet_company'),
                (5, 'trap.ENFP.after_crowd_peak.quiet_company'),
            )
            self.assertIsNone(yeardb.trap_value(conn, 'ENFP', 'after_crowd_peak', 'missing.intent'))
        finally:
            conn.close()

    def test_hamjeong_csv_bytes_and_x003(self):
        rows = fx.synthetic_rows()
        rows['emotion'] = _emotions()
        rows['situation_tag'] = [{
            'situation_tag_id': 'synthetic.quiet',
            'label_ko': 'Synthetic situation',
            'description_ko': 'Synthetic description',
            'sort_order': 0,
        }]
        rows['option_intent'] = [{
            'intent_id': 'synthetic.quiet',
            'situation_tag_id': 'synthetic.quiet',
            'label_ko': 'Synthetic intent',
            'sort_order': 0,
        }]
        rows['type_trap'] = [_trap_row(
            'trap.synthetic.quiet', 'ENFP', 'synthetic.quiet', 'synthetic.quiet',
            5, 'wariness', 'synthetic-ref',
        )]
        rows['type_trap'][0]['hint_text_draft'] = 'Synthetic hint'
        rows['type_trap'][0]['journal_text_draft'] = 'Synthetic journal'
        dest = self.root / 'csv-seed'
        yeardb.write_seed(rows, dest)
        conn = yeardb.build(':memory:', dest)
        try:
            files = render_csv_files(conn)
        finally:
            conn.close()
        self.assertEqual(files['함정.csv'].decode('utf-8'), TRAP_CSV_ONE)

        rows['type_trap'][0]['hint_text_draft'] = '=1+1'
        yeardb.write_seed(rows, dest)
        conn = yeardb.build(':memory:', dest)
        try:
            with self.assertRaises(yeardb.CliError) as cm:
                render_csv_files(conn)
            self.assertEqual(cm.exception.code, 'X003')
        finally:
            conn.close()


def _prepare_f169(cat, quiet_delta=5, quiet_authored=0, crowd_authored=5):
    old_cast, new_cast = fx.CAST, 'cast.synthetic'
    old_beat, new_beat = fx.BEAT, 'ev.synthetic.b100'
    opt_map = dict(zip(fx.OPTIONS, ['ev.synthetic.a', 'ev.synthetic.b', 'ev.synthetic.c']))
    for _table, table_rows in cat.rows.items():
        for r in table_rows:
            for k, v in list(r.items()):
                if v == old_cast:
                    r[k] = new_cast
                elif v == old_beat:
                    r[k] = new_beat
                elif isinstance(v, str) and v in opt_map:  # values may be dict/list (e.g. extra_json)
                    r[k] = opt_map[v]
    cat.rows['emotion'] = _emotions()
    cat.rows['situation_tag'] = [{
        'situation_tag_id': 'after_crowd_peak',
        'label_ko': '사람 많은 일정을 막 끝낸 직후',
        'description_ko': '하루 종일 사람들 사이에서 움직인 뒤 한숨 돌리는 순간',
        'sort_order': 0,
    }]
    cat.rows['option_intent'] = [
        {
            'intent_id': INTENTS[0], 'situation_tag_id': 'after_crowd_peak',
            'label_ko': '무리 속으로 데려가 더 어울린다', 'sort_order': 0,
        },
        {
            'intent_id': INTENTS[1], 'situation_tag_id': 'after_crowd_peak',
            'label_ko': '조용한 곳에서 곁에 있어 준다', 'sort_order': 1,
        },
        {
            'intent_id': INTENTS[2], 'situation_tag_id': 'after_crowd_peak',
            'label_ko': '수고했다고 하고 각자 쉰다', 'sort_order': 2,
        },
    ]
    cat.rows['type_trap'] = [
        _trap_row(
            'trap.ENFP.after_crowd_peak.join_crowd', 'ENFP', 'after_crowd_peak',
            INTENTS[0], -5, 'hurt', 'docs/research/mbti/types/ENFP.md#7.5 (v10)',
        ),
        _trap_row(
            'trap.ENFP.after_crowd_peak.quiet_company', 'ENFP', 'after_crowd_peak',
            INTENTS[1], quiet_delta, 'moved', 'docs/research/mbti/types/ENFP.md#7.5 (v10)',
        ),
    ]
    for beat in cat.rows['template_beat']:
        if beat['beat_id'] == new_beat:
            beat['situation_tag_id'] = 'after_crowd_peak'
    options = [r for r in cat.rows['choice_option'] if r['beat_id'] == new_beat]
    options.sort(key=lambda r: r['display_order'])
    amounts = [crowd_authored, quiet_authored, 0]
    authored = []
    for opt, intent, amount in zip(options, INTENTS, amounts):
        opt['intent_id'] = intent
        authored.append({'option_id': opt['option_id'], 'slot': new_cast, 'amount': amount})
    cat.rows['beat_option_authored'] = authored
    cat.rewrite()
    return cat


class F23ExportCheckTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = pathlib.Path(self.tmp.name)

    def _conn(self, cat):
        return yeardb.build(':memory:', cat.seed)

    def test_f169_pass_and_fail(self):
        cat = _prepare_f169(fx.Catalog(self.root / 'pass'))
        conn = self._conn(cat)
        try:
            warnings = yeardb.check_f23_traps(conn)
            self.assertEqual(warnings, [])
        finally:
            conn.close()

        cat = _prepare_f169(fx.Catalog(self.root / 'fail'), quiet_delta=0)
        conn = self._conn(cat)
        try:
            with self.assertRaises(yeardb.CliError) as cm:
                yeardb.check_f23_traps(conn)
            self.assertEqual(cm.exception.code, 'F169')
            self.assertEqual(cm.exception.message, '이길 길 없음: ev.synthetic.b100/cast.synthetic/cast.synthetic')
        finally:
            conn.close()

    def test_f170_warn_equal_plus_five(self):
        cat = _prepare_f169(fx.Catalog(self.root / 'f170'), quiet_authored=5)
        conn = self._conn(cat)
        try:
            warnings = yeardb.check_f23_traps(conn)
            self.assertEqual(len(warnings), 1)
            self.assertEqual(warnings[0][0], 'F170')
            self.assertEqual(
                warnings[0][2],
                '예상과 반대 아님: ev.synthetic.b100/cast.synthetic/'
                'ev.synthetic.b/trap.ENFP.after_crowd_peak.quiet_company',
            )
        finally:
            conn.close()

    def test_f171_limits_and_beat_invariant(self):
        boundary = datetime.date(2024, 10, 25)
        base = {
            'display_order': 0, 'order_key': 0,
            'not_before': '2024-01-01', 'not_after': '2024-01-01',
        }
        beat_two_tags = [
            dict(base, beat_id='ev.synthetic.b100', event_id='ev.synthetic',
                 cast_id='cast.synthetic', situation_tag_id='after_crowd_peak'),
            dict(base, beat_id='ev.synthetic.b100', event_id='ev.synthetic',
                 cast_id='cast.synthetic', situation_tag_id='own_topic'),
        ]
        hit = yeardb.f171_first_violation(beat_two_tags, boundary)
        self.assertEqual(hit[0], 'F171')
        self.assertEqual(hit[1], '함정 개수 상한: beat ev.synthetic.b100 count=2 max=1')

        two_beats = [
            dict(base, beat_id='ev.synthetic.b100', event_id='ev.synthetic',
                 cast_id='cast.synthetic', situation_tag_id='after_crowd_peak'),
            dict(base, beat_id='ev.synthetic.b200', event_id='ev.synthetic',
                 cast_id='cast.synthetic', situation_tag_id='after_crowd_peak', order_key=200),
        ]
        hit = yeardb.f171_first_violation(two_beats, boundary)
        self.assertEqual(
            hit[1],
            '함정 개수 상한: event ev.synthetic cast cast.synthetic count=2 max=1',
        )

        three = [
            dict(base, beat_id=f'ev.s{i}.b100', event_id=f'ev.s{i}',
                 cast_id='cast.synthetic', situation_tag_id='after_crowd_peak',
                 display_order=i)
            for i in range(3)
        ]
        hit = yeardb.f171_first_violation(three, boundary)
        self.assertEqual(
            hit[1],
            '함정 개수 상한: before October cast cast.synthetic count=3 max=2',
        )

        cat = _prepare_f169(fx.Catalog(self.root / 'f171'))
        second = copy.deepcopy(
            [b for b in cat.rows['template_beat'] if b['beat_id'] == 'ev.synthetic.b100'][0],
        )
        second['beat_id'] = 'ev.synthetic.b200'
        second['order_key'] = 200
        cat.rows['template_beat'].append(second)
        extra_opts = []
        extra_authored = []
        for i, intent in enumerate(INTENTS):
            oid = f'ev.synthetic.b200.{i}'
            extra_opts.append({
                'option_id': oid, 'event_id': 'ev.synthetic', 'beat_id': 'ev.synthetic.b200',
                'display_order': i, 'appeal': None, 'intent_id': intent, 'favors_slot': None,
                'soothe_for_emotion': None, 'flow': 'end_event', 'text': f'Synthetic {i}',
                'text_key': None, 'requires_condition_id': None,
                'visible_when_condition_id': None, 'enabled_when_condition_id': None,
                'response_contract': None, 'extra_json': {},
            })
            extra_authored.append({'option_id': oid, 'slot': 'cast.synthetic', 'amount': 0})
        cat.rows['choice'].append({
            'event_id': 'ev.synthetic', 'beat_id': 'ev.synthetic.b200',
            'choice_id': 'ev.synthetic.choice2', 'prompt': 'Synthetic prompt 2',
            'choice_family': 'authored',
        })
        cat.rows['choice_option'].extend(extra_opts)
        cat.rows['beat_option_authored'].extend(extra_authored)
        cat.rewrite()
        conn = self._conn(cat)
        try:
            with self.assertRaises(yeardb.CliError) as cm:
                yeardb.check_f171(conn)
            self.assertEqual(cm.exception.code, 'F171')
            self.assertEqual(
                cm.exception.message,
                '함정 개수 상한: event ev.synthetic cast cast.synthetic count=2 max=1',
            )
            tags = [
                r[0] for r in conn.execute(
                    'SELECT COUNT(DISTINCT situation_tag_id) FROM template_beat '
                    'WHERE situation_tag_id IS NOT NULL GROUP BY beat_id',
                )
            ]
            self.assertTrue(all(n <= 1 for n in tags))
        finally:
            conn.close()

        three_cat = _prepare_f169(fx.Catalog(self.root / 'f171-oct'))
        # the extra events use these dates; availability dates must exist in the calendar (FK)
        for d in ('2024-02-01', '2024-10-25'):
            three_cat.rows['calendar_entry'].append(dict(
                three_cat.rows['calendar_entry'][0], entry_id='cal.synthetic.' + d, date=d))
        three_cat.rows['event'].append({
            'event_id': 'ev.oct', 'title': 'Synthetic october', 'type': 'mandatory',
            'cast_id': None, 'repeat_policy': 'mandatory-once', 'scene_id': fx.SCENE,
            'purpose': 'Synthetic october.', 'display_order': 9,
            'not_before': '2024-10-25', 'not_after': '2024-10-25',
            'requires_introduction': 0, 'requires_world_flag_id': None,
            'requires_selected_route_id': None, 'open_condition_id': None,
            'resolved_ending_id': None, 'activity_cost': None, 'extra_json': {},
        })
        three_cat.rows['template_beat'].append({
            'beat_id': 'ev.oct.b0', 'event_id': 'ev.oct', 'order_key': 0, 'title': None,
            'stage_split': 0, 'location_id': None, 'season': None, 'weather': None,
            'time_of_day': None, 'situation_tag_id': None, 'note': None, 'source': None,
        })
        three_cat.rows['boundary'] = [{
            'boundary_id': 'b.route', 'kind': 'route', 'after_event_id': 'ev.oct',
            'route_id': None, 'zero_candidate_ending_id': 'end.synthetic',
            'decline_reason': None, 'one_candidate': None, 'priority': None,
            'resolution': None, 'sort_order': 0,
        }]
        for i in range(2):
            eid = f'ev.extra{i}'
            bid = eid + '.b100'
            three_cat.rows['event'].append({
                'event_id': eid, 'title': f'Synthetic extra {i}', 'type': 'mandatory',
                'cast_id': 'cast.synthetic', 'repeat_policy': 'mandatory-once',
                'scene_id': fx.SCENE, 'purpose': 'Synthetic extra.',
                'display_order': 10 + i, 'not_before': '2024-02-01', 'not_after': '2024-02-01',
                'requires_introduction': 0, 'requires_world_flag_id': None,
                'requires_selected_route_id': None, 'open_condition_id': None,
                'resolved_ending_id': None, 'activity_cost': None, 'extra_json': {},
            })
            three_cat.rows['event_cast_binding'].append(
                {'event_id': eid, 'cast_id': 'cast.synthetic', 'role': 'active', 'seq': 0},
            )
            three_cat.rows['event_cast_binding'].append(
                {'event_id': eid, 'cast_id': 'cast.synthetic', 'role': 'effect_target', 'seq': 0},
            )
            three_cat.rows['template_beat'].append({
                'beat_id': bid, 'event_id': eid, 'order_key': 100, 'title': None,
                'stage_split': 0, 'location_id': None, 'season': None, 'weather': None,
                'time_of_day': None, 'situation_tag_id': 'after_crowd_peak',
                'note': None, 'source': None,
            })
            three_cat.rows['choice'].append({
                'event_id': eid, 'beat_id': bid, 'choice_id': eid + '.choice',
                'prompt': 'Synthetic', 'choice_family': 'authored',
            })
            for j, intent in enumerate(INTENTS):
                oid = f'{eid}.{j}'
                three_cat.rows['choice_option'].append({
                    'option_id': oid, 'event_id': eid, 'beat_id': bid, 'display_order': j,
                    'appeal': None, 'intent_id': intent, 'favors_slot': None,
                    'soothe_for_emotion': None, 'flow': 'end_event', 'text': f'Synthetic {j}',
                    'text_key': None, 'requires_condition_id': None,
                    'visible_when_condition_id': None, 'enabled_when_condition_id': None,
                    'response_contract': None, 'extra_json': {},
                })
                three_cat.rows['beat_option_authored'].append(
                    {'option_id': oid, 'slot': 'cast.synthetic', 'amount': 0},
                )
        three_cat.rewrite()
        conn = self._conn(three_cat)
        try:
            with self.assertRaises(yeardb.CliError) as cm:
                yeardb.check_f171(conn)
            self.assertEqual(
                cm.exception.message,
                '함정 개수 상한: before October cast cast.synthetic count=3 max=2',
            )
        finally:
            conn.close()

    def test_f172_sql_and_mock(self):
        with self.assertRaises(yeardb.CliError) as cm:
            yeardb.check_f172([{'trap_id': 'trap.synthetic.bad', 'type_doc_ref': '   '}])
        self.assertEqual(cm.exception.code, 'F172')
        self.assertEqual(cm.exception.message, '함정 근거 없음: trap.synthetic.bad')


class F23SyncTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = pathlib.Path(self.tmp.name)
        self.seed = self.root / 'seed'
        self.migrations = self.root / 'migrations'
        self.highlight = self.root / 'highlight'
        self.highlight.mkdir()
        fx.copy_repo_seed(self.seed)
        fx.copy_migrations(self.migrations)
        with fx.highlight_env(self.highlight):
            code, stdout, err = fx.run_migrate([
                '--seed-dir', str(self.seed), '--migrations-dir', str(self.migrations),
                '--runtime-root', str(fx.RUNTIME), '--repo-root', str(fx.REPO),
                '--year', str(fx.YEAR),
            ])
        self.assertEqual(code, 0, err)

    def _sync(self, directory, *extra):
        with fx.highlight_env(self.highlight):
            return fx.run_yeardb([
                'sync-registry', '--dir', str(directory),
                '--seed-dir', str(self.seed),
                '--runtime-root', str(fx.RUNTIME),
                '--year', str(fx.YEAR),
                *extra,
            ])

    def test_noop_original_snapshot(self):
        code, stdout, err = self._sync(fx.REPO / 'db/imports/mbti-registry')
        self.assertEqual(code, 0, err)
        self.assertEqual(stdout, 'NOOP registry: situation_tags=21 option_intents=63 type_traps=44\n')

    def test_added_g002_check_and_noop(self):
        tags, traps = _load_registry_json()
        _add_synthetic_arrival(tags, traps)
        snap = _write_snapshot(self.root / 'snap-add', tags, traps)
        before = fx.snapshot_jsonl(self.seed)
        code, stdout, err = self._sync(snap)
        self.assertEqual(code, 1)
        self.assertEqual(err, 'ERROR G002: source commit unavailable for registry snapshot\n')
        self.assertEqual(stdout, '')
        self.assertEqual(fx.snapshot_jsonl(self.seed), before)

        code, stdout, err = self._sync(snap, '--check')
        self.assertEqual(code, 1)
        self.assertEqual(err, 'ERROR G001: registry sync pending\n')
        self.assertEqual(stdout, '')
        self.assertEqual(fx.snapshot_jsonl(self.seed), before)

        code, stdout, err = self._sync(snap, '--source-commit', 'abcdef0')
        self.assertEqual(code, 0, err)
        self.assertEqual(
            stdout,
            'SYNC situation_tag added=synthetic.arrival removed=- changed=-\n'
            'SYNC option_intent added=synthetic.arrival.wait removed=- changed=-\n'
            'SYNC type_trap added=trap.ENFP.synthetic.arrival.wait removed=- changed=-\n'
            'SYNCED registry_import=2\n',
        )
        fx.assert_k1(self, self.seed, self.highlight)
        code, stdout, err = self._sync(snap, '--check')
        self.assertEqual(code, 0, err)
        self.assertEqual(stdout, 'OK registry: situation_tags=22 option_intents=64 type_traps=45\n')
        after = fx.snapshot_jsonl(self.seed)
        code, stdout, err = self._sync(snap, '--source-commit', 'abcdef0')
        self.assertEqual(code, 0, err)
        self.assertEqual(stdout, 'NOOP registry: situation_tags=22 option_intents=64 type_traps=45\n')
        self.assertEqual(fx.snapshot_jsonl(self.seed), after)

    def test_g003_referenced_intent_rollback(self):
        options = (self.seed / 'choice_option.jsonl').read_text(encoding='utf-8').splitlines()
        row = json.loads(options[0])
        row['intent_id'] = 'after_crowd_peak.join_crowd'
        options[0] = json.dumps(row, ensure_ascii=False, separators=(',', ':'))
        (self.seed / 'choice_option.jsonl').write_text('\n'.join(options) + '\n', encoding='utf-8')
        before = fx.snapshot_jsonl(self.seed)
        tags, traps = _load_registry_json()
        tags['registryVersion'] = 2
        tags['option_intents'] = [
            r for r in tags['option_intents'] if r['intent_id'] != 'after_crowd_peak.join_crowd'
        ]
        traps['type_traps'] = [
            r for r in traps['type_traps'] if r['intent_id'] != 'after_crowd_peak.join_crowd'
        ]
        snap = _write_snapshot(self.root / 'snap-del', tags, traps)
        code, stdout, err = self._sync(snap, '--source-commit', 'abcdef0')
        self.assertEqual(code, 1)
        self.assertEqual(
            err,
            'ERROR G003: referenced registry ID: choice_option:after_crowd_peak.join_crowd\n',
        )
        self.assertEqual(stdout, '')
        self.assertEqual(fx.snapshot_jsonl(self.seed), before)


if __name__ == '__main__':
    unittest.main()


class F169SlotPairTests(unittest.TestCase):
    """Reviewer-added: event-system slot→cast rule (traps.md §3, 2ba2cab) — each (slot, cast) pair is checked alone."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = pathlib.Path(self.tmp.name)

    def test_pairs_fixed_candidates_and_focus(self):
        conn = sqlite3.connect(':memory:')
        conn.executescript('''
            CREATE TABLE event(event_id TEXT, cast_id TEXT);
            CREATE TABLE event_cast_binding(event_id TEXT, cast_id TEXT, role TEXT);
            CREATE TABLE event_slot_candidate(event_id TEXT, slot TEXT, cast_id TEXT);
            CREATE TABLE template_beat(beat_id TEXT, event_id TEXT, order_key INTEGER, focus_from_beat_id TEXT);
            CREATE TABLE choice_option(option_id TEXT, event_id TEXT, beat_id TEXT, favors_slot TEXT);
            CREATE TABLE beat_option_authored(option_id TEXT, slot TEXT, amount INTEGER);
            INSERT INTO event VALUES ('ev', 'cast.fixed');
            INSERT INTO event_slot_candidate VALUES ('ev', '@a', 'cast.x'), ('ev', '@a', 'cast.y'), ('ev', '@b', 'cast.z');
            INSERT INTO template_beat VALUES ('ev.b100', 'ev', 100, NULL), ('ev.b200', 'ev', 200, NULL);
            INSERT INTO choice_option VALUES ('o1', 'ev', 'ev.b100', '@a'), ('o2', 'ev', 'ev.b200', NULL);
            INSERT INTO beat_option_authored VALUES ('o2', '@focus', 5);
        ''')
        from yeardb import rules
        pairs = rules._slot_pairs(conn, 'ev', 'ev.b200', 200)
        self.assertEqual(pairs, [
            ('@a', 'cast.x'), ('@a', 'cast.y'), ('@b', 'cast.z'),
            ('@focus', 'cast.x'), ('@focus', 'cast.y'), ('cast.fixed', 'cast.fixed'),
        ])
        # explicit focus_from_beat_id wins over "previous beat": point b200 at a beat that favours @b
        conn.executescript('''
            INSERT INTO template_beat VALUES ('ev.b050', 'ev', 0, NULL);
            INSERT INTO choice_option VALUES ('o0', 'ev', 'ev.b050', '@b');
            UPDATE template_beat SET focus_from_beat_id='ev.b050' WHERE beat_id='ev.b200';
        ''')
        pairs = rules._slot_pairs(conn, 'ev', 'ev.b200', 200)
        self.assertIn(('@focus', 'cast.z'), pairs)
        self.assertNotIn(('@focus', 'cast.x'), pairs)
        conn.close()

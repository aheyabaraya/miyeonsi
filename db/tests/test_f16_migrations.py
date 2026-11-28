#!/usr/bin/env python3
"""F16 §5: chain 1→11, per-step K1, 007 appeal copy, CHECKs, 009 flags, 010 traps."""
import copy, importlib.util, json, pathlib, sqlite3, sys, tempfile, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import change_fixture as fx  # noqa: E402
import yeardb  # noqa: E402

NEW_FLAGS = (
    'met', 'present', 'dropped', 'trend.down1', 'reached20', 'cut', 'contender',
    'emo.sulk', 'emo.jealousy', 'emo.hurt', 'emo.disappointment',
    'emo.wariness', 'emo.flutter', 'emo.moved',
)
EMOTION_PK = (
    ('disappointment', 'capPositive', 'event'),
    ('flutter', 'negativeToNeutral', 'event'),
    ('hurt', 'capPositive', 'next_choice'),
    ('jealousy', 'neutralToNegative', 'event'),
    ('moved', 'negativeToNeutral', 'event'),
    ('sulk', 'capPositive', 'event'),
    ('wariness', 'none', 'event'),
)
EMPTY_008 = (
    'relationship_checkpoint', 'event_outcome_line', 'event_memory_flag',
    'event_open_alt', 'ladder_template', 'ladder_rung', 'event_presence_rule',
    'event_slot_candidate', 'emotion_line', 'memory_line', 'emotion_shift_line',
    'stage_tail_line', 'stage_meaning',
)


def _load_mod(name):
    path = fx.MIGRATIONS / name
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class F16MigrationTests(unittest.TestCase):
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
        self.migrate_mod = fx.load_migrate()
        self.mods = self.migrate_mod.load_migrations(self.migrations)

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

    def test_chain_v1_to_11_noop_and_check(self):
        v1 = yeardb.load_seed_dicts(self.seed)
        self.assertEqual(len(v1['event']), 51)
        self.assertEqual(len(v1['choice']), 40)
        self.assertEqual(len(v1['choice_option']), 101)
        self.assertEqual(len(v1['event_line']), 1010)
        self.assertEqual(len(v1['relationship_flag']), 48)
        self.assertEqual(len(v1['ending']), 4)
        self.assertEqual(len(v1['effect']), 149)
        self.assertNotIn('choice_option_appeal', v1)
        self.assertFalse((self.seed / 'seed_meta.jsonl').exists())

        code, stdout, err = self._run_migrate()
        self.assertEqual(code, 0, err)
        self.assertEqual(stdout, 'MIGRATED 1 -> 15 steps=001,002,003,004,005,006,007,008,009,010,011,012,013,014\n')
        self.assertEqual(yeardb.seed_format_version(self.seed), 15)
        fx.assert_k1(self, self.seed, self.highlight)
        after = fx.snapshot_jsonl(self.seed)

        code, stdout, err = self._run_migrate()
        self.assertEqual(code, 0, err)
        self.assertEqual(stdout, 'NOOP seed_format_version=15\n')
        self.assertEqual(fx.snapshot_jsonl(self.seed), after)

        code, stdout, err = self._run_migrate('--check')
        self.assertEqual(code, 0, err)
        self.assertEqual(stdout, 'OK migration: seed_format_version=15 pending=0\n')

        conn = yeardb.build(':memory:', self.seed)
        try:
            self.assertEqual(conn.execute('PRAGMA foreign_key_check').fetchall(), [])
            for (base_tier,) in conn.execute('SELECT base_tier FROM event_line'):
                self.assertIsNone(base_tier)
            for (relation,) in conn.execute('SELECT relation FROM "cast"'):
                self.assertIsNone(relation)
            self.assertEqual(conn.execute('SELECT count(*) FROM line_variant').fetchone()[0], 0)
            for eid, raw in conn.execute('SELECT emotion_id, allowed_deltas FROM emotion'):
                self.assertEqual(json.loads(raw), yeardb.PUBLISHED_ALLOWED_DELTAS[eid])
            opt_ids = {r[0] for r in conn.execute('SELECT option_id FROM choice_option')}
            for oid, in conn.execute('SELECT option_id FROM condition WHERE option_id IS NOT NULL'):
                self.assertIn(oid, opt_ids)
            for oid, in conn.execute('SELECT option_id FROM effect WHERE option_id IS NOT NULL'):
                self.assertIn(oid, opt_ids)
            for oid, eid in conn.execute(
                'SELECT option_id, event_id FROM event_line WHERE option_id IS NOT NULL',
            ):
                self.assertIn(oid, opt_ids)
            for eid, bid in conn.execute('SELECT event_id, beat_id FROM choice_option'):
                self.assertEqual(bid, eid + '.b0')
            for eid, bid in conn.execute('SELECT event_id, beat_id FROM choice'):
                self.assertEqual(bid, eid + '.b0')
        finally:
            conn.close()

    def test_per_step_k1_and_seeded_rows(self):
        working = yeardb.load_seed_dicts(self.seed)
        current = yeardb.seed_format_version(self.seed)
        self.assertEqual(current, 1)
        for num, name, mod in self.mods:
            reviews = {}
            ctx = self.migrate_mod.MigrationContext(
                fx.REPO, fx.RUNTIME, self.seed, mod.FROM_VERSION, mod.TO_VERSION, reviews,
            )
            with fx.highlight_env(self.highlight):
                result = mod.migrate(copy.deepcopy(working), ctx)
            self.assertIsNot(result, working)
            self.migrate_mod._set_version(result, mod.TO_VERSION)
            dest = self.root / f'k1-{num}'
            fx.finish_migrations(
                result, mod.TO_VERSION, self.mods, dest, self.highlight, self.seed,
            )
            fx.assert_k1(self, dest, self.highlight)

            if num == '005':
                self.assertEqual(len(result['event_line']), 1010)
                for row in result['event_line']:
                    self.assertIsNone(row['emotion_tag'])
                    self.assertIsNone(row['stage'])
            elif num == '006':
                self.assertEqual(len(result['template_beat']), 51)
                self.assertEqual(len(result['choice']), 40)
                self.assertEqual(len(result['choice_option']), 101)
                event_ids = {r['event_id'] for r in result['event']}
                beat_ids = {r['beat_id'] for r in result['template_beat']}
                self.assertEqual(beat_ids, {eid + '.b0' for eid in event_ids})
                for row in result['template_beat']:
                    self.assertEqual(row['order_key'], 0)
                    self.assertEqual(row['stage_split'], 0)
                    self.assertIsNone(row['title'])
                for row in result['choice']:
                    self.assertEqual(row['beat_id'], row['event_id'] + '.b0')
                for row in result['choice_option']:
                    self.assertEqual(row['beat_id'], row['event_id'] + '.b0')
            elif num == '007':
                self.assertEqual(
                    [(r['emotion_id'], r['read_shift'], r['lifetime']) for r in result['emotion']],
                    list(EMOTION_PK),
                )
                self.assertEqual(len(result['choice_option']), 101)
                for row in result['choice_option']:
                    self.assertEqual(row['flow'], 'end_event')
                    self.assertIsNone(row['soothe_for_emotion'])
                self.assertNotIn('choice_option_appeal', result)
                self.assertEqual(result['beat_option_authored'], [])
                self.assertEqual(result['beat_option_memory'], [])
            elif num == '008':
                self.assertEqual(
                    result['rule_event_outcome'],
                    [{'id': 1, 'good_min_sum': 5, 'bad_max_sum': -5}],
                )
                self.assertEqual(
                    result['rule_dropout'],
                    [{'id': 1, 'consecutive_bad': 2, 'floor_after_reached': 20, 'reversible': 0}],
                )
                for name_ in EMPTY_008:
                    self.assertEqual(result[name_], [], name_)
                self.assertEqual(len(result['emotion']), 7)
                for row in result['event']:
                    self.assertIn('open_condition_id', row)
            elif num == '009':
                ready = [r for r in result['relationship_flag'] if r['runtime_ready'] == 1]
                not_ready = [r for r in result['relationship_flag'] if r['runtime_ready'] == 0]
                self.assertEqual(len(ready), 48)
                self.assertEqual(len(not_ready), 14)
                self.assertEqual(
                    [r['flag_id'] for r in sorted(not_ready, key=lambda r: r['sort_order'])],
                    list(NEW_FLAGS),
                )
                for i, flag_id in enumerate(NEW_FLAGS):
                    row = next(r for r in not_ready if r['flag_id'] == flag_id)
                    self.assertEqual(row['sort_order'], 48 + i)
            elif num == '010':
                self.assertEqual(len(result['situation_tag']), 21)
                self.assertEqual(len(result['option_intent']), 63)
                self.assertEqual(len(result['type_trap']), 44)
                self.assertEqual(len(result['registry_import']), 2)
                for row in result['choice_option']:
                    self.assertIsNone(row['intent_id'])
            working = result

    def test_007_synthetic_appeal_moves_pole(self):
        mod = _load_mod('007_choice_option_flow.py')
        tables = {
            'choice_option': [{
                'option_id': 'ev.synthetic.choice.a',
                'event_id': 'ev.synthetic',
                'beat_id': 'ev.synthetic.b0',
                'display_order': 0,
                'text': 'Synthetic A',
                'text_key': None,
                'requires_condition_id': None,
                'visible_when_condition_id': None,
                'enabled_when_condition_id': None,
                'response_contract': None,
                'extra_json': {},
            }],
            'choice_option_appeal': [
                {'option_id': 'ev.synthetic.choice.a', 'pole': 'E'},
            ],
        }
        ctx = type('C', (), {'inject_fail': None})()
        out = mod.migrate(tables, ctx)
        self.assertEqual(out['choice_option'][0]['option_id'], 'ev.synthetic.choice.a')
        self.assertEqual(out['choice_option'][0]['appeal'], 'E')
        self.assertEqual(out['choice_option'][0]['flow'], 'end_event')
        self.assertNotIn('choice_option_appeal', out)
        self.assertEqual(tables['choice_option'][0].get('appeal'), None)

    def test_m003_inject_after_006_options(self):
        before = fx.snapshot_jsonl(self.seed)
        code, stdout, err = self._run_migrate('--inject-fail', 'after_006_options')
        self.assertEqual(code, 1)
        self.assertEqual(
            err, 'ERROR M003: migration rolled back: injected failure after 006 option rows\n',
        )
        self.assertEqual(fx.snapshot_jsonl(self.seed), before)
        self.assertEqual(yeardb.seed_format_version(self.seed), 1)

    def test_008_009_check_rejects(self):
        code, stdout, err = self._run_migrate()
        self.assertEqual(code, 0, err)
        conn = yeardb.build(':memory:', self.seed)
        try:
            event_id = conn.execute('SELECT event_id FROM event ORDER BY event_id LIMIT 1').fetchone()[0]
            cast_id = conn.execute('SELECT cast_id FROM "cast" ORDER BY cast_id LIMIT 1').fetchone()[0]
            cases = [
                (
                    'INSERT INTO ladder_template(ladder_template_id,rung,order_key,min_affection,beat_count,kind) '
                    "VALUES ('synthetic',0,0,50,0,'meet')",
                ),
                (
                    'INSERT INTO event_presence_rule(event_id,min_affection,max_present,rank_by) '
                    f"VALUES ('{event_id}',0,6,'affection')",
                ),
                (
                    'INSERT INTO relationship_checkpoint(event_id,keep_min,contender_min) '
                    f"VALUES ('{event_id}',40,40)",
                ),
                (
                    "INSERT INTO emotion(emotion_id,read_shift,lifetime) VALUES ('synthetic.emo','none','forever')",
                ),
                ("INSERT INTO stage_meaning(stage) VALUES (10)",),
                (
                    'INSERT INTO stage_tail_line(cast_id,stage,result,text) '
                    f"VALUES ('{cast_id}',0,4,'Synthetic tail')",
                ),
                (
                    'INSERT INTO emotion_shift_line(cast_id,emotion_id,shift_kind,text) '
                    f"VALUES ('{cast_id}','wariness','none','Synthetic shift')",
                ),
                (
                    'INSERT INTO emotion_shift_line(cast_id,emotion_id,shift_kind,text) '
                    f"VALUES ('{cast_id}','sulk','negativeToNeutral','Synthetic mismatch')",
                ),
            ]
            for (sql,) in cases:
                with self.assertRaises(sqlite3.IntegrityError, msg=sql):
                    conn.execute(sql)
                conn.rollback()
            n_emo = conn.execute('SELECT count(*) FROM emotion').fetchone()[0]
            self.assertEqual(n_emo, 7)
            self.assertEqual(conn.execute('SELECT count(*) FROM ladder_template').fetchone()[0], 0)
            self.assertEqual(conn.execute('SELECT count(*) FROM relationship_checkpoint').fetchone()[0], 0)
            self.assertEqual(
                conn.execute('SELECT id, good_min_sum, bad_max_sum FROM rule_event_outcome').fetchone(),
                (1, 5, -5),
            )
            self.assertEqual(
                conn.execute(
                    'SELECT id, consecutive_bad, floor_after_reached, reversible FROM rule_dropout',
                ).fetchone(),
                (1, 2, 20, 0),
            )
        finally:
            conn.close()


if __name__ == '__main__':
    unittest.main()

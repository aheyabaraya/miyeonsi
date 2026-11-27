#!/usr/bin/env python3
"""F20 §3 tests 1–2: migrate 001→011, K1, L001–L003 (line-variant checks), emotion FK, M011 refuse."""
import copy, json, pathlib, sys, tempfile, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import agentq_fixture as afx  # noqa: E402
import change_fixture as fx  # noqa: E402
import yeardb  # noqa: E402


def _write_raw(tables, dest):
    dest = pathlib.Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    for old in dest.glob('*.jsonl'):
        old.unlink()
    for name, rows in tables.items():
        with (dest / f'{name}.jsonl').open('w', encoding='utf-8') as fh:
            for row in rows or []:
                fh.write(json.dumps(row, ensure_ascii=False, separators=(',', ':')) + '\n')


def _yeardb_build(seed, db):
    return fx.run_yeardb(['build', '--seed-dir', str(seed), '--db', str(db)])


def _synthetic_line():
    return {
        'line_id': 'line.synthetic',
        'event_id': afx.EVENT,
        'section': 'body',
        'option_id': None,
        'reason_variant': None,
        'seq': 0,
        'speaker_id': afx.SPEAKER,
        'text': 'Synthetic base.',
        'base_tier': 'polite',
        'emotion_tag': None,
        'stage': None,
        'text_key': None,
        'condition_id': None,
    }


class F20MigrationTests(unittest.TestCase):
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

    def _migrate_argv(self, seed, *extra):
        return [
            '--seed-dir', str(seed),
            '--migrations-dir', str(self.migrations),
            '--runtime-root', str(fx.RUNTIME),
            '--repo-root', str(fx.REPO),
            '--year', str(fx.YEAR),
            *extra,
        ]

    def _run_migrate(self, seed, *extra):
        with fx.highlight_env(self.highlight):
            return fx.run_migrate(self._migrate_argv(seed, *extra))

    def _ctx_factory(self, seed):
        def ctx_factory(frm, to, reviews):
            return self.migrate_mod.MigrationContext(
                fx.REPO, fx.RUNTIME, seed, frm, to, reviews,
            )
        return ctx_factory

    def _format_11(self):
        working = yeardb.load_seed_dicts(self.seed)
        mods = [t for t in self.mods if t[2].FROM_VERSION < 11]
        with fx.highlight_env(self.highlight):
            result, _steps, _reviews = self.migrate_mod.apply_in_memory(
                working, mods, 1, self._ctx_factory(self.seed),
            )
        dest = self.root / 'seed-v11'
        _write_raw(result, dest)
        return dest, result

    def test_chain_v1_to_12_k1_and_noop(self):
        code, stdout, err = self._run_migrate(self.seed)
        self.assertEqual(code, 0, err)
        self.assertEqual(stdout, 'MIGRATED 1 -> 15 steps=001,002,003,004,005,006,007,008,009,010,011,012,013,014\n')
        self.assertEqual(yeardb.seed_format_version(self.seed), 15)
        fx.assert_k1(self, self.seed, self.highlight)
        after = fx.snapshot_jsonl(self.seed)

        code, stdout, err = self._run_migrate(self.seed)
        self.assertEqual(code, 0, err)
        self.assertEqual(stdout, 'NOOP seed_format_version=15\n')
        self.assertEqual(fx.snapshot_jsonl(self.seed), after)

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
        finally:
            conn.close()

    def test_per_step_k1(self):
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
            working = result

    def test_m011_refuses_nonempty_stage_shift(self):
        v11, tables = self._format_11()
        cast_id = tables['cast'][0]['cast_id']
        tail = {
            'cast_id': cast_id, 'stage': 0, 'result': 0,
            'text': 'Synthetic tail.', 'text_key': None,
        }
        path = v11 / 'stage_tail_line.jsonl'
        path.write_text(json.dumps(tail, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
        before = fx.snapshot_jsonl(v11)
        code, stdout, err = self._run_migrate(v11)
        self.assertEqual(code, 1)
        self.assertEqual(err, 'ERROR M011: nonempty stage/shift seed requires line IDs\n')
        self.assertEqual(stdout, '')
        self.assertEqual(fx.snapshot_jsonl(v11), before)

    def test_m011_refuses_preexisting_line_variant(self):
        v11, _tables = self._format_11()
        row = {
            'line_id': 'line.synthetic', 'speech_tier': 'casual',
            'text': 'Synthetic alternate.', 'text_key': None,
        }
        (v11 / 'line_variant.jsonl').write_text(
            json.dumps(row, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8',
        )
        before = fx.snapshot_jsonl(v11)
        code, stdout, err = self._run_migrate(v11)
        self.assertEqual(code, 1)
        self.assertEqual(err, 'ERROR M011: unexpected preexisting rows in line_variant\n')
        self.assertEqual(stdout, '')
        self.assertEqual(fx.snapshot_jsonl(v11), before)


class F20VariantCheckTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.h = afx.Harness(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.h.restore)
        self.db = self.h.root / 'check.db'

    def _build(self):
        return _yeardb_build(self.h.seed, self.db)

    def test_v001_v002_v003_and_emotion_fk(self):
        data = yeardb.load_seed_dicts(self.h.seed)
        data['event_line'] = list(data['event_line']) + [_synthetic_line()]
        data['line_variant'] = [{
            'line_id': 'missing.synthetic',
            'speech_tier': 'casual',
            'text': 'Synthetic alternate.',
            'text_key': None,
        }]
        yeardb.write_seed(data, self.h.seed)
        code, stdout, err = self._build()
        self.assertEqual(code, 1, stdout)
        self.assertEqual(err, 'ERROR L001: variant line has no unique parent: missing.synthetic\n')

        data['line_variant'][0]['line_id'] = 'line.synthetic'
        data['line_variant'][0]['speech_tier'] = 'polite'
        yeardb.write_seed(data, self.h.seed)
        code, stdout, err = self._build()
        self.assertEqual(code, 1, stdout)
        self.assertEqual(err, 'ERROR L002: invalid variant tier for base line: line.synthetic/polite\n')

        data['line_variant'][0]['speech_tier'] = 'casual'
        yeardb.write_seed(data, self.h.seed)
        code, stdout, err = self._build()
        self.assertEqual(code, 0, err)
        self.assertIn('database built:', stdout)

        data['stage_tail_line'] = [{
            'line_id': 'line.synthetic',
            'cast_id': afx.CAST,
            'stage': 20,
            'result': 0,
            'text': 'Synthetic tail.',
            'base_tier': 'polite',
            'text_key': None,
        }]
        yeardb.write_seed(data, self.h.seed)
        code, stdout, err = self._build()
        self.assertEqual(code, 1, stdout)
        self.assertEqual(err, 'ERROR L003: duplicate line ID across line tables: line.synthetic\n')

        data['stage_tail_line'] = []
        data['emotion'] = list(data['emotion']) + [{
            'emotion_id': 'flustered',
            'read_shift': 'none',
            'lifetime': 'event',
            'note': None,
            'source': None,
            'allowed_deltas': '[0]',
        }]
        for row in data['event_line']:
            if row['line_id'] == 'line.synthetic':
                row['emotion_tag'] = 'flustered'
        yeardb.write_seed(data, self.h.seed)
        code, stdout, err = self._build()
        self.assertEqual(code, 0, err)

        for row in data['event_line']:
            if row['line_id'] == 'line.synthetic':
                row['emotion_tag'] = 'unknown.synthetic'
        yeardb.write_seed(data, self.h.seed)
        code, stdout, err = self._build()
        self.assertEqual(code, 1, stdout)
        self.assertTrue(err.startswith('FAIL:'), err)
        self.assertIn('Foreign key', err)


if __name__ == '__main__':
    unittest.main()

#!/usr/bin/env python3
"""Change-management tests 1, 2, 12 and migration rollback (M003/M004)."""
import hashlib, json, pathlib, shutil, sys, tempfile, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import change_fixture as fx  # noqa: E402
import yeardb  # noqa: E402

FAKE_003_RAISE = '''FROM_VERSION = 3
TO_VERSION = 4

def migrate(tables, ctx):
    import copy
    out = copy.deepcopy(tables)
    lines = list(out.get("event_line") or [])
    if lines:
        row = dict(lines[0])
        row["text"] = "Synthetic migration failure"
        lines[0] = row
        out["event_line"] = lines
    raise RuntimeError("synthetic failure")
'''

FAKE_003_M004 = '''FROM_VERSION = 3
TO_VERSION = 4

def migrate(tables, ctx):
    import copy
    out = copy.deepcopy(tables)
    lines = list(out.get("event_line") or [])
    if lines:
        row = dict(lines[0])
        row["text"] = "Synthetic migration failure"
        lines[0] = row
        out["event_line"] = lines
    return out
'''

ACTOR_FILES = (
    'game/data/year.json',
    'game/data/saeyan_actor.json',
    'game/data/lua_actor.json',
    'game/data/actors.json',
)


class MigrateTests(unittest.TestCase):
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
        self.pending_bytes = fx.PENDING.read_bytes()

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

    def test_1_version_mismatch_then_migrate_noop(self):
        self.assertFalse((self.seed / 'seed_meta.jsonl').exists())
        code, stdout, err = fx.run_yeardb([
            'build', '--seed-dir', str(self.seed), '--db', str(self.root / 'content.db'),
        ])
        self.assertEqual(code, 1)
        self.assertEqual(err, 'ERROR S001: seed format 1, schema expects 15; run db/tools/migrate.py\n')
        self.assertEqual(stdout, '')

        code, stdout, err = self._run_migrate('--check')
        self.assertEqual(code, 1)
        self.assertEqual(err, 'ERROR M001: pending seed migrations: 001,002,003,004,005,006,007,008,009,010,011,012,013,014\n')
        self.assertEqual(stdout, '')

        code, stdout, err = self._run_migrate()
        self.assertEqual(code, 0, err)
        self.assertEqual(stdout, 'MIGRATED 1 -> 15 steps=001,002,003,004,005,006,007,008,009,010,011,012,013,014\n')
        self.assertEqual(yeardb.seed_format_version(self.seed), 15)
        after = fx.snapshot_jsonl(self.seed)
        report = (self.migrations / 'report.jsonl').read_bytes()

        code, stdout, err = self._run_migrate()
        self.assertEqual(code, 0, err)
        self.assertEqual(stdout, 'NOOP seed_format_version=15\n')
        self.assertEqual(fx.snapshot_jsonl(self.seed), after)
        self.assertEqual((self.migrations / 'report.jsonl').read_bytes(), report)

        code, stdout, err = self._run_migrate('--check')
        self.assertEqual(code, 0, err)
        self.assertEqual(stdout, 'OK migration: seed_format_version=15 pending=0\n')

    def test_2_golden_migration_byte_identical(self):
        captured = {rel: hashlib.sha256((fx.RUNTIME / rel).read_bytes()).hexdigest() for rel in ACTOR_FILES}
        pending_before = fx.PENDING.read_bytes()
        code, stdout, err = self._run_migrate()
        self.assertEqual(code, 0, err)
        self.assertEqual(stdout, 'MIGRATED 1 -> 15 steps=001,002,003,004,005,006,007,008,009,010,011,012,013,014\n')
        with fx.highlight_env(self.highlight):
            code, stdout, err = fx.run_yeardb([
                'check', '--seed-dir', str(self.seed),
                '--runtime-root', str(fx.RUNTIME), '--year', str(fx.YEAR),
            ])
        self.assertEqual(code, 0, err)
        self.assertIn('OK: seed export is byte-identical to', stdout)
        with fx.highlight_env(self.highlight):
            year_text, actor_texts, _warnings = yeardb.export_bundle(self.seed, 'development', fx.RUNTIME)
        self.assertEqual(hashlib.sha256(year_text.encode('utf-8')).hexdigest(), captured['game/data/year.json'])
        self.assertEqual(year_text, fx.YEAR.read_text(encoding='utf-8'))
        for rel, text in actor_texts.items():
            self.assertEqual(hashlib.sha256(text.encode('utf-8')).hexdigest(), captured[rel], rel)
            self.assertEqual(text, (fx.RUNTIME / rel).read_text(encoding='utf-8'))
        self.assertEqual(fx.PENDING.read_bytes(), pending_before)
        self.assertEqual(self.pending_bytes, pending_before)

    def test_m003_fake_003_restores_bytes(self):
        (self.migrations / '003_name_tokens.py').write_text(FAKE_003_RAISE, encoding='utf-8')
        before_seed = fx.snapshot_jsonl(self.seed)
        before_mig = fx.snapshot_jsonl(self.migrations)
        code, stdout, err = self._run_migrate()
        self.assertEqual(code, 1)
        self.assertEqual(err, 'ERROR M003: migration rolled back: synthetic failure\n')
        self.assertEqual(fx.snapshot_jsonl(self.seed), before_seed)
        self.assertEqual(fx.snapshot_jsonl(self.migrations), before_mig)
        self.assertFalse((self.seed.parent / '.migrate-backup').exists())
        self.assertFalse((self.seed.parent / '.migrate-new').exists())
        self.assertEqual(yeardb.seed_format_version(self.seed), 1)

    def test_m004_fake_003_restores_bytes(self):
        (self.migrations / '003_name_tokens.py').write_text(FAKE_003_M004, encoding='utf-8')
        before_seed = fx.snapshot_jsonl(self.seed)
        code, stdout, err = self._run_migrate()
        self.assertEqual(code, 1)
        self.assertTrue(err.startswith('ERROR M004: phase-1 export differs: '), err)
        self.assertEqual(fx.snapshot_jsonl(self.seed), before_seed)
        self.assertFalse((self.seed.parent / '.migrate-backup').exists())
        self.assertFalse((self.seed.parent / '.migrate-new').exists())
        self.assertEqual(yeardb.seed_format_version(self.seed), 1)

    def test_m003_inject_after_first_replace(self):
        before_seed = fx.snapshot_jsonl(self.seed)
        code, stdout, err = self._run_migrate('--inject-fail', 'after_first_replace')
        self.assertEqual(code, 1)
        self.assertEqual(
            err, 'ERROR M003: migration rolled back: injected failure after first file replacement\n',
        )
        self.assertEqual(fx.snapshot_jsonl(self.seed), before_seed)
        self.assertFalse((self.seed.parent / '.migrate-backup').exists())
        self.assertFalse((self.seed.parent / '.migrate-new').exists())
        self.assertEqual(yeardb.seed_format_version(self.seed), 1)

    def test_m003_inject_after_006_options(self):
        before_seed = fx.snapshot_jsonl(self.seed)
        code, stdout, err = self._run_migrate('--inject-fail', 'after_006_options')
        self.assertEqual(code, 1)
        self.assertEqual(
            err, 'ERROR M003: migration rolled back: injected failure after 006 option rows\n',
        )
        self.assertEqual(fx.snapshot_jsonl(self.seed), before_seed)
        self.assertFalse((self.seed.parent / '.migrate-backup').exists())
        self.assertFalse((self.seed.parent / '.migrate-new').exists())
        self.assertEqual(yeardb.seed_format_version(self.seed), 1)

    def test_12_portraits_and_tombstones(self):
        code, stdout, err = self._run_migrate()
        self.assertEqual(code, 0, err)
        tables = yeardb.load_seed_dicts(self.seed)
        members = {r['member_id']: r for r in tables['member']}
        self.assertEqual(len(members), 16)
        for i in range(1, 17):
            self.assertIn(f'M{i:02d}', members)
            self.assertEqual(members[f'M{i:02d}']['identity_ref'], f'identity.M{i:02d}')
        self.assertIsNone(members['M01']['canonical_mbti'])
        names = {
            (r['member_id'], r['kind'], r['locale']): r['text']
            for r in tables['member_name']
        }
        self.assertEqual(names[('M01', 'full', 'ko')], '새얀')
        self.assertEqual(names[('M14', 'full', 'ko')], '미루')
        self.assertEqual(names[('M15', 'full', 'ko')], '단아')
        self.assertEqual(names[('M16', 'full', 'ko')], '모아')
        self.assertEqual(len([n for n in tables['member_name'] if n['kind'] == 'full' and n['locale'] == 'ko']), 16)
        retired = {(r['id_kind'], r['id']): r for r in tables['retired_id']}
        self.assertEqual(retired[('member', 'N01')]['replaced_by'], 'M14')
        self.assertEqual(retired[('member', 'N02')]['replaced_by'], 'M15')
        self.assertEqual(retired[('member', 'N03')]['replaced_by'], 'M16')
        portraits = [
            r for r in tables['asset']
            if r['asset_id'].endswith('.portrait') and r['kind'] == 'standing'
        ]
        self.assertEqual(len(portraits), 16)
        highlight_revs = [r for r in tables['asset_revision'] if r['path_root'] == 'highlight_storage']
        self.assertEqual(len(highlight_revs), 16)
        for r in highlight_revs:
            gen = r['generator_json'] if isinstance(r['generator_json'], dict) else json.loads(r['generator_json'])
            self.assertIn('lookMemo', gen)
        ca_ids = {r['asset_id'] for r in tables.get('cast_asset') or []}
        portrait_ids = {p['asset_id'] for p in portraits}
        self.assertFalse(ca_ids & portrait_ids)
        with fx.highlight_env(self.highlight):
            year_text, actor_texts, warnings = yeardb.export_bundle(self.seed, 'development', fx.RUNTIME)
        self.assertEqual(year_text, fx.YEAR.read_text(encoding='utf-8'))
        for rel, text in actor_texts.items():
            self.assertEqual(text, (fx.RUNTIME / rel).read_text(encoding='utf-8'))
        warn_codes = [w[0] for w in warnings]
        self.assertIn('A104', warn_codes)
        with fx.highlight_env(self.highlight):
            code, stdout, err = fx.run_yeardb([
                'check', '--seed-dir', str(self.seed),
                '--runtime-root', str(fx.RUNTIME), '--year', str(fx.YEAR),
            ])
        self.assertEqual(code, 0, err)
        self.assertIn('WARN A104:', err)

        dirty = self.root / 'highlight-dirty'
        dest = dirty / 'identity' / 'final' / 'M01'
        dest.mkdir(parents=True)
        (dest / 'M01-portrait.png').write_bytes(b'synthetic-not-a-portrait')
        seed2 = self.root / 'seed-dirty'
        fx.copy_repo_seed(seed2)
        mig2 = self.root / 'mig-dirty'
        fx.copy_migrations(mig2)
        before = fx.snapshot_jsonl(seed2)
        with fx.highlight_env(dirty):
            code, stdout, err = fx.run_migrate([
                '--seed-dir', str(seed2), '--migrations-dir', str(mig2),
                '--runtime-root', str(fx.RUNTIME), '--repo-root', str(fx.REPO),
                '--year', str(fx.YEAR),
            ])
        self.assertEqual(code, 1)
        self.assertTrue(err.startswith('ERROR M004:'), err)
        self.assertEqual(fx.snapshot_jsonl(seed2), before)

        tables['member'].append({
            'member_id': 'N01', 'source_version': None, 'canonical_mbti': None,
            'sort_order': 99, 'identity_ref': None, 'idol_member_ref': None,
        })
        yeardb.write_seed(tables, self.seed)
        with fx.highlight_env(self.highlight), fx.pending_file(fx.PENDING):
            try:
                yeardb.export_bundle(self.seed, 'development', fx.RUNTIME)
                self.fail('expected C401')
            except yeardb.CliError as e:
                self.assertEqual(e.code, 'C401')
                self.assertEqual(e.message, 'retired member ID reused: N01')


if __name__ == '__main__':
    unittest.main()

#!/usr/bin/env python3
"""DB-08 migration output declaration, using the frozen v1 runtime."""
import contextlib
import hashlib
import json
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import change_fixture as fx  # noqa: E402
import yeardb  # noqa: E402
from yeardb import core  # noqa: E402


SYNTHETIC_015 = '''import copy
FROM_VERSION = 15
TO_VERSION = 16
{flag}

def migrate(tables, ctx):
    out = copy.deepcopy(tables)
    out["event_line"][0]["text"] = "Synthetic DB-08 output text"
    return out
'''


class MigrationOutputTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = pathlib.Path(self.tmp.name)
        self.seed = fx.copy_repo_seed(self.root / 'seed')
        self.migrations = fx.copy_migrations(self.root / 'migrations')
        self.highlight = self.root / 'highlight'
        self.highlight.mkdir()

    def argv(self):
        return [
            '--seed-dir', str(self.seed), '--migrations-dir', str(self.migrations),
            '--runtime-root', str(fx.RUNTIME), '--repo-root', str(fx.REPO),
            '--year', str(fx.YEAR),
        ]

    def run_migrate(self):
        with fx.highlight_env(self.highlight):
            return fx.run_migrate(self.argv())

    def runtime_hashes(self):
        return {
            p.relative_to(fx.PHASE1_FROZEN).as_posix():
                hashlib.sha256((fx.RUNTIME / p.relative_to(fx.PHASE1_FROZEN)).read_bytes()).hexdigest()
            for p in sorted(fx.PHASE1_FROZEN.rglob('*.json'))
            if p.relative_to(fx.PHASE1_FROZEN).parts[:2] == ('game', 'data')
        }

    @contextlib.contextmanager
    def synthetic_step(self, output_change):
        (self.migrations / '015_synthetic_output.py').write_text(
            SYNTHETIC_015.format(flag='OUTPUT_CHANGE = True' if output_change else ''),
            encoding='utf-8',
        )
        schema = self.root / 'schema.sql'
        source = (fx.DB_DIR / 'schema.sql').read_text(encoding='utf-8')
        self.assertTrue(source.startswith('-- seed_format_version: 15\n'))
        schema.write_text(source.replace('-- seed_format_version: 15\n',
                                         '-- seed_format_version: 16\n', 1), encoding='utf-8')
        with mock.patch.object(core, 'SCHEMA', schema), mock.patch.object(yeardb, 'SEED_FORMAT_CURRENT', 16):
            yield

    def test_default_chain_checks_frozen_output(self):
        # The frozen v1 catalog predates format-5 tier flags; this fixture checks year and actors.
        code, stdout, err = self.run_migrate()
        self.assertEqual(code, 0, err)
        self.assertEqual(stdout, 'MIGRATED 1 -> 15 steps=001,002,003,004,005,006,007,008,009,010,011,012,013,014\n')
        self.assertFalse(core.format5_ready(json.loads(fx.YEAR.read_text(encoding='utf-8'))))
        rows = [json.loads(line) for line in (self.migrations / 'report.jsonl').read_text(encoding='utf-8').splitlines()]
        self.assertTrue(rows)
        for row in rows:
            self.assertIs(row['outputChange'], False)
            self.assertEqual(row['check'], 'passed')
            self.assertEqual(row['exportSHA256']['game/data/year.json'], row['yearSHA256'])
            self.assertEqual(set(row['exportSHA256']), set(self.runtime_hashes()))

    def test_undeclared_change_rolls_back(self):
        before_seed = fx.snapshot_jsonl(self.seed)
        before_runtime = self.runtime_hashes()
        with self.synthetic_step(False):
            code, stdout, err = self.run_migrate()
        self.assertEqual(code, 1)
        self.assertEqual(stdout, '')
        self.assertEqual(err, 'ERROR M004: phase-1 export differs: year.json\n')
        self.assertEqual(fx.snapshot_jsonl(self.seed), before_seed)
        self.assertEqual(self.runtime_hashes(), before_runtime)

    def test_declared_change_reports_without_writing_runtime(self):
        before_runtime = self.runtime_hashes()
        with self.synthetic_step(True):
            code, stdout, err = self.run_migrate()
        self.assertEqual(code, 0, err)
        self.assertTrue(stdout.endswith('OUTPUT_CHANGED run: python3 db/tools/yeardb.py export\n'))
        self.assertEqual(yeardb.seed_format_version(self.seed), 16)
        self.assertEqual(self.runtime_hashes(), before_runtime)
        rows = [json.loads(line) for line in (self.migrations / 'report.jsonl').read_text(encoding='utf-8').splitlines()]
        self.assertTrue(all(row['outputChange'] is True and row['check'] == 'output-changed' for row in rows))
        self.assertNotEqual(rows[-1]['exportSHA256']['game/data/year.json'], before_runtime['game/data/year.json'])


if __name__ == '__main__':
    unittest.main()

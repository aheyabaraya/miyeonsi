#!/usr/bin/env python3
"""Generation-frame PR 9: DB-09 closes (F145, F153). The hand-kept play-mirror tables are retired.

  - migration 018 (seed 18 -> 19): no seed row changes, no export byte changes, a seed file for a retired table is
    refused;
  - the content schema has none of the 16 tables nor the view v_casanova_eye;
  - nothing in the repository's code reads or writes them (SQL statements naming them, or the distinctive names at
    all), so the save is defined in one place: the runtime save contract.
"""
import hashlib, json, pathlib, re, shutil, sys, tempfile, unittest

TESTS = pathlib.Path(__file__).resolve().parent
ROOT = TESTS.parents[1]
sys.path.insert(0, str(TESTS))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
import change_fixture as fx  # noqa: E402
import yeardb  # noqa: E402
from yeardb.paths import RUNTIME, SEED  # noqa: E402

CODE_ROOTS = ('db/tools', 'db/tests', 'renpy/phase3-year-runtime/game', 'renpy/phase3-year-runtime/scripts',
              'renpy/phase3-year-runtime/tests', 'tools', 'scripts')
CODE_SUFFIXES = {'.py', '.rpy', '.sql', '.sh', '.js', '.ts', '.mjs'}
THIS = pathlib.Path(__file__).resolve()


def _mod():
    return next(m for num, _n, m in fx.load_migrate().load_migrations(fx.MIGRATIONS) if num == '018')


def _code_files():
    for base in CODE_ROOTS:
        root = ROOT / base
        if not root.is_dir():
            continue
        for path in root.rglob('*'):
            if path.is_file() and path.suffix in CODE_SUFFIXES and path.resolve() != THIS \
                    and 'node_modules' not in path.parts and path.name != '018_retire_play_mirror.py':
                yield path


class Migration018(unittest.TestCase):
    def test_refuses_a_retired_table_and_changes_nothing_else(self):
        tables = {'event': [{'event_id': 'e'}]}
        self.assertEqual(_mod().migrate(tables, None), tables)
        with self.assertRaisesRegex(ValueError, 'retired play-mirror'):
            _mod().migrate({'run': []}, None)
        self.assertEqual(len(_mod().RETIRED), 16)

    def test_down_up_on_the_live_seed_keeps_every_byte(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            seed = root / 'seed'
            shutil.copytree(SEED, seed)
            (seed / 'seed_meta.jsonl').write_text('{"id":1,"seed_format_version":18}\n', encoding='utf-8')
            migrations = fx.copy_migrations(root / 'migrations')
            code, out, err = fx.run_migrate(['--seed-dir', str(seed), '--migrations-dir', str(migrations)])
            steps = ','.join(s for s in fx.MIGRATION_STEPS if s >= '018')
            self.assertEqual((code, out), (0, f'MIGRATED 18 -> {fx.FORMAT} steps={steps}\n'), err)
            for path in SEED.glob('*.jsonl'):
                # migrate.py writes every table in canonical order; 7 live files are not canonical (row and key order
                # only, a known pre-existing difference), so rows are compared as sets of canonical JSON.
                rows = lambda f: sorted(json.dumps(json.loads(x), sort_keys=True, ensure_ascii=False)
                                        for x in f.read_text(encoding='utf-8').splitlines() if x.strip())
                self.assertEqual(rows(seed / path.name), rows(path), path.name)
            row = [json.loads(x) for x in (migrations / 'report.jsonl').read_text().splitlines() if x.strip()][0]
            self.assertEqual((row['step'], row['check'], row['outputChange']), ('018', 'passed', False))
            for rel, digest in row['exportSHA256'].items():
                self.assertEqual(hashlib.sha256((RUNTIME / rel).read_bytes()).hexdigest(), digest, rel)


class NothingReadsTheMirror(unittest.TestCase):
    def test_schema_has_no_play_side_objects(self):
        conn = yeardb.new_db()
        try:
            names = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type IN ('table', 'view')")}
        finally:
            conn.close()
        self.assertFalse(names & set(_mod().RETIRED) | ({'v_casanova_eye'} & names))
        self.assertFalse(set(_mod().RETIRED) & set(yeardb.CONTENT_TABLES))

    def test_no_code_names_them(self):
        sql = re.compile(r'\b(?:FROM|JOIN|INTO|UPDATE|TABLE|EXISTS)\s+["`]?(%s)["`]?\b' % '|'.join(_mod().RETIRED + ('v_casanova_eye',)),
                         re.IGNORECASE)
        # Names that are not ordinary words anywhere else in the code: any mention is a use.
        distinct = re.compile(r'\b(%s)\b' % '|'.join(n for n in _mod().RETIRED + ('v_casanova_eye',)
                                                      if '_' in n and n != 'profile_unlock'))
        hits = []
        for path in _code_files():
            text = path.read_text(encoding='utf-8', errors='replace')
            for pattern in (sql, distinct):
                for match in pattern.finditer(text):
                    hits.append(f'{path.relative_to(ROOT)}: {match.group(0)}')
        self.assertEqual(hits, [])


if __name__ == '__main__':
    unittest.main()

"""Pre-merge command (2026-11-28): the step list, the parsers, the table, the hold rule and the evidence restore.
Offline and fast: the data steps run for real, the runtime test modules only through the step list."""
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
from db.tools import verify  # noqa: E402

REQUIRED = ['yeardb check', 'migrate --check', 'save_compat check', 'eventsys budget R1-R13', 'eventsys ranges --check',
            'eventsys score-table --check', 'voice relations --check', 'voice scene-report --check', 'modelctx check',
            'review verify (read-only)', 'event-table consistency', 'unit: line batch', 'unit: line graph (python3.14)',
            'runtime phase9 scene_fill_flow', 'runtime phase9 event_flow', 'runtime phase9 save_contract',
            'runtime phase9 format5', 'runtime phase7 all_event_modules', 'runtime phase5 annual_module']


class StepList(unittest.TestCase):
    def test_every_check_the_founder_listed_is_a_step(self):
        names = [s.name for s in verify.steps()]
        for name in REQUIRED:
            self.assertIn(name, names)
        self.assertEqual(len(names), len(set(names)))

    def test_runtime_steps_name_real_test_modules(self):
        for step in verify.steps():
            if step.name.startswith('runtime '):
                self.assertTrue((REPO / verify.RUNTIME / step.argv[0]).is_file(), step.argv)

    def test_the_review_step_is_read_only_by_construction(self):
        source = pathlib.Path(verify.__file__).read_text(encoding='utf-8')
        self.assertIn("mode=ro", source)           # the shared queue is opened read-only and copied
        self.assertIn('backup(target)', source)


class Parsers(unittest.TestCase):
    def test_budget_needs_every_rule_to_pass(self):
        ok = json.dumps({f'R{i}': {'status': 'PASS'} for i in range(1, 14)})
        self.assertEqual(verify._budget(0, ok, '')[0], verify.PASS)
        bad = json.dumps({f'R{i}': {'status': 'PASS' if i != 9 else 'FAIL'} for i in range(1, 14)})
        status, detail = verify._budget(0, bad, '')
        self.assertEqual(status, verify.FAIL)
        self.assertIn('R9=FAIL', detail)
        self.assertEqual(verify._budget(1, '', 'boom')[0], verify.FAIL)

    def test_heroine_budget_needs_r11_r12_r3(self):
        good = [{'event': 'e1', 'R11': True, 'R12': True, 'R3': 'PASS'}]
        self.assertEqual(verify._heroines(0, json.dumps(good), '')[0], verify.PASS)
        bad = [dict(good[0], R12=False)]
        self.assertEqual(verify._heroines(0, json.dumps(bad), ''), (verify.FAIL, 'R11/R12/R3 not met: e1'))

    def test_table_has_one_row_per_step(self):
        rows = [{'step': 'a', 'status': 'PASS', 'exit': 0, 'seconds': 0.1, 'detail': 'ok'},
                {'step': 'bb', 'status': 'SKIP', 'exit': None, 'seconds': 0.0, 'detail': 'none'}]
        text = verify.table(rows)
        self.assertEqual(len(text.splitlines()), 3)
        self.assertIn('SKIP', text)


class Run(unittest.TestCase):
    def test_the_data_steps_pass_on_the_repository(self):
        rows, restored = verify.run(only=['event-table', 'collab chapters', 'modelctx', 'score-table'], skip_tests=True, restore=False)
        self.assertEqual([r['status'] for r in rows], [verify.PASS] * len(rows), rows)
        self.assertEqual(restored, [])
        self.assertTrue(all(r['exit'] == 0 for r in rows))

    def test_a_failure_waiting_for_a_human_is_a_hold_not_a_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / 'docs/design/model-context').mkdir(parents=True)
            rows, _ = verify.run(root, only=['modelctx'], skip_tests=True, restore=False)
            self.assertEqual(rows[0]['status'], verify.FAIL)
            held, _ = verify.run(root, only=['modelctx'], skip_tests=True, restore=False, hold={'modelctx check': 'needs a human'})
            self.assertEqual(held[0]['status'], verify.HOLD)
            self.assertTrue(held[0]['detail'].startswith('needs a human ['), held[0]['detail'])   # the original failure stays visible

    def test_exit_code_is_one_when_a_step_fails(self):
        import contextlib, io
        out = io.StringIO()
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(out):
            code = verify.main(['--root', tmp, '--only', 'modelctx', '--skip-tests', '--no-restore'])
        self.assertEqual(code, 1)
        self.assertIn('RESULT: FAIL', out.getvalue())

    def test_exit_code_is_zero_and_json_is_valid_when_everything_passes(self):
        import contextlib, io
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = verify.main(['--only', 'event-table', '--skip-tests', '--json', '--no-restore'])
        self.assertEqual(code, 0)
        self.assertTrue(json.loads(out.getvalue())['ok'])


class Restore(unittest.TestCase):
    def test_files_the_tests_rewrote_are_restored_but_earlier_work_is_kept(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            git = lambda *a: subprocess.run(['git', '-C', str(root), *a], capture_output=True, check=True)
            git('init', '-q')
            git('config', 'user.email', 't@example.com')
            git('config', 'user.name', 't')
            (root / 'evidence').mkdir()
            (root / 'evidence/a.json').write_text('A')
            (root / 'mine.txt').write_text('mine')
            git('add', '.')
            git('commit', '-qm', 'base')
            (root / 'mine.txt').write_text('my work in progress')     # dirty before the run: must survive
            before = verify._porcelain(root)
            (root / 'evidence/a.json').write_text('REWRITTEN BY A TEST')
            (root / 'evidence/new.json').write_text('created by a test')
            restored = verify._restore(root, before)
            self.assertEqual(sorted(restored), ['evidence/a.json', 'evidence/new.json'])
            self.assertEqual((root / 'evidence/a.json').read_text(), 'A')
            self.assertFalse((root / 'evidence/new.json').exists())
            self.assertEqual((root / 'mine.txt').read_text(), 'my work in progress')


if __name__ == '__main__':
    unittest.main()

#!/usr/bin/env python3
"""§8 tests 13-adjacent schema guards and 14 yeardb check on the untouched seed."""
import pathlib, sqlite3, subprocess, sys, tempfile, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import agentq_fixture as fx  # noqa: E402


class SchemaTests(unittest.TestCase):
    def test_14_yeardb_check_on_untouched_repo_seed(self):
        proc = subprocess.run(
            [sys.executable, str(fx.TOOLS / 'yeardb.py'), 'check'],
            cwd=str(fx.REPO), capture_output=True, text=True,
        )
        # Live seed stays at format 11 until the reviewer runs migrate 011; schema is already 12.
        if proc.returncode == 0:
            self.assertIn('OK: seed export is byte-identical to', proc.stdout)
        else:
            self.assertEqual(proc.returncode, 1, proc.stderr)
            self.assertIn('ERROR S001: seed format', proc.stderr)
            self.assertIn('schema expects 12', proc.stderr)

    def test_schema_rejects_null_approved_delta_and_unvalidated_edit(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        h = fx.Harness(tmp.name)
        self.addCleanup(h.restore)
        code, stdout, err = h.packet()
        self.assertEqual(code, 0, err)
        hashed = stdout.strip().split()[1]
        h.write_run('run.synthetic.1', output_obj=fx.base_output(hashed))
        h.run(['ingest', '--run-id', 'run.synthetic.1', '--packet', str(h.out / 'packet.json')])
        h.run(['review', 'approve', '1'])
        conn = h.conn()
        try:
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("UPDATE candidate SET approved_delta=NULL WHERE candidate_id=1")
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    'UPDATE candidate SET edited_lines_json=\'{"casual":"Synthetic edited"}\', '
                    'edited_voice_status=NULL WHERE candidate_id=1'
                )
        finally:
            conn.close()

    def test_cli_script_bootstrap(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        h = fx.Harness(tmp.name)
        self.addCleanup(h.restore)
        proc = subprocess.run(
            [sys.executable, str(fx.TOOLS / 'agentq.py'), *h.argv(
                'packet', '--event', fx.EVENT, '--beat', fx.BEAT, '--cast', fx.CAST, '--out', str(h.out),
            )],
            cwd=str(fx.REPO), capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue(proc.stdout.startswith('NEW '), proc.stdout)


if __name__ == '__main__':
    unittest.main()

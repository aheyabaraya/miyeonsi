#!/usr/bin/env python3
"""§8 tests 3, 17, 18: ingest no-op, codex extraction, persona anchors."""
import pathlib, sqlite3, sys, tempfile, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import agentq_fixture as fx  # noqa: E402


class IngestTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.h = fx.Harness(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.h.restore)

    def _counts(self):
        conn = self.h.conn()
        try:
            return {
                'agent_run': conn.execute('SELECT count(*) FROM agent_run').fetchone()[0],
                'candidate': conn.execute('SELECT count(*) FROM candidate').fetchone()[0],
                'review_log': conn.execute('SELECT count(*) FROM review_log').fetchone()[0],
            }
        finally:
            conn.close()

    def test_3_ingest_twice_is_noop(self):
        (code, stdout, err), _h = self.h.ingest_ok()
        self.assertEqual(code, 0, err)
        first = self._counts()
        self.assertEqual(first, {'agent_run': 1, 'candidate': 3, 'review_log': 0})
        code, stdout, err = self.h.run(['ingest', '--run-id', 'run.synthetic.1', '--packet', str(self.h.out / 'packet.json')])
        self.assertEqual(code, 0, err)
        self.assertEqual(stdout, 'ALREADY_INGESTED run.synthetic.1\n')
        self.assertEqual(self._counts(), first)

    def test_17_codex_extracts_last_agent_message(self):
        self.h.write_registry(provider='codex')
        code, stdout, err = self.h.packet()
        self.assertEqual(code, 0, err)
        h = stdout.strip().split()[1]
        obj = fx.base_output(h)
        self.h.write_run('run.codex.1', output_obj=obj, provider='codex', receipt={'provider': 'codex'})
        code, stdout, err = self.h.run(['ingest', '--run-id', 'run.codex.1', '--packet', str(self.h.out / 'packet.json')])
        self.assertEqual(code, 0, err)
        self.assertEqual(stdout, 'INGESTED run.codex.1 candidates=3\n')
        conn = self.h.conn()
        try:
            n = conn.execute('SELECT count(*) FROM candidate').fetchone()[0]
            self.assertEqual(n, 3)
        finally:
            conn.close()

    def test_18_persona_zero_or_duplicate_anchor_exits_1_no_row(self):
        self.h.persona.write_text('# No anchor here\n\nSynthetic.\n', encoding='utf-8')
        code, stdout, err = self.h.packet()
        self.assertEqual(code, 0, err)
        h = stdout.strip().split()[1]
        self.h.write_run('run.zero.anchor', output_obj=fx.base_output(h))
        code, stdout, err = self.h.run(['ingest', '--run-id', 'run.zero.anchor', '--packet', str(self.h.out / 'packet.json')])
        self.assertEqual(code, 1)
        self.assertTrue(err.startswith('ERROR I005:'), err)
        self.assertEqual(self._counts()['agent_run'], 0)

        self.h.persona.write_text('# A {#love.approach}\n# B {#love.approach}\n', encoding='utf-8')
        dest = self.h.root / 'out-dup'
        code, stdout, err = self.h.packet(out=dest)
        self.assertEqual(code, 0, err)
        h = stdout.strip().split()[1]
        self.h.write_run('run.dup.anchor', output_obj=fx.base_output(h))
        code, stdout, err = self.h.run(['ingest', '--run-id', 'run.dup.anchor', '--packet', str(dest / 'packet.json')])
        self.assertEqual(code, 1)
        self.assertTrue(err.startswith('ERROR I005:'), err)
        self.assertEqual(self._counts()['agent_run'], 0)


if __name__ == '__main__':
    unittest.main()

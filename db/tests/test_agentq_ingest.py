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

    def test_split_ingest_six_slots(self):
        ranges = self.h.root / 'stage_ranges.jsonl'
        fx.write_stage_ranges(ranges, fx.SPLIT_EVENT, fx.SPLIT_BEAT, fx.CAST, [20, 40])
        dest = self.h.root / 'split-out'
        code, stdout, err = self.h.packet(
            event=fx.SPLIT_EVENT, beat=fx.SPLIT_BEAT, out=dest, stage_ranges=ranges,
        )
        self.assertEqual(code, 0, err)
        h = stdout.strip().split()[1]
        self.h.write_run('run.split.1', output_obj=fx.split_output(h, [20, 40]))
        code, stdout, err = self.h.run([
            'ingest', '--run-id', 'run.split.1', '--packet', str(dest / 'packet.json'),
            '--stage-ranges', str(ranges),
        ])
        self.assertEqual(code, 0, err)
        self.assertEqual(stdout, 'INGESTED run.split.1 candidates=6\n')
        conn = self.h.conn()
        try:
            rows = list(conn.execute(
                'SELECT event_id, beat_id, option_id, cast_id, stage, flow '
                'FROM candidate ORDER BY candidate_id',
            ))
            self.assertEqual(len(rows), 6)
            expected = [(oid, st) for oid in fx.SPLIT_OPTIONS for st in (20, 40)]
            self.assertEqual([(r['option_id'], r['stage']) for r in rows], expected)
            slots = {(r['event_id'], r['beat_id'], r['option_id'], r['cast_id'], r['stage']) for r in rows}
            self.assertEqual(len(slots), 6)
            self.assertTrue(all(r['flow'] == 'end_event' for r in rows))
            self.assertTrue(all(r['event_id'] == fx.SPLIT_EVENT for r in rows))
            self.assertTrue(all(r['beat_id'] == fx.SPLIT_BEAT for r in rows))
        finally:
            conn.close()


if __name__ == '__main__':
    unittest.main()

#!/usr/bin/env python3
"""Change-management test 11: R1 stale, R2 revert, R4 no template branch."""
import json, pathlib, sys, tempfile, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import agentq_fixture as fx  # noqa: E402


def rule_changed(option_id, cast_id, beat_id, state):
    if option_id == fx.OPTIONS[0]:
        return (0, None)
    return fx.default_rule(option_id, cast_id, beat_id, state)


class QueueChangeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.h = fx.Harness(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.h.restore)

    def _ingest_two_samples(self):
        # Samples 1 and 2: sample 0 is already ingested twice (old then new persona).
        code, stdout, err = self.h.packet(sample=1)
        self.assertEqual(code, 0, err)
        hashed = stdout.strip().split()[1]
        self.h.write_run('run.synthetic.3', output_obj=fx.base_output(hashed))
        code, stdout, err = self.h.run(
            ['ingest', '--run-id', 'run.synthetic.3', '--packet', str(self.h.out / 'packet.json')],
        )
        self.assertEqual(code, 0, err)
        code, stdout, err = self.h.packet(sample=2, out=self.h.root / 'out-s1')
        self.assertEqual(code, 0, err)
        self.h.write_run('run.synthetic.4', output_obj=fx.base_output(hashed))
        code, stdout, err = self.h.run(
            ['ingest', '--run-id', 'run.synthetic.4', '--packet', str(self.h.root / 'out-s1' / 'packet.json')],
        )
        self.assertEqual(code, 0, err)
        return hashed

    def test_11_stale_revert_and_r4_contract(self):
        code, stdout, err = self.h.packet()
        self.assertEqual(code, 0, err)
        hashed = stdout.strip().split()[1]
        self.h.write_run('run.synthetic.1', output_obj=fx.base_output(hashed))
        code, stdout, err = self.h.run(
            ['ingest', '--run-id', 'run.synthetic.1', '--packet', str(self.h.out / 'packet.json')],
        )
        self.assertEqual(code, 0, err)
        code, stdout, err = self.h.run(['review', 'approve', '1'])
        self.assertEqual(code, 0, err)

        self.h.persona.write_text(fx.PERSONA_TEXT + '\nSynthetic persona change.\n', encoding='utf-8')
        out2 = self.h.root / 'out-stale'
        code, stdout, err = self.h.packet(out=out2)
        self.assertEqual(code, 0, err)
        hashed2 = stdout.strip().split()[1]
        self.h.write_run('run.synthetic.2', output_obj=fx.base_output(hashed2))
        code, stdout, err = self.h.run(
            ['ingest', '--run-id', 'run.synthetic.2', '--packet', str(out2 / 'packet.json')],
        )
        self.assertEqual(code, 0, err)
        code, stdout, err = self.h.run(['review', 'approve', '5'])
        self.assertEqual(code, 0, err)

        packets = self.h.root / 'stale-packets'
        code, stdout, err = self.h.run(['review', 'stale', '--packets', str(packets)])
        self.assertEqual(code, 0, err)
        lines = stdout.splitlines()
        self.assertEqual(lines[0], 'ID\tEVENT\tBEAT\tOPTION\tCAST\tREASONS')
        self.assertEqual(len(lines), 2)
        cols = lines[1].split('\t')
        self.assertEqual(cols[0], '1')
        self.assertEqual(cols[5], 'persona')
        self.assertTrue((packets / '1' / 'packet.json').is_file())
        self.assertTrue((packets / '1' / 'prompt.md').is_file())
        self.assertFalse((packets / '5').exists())

        src = (fx.TOOLS / 'agentq' / 'seedwrite.py').read_text(encoding='utf-8')
        self.assertNotIn('is_template', src)
        self.assertNotIn('template_event', src)
        self.assertNotIn('template_marker', src)

        h = self._ingest_two_samples()
        code, stdout, err = self.h.run(['review', 'approve', '7', '--write-seed'])
        self.assertEqual(code, 0, err)
        code, stdout, err = self.h.run(['review', 'approve', '10', '--write-seed'])
        self.assertEqual(code, 0, err)
        authored_line = None
        for raw in (self.h.seed / 'event_line.jsonl').read_text(encoding='utf-8').splitlines():
            row = json.loads(raw)
            if row['line_id'] == f'{fx.OPTIONS[2]}.body.002':
                authored_line = raw
        authored_effect = None
        for raw in (self.h.seed / 'effect.jsonl').read_text(encoding='utf-8').splitlines():
            row = json.loads(raw)
            if row.get('effect_id') == 41:
                authored_effect = raw
        self.assertIsNotNone(authored_line)
        self.assertIsNotNone(authored_effect)
        before = fx.seed_snapshot(self.h.seed)

        code, stdout, err = self.h.run(['review', 'revert', '10'], rule_fn=rule_changed)
        self.assertEqual(code, 1)
        self.assertEqual(err, 'ERROR R202: previous candidate rule or voice is no longer valid: 10\n')
        self.assertEqual(fx.seed_snapshot(self.h.seed), before)

        code, stdout, err = self.h.run(['review', 'revert', '10', '--write-seed'])
        self.assertEqual(code, 0, err)
        self.assertTrue(stdout.startswith('REVERTED 10 -> 7\n'), stdout)
        conn = self.h.conn()
        try:
            st = {
                r['candidate_id']: r['review_status']
                for r in conn.execute('SELECT candidate_id, review_status FROM candidate WHERE candidate_id IN (7,10)')
            }
            self.assertEqual(st[7], 'approved')
            self.assertEqual(st[10], 'superseded')
            logs = list(conn.execute(
                "SELECT action, candidate_id, note FROM review_log WHERE action='revert'",
            ))
            self.assertEqual(len(logs), 1)
            self.assertEqual(logs[0]['candidate_id'], 10)
            self.assertEqual(logs[0]['note'], 'restore 7')
            row7 = conn.execute('SELECT approved_delta, agent_delta, rule_delta FROM candidate WHERE candidate_id=7').fetchone()
            self.assertEqual(row7['approved_delta'], row7['rule_delta'])
            self.assertNotEqual(row7['approved_delta'], None)
        finally:
            conn.close()
        lines_now = (self.h.seed / 'event_line.jsonl').read_text(encoding='utf-8').splitlines()
        self.assertIn(authored_line, lines_now)
        effects_now = (self.h.seed / 'effect.jsonl').read_text(encoding='utf-8').splitlines()
        self.assertIn(authored_effect, effects_now)
        prov_ids = {
            json.loads(raw)['candidate_id']
            for raw in (self.h.seed / 'content_provenance.jsonl').read_text(encoding='utf-8').splitlines()
        }
        self.assertIn(7, prov_ids)
        self.assertNotIn(10, prov_ids)
        code, stdout, err = self.h.run(['review', 'verify'])
        self.assertEqual(code, 0, err)
        self.assertEqual(stdout, 'OK\n')

        code, stdout, err = self.h.run(['review', 'revert', '10', '--write-seed'])
        self.assertEqual(code, 1)
        self.assertEqual(err, 'ERROR R203: candidate is not the current approval: 10\n')

        _ = h


if __name__ == '__main__':
    unittest.main()

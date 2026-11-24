#!/usr/bin/env python3
"""§8 tests 5–9 and 13: review, voice, rule, trap, clean, append-only log."""
import pathlib, sqlite3, sys, tempfile, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import agentq_fixture as fx  # noqa: E402


def voice_fail_a(text, profile_id, profile_version):
    if text == 'Synthetic line A':
        return [{'ruleID': 'VOICE_TEST', 'severity': 'error', 'span': [0, len(text)], 'message': 'synthetic fail'}]
    return []


def rule_mismatch(option_id, cast_id, beat_id, state):
    if option_id == fx.OPTIONS[0]:
        return (5, None)
    return fx.default_rule(option_id, cast_id, beat_id, state)


def rule_trap(option_id, cast_id, beat_id, state):
    if option_id == fx.OPTIONS[0]:
        return (-5, 'trap.synthetic')
    return fx.default_rule(option_id, cast_id, beat_id, state)


def rule_none(option_id, cast_id, beat_id, state):
    return (None, None)


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.h = fx.Harness(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.h.restore)

    def test_5_voice_fail_edit_then_approve(self):
        code, stdout, err = self.h.packet()
        self.assertEqual(code, 0, err)
        h = stdout.strip().split()[1]
        self.h.write_run('run.synthetic.1', output_obj=fx.base_output(h))
        code, stdout, err = self.h.run(
            ['ingest', '--run-id', 'run.synthetic.1', '--packet', str(self.h.out / 'packet.json')],
            voice_fn=voice_fail_a,
        )
        self.assertEqual(code, 0, err)
        conn = self.h.conn()
        try:
            row = conn.execute('SELECT * FROM candidate WHERE option_id=?', (fx.OPTIONS[0],)).fetchone()
            self.assertEqual(row['voice_status'], 'fail')
            cid = row['candidate_id']
        finally:
            conn.close()
        code, stdout, err = self.h.run(['review', 'approve', str(cid)], voice_fn=voice_fail_a)
        self.assertEqual(code, 1)
        self.assertEqual(err, f'ERROR R002: approval refused for candidate {cid}: effective voice is fail\n')
        code, stdout, err = self.h.run(['review', 'edit', str(cid), '--text', 'Synthetic corrected line A'], voice_fn=voice_fail_a)
        self.assertEqual(code, 0, err)
        self.assertEqual(stdout, f'EDITED {cid} voice=pass\n')
        code, stdout, err = self.h.run(['review', 'approve', str(cid)], voice_fn=voice_fail_a)
        self.assertEqual(code, 0, err)
        self.assertTrue(stdout.startswith(f'APPROVED {cid}\n'), stdout)

    def test_6_rule_mismatch_approves_rule_delta(self):
        code, stdout, err = self.h.packet()
        h = stdout.strip().split()[1]
        obj = fx.base_output(h)
        obj['reactions'][0]['affectionDelta'] = -5
        self.h.write_run('run.synthetic.1', output_obj=obj)
        code, stdout, err = self.h.run(['ingest', '--run-id', 'run.synthetic.1', '--packet', str(self.h.out / 'packet.json')])
        self.assertEqual(code, 0, err)
        conn = self.h.conn()
        try:
            row = conn.execute('SELECT * FROM candidate WHERE option_id=?', (fx.OPTIONS[0],)).fetchone()
            self.assertEqual(row['score_status'], 'mismatch')
            self.assertEqual(row['agent_delta'], -5)
            self.assertEqual(row['rule_delta'], 5)
            cid = row['candidate_id']
        finally:
            conn.close()
        code, stdout, err = self.h.run(['review', 'approve', str(cid)])
        self.assertEqual(code, 0, err)
        conn = self.h.conn()
        try:
            row = conn.execute('SELECT * FROM candidate WHERE candidate_id=?', (cid,)).fetchone()
            self.assertEqual(row['approved_delta'], 5)
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute('UPDATE candidate SET approved_delta=-5 WHERE candidate_id=?', (cid,))
        finally:
            conn.close()

    def test_7_trap_swapped_rule_delta(self):
        code, stdout, err = self.h.packet()
        h = stdout.strip().split()[1]
        self.h.write_run('run.synthetic.1', output_obj=fx.base_output(h))
        code, stdout, err = self.h.run(
            ['ingest', '--run-id', 'run.synthetic.1', '--packet', str(self.h.out / 'packet.json')],
            rule_fn=rule_trap,
        )
        self.assertEqual(code, 0, err)
        conn = self.h.conn()
        try:
            row = conn.execute('SELECT * FROM candidate WHERE option_id=?', (fx.OPTIONS[0],)).fetchone()
            self.assertEqual(row['rule_trap_id'], 'trap.synthetic')
            self.assertEqual(row['rule_delta'], -5)
            self.assertEqual(row['agent_delta'], 5)
            self.assertEqual(row['score_status'], 'mismatch')
            cid = row['candidate_id']
        finally:
            conn.close()
        code, stdout, err = self.h.run(['review', 'approve', str(cid)], rule_fn=rule_trap)
        self.assertEqual(code, 0, err)
        conn = self.h.conn()
        try:
            row = conn.execute('SELECT * FROM candidate WHERE candidate_id=?', (cid,)).fetchone()
            self.assertEqual(row['approved_delta'], -5)
        finally:
            conn.close()

    def test_8_no_rule_refuses_approval(self):
        code, stdout, err = self.h.packet()
        h = stdout.strip().split()[1]
        self.h.write_run('run.synthetic.1', output_obj=fx.base_output(h))
        code, stdout, err = self.h.run(
            ['ingest', '--run-id', 'run.synthetic.1', '--packet', str(self.h.out / 'packet.json')],
            rule_fn=rule_none,
        )
        self.assertEqual(code, 0, err)
        conn = self.h.conn()
        try:
            row = conn.execute('SELECT * FROM candidate WHERE option_id=?', (fx.OPTIONS[0],)).fetchone()
            self.assertEqual(row['score_status'], 'no_rule')
            cid = row['candidate_id']
        finally:
            conn.close()
        code, stdout, err = self.h.run(['review', 'approve', str(cid)], rule_fn=rule_none)
        self.assertEqual(code, 1)
        self.assertEqual(err, f'ERROR R002: approval refused for candidate {cid}: rule delta is missing\n')

    def test_9_clean_only_pass_match(self):
        code, stdout, err = self.h.packet()
        self.assertEqual(code, 0, err)
        conn = self.h.conn()
        try:
            conn.execute(
                "INSERT INTO agent_run (run_id,input_hash,sample_index,packet_json,packet_schema_version,"
                "prompt_template_id,prompt_template_sha256,persona_id,persona_version,persona_sha256,"
                "voice_profile_id,voice_profile_version,voice_profile_sha256,host,provider,model,effort,"
                "format_status,format_errors_json,ingested_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                ('run.clean', 'a' * 64, 0, '{}', 1, 'heroine_reaction.v1', 'p', 'persona.synthetic', 'v1', 'p',
                 'voice.synthetic', 'v1', 'v', 'native-grok', 'grok', 'grok-4.6', 'high', 'ok', '[]', '2026-01-01T00:00:00Z'),
            )
            specs = [
                ('opt.passmatch', 'pass', 'match', 5, 5),
                ('opt.warnmatch', 'warn', 'match', 5, 5),
                ('opt.passmis', 'pass', 'mismatch', 5, -5),
                ('opt.failmatch', 'fail', 'match', 5, 5),
            ]
            for opt, voice, score, agent, rule in specs:
                conn.execute(
                    "INSERT INTO candidate (run_id,event_id,beat_id,option_id,cast_id,reaction_class,"
                    "agent_delta,rule_delta,score_status,line_draft,rationale_json,voice_status,review_status) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    ('run.clean', fx.EVENT, fx.BEAT, opt, fx.CAST, 'neutral', agent, rule, score,
                     'Synthetic line', '[]', voice, 'pending'),
                )
        finally:
            conn.close()
        code, stdout, err = self.h.run(['review', 'approve', '--clean', '--event', fx.EVENT])
        self.assertEqual(code, 0, err)
        lines = stdout.strip().splitlines()
        self.assertEqual(lines[0], 'APPROVED 1')
        self.assertEqual(lines[1], 'APPROVED_COUNT 1')
        conn = self.h.conn()
        try:
            rows = list(conn.execute('SELECT option_id, review_status FROM candidate ORDER BY candidate_id'))
            self.assertEqual(rows[0]['review_status'], 'approved')
            self.assertEqual(rows[0]['option_id'], 'opt.passmatch')
            for r in rows[1:]:
                self.assertEqual(r['review_status'], 'pending')
        finally:
            conn.close()

    def test_13_review_log_append_only(self):
        code, stdout, err = self.h.packet()
        h = stdout.strip().split()[1]
        self.h.write_run('run.synthetic.1', output_obj=fx.base_output(h))
        self.h.run(['ingest', '--run-id', 'run.synthetic.1', '--packet', str(self.h.out / 'packet.json')])
        self.h.run(['review', 'reject', '1', '--note', 'synthetic reject'])
        conn = self.h.conn()
        try:
            with self.assertRaises(sqlite3.IntegrityError) as cm:
                conn.execute("UPDATE review_log SET note='x' WHERE log_id=1")
            self.assertIn('review_log is append-only', str(cm.exception))
            with self.assertRaises(sqlite3.IntegrityError) as cm:
                conn.execute('DELETE FROM review_log WHERE log_id=1')
            self.assertIn('review_log is append-only', str(cm.exception))
        finally:
            conn.close()

    def test_list_and_show_and_reject_edit_propose(self):
        code, stdout, err = self.h.packet()
        h = stdout.strip().split()[1]
        self.h.write_run('run.synthetic.1', output_obj=fx.base_output(h))
        self.h.run(['ingest', '--run-id', 'run.synthetic.1', '--packet', str(self.h.out / 'packet.json')])
        code, stdout, err = self.h.run(['review', 'list'])
        self.assertEqual(code, 0, err)
        header, *rows = stdout.splitlines()
        self.assertEqual(header, 'ID\tSTATUS\tEVENT\tBEAT\tOPTION\tCAST\tVOICE\tSCORE\tAGENT\tRULE\tTRAP')
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0].split('\t')[0], '1')
        code, stdout, err = self.h.run(['review', 'show', '1'])
        self.assertEqual(code, 0, err)
        self.assertIn('ID: 1\n', stdout)
        self.assertIn('Voice: pass\n', stdout)
        code, stdout, err = self.h.run(['review', 'show', '99'])
        self.assertEqual(code, 1)
        self.assertEqual(err, 'ERROR R001: candidate not found: 99\n')
        code, stdout, err = self.h.run(['review', 'propose-trap', '1', '--note', 'maybe a trap'])
        self.assertEqual(stdout, 'PROPOSED_TRAP 1\n')
        outp = self.h.root / 'traps.jsonl'
        code, stdout, err = self.h.run(['review', 'export-trap-proposals', '--out', str(outp)])
        self.assertEqual(code, 0, err)
        self.assertEqual(stdout, f'EXPORTED 1 {outp}\n')
        self.assertTrue(outp.read_text(encoding='utf-8').startswith('{'))


if __name__ == '__main__':
    unittest.main()

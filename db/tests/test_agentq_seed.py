#!/usr/bin/env python3
"""§8 tests 10–12, 15–16 and seed rollback."""
import json, pathlib, sys, tempfile, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import agentq_fixture as fx  # noqa: E402
import yeardb  # noqa: E402


class SeedTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.h = fx.Harness(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.h.restore)

    def _ingest_two_samples(self):
        code, stdout, err = self.h.packet(sample=0)
        self.assertEqual(code, 0, err)
        h = stdout.strip().split()[1]
        self.h.write_run('run.synthetic.1', output_obj=fx.base_output(h))
        code, stdout, err = self.h.run(['ingest', '--run-id', 'run.synthetic.1', '--packet', str(self.h.out / 'packet.json')])
        self.assertEqual(code, 0, err)
        code, stdout, err = self.h.packet(sample=1, out=self.h.root / 'out-s1')
        self.assertEqual(code, 0, err)
        self.h.write_run('run.synthetic.2', output_obj=fx.base_output(h))
        code, stdout, err = self.h.run(['ingest', '--run-id', 'run.synthetic.2', '--packet', str(self.h.root / 'out-s1' / 'packet.json')])
        self.assertEqual(code, 0, err)
        return h

    def test_10_supersede_replaces_provenance_rows(self):
        self._ingest_two_samples()
        before = fx.seed_snapshot(self.h.seed)
        code, stdout, err = self.h.run(['review', 'approve', '1', '--write-seed'])
        self.assertEqual(code, 0, err)
        self.assertTrue(stdout.startswith('APPROVED 1\n'), stdout)
        conn = self.h.conn()
        try:
            self.assertEqual(conn.execute('SELECT review_status FROM candidate WHERE candidate_id=1').fetchone()[0], 'approved')
        finally:
            conn.close()
        code, stdout, err = self.h.run(['review', 'approve', '4', '--write-seed'])
        self.assertEqual(code, 0, err)
        conn = self.h.conn()
        try:
            self.assertEqual(conn.execute('SELECT review_status FROM candidate WHERE candidate_id=1').fetchone()[0], 'superseded')
            self.assertEqual(conn.execute('SELECT review_status FROM candidate WHERE candidate_id=4').fetchone()[0], 'approved')
            logs = [r['action'] for r in conn.execute('SELECT action FROM review_log ORDER BY log_id')]
            self.assertIn('supersede', logs)
            self.assertIn('approve', logs)
        finally:
            conn.close()
        prov = (self.h.seed / 'content_provenance.jsonl').read_text(encoding='utf-8').splitlines()
        ids = {json.loads(ln)['candidate_id'] for ln in prov}
        self.assertIn(4, ids)
        self.assertNotIn(1, ids)
        self.assertNotEqual(fx.seed_snapshot(self.h.seed), before)

    def test_11_authored_effect_conflict(self):
        code, stdout, err = self.h.packet()
        h = stdout.strip().split()[1]
        self.h.write_run('run.synthetic.1', output_obj=fx.base_output(h))
        self.h.run(['ingest', '--run-id', 'run.synthetic.1', '--packet', str(self.h.out / 'packet.json')])
        # authored affection for option a × cast.synthetic
        eff = self.h.seed / 'effect.jsonl'
        row = {
            'effect_id': 99, 'option_id': fx.OPTIONS[0], 'on_complete_event_id': None, 'seq': 1,
            'kind': 'affection', 'scope': None, 'cast_id': fx.CAST, 'amount': 5,
            'world_flag_id': None, 'relationship_flag_id': None, 'clue_id': None, 'value': None, 'when_condition_id': None,
        }
        with eff.open('a', encoding='utf-8') as fh:
            fh.write(json.dumps(row, ensure_ascii=False, separators=(',', ':')) + '\n')
        before = fx.seed_snapshot(self.h.seed)
        code, stdout, err = self.h.run(['review', 'approve', '1', '--write-seed'])
        self.assertEqual(code, 1)
        self.assertIn('ERROR R002:', err)
        self.assertIn('authored affection', err)
        self.assertEqual(fx.seed_snapshot(self.h.seed), before)
        conn = self.h.conn()
        try:
            self.assertEqual(conn.execute('SELECT review_status FROM candidate WHERE candidate_id=1').fetchone()[0], 'pending')
        finally:
            conn.close()

    def test_12_write_seed_then_load_and_preview_is_dry(self):
        code, stdout, err = self.h.packet()
        h = stdout.strip().split()[1]
        self.h.write_run('run.synthetic.1', output_obj=fx.base_output(h))
        self.h.run(['ingest', '--run-id', 'run.synthetic.1', '--packet', str(self.h.out / 'packet.json')])
        before = fx.seed_snapshot(self.h.seed)
        code, stdout, err = self.h.run(['review', 'approve', '1'])
        self.assertEqual(code, 0, err)
        self.assertTrue(stdout.startswith('APPROVED 1\n'), stdout)
        self.assertIn('SEED_PREVIEW ', stdout)
        self.assertEqual(fx.seed_snapshot(self.h.seed), before)
        # reopen as pending? already approved; write-seed still writes
        code, stdout, err = self.h.run(['review', 'approve', '1', '--write-seed'])
        self.assertEqual(code, 0, err)
        self.assertNotEqual(fx.seed_snapshot(self.h.seed), before)
        conn = yeardb.new_db()
        try:
            yeardb.load_seed(conn, self.h.seed)
            yeardb.check_rules(conn)
        finally:
            conn.close()

    def test_15_verify_mismatch_and_r003(self):
        code, stdout, err = self.h.packet()
        h = stdout.strip().split()[1]
        self.h.write_run('run.synthetic.1', output_obj=fx.base_output(h))
        self.h.run(['ingest', '--run-id', 'run.synthetic.1', '--packet', str(self.h.out / 'packet.json')])
        code, stdout, err = self.h.run(['review', 'approve', '1', '--write-seed'])
        self.assertEqual(code, 0, err)
        prov_path = self.h.seed / 'content_provenance.jsonl'
        lines = prov_path.read_text(encoding='utf-8').splitlines()
        self.assertGreaterEqual(len(lines), 2)
        prov_path.write_text(lines[0] + '\n', encoding='utf-8')
        code, stdout, err = self.h.run(['review', 'verify'])
        self.assertEqual(code, 1)
        self.assertTrue(any(ln.startswith('MISMATCH ') for ln in stdout.splitlines()), stdout)
        code, stdout, err = self.h.run(['review', 'approve', '2', '--write-seed'])
        self.assertEqual(code, 1)
        self.assertIn('ERROR R003: provenance and queue disagree; run review verify', err)

    def test_16_repo_seed_requires_authority(self):
        code, stdout, err = self.h.packet()
        h = stdout.strip().split()[1]
        self.h.write_run('run.synthetic.1', output_obj=fx.base_output(h))
        self.h.run(['ingest', '--run-id', 'run.synthetic.1', '--packet', str(self.h.out / 'packet.json')])
        before = fx.seed_snapshot(fx.DB_DIR / 'seed')
        import os
        os.environ.pop('MIYEONSI_SEED_AUTHORITY', None)
        # omit --seed-dir by calling CLI with default seed path
        args = [a for a in self.h.argv('review', 'approve', '1', '--write-seed') if a != '--seed-dir' and a != str(self.h.seed)]
        # argv helper always injects --seed-dir; drop the pair
        argv = []
        skip = False
        for i, a in enumerate(self.h.argv('review', 'approve', '1', '--write-seed')):
            if skip:
                skip = False
                continue
            if a == '--seed-dir':
                skip = True
                continue
            argv.append(a)
        import contextlib, io
        out, errb = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(errb):
            code = fx.CLI.main(argv, voice_fn=fx.pass_voice, rule_fn=fx.default_rule) or 0
        self.assertEqual(code, 1)
        self.assertEqual(errb.getvalue().splitlines()[-1], "ERROR R004: seed authority not switched (set MIYEONSI_SEED_AUTHORITY=db-seed after the commander's decision)")
        self.assertEqual(fx.seed_snapshot(fx.DB_DIR / 'seed'), before)
        conn = self.h.conn()
        try:
            self.assertEqual(conn.execute('SELECT review_status FROM candidate WHERE candidate_id=1').fetchone()[0], 'pending')
        finally:
            conn.close()

    def test_rollback_missing_speaker_and_after_replace(self):
        code, stdout, err = self.h.packet()
        h = stdout.strip().split()[1]
        self.h.write_run('run.synthetic.1', output_obj=fx.base_output(h))
        self.h.run(['ingest', '--run-id', 'run.synthetic.1', '--packet', str(self.h.out / 'packet.json')])
        before = fx.seed_snapshot(self.h.seed)
        code, stdout, err = self.h.run(['review', 'approve', '1', '--write-seed'], inject_fail='missing_speaker')
        self.assertEqual(code, 1)
        self.assertEqual(fx.seed_snapshot(self.h.seed), before)
        conn = self.h.conn()
        try:
            self.assertEqual(conn.execute('SELECT review_status FROM candidate WHERE candidate_id=1').fetchone()[0], 'pending')
            self.assertEqual(conn.execute('SELECT count(*) FROM review_log').fetchone()[0], 0)
        finally:
            conn.close()
        leftovers = list(self.h.seed.glob('.*')) + list(self.h.seed.parent.glob('agentq-seed-*'))
        self.assertEqual(leftovers, [])
        code, stdout, err = self.h.run(['review', 'approve', '1', '--write-seed'], inject_fail='after_first_replace')
        self.assertEqual(code, 1)
        self.assertEqual(fx.seed_snapshot(self.h.seed), before)
        conn = self.h.conn()
        try:
            self.assertEqual(conn.execute('SELECT review_status FROM candidate WHERE candidate_id=1').fetchone()[0], 'pending')
        finally:
            conn.close()

    def test_split_seedwrite_one_stage(self):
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
            cid = conn.execute(
                'SELECT candidate_id FROM candidate WHERE option_id=? AND stage=20',
                (fx.SPLIT_OPTIONS[0],),
            ).fetchone()[0]
            rule_delta = conn.execute(
                'SELECT rule_delta FROM candidate WHERE candidate_id=?', (cid,),
            ).fetchone()[0]
        finally:
            conn.close()
        self.assertEqual(rule_delta, 5)
        code, stdout, err = self.h.run(['review', 'approve', str(cid), '--write-seed'])
        self.assertEqual(code, 0, err)
        want = f'{fx.SPLIT_OPTIONS[0]}.agent.{fx.CAST}.s20.001'
        found = None
        for raw in (self.h.seed / 'event_line.jsonl').read_text(encoding='utf-8').splitlines():
            row = json.loads(raw)
            if row['line_id'] == want:
                found = row
        self.assertIsNotNone(found, want)
        self.assertEqual(found['stage'], 20)
        self.assertIsNone(found['emotion_tag'])
        self.assertEqual(found['text'], 'Synthetic line A s20')
        self.assertNotIn(
            f'{fx.SPLIT_OPTIONS[0]}.agent.{fx.CAST}.s40.001',
            (self.h.seed / 'event_line.jsonl').read_text(encoding='utf-8'),
        )
        amounts = []
        for raw in (self.h.seed / 'effect.jsonl').read_text(encoding='utf-8').splitlines():
            row = json.loads(raw)
            if row.get('kind') == 'affection' and row.get('option_id') == fx.SPLIT_OPTIONS[0]:
                amounts.append(row['amount'])
        self.assertEqual(amounts, [5])
        conn = yeardb.new_db()
        try:
            yeardb.load_seed(conn, self.h.seed)
            yeardb.check_rules(conn)
        finally:
            conn.close()


if __name__ == '__main__':
    unittest.main()

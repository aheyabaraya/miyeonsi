#!/usr/bin/env python3
"""F20 §3 test 5: agent.db 2→3 casual-only map, two-tier I007, review edit codes."""
import json, pathlib, sqlite3, sys, tempfile, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import agentq_fixture as fx  # noqa: E402
from agentq import store  # noqa: E402


def _insert_v2(path, packet_json, candidates, logs):
    conn = sqlite3.connect(str(path))
    try:
        conn.executescript(store.V2_SCHEMA)
        conn.execute(
            "INSERT INTO agent_run (run_id,input_hash,sample_index,packet_json,packet_schema_version,"
            "prompt_template_id,prompt_template_sha256,persona_id,persona_version,persona_sha256,"
            "voice_profile_id,voice_profile_version,voice_profile_sha256,host,provider,model,effort,"
            "format_status,format_errors_json,ingested_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                'run.v2', 'a' * 64, 0, packet_json, 1,
                'heroine_reaction.v2', 'p', 'persona.synthetic', 'v1', 'p',
                'voice.synthetic', 'v1', 'v', 'native-grok', 'grok', 'grok-4.6', 'high',
                'ok', '[]', '2026-01-01T00:00:00Z',
            ),
        )
        for row in candidates:
            conn.execute(
                "INSERT INTO candidate (run_id,event_id,beat_id,option_id,cast_id,flow,reaction_class,"
                "agent_delta,rule_delta,score_status,tag_status,line_draft,rationale_json,voice_status,"
                "review_status,approved_delta) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                row,
            )
        for row in logs:
            conn.execute(
                "INSERT INTO review_log (candidate_id,action,actor,at,note) VALUES (?,?,?,?,?)",
                row,
            )
        conn.commit()
    finally:
        conn.close()


class F20QueueTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.h = fx.Harness(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.h.restore)

    def test_v2_casual_only_upgrade_and_second_open(self):
        path = self.h.agent_db
        _insert_v2(
            path,
            '{"speechTiers":["casual"]}',
            [
                (
                    'run.v2', fx.EVENT, fx.BEAT, fx.OPTIONS[0], fx.CAST, 'end_event', 'match',
                    5, 5, 'match', 'ok', 'Synthetic line.', '[]', 'pass', 'pending', None,
                ),
                (
                    'run.v2', fx.EVENT, fx.BEAT, fx.OPTIONS[1], fx.CAST, 'end_event', 'opposite',
                    -5, -5, 'match', 'ok', 'Synthetic line.', '[]', 'pass', 'approved', -5,
                ),
            ],
            [
                (1, 'edit', 'tester', '2026-01-01T00:00:00Z', None),
                (2, 'approve', 'tester', '2026-01-01T00:00:01Z', None),
            ],
        )
        original = path.read_bytes()
        code, stdout, err = self.h.run(['review', 'list'])
        self.assertEqual(code, 0, err)
        bak = path.with_name(path.name + '.v2.bak')
        self.assertTrue(bak.is_file())
        self.assertEqual(bak.read_bytes(), original)
        conn = self.h.conn()
        try:
            self.assertEqual(conn.execute('PRAGMA user_version').fetchone()[0], store.SCHEMA_VERSION)
            rows = list(conn.execute(
                'SELECT candidate_id, review_status, lines_json FROM candidate ORDER BY candidate_id',
            ))
            self.assertEqual(len(rows), 2)
            self.assertEqual(json.loads(rows[0]['lines_json']), {'casual': 'Synthetic line.'})
            self.assertEqual(json.loads(rows[1]['lines_json']), {'casual': 'Synthetic line.'})
            self.assertEqual(rows[0]['review_status'], 'pending')
            self.assertEqual(rows[1]['review_status'], 'approved')
            self.assertEqual(conn.execute('SELECT count(*) FROM agent_run').fetchone()[0], 1)
            self.assertEqual(conn.execute('SELECT count(*) FROM review_log').fetchone()[0], 2)
            with self.assertRaises(sqlite3.IntegrityError) as cm:
                conn.execute("UPDATE review_log SET note='x' WHERE log_id=1")
            self.assertIn('review_log is append-only', str(cm.exception))
            with self.assertRaises(sqlite3.IntegrityError) as cm:
                conn.execute('DELETE FROM review_log WHERE log_id=1')
            self.assertIn('review_log is append-only', str(cm.exception))
            after = {
                r['candidate_id']: r['lines_json']
                for r in conn.execute('SELECT candidate_id, lines_json FROM candidate')
            }
        finally:
            conn.close()
        bak_bytes = bak.read_bytes()
        code, stdout, err = self.h.run(['review', 'list'])
        self.assertEqual(code, 0, err)
        self.assertEqual(bak.read_bytes(), bak_bytes)
        conn = self.h.conn()
        try:
            now = {
                r['candidate_id']: r['lines_json']
                for r in conn.execute('SELECT candidate_id, lines_json FROM candidate')
            }
            self.assertEqual(now, after)
            self.assertEqual(conn.execute('PRAGMA user_version').fetchone()[0], store.SCHEMA_VERSION)
        finally:
            conn.close()

    def test_v2_two_tier_i007_leaves_bytes(self):
        path = self.h.root / 'agent-twotier.db'
        _insert_v2(
            path,
            '{"speechTiers":["polite","casual"]}',
            [
                (
                    'run.v2', fx.EVENT, fx.BEAT, fx.OPTIONS[0], fx.CAST, 'end_event', 'match',
                    5, 5, 'match', 'ok', 'Synthetic line.', '[]', 'pass', 'pending', None,
                ),
            ],
            [],
        )
        before = path.read_bytes()
        code, stdout, err = self.h.run(['--agent-db', str(path), 'review', 'list'])
        self.assertEqual(code, 1)
        self.assertEqual(err, 'ERROR I007: agent.db schema version 2 needs manual upgrade\n')
        self.assertEqual(path.read_bytes(), before)
        self.assertFalse(path.with_name(path.name + '.v2.bak').exists())
        conn = sqlite3.connect(str(path))
        try:
            self.assertEqual(conn.execute('PRAGMA user_version').fetchone()[0], 2)
            draft = conn.execute('SELECT line_draft FROM candidate').fetchone()[0]
            self.assertEqual(draft, 'Synthetic line.')
            cols = [r[1] for r in conn.execute('PRAGMA table_info(candidate)')]
            self.assertIn('line_draft', cols)
            self.assertNotIn('lines_json', cols)
        finally:
            conn.close()

    def test_edit_a001_r012_r013_r008(self):
        code, stdout, err = self.h.packet()
        self.assertEqual(code, 0, err)
        hashed = stdout.strip().split()[1]
        self.h.write_run('run.synthetic.1', output_obj=fx.f20_output(hashed))
        self.h.run(['ingest', '--run-id', 'run.synthetic.1', '--packet', str(self.h.out / 'packet.json')])

        code, stdout, err = self.h.run(['review', 'edit', '1', '--text', 'Synthetic corrected.'])
        self.assertEqual(code, 1)
        self.assertTrue(err.startswith('ERROR A001:'), err)
        self.assertIn('--tier', err)

        code, stdout, err = self.h.run(
            ['review', 'edit', '1', '--tier', 'casual', '--text', '   '],
        )
        self.assertEqual(code, 1)
        self.assertEqual(err, 'ERROR R013: empty edit for tier casual\n')

        ranges = self.h.root / 'polite-only.jsonl'
        fx.write_stage_ranges(ranges, fx.EVENT, fx.BEAT, fx.CAST, [20, 40], speech_tiers=['polite'])
        dest = self.h.root / 'polite-out'
        self.h.agent_db.unlink(missing_ok=True)
        code, stdout, err = self.h.packet(out=dest, stage_ranges=ranges)
        self.assertEqual(code, 0, err)
        hashed = stdout.strip().split()[1]
        obj = fx.f20_output(hashed)
        for reaction in obj['reactions']:
            reaction['lines'] = {'polite': reaction['lines']['polite']}
        self.h.write_run('run.polite.1', output_obj=obj)
        code, stdout, err = self.h.run([
            'ingest', '--run-id', 'run.polite.1', '--packet', str(dest / 'packet.json'),
            '--stage-ranges', str(ranges),
        ])
        self.assertEqual(code, 0, err)
        code, stdout, err = self.h.run(
            ['review', 'edit', '1', '--tier', 'casual', '--text', 'Synthetic casual.'],
        )
        self.assertEqual(code, 1)
        self.assertEqual(err, 'ERROR R012: tier is not reachable for candidate 1: casual\n')

        code, stdout, err = self.h.run(['review', 'approve', '1'])
        self.assertEqual(code, 0, err)
        code, stdout, err = self.h.run(
            ['review', 'edit', '1', '--tier', 'polite', '--text', 'Synthetic after approve.'],
        )
        self.assertEqual(code, 1)
        self.assertEqual(err, 'ERROR R008: edit requires a pending candidate: 1\n')


if __name__ == '__main__':
    unittest.main()

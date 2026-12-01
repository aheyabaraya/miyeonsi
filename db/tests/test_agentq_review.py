#!/usr/bin/env python3
"""§8 tests 5–9 and 13: review, voice, rule, trap, clean, append-only log."""
import json, pathlib, sqlite3, sys, tempfile, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import agentq_fixture as fx  # noqa: E402
from agentq import store  # noqa: E402


def voice_fail_a(variants, profile, ctx):
    out = {}
    for tier, text in variants.items():
        if tier == 'casual' and text == 'Synthetic line A':
            out[tier] = {
                'schema': 'miyeonsi.voice_check_result.v1',
                'verdict': 'fail',
                'issues': [{
                    'code': 'VOICE_TEST', 'severity': 'fail', 'sentenceIndex': 0,
                    'stage': None, 'evidence': '', 'expected': [], 'found': 'synthetic fail',
                }],
                'checkerVersion': '0.1.0',
            }
        else:
            out[tier] = {
                'schema': 'miyeonsi.voice_check_result.v1',
                'verdict': 'pass',
                'issues': [],
                'checkerVersion': '0.1.0',
            }
    return out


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
        code, stdout, err = self.h.run(
            ['review', 'edit', str(cid), '--tier', 'casual', '--text', 'Synthetic corrected line A'],
            voice_fn=voice_fail_a,
        )
        self.assertEqual(code, 0, err)
        self.assertEqual(stdout, f'EDITED {cid} tier=casual voice=pass\n')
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
                ('run.clean', 'a' * 64, 0, '{"speechTiers":["casual"],"stateKinds":[],"state":{}}', 1, 'heroine_reaction.v1', 'p', 'persona.synthetic', 'v1', 'p',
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
                    "INSERT INTO candidate (run_id,event_id,beat_id,option_id,cast_id,stage,flow,reaction_class,"
                    "agent_delta,rule_delta,score_status,emotion_tag,tag_status,lines_json,rationale_json,"
                    "voice_status,review_status) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    ('run.clean', fx.EVENT, fx.BEAT, opt, fx.CAST, None, 'end_event', 'neutral', agent, rule, score,
                     None, 'ok', '{"casual":"Synthetic line"}', '[]', voice, 'pending'),
                )
        finally:
            conn.close()
        code, stdout, err = self.h.run(['review', 'approve', '--clean', '--event', fx.EVENT],
                                       rule_fn=lambda option_id, cast_id, beat_id, state: (5, None))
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

    def test_tag_score_matrix_and_edit_tag(self):
        from agentq.contracts import tag_status
        allowed_by_id = {k: set(v) for k, v in __import__('yeardb').PUBLISHED_ALLOWED_DELTAS.items()}
        expected = {
            None: {-5, 0, 5},
            'wariness': {-5, 0, 5},
            'sulk': {-5},
            'hurt': {-5},
            'jealousy': {0},
            'disappointment': {0},
            'flutter': {5},
            'moved': {5},
        }
        n = 0
        for tag, allowed in expected.items():
            for delta in (-5, 0, 5):
                n += 1
                status = tag_status(tag, delta, allowed_by_id)
                self.assertEqual(status, 'ok' if delta in allowed else 'conflict', (tag, delta))
        self.assertEqual(n, 24)

        code, stdout, err = self.h.packet()
        h = stdout.strip().split()[1]
        obj = fx.base_output(h)
        obj['reactions'][0]['affectionDelta'] = 5
        obj['reactions'][0]['emotionTag'] = 'sulk'
        self.h.write_run('run.synthetic.1', output_obj=obj)
        code, stdout, err = self.h.run(
            ['ingest', '--run-id', 'run.synthetic.1', '--packet', str(self.h.out / 'packet.json')],
            rule_fn=lambda option_id, cast_id, beat_id, state: (-5, None) if option_id == fx.OPTIONS[0] else fx.default_rule(option_id, cast_id, beat_id, state),
        )
        self.assertEqual(code, 0, err)
        conn = self.h.conn()
        try:
            row = conn.execute('SELECT * FROM candidate WHERE option_id=?', (fx.OPTIONS[0],)).fetchone()
            self.assertEqual(row['agent_delta'], 5)
            self.assertEqual(row['rule_delta'], -5)
            self.assertEqual(row['score_status'], 'mismatch')
            self.assertEqual(row['tag_status'], 'ok')
            cid = row['candidate_id']
        finally:
            conn.close()
        code, stdout, err = self.h.run(
            ['review', 'approve', str(cid)],
            rule_fn=lambda option_id, cast_id, beat_id, state: (-5, None) if option_id == fx.OPTIONS[0] else fx.default_rule(option_id, cast_id, beat_id, state),
        )
        self.assertEqual(code, 0, err)
        conn = self.h.conn()
        try:
            row = conn.execute('SELECT * FROM candidate WHERE candidate_id=?', (cid,)).fetchone()
            self.assertEqual(row['approved_delta'], -5)
        finally:
            conn.close()

        h2 = self.h.root / 'out2'
        code, stdout, err = self.h.packet(sample=1, out=h2)
        self.assertEqual(code, 0, err)
        hsh = stdout.strip().split()[1]
        obj = fx.base_output(hsh)
        obj['reactions'][0]['affectionDelta'] = -5
        obj['reactions'][0]['emotionTag'] = 'sulk'
        self.h.write_run('run.synthetic.2', output_obj=obj)
        code, stdout, err = self.h.run(
            ['ingest', '--run-id', 'run.synthetic.2', '--packet', str(h2 / 'packet.json')],
            rule_fn=lambda option_id, cast_id, beat_id, state: (5, None) if option_id == fx.OPTIONS[0] else fx.default_rule(option_id, cast_id, beat_id, state),
        )
        self.assertEqual(code, 0, err)
        conn = self.h.conn()
        try:
            row = conn.execute(
                "SELECT * FROM candidate WHERE run_id='run.synthetic.2' AND option_id=?",
                (fx.OPTIONS[0],),
            ).fetchone()
            cid2 = row['candidate_id']
            self.assertEqual(row['tag_status'], 'conflict')
        finally:
            conn.close()
        code, stdout, err = self.h.run(['review', 'approve', str(cid2)])
        self.assertEqual(code, 1)
        self.assertEqual(err, f'ERROR R002: approval refused for candidate {cid2}: tag status is conflict\n')
        before = self.h.agent_db.read_bytes()
        code, stdout, err = self.h.run(['review', 'edit-tag', str(cid2), '--tag', 'nope'])
        self.assertEqual(code, 1)
        self.assertEqual(err, 'ERROR R009: invalid emotion tag: nope\n')
        self.assertEqual(self.h.agent_db.read_bytes(), before)
        code, stdout, err = self.h.run(['review', 'edit-tag', '1', '--tag', 'flutter'])
        self.assertEqual(code, 1)
        self.assertEqual(err, 'ERROR R008: edit-tag requires a pending candidate: 1\n')
        code, stdout, err = self.h.run(['review', 'edit-tag', str(cid2), '--tag', 'flutter'])
        self.assertEqual(code, 0, err)
        self.assertEqual(stdout, f'EDITED_TAG {cid2} tag=flutter status=ok\n')
        code, stdout, err = self.h.run(['review', 'approve', str(cid2)])
        self.assertEqual(code, 0, err)
        conn = self.h.conn()
        try:
            row = conn.execute('SELECT * FROM candidate WHERE candidate_id=?', (cid2,)).fetchone()
            self.assertEqual(row['approved_delta'], 5)
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "UPDATE candidate SET review_status='approved', tag_status='conflict' WHERE candidate_id=?",
                    (cid2,),
                )
        finally:
            conn.close()

    def test_list_show_stage_flow(self):
        (code, stdout, err), _h = self.h.ingest_ok()
        self.assertEqual(code, 0, err)
        code, stdout, err = self.h.run(['review', 'list'])
        self.assertEqual(code, 0, err)
        header = stdout.splitlines()[0]
        self.assertEqual(
            header,
            'ID\tSTATUS\tEVENT\tBEAT\tOPTION\tCAST\tSTAGE\tFLOW\tTIERS\tVOICE\tSCORE\tAGENT\tRULE\tTRAP\tTAG\tTAG_STATUS',
        )
        self.assertNotIn('BRANCH', stdout)
        cols = stdout.splitlines()[1].split('\t')
        self.assertEqual(cols[6], '공통')
        self.assertEqual(cols[7], 'end_event')
        self.assertEqual(cols[8], 'polite,casual')
        code, stdout, err = self.h.run(['review', 'show', '1'])
        self.assertEqual(code, 0, err)
        self.assertIn('Stage: common', stdout)
        self.assertIn('Flow: end_event', stdout)
        self.assertIn('Lines: {"casual":"Synthetic line A","polite":"Synthetic line A"}', stdout)
        self.assertIn('Tiers: polite,casual', stdout)
        self.assertIn('Month: 2024-07', stdout)
        self.assertIn('Relation: -', stdout)
        self.assertIn('Affection stages: 20,40', stdout)
        self.assertNotIn('BRANCH', stdout)

    def test_v1_queue_upgrade_and_i007(self):
        v1_sql = """
        CREATE TABLE agent_run (
          run_id TEXT PRIMARY KEY, input_hash TEXT NOT NULL, sample_index INTEGER NOT NULL DEFAULT 0,
          packet_json TEXT NOT NULL, packet_schema_version INTEGER NOT NULL,
          prompt_template_id TEXT NOT NULL, prompt_template_sha256 TEXT NOT NULL,
          persona_id TEXT NOT NULL, persona_version TEXT NOT NULL, persona_sha256 TEXT NOT NULL,
          voice_profile_id TEXT NOT NULL, voice_profile_version TEXT NOT NULL, voice_profile_sha256 TEXT NOT NULL,
          host TEXT NOT NULL, provider TEXT NOT NULL, model TEXT NOT NULL, effort TEXT NOT NULL,
          exact_model_match INTEGER, native_session_id TEXT, started_at TEXT, ended_at TEXT, exit_code INTEGER,
          raw_output_json TEXT, raw_output_sha256 TEXT, output_schema_version INTEGER,
          format_status TEXT NOT NULL, format_errors_json TEXT NOT NULL DEFAULT '[]', ingested_at TEXT NOT NULL
        );
        CREATE TABLE candidate (
          candidate_id INTEGER PRIMARY KEY, run_id TEXT NOT NULL REFERENCES agent_run(run_id),
          event_id TEXT NOT NULL, beat_id TEXT NOT NULL, option_id TEXT NOT NULL, cast_id TEXT NOT NULL,
          reaction_class TEXT NOT NULL, agent_delta INTEGER NOT NULL, rule_delta INTEGER,
          rule_trap_id TEXT, score_status TEXT NOT NULL, other_heroine_json TEXT NOT NULL DEFAULT '[]',
          emotion_json TEXT, line_draft TEXT NOT NULL, rationale_json TEXT NOT NULL,
          voice_status TEXT NOT NULL, voice_findings_json TEXT NOT NULL DEFAULT '[]',
          review_status TEXT NOT NULL DEFAULT 'pending', approved_delta INTEGER, edited_text TEXT,
          edited_voice_status TEXT
        );
        CREATE TABLE review_log (
          log_id INTEGER PRIMARY KEY, candidate_id INTEGER NOT NULL REFERENCES candidate(candidate_id),
          action TEXT NOT NULL, actor TEXT NOT NULL, at TEXT NOT NULL, note TEXT
        );
        PRAGMA user_version=1;
        """
        conn = sqlite3.connect(str(self.h.agent_db))
        try:
            conn.executescript(v1_sql)
            conn.execute(
                "INSERT INTO agent_run (run_id,input_hash,sample_index,packet_json,packet_schema_version,"
                "prompt_template_id,prompt_template_sha256,persona_id,persona_version,persona_sha256,"
                "voice_profile_id,voice_profile_version,voice_profile_sha256,host,provider,model,effort,"
                "format_status,format_errors_json,ingested_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                ('run.v1', 'a' * 64, 0, '{"speechTiers":["casual"]}', 1, 'heroine_reaction.v1', 'p', 'persona.synthetic', 'v1', 'p',
                 'voice.synthetic', 'v1', 'v', 'native-grok', 'grok', 'grok-4.6', 'high', 'ok', '[]', '2026-01-01T00:00:00Z'),
            )
            conn.execute(
                "INSERT INTO candidate (run_id,event_id,beat_id,option_id,cast_id,reaction_class,"
                "agent_delta,rule_delta,score_status,emotion_json,line_draft,rationale_json,voice_status,"
                "review_status,approved_delta) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                ('run.v1', fx.EVENT, fx.BEAT, fx.OPTIONS[0], fx.CAST, 'match', 5, 5, 'match', '[]',
                 'Synthetic line A', '[]', 'pass', 'approved', 5),
            )
            conn.execute(
                "INSERT INTO candidate (run_id,event_id,beat_id,option_id,cast_id,reaction_class,"
                "agent_delta,rule_delta,score_status,emotion_json,line_draft,rationale_json,voice_status,"
                "review_status) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                ('run.v1', fx.EVENT, fx.BEAT, fx.OPTIONS[1], fx.CAST, 'opposite', -5, -5, 'match', '[]',
                 'Synthetic line B', '[]', 'pass', 'pending'),
            )
            conn.execute(
                "INSERT INTO review_log (candidate_id,action,actor,at,note) VALUES (1,'approve','tester','2026-01-01T00:00:00Z',NULL)",
            )
            conn.execute(
                "INSERT INTO review_log (candidate_id,action,actor,at,note) VALUES (2,'edit','tester','2026-01-01T00:00:01Z',NULL)",
            )
            conn.commit()
        finally:
            conn.close()
        original = self.h.agent_db.read_bytes()
        code, stdout, err = self.h.run(['review', 'list'])
        self.assertEqual(code, 0, err)
        bak = self.h.agent_db.with_name(self.h.agent_db.name + '.v1.bak')
        self.assertTrue(bak.is_file())
        self.assertEqual(bak.read_bytes(), original)
        conn = self.h.conn()
        try:
            self.assertEqual(conn.execute('PRAGMA user_version').fetchone()[0], store.SCHEMA_VERSION)
            rows = list(conn.execute(
                'SELECT candidate_id, review_status, emotion_tag, tag_status, approved_delta, lines_json '
                'FROM candidate ORDER BY candidate_id'
            ))
            self.assertEqual(json.loads(rows[0]['lines_json']), {'casual': 'Synthetic line A'})
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[0]['review_status'], 'approved')
            self.assertEqual(rows[0]['approved_delta'], 5)
            self.assertIsNone(rows[0]['emotion_tag'])
            self.assertEqual(rows[0]['tag_status'], 'ok')
            self.assertEqual(rows[1]['review_status'], 'pending')
            self.assertEqual(conn.execute('SELECT count(*) FROM review_log').fetchone()[0], 2)
            self.assertEqual(conn.execute('SELECT count(*) FROM agent_run').fetchone()[0], 1)
        finally:
            conn.close()

        bad = self.h.root / 'agent-bad.db'
        conn = sqlite3.connect(str(bad))
        try:
            conn.executescript(v1_sql)
            conn.execute(
                "INSERT INTO agent_run (run_id,input_hash,sample_index,packet_json,packet_schema_version,"
                "prompt_template_id,prompt_template_sha256,persona_id,persona_version,persona_sha256,"
                "voice_profile_id,voice_profile_version,voice_profile_sha256,host,provider,model,effort,"
                "format_status,format_errors_json,ingested_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                ('run.v1', 'a' * 64, 0, '{"speechTiers":["casual"]}', 1, 'heroine_reaction.v1', 'p', 'persona.synthetic', 'v1', 'p',
                 'voice.synthetic', 'v1', 'v', 'native-grok', 'grok', 'grok-4.6', 'high', 'ok', '[]', '2026-01-01T00:00:00Z'),
            )
            conn.execute(
                "INSERT INTO candidate (run_id,event_id,beat_id,option_id,cast_id,reaction_class,"
                "agent_delta,rule_delta,score_status,emotion_json,line_draft,rationale_json,voice_status,"
                "review_status) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                ('run.v1', fx.EVENT, fx.BEAT, fx.OPTIONS[0], fx.CAST, 'match', 5, 5, 'match', '[1]',
                 'Synthetic line A', '[]', 'pass', 'pending'),
            )
            conn.commit()
        finally:
            conn.close()
        before_bad = bad.read_bytes()
        code, stdout, err = self.h.run(['--agent-db', str(bad), 'review', 'list'])
        self.assertEqual(code, 1)
        self.assertEqual(err, 'ERROR I007: agent.db schema version 1 needs manual upgrade\n')
        self.assertEqual(bad.read_bytes(), before_bad)
        self.assertFalse(bad.with_name(bad.name + '.v1.bak').exists())

    def test_list_and_show_and_reject_edit_propose(self):
        code, stdout, err = self.h.packet()
        h = stdout.strip().split()[1]
        self.h.write_run('run.synthetic.1', output_obj=fx.base_output(h))
        self.h.run(['ingest', '--run-id', 'run.synthetic.1', '--packet', str(self.h.out / 'packet.json')])
        code, stdout, err = self.h.run(['review', 'list'])
        self.assertEqual(code, 0, err)
        header, *rows = stdout.splitlines()
        self.assertEqual(
            header,
            'ID\tSTATUS\tEVENT\tBEAT\tOPTION\tCAST\tSTAGE\tFLOW\tTIERS\tVOICE\tSCORE\tAGENT\tRULE\tTRAP\tTAG\tTAG_STATUS',
        )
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

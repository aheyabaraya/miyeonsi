#!/usr/bin/env python3
"""Batch generation, batch reading, the current-reading export filter, decidedBy, body units and the graph records
(line graph PR, 2026-11-29). Runs on any Python (no LangGraph); the graph itself is test_line_graph.py.

Offline: every model answer is a synthetic fixture produced from the packet inside the prompt (linegraph_fakes.py), and
goes through the real parsers and checks.

Run: PYTHONPATH=. python3 db/tests/test_line_batch.py
"""
import json, pathlib, sqlite3, sys, tempfile, unittest

TESTS = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))
sys.path.insert(0, str(TESTS.parent.parent))
import linegraph_fakes as lf  # noqa: E402
from db.tools.agentq import batch, gate, graphdb, packet as packetmod, readbatch, runner, store  # noqa: E402
from db.tools.agentq.hashing import AgentqError, FormatError  # noqa: E402

CAST = 'cast.16'


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.env = lf.LineEnv(self.tmp.name)
        self.ctx = self.env.ctx()

    def generate(self, fake, beat_ids=None, **kw):
        prep = batch.prepare(self.ctx, lf.M16_GAME, CAST, beat_ids=beat_ids, **kw)
        run_id, receipt, path = batch.call(self.ctx, prep, 'test')
        return prep, batch.ingest(self.ctx, run_id, path)

    def rows(self, sql, *args):
        conn = self.env.conn()
        try:
            return [dict(r) for r in conn.execute(sql, args)]
        finally:
            conn.close()


class BatchGeneration(Base):
    def test_one_call_holds_every_beat_and_option_with_the_rule_cells(self):
        with lf.FakeModel(self.ctx) as fake:
            prep, res = self.generate(fake)
        self.assertEqual(len(fake.calls), 1)
        self.assertEqual(res['status'], 'ingested')
        self.assertEqual(len(res['candidateIDs']), 6)       # 2 beats x 3 options for one heroine
        rows = self.rows('SELECT * FROM candidate ORDER BY candidate_id')
        self.assertEqual({r['unit_kind'] for r in rows}, {'reaction'})
        self.assertEqual(sorted(r['rule_delta'] for r in rows), [-5, -5, 0, 0, 5, 5])
        self.assertTrue(all(r['voice_status'] == 'pass' and r['score_status'] == 'match' and r['tag_status'] == 'ok'
                            for r in rows))
        self.assertEqual({r['run_id'] for r in rows}, {res['candidateIDs'] and rows[0]['run_id']})

    def test_beat_packet_is_the_exact_scene_packet_of_each_beat(self):
        packet = batch.build_batch_packet(self.ctx, lf.M16_GAME, CAST)
        conn = packetmod.open_content(self.ctx.content_db)
        try:
            for beat in packet['beats']:
                rng = packetmod.stage_range_row(self.ctx, lf.M16_GAME, beat['beatID'], CAST)
                exact, _s = packetmod.build_packet_object(conn, lf.M16_GAME, beat['beatID'], CAST, stage_range=rng)
                self.assertEqual(packetmod.beat_packet(packet, beat['beatID']), exact)
        finally:
            conn.close()
        self.assertEqual(packetmod.beat_packet(packet, 'no.such.beat'), {})
        single = packet['beats'][0]
        self.assertIs(packetmod.beat_packet(single, 'anything'), single)    # a non-batch packet is its own beat packet

    def test_the_prompt_carries_the_shared_rules_once(self):
        packet = batch.build_batch_packet(self.ctx, lf.SUMMER_GAME, 'cast.01')
        self.assertEqual(len(packet['beats']), 4)           # the fifth beat is stage-split: not asked for
        self.assertEqual(packet['write'], {'p3.common.m07.b2': ['p3.common.m07.b2.choice.b',
                                                                'p3.common.m07.b2.choice.c']})   # b2.a has no rule score
        view = batch.prompt_view(packet)
        self.assertIn('modelContext', view['shared']['sceneContext'])
        self.assertTrue(all('modelContext' not in b.get('sceneContext', {}) for b in view['beats']))
        full, shown = len(json.dumps(packet, ensure_ascii=False)), len(json.dumps(view, ensure_ascii=False))
        self.assertLess(shown, full * 0.5)                  # what each beat repeated is said once

    def test_a_cached_input_makes_no_call(self):
        with lf.FakeModel(self.ctx) as fake:
            self.generate(fake)
            again = batch.prepare(self.ctx, lf.M16_GAME, CAST)
        self.assertTrue(again['cached'])
        self.assertEqual(len(fake.calls), 1)

    def test_a_beat_with_a_format_error_does_not_cost_the_others_and_a_retry_covers_it(self):
        with lf.FakeModel(self.ctx) as fake:
            fake.gen_break = lambda cast, n: {'p3.m16.meet.b2'} if n == 1 else set()
            prep, res = self.generate(fake)
            self.assertEqual(len(res['candidateIDs']), 3)    # beat b1 only
            self.assertEqual(list(res['beatErrors']), ['p3.m16.meet.b2'])
            self.assertEqual(res['beatErrors']['p3.m16.meet.b2']['code'], 'F005')      # one reaction short
            run = self.rows('SELECT format_status, format_errors_json FROM agent_run')[0]
            self.assertEqual(run['format_status'], 'ok')
            self.assertEqual(json.loads(run['format_errors_json'])[0]['beatID'], 'p3.m16.meet.b2')
            # The retry: the same builder over the failed beat, with the error in the packet (so in the input hash).
            errs = [{'beatID': 'p3.m16.meet.b2', 'code': 'F005', 'message': 'output shape mismatch: $.reactions'}]
            retry, res2 = self.generate(fake, beat_ids=['p3.m16.meet.b2'], retry_errors=errs)
        self.assertNotEqual(retry['inputHash'], prep['inputHash'])
        self.assertEqual(len(res2['candidateIDs']), 3)
        self.assertEqual(len(fake.calls), 2)

    def test_a_reply_with_a_wrong_hash_is_a_failed_run_without_candidates(self):
        with lf.FakeModel(self.ctx) as fake:
            real = fake._generate
            fake._generate = lambda *a: dict(real(*a), packetHash='0' * 64)
            _prep, res = self.generate(fake)
        self.assertEqual((res['status'], res['rootError']['code']), ('format_failed', 'F007'))
        self.assertEqual(self.rows('SELECT count(*) n FROM candidate')[0]['n'], 0)
        self.assertEqual(self.rows('SELECT format_status FROM agent_run')[0]['format_status'], 'failed')

    def test_write_and_feedback_ask_for_only_the_listed_options(self):
        with lf.FakeModel(self.ctx) as fake:
            _p, first = self.generate(fake)
            slot = self.rows("SELECT * FROM candidate WHERE rule_delta=-5 AND beat_id='p3.m16.meet.b1'")[0]
            write = {slot['beat_id']: [slot['option_id']]}
            fb = {slot['beat_id']: {slot['option_id']: {'draft': json.loads(slot['lines_json']), 'why': ['too flat']}}}
            prep, res = self.generate(fake, beat_ids=[slot['beat_id']], write=write, feedback=fb)
        self.assertEqual(len(res['candidateIDs']), 1)
        new = self.rows('SELECT * FROM candidate WHERE candidate_id=?', res['candidateIDs'][0])[0]
        self.assertEqual((new['beat_id'], new['option_id']), (slot['beat_id'], slot['option_id']))
        self.assertNotEqual(new['lines_json'], slot['lines_json'])      # the attempt number is in the text
        view = batch.prompt_view(prep['packet'])
        self.assertEqual(view['write'], write)
        self.assertEqual(view['feedback'], fb)

    def test_the_stored_batch_packet_still_reads_for_every_consumer(self):
        with lf.FakeModel(self.ctx) as fake:
            _p, res = self.generate(fake)
        conn = self.env.conn()
        try:
            cand = conn.execute('SELECT * FROM candidate WHERE rule_delta=-5 ORDER BY candidate_id').fetchone()
            item = gate.candidate_item(self.ctx, conn, cand, {}, gate._seed_lines(self.ctx, cand['event_id']))
        finally:
            conn.close()
        self.assertTrue(item['optionText'])                 # the option text of the right beat
        self.assertEqual(item['ruleDelta'], -5)
        self.assertEqual(item['relation']['baseTier'], 'polite')
        # Readers written before the batch packet look at the top level: they find the summary fields.
        top = json.loads(self.rows('SELECT packet_json FROM agent_run')[0]['packet_json'])
        self.assertEqual(top['month'], '2024-04')
        self.assertEqual(len(top['options']), 6)
        self.assertEqual(top['sceneContext']['relation']['baseTier'], 'polite')


class Reading(Base):
    def candidates(self, fake):
        _p, res = self.generate(fake)
        return res['candidateIDs']

    def test_one_call_reads_every_candidate_and_the_local_edit_validator_decides(self):
        with lf.FakeModel(self.ctx) as fake:
            ids = self.candidates(fake)
            fake.reading = lambda c: ({1: {'verdict': 'revise'}, 2: {'verdict': 'revise_bad'},
                                       3: {'verdict': 'reject'}}.get(c['candidateID']))
            out = readbatch.read_batch(self.ctx, ids, lf.M16_GAME)
        self.assertEqual(len(out['runs']), 1)
        self.assertEqual(out['unread'], [])
        by = {r['candidate_id']: r for r in self.rows('SELECT * FROM gate_reading')}
        self.assertEqual(len(by), 6)
        self.assertEqual({r['prompt_id'] for r in by.values()}, {'editor_reading.v4'})
        self.assertEqual({r['rules_hash'] for r in by.values()}, {gate.current_rules_hash()})
        self.assertEqual(by[1]['verdict'], 'revise')                      # a valid local edit, voice checked again
        self.assertIn('무겁네요', by[1]['revision_json'])
        self.assertIn(by[1]['revision_check'], ('pass', 'warn'))
        self.assertEqual((by[2]['verdict'], by[2]['revision_json']), (gate.OVEREDIT, None))   # not the same action
        self.assertIn('action_changed', by[2]['proposal_json'])
        self.assertEqual(by[3]['verdict'], 'reject')
        self.assertEqual({by[i]['verdict'] for i in (4, 5, 6)}, {'pass'})

    def test_a_second_call_for_the_same_candidates_is_cached(self):
        with lf.FakeModel(self.ctx) as fake:
            ids = self.candidates(fake)
            readbatch.read_batch(self.ctx, ids, lf.M16_GAME)
            again = readbatch.read_batch(self.ctx, ids, lf.M16_GAME)
        self.assertEqual(len(again['runs']), 0)
        self.assertEqual(sorted(again['cached']), sorted(ids))
        self.assertEqual(sum(1 for c in fake.calls if c[0] == 'editor_reading_batch'), 1)

    def test_a_missing_entry_leaves_that_candidate_unread_and_an_unknown_id_fails_the_call(self):
        with lf.FakeModel(self.ctx) as fake:
            ids = self.candidates(fake)
            real = fake._read
            fake._read = lambda *a: dict(real(*a), readings=real(*a)['readings'][:-1])
            out = readbatch.read_batch(self.ctx, ids, lf.M16_GAME)
            self.assertEqual(out['unread'], [6])
            self.assertEqual(len(self.rows('SELECT * FROM gate_reading')), 5)
            fake._read = lambda *a: dict(real(*a), readings=real(*a)['readings'] + [
                {'candidateID': 999, 'reading': 'x', 'verdict': 'pass', 'edits': None}])
            out = readbatch.read_batch(self.ctx, [6], lf.M16_GAME)
        self.assertEqual(out['failures'], 1)
        self.assertEqual(len(self.rows('SELECT * FROM gate_reading')), 5)

    def test_batch_parser_errors_use_the_reading_codes(self):
        packet = {'candidates': [{'candidateID': 1, 'candidateLines': {'polite': '네, 알겠어요.'}, 'baseTier': 'polite'}]}
        ok = {'outputSchemaVersion': 4, 'kind': 'editor_reading_batch', 'packetHash': 'h',
              'readings': [{'candidateID': 1, 'reading': '자연스럽다.', 'verdict': 'pass', 'edits': None}]}
        results, errors = readbatch.validate_batch(json.dumps(ok), packet, 'h')
        self.assertEqual((list(results), errors), ([1], {}))
        for patch, code in (({'packetHash': 'x'}, 'E004'), ({'kind': 'editor_reading'}, 'E003'),
                            ({'extra': 1}, 'E002')):
            with self.assertRaises(FormatError) as cm:
                readbatch.validate_batch(json.dumps(dict(ok, **patch)), packet, 'h')
            self.assertEqual(cm.exception.code, code)
        bad = dict(ok, readings=[{'candidateID': 1, 'reading': '자연스럽다.', 'verdict': 'pass', 'edits': {'polite': []}}])
        results, errors = readbatch.validate_batch(json.dumps(bad), packet, 'h')
        self.assertEqual((results, errors[1].code), ({}, 'E008'))


class SiteExport(Base):
    def prepared(self, fake):
        _p, res = self.generate(fake)
        conn = self.env.conn()
        try:
            gate.ensure_tables(conn)
        finally:
            conn.close()
        gate.cmd_review(self.ctx, res['candidateIDs'], lf.M16_GAME)
        return res['candidateIDs']

    def export_ids(self):
        out = pathlib.Path(self.tmp.name) / 'queue.json'
        gate.cmd_export(self.ctx, str(out))
        return sorted(i['candidateID'] for i in json.loads(out.read_text(encoding='utf-8'))['items'])

    def test_only_a_reading_of_the_current_prompt_and_rules_reaches_the_site(self):
        with lf.FakeModel(self.ctx) as fake:
            ids = self.prepared(fake)
            self.assertEqual(self.export_ids(), [])                     # no reading yet
            readbatch.read_batch(self.ctx, ids, lf.M16_GAME)
            self.assertEqual(self.export_ids(), ids)
            conn = self.env.conn()
            try:
                # an older prompt, an older rules pack and a row from before the column existed are not current
                conn.execute("UPDATE gate_reading SET prompt_id='editor_reading.v2' WHERE candidate_id=1")
                conn.execute("UPDATE gate_reading SET rules_hash='0' WHERE candidate_id=2")
                conn.execute('UPDATE gate_reading SET rules_hash=NULL WHERE candidate_id=3')
            finally:
                conn.close()
            self.assertEqual(self.export_ids(), [4, 5, 6])
            # a one-candidate reading (editor_reading.v3) under the current rules counts too
            conn = self.env.conn()
            try:
                conn.execute("UPDATE gate_reading SET prompt_id='editor_reading.v3', rules_hash=?, run_id='r3' "
                             'WHERE candidate_id=1', (gate.current_rules_hash(),))
            finally:
                conn.close()
            self.assertEqual(self.export_ids(), [1, 4, 5, 6])

    def test_a_site_decision_records_the_reviewer_and_the_account_that_pulled_it(self):
        with lf.FakeModel(self.ctx) as fake:
            ids = self.prepared(fake)
            readbatch.read_batch(self.ctx, ids, lf.M16_GAME)
        conn = self.env.conn()
        try:
            cand = conn.execute("SELECT * FROM candidate WHERE rule_delta=0 ORDER BY candidate_id").fetchone()
            key = gate.gate_key(cand['candidate_id'], gate.review_state(conn, cand))
        finally:
            conn.close()
        row = {'id': 7, 'batch_id': 'batch-1', 'author': '창작자 희연',
               'new_value': {'candidateID': cand['candidate_id'], 'gateKey': key, 'decision': 'reject', 'note': 'n'}}
        out = gate.apply_collab(self.ctx, [row], accept=True)
        self.assertTrue(out[0]['ok'], out)
        d = self.rows('SELECT * FROM gate_decision')[0]
        self.assertEqual((d['source'], d['reviewer'], d['actor']), ('collab', '창작자 희연', 'tester'))
        cli = self.env.ctx(actor='cli-user')
        conn = self.env.conn()
        try:
            other = conn.execute("SELECT * FROM candidate WHERE rule_delta=5 ORDER BY candidate_id").fetchone()
            with store.transaction(conn):
                gate.record_decision(cli, conn, other['candidate_id'], 'reject')
        finally:
            conn.close()
        d = self.rows('SELECT * FROM gate_decision ORDER BY decision_id')[1]
        self.assertEqual((d['source'], d['reviewer'], d['actor']), ('cli', 'cli-user', 'cli-user'))

    def test_a_promoted_line_names_the_reviewer_not_the_os_user(self):
        with lf.FakeModel(self.ctx) as fake:
            ids = self.prepared(fake)
            readbatch.read_batch(self.ctx, ids, lf.M16_GAME)
        conn = self.env.conn()
        try:
            cand = conn.execute("SELECT * FROM candidate WHERE rule_delta=5 ORDER BY candidate_id").fetchone()
            key = gate.gate_key(cand['candidate_id'], gate.review_state(conn, cand))
        finally:
            conn.close()
        row = {'id': 8, 'batch_id': 'batch-2', 'author': '창작자 희연',
               'new_value': {'candidateID': cand['candidate_id'], 'gateKey': key, 'decision': 'pass'}}
        out = gate.apply_collab(self.ctx, [row], accept=True)
        self.assertTrue(out[0]['ok'], out)
        doc = json.loads((self.env.lines / 'ev.2024-04.m16.meet.json').read_text(encoding='utf-8'))
        items = [i for s in doc['scenes'] for o in s.get('options', []) for i in o.get('reactions', [])
                 if 'generated' in i]
        self.assertEqual(len(items), 1)
        gen = items[0]['generated']
        self.assertEqual((gen['decidedBy'], gen['pulledBy'], gen['decisionSource']), ('창작자 희연', 'tester', 'collab'))


class QueueSchema(unittest.TestCase):
    OLD_CANDIDATE = """
    CREATE TABLE agent_run (run_id TEXT PRIMARY KEY, input_hash TEXT NOT NULL, sample_index INTEGER NOT NULL DEFAULT 0,
      packet_json TEXT NOT NULL, packet_schema_version INTEGER NOT NULL, prompt_template_id TEXT NOT NULL,
      prompt_template_sha256 TEXT NOT NULL, persona_id TEXT NOT NULL, persona_version TEXT NOT NULL,
      persona_sha256 TEXT NOT NULL, voice_profile_id TEXT NOT NULL, voice_profile_version TEXT NOT NULL,
      voice_profile_sha256 TEXT NOT NULL, host TEXT NOT NULL, provider TEXT NOT NULL, model TEXT NOT NULL,
      effort TEXT NOT NULL, exact_model_match INTEGER, native_session_id TEXT, started_at TEXT, ended_at TEXT,
      exit_code INTEGER, raw_output_json TEXT, raw_output_sha256 TEXT, output_schema_version INTEGER,
      format_status TEXT NOT NULL, format_errors_json TEXT NOT NULL DEFAULT '[]', ingested_at TEXT NOT NULL);
    CREATE TABLE candidate (candidate_id INTEGER PRIMARY KEY, run_id TEXT NOT NULL REFERENCES agent_run(run_id),
      event_id TEXT NOT NULL, beat_id TEXT NOT NULL, option_id TEXT NOT NULL, cast_id TEXT NOT NULL, stage INTEGER,
      flow TEXT NOT NULL, reaction_class TEXT NOT NULL, agent_delta INTEGER NOT NULL, rule_delta INTEGER,
      rule_trap_id TEXT, score_status TEXT NOT NULL, other_heroine_json TEXT NOT NULL DEFAULT '[]', emotion_tag TEXT,
      tag_status TEXT NOT NULL, lines_json TEXT NOT NULL, rationale_json TEXT NOT NULL,
      voice_status TEXT NOT NULL, voice_findings_json TEXT NOT NULL DEFAULT '{}', voice_checker_version TEXT,
      review_status TEXT NOT NULL DEFAULT 'pending', approved_delta INTEGER, edited_lines_json TEXT,
      edited_voice_status TEXT);
    CREATE UNIQUE INDEX candidate_run_slot ON candidate(run_id, beat_id, option_id, cast_id, coalesce(stage, -1));
    CREATE UNIQUE INDEX candidate_one_approved_per_slot
      ON candidate(event_id, beat_id, option_id, cast_id, coalesce(stage, -1)) WHERE review_status = 'approved';
    CREATE TABLE review_log (log_id INTEGER PRIMARY KEY, candidate_id INTEGER NOT NULL, action TEXT NOT NULL,
      actor TEXT NOT NULL, at TEXT NOT NULL, note TEXT);
    PRAGMA user_version = 3;
    """

    def test_a_queue_from_before_the_column_gains_unit_kind_and_keeps_its_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / 'agent.db'
            raw = sqlite3.connect(str(path))
            raw.executescript(self.OLD_CANDIDATE)
            raw.execute("INSERT INTO agent_run VALUES ('r','h',0,'{}',3,'p','s','a','1','s','v','1','s','h','p','m','e',"
                        "NULL,NULL,NULL,NULL,0,'x','x',3,'ok','[]','t')")
            raw.execute("INSERT INTO candidate (run_id,event_id,beat_id,option_id,cast_id,flow,reaction_class,"
                        "agent_delta,score_status,tag_status,lines_json,rationale_json,voice_status) VALUES "
                        "('r','e','b','o','c','end_event','neutral',0,'match','ok','{}','[]','pass')")
            raw.commit()
            raw.close()
            conn = store.open_agent_db(path)
            self.assertEqual(conn.execute('SELECT unit_kind FROM candidate').fetchone()[0], 'reaction')
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("UPDATE candidate SET unit_kind='haiku'")
            self.assertEqual(conn.execute("SELECT count(*) FROM sqlite_master WHERE name IN "
                                          "('graph_run','graph_step','graph_candidate')").fetchone()[0], 3)
            idx = conn.execute("SELECT sql FROM sqlite_master WHERE name='candidate_one_approved_per_slot'").fetchone()[0]
            self.assertIn('unit_kind', idx)
            store.open_agent_db(path).close()                           # opening again changes nothing
            conn.close()

    def test_a_new_queue_has_the_column_and_the_graph_tables(self):
        with tempfile.TemporaryDirectory() as tmp:
            conn = store.open_agent_db(pathlib.Path(tmp) / 'agent.db')
            cols = [r[1] for r in conn.execute('PRAGMA table_info(candidate)')]
            tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            conn.close()
        self.assertIn('unit_kind', cols)
        self.assertTrue({'graph_run', 'graph_step', 'graph_candidate', 'approval_job'} <= tables)


class GraphRecords(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.conn = store.open_agent_db(pathlib.Path(self.tmp.name) / 'agent.db')
        graphdb.start_run(self.conn, 'g1', 't1', 'p3.m16.meet', 'ev.2024-04.m16.meet', ['cast.16'], 'h')

    def tearDown(self):
        self.conn.close()

    def test_verify_is_clean_for_well_formed_records_and_names_the_broken_ones(self):
        self.assertEqual(graphdb.verify(self.conn), [])
        graphdb.add_step(self.conn, 'g1', 'context', 'ok', input_hash='x')
        self.assertEqual(graphdb.verify(self.conn), [])
        graphdb.add_step(self.conn, 'g1', 'generate', 'ok', scope='cast.16', input_hash='h', model_run_id='ghost')
        self.assertEqual([m.split()[1] for m in graphdb.verify(self.conn)], ['graph_step_run'])
        with self.assertRaises(ValueError):
            graphdb.add_step(self.conn, 'g1', 'no_such_node', 'ok')

    def test_a_run_points_at_a_finished_manuscript_job_or_verify_says_so(self):
        self.conn.execute("INSERT INTO approval_job VALUES ('j1','manuscript_promote','[1]','started','m','t','t')")
        graphdb.set_status(self.conn, 'g1', 'done', approval_job_id='j1')
        self.assertEqual([m.split()[1] for m in graphdb.verify(self.conn)], ['graph_run_job'])
        self.conn.execute("UPDATE approval_job SET state='done'")
        self.assertEqual(graphdb.verify(self.conn), [])

    def test_calls_by_node_adds_up_the_steps(self):
        graphdb.add_step(self.conn, 'g1', 'generate', 'ok', scope='cast.16', calls=1, seconds=3.2)
        graphdb.add_step(self.conn, 'g1', 'generate', 'cached', scope='cast.04')
        graphdb.add_step(self.conn, 'g1', 'review', 'ok', calls=1, seconds=1.0)
        calls = graphdb.calls_by_node(self.conn, 'g1')
        self.assertEqual((calls['generate']['calls'], calls['review']['calls']), (1, 1))
        self.assertEqual(list(calls), ['generate', 'review'])


if __name__ == '__main__':
    unittest.main()

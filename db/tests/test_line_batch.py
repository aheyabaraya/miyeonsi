#!/usr/bin/env python3
"""Batch generation, batch reading, the current-reading export filter, decidedBy, body units and the graph records
(line graph PR, 2026-11-29). Runs on any Python (no LangGraph); the graph itself is test_line_graph.py.

Offline: every model answer is a synthetic fixture produced from the packet inside the prompt (linegraph_fakes.py), and
goes through the real parsers and checks.

Run: PYTHONPATH=. python3 db/tests/test_line_batch.py
"""
import dataclasses, json, pathlib, sqlite3, sys, tempfile, unittest

TESTS = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))
sys.path.insert(0, str(TESTS.parent.parent))
import linegraph_fakes as lf  # noqa: E402
from db.tools.agentq import batch, gate, graphdb, linereview, packet as packetmod, readbatch, runner, store  # noqa: E402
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
                exact, _s = packetmod.build_packet_object(conn, lf.M16_GAME, beat['beatID'], CAST, stage_range=rng,
                                                        model_context=True)      # the v7 prompt reads the rules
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
            fake.batch_break = lambda cast, n: {'p3.m16.meet.b2'} if n == 1 else set()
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

    def read(self, ids):
        return gate.read_candidates(self.ctx, ids, lf.M16_GAME)

    def test_only_a_reading_of_the_current_prompt_reaches_the_site(self):
        with lf.FakeModel(self.ctx) as fake:
            ids = self.prepared(fake)
            self.assertEqual(self.export_ids(), [])                     # no reading yet
            self.read(ids)
            self.assertEqual(self.export_ids(), ids)
            conn = self.env.conn()
            try:
                # the span-edit reading (v3), the batch reading (v4) and an older one are not current: read again
                conn.execute("UPDATE gate_reading SET prompt_id='editor_reading.v3', rules_hash=? WHERE candidate_id=1",
                             (gate.current_rules_hash(),))
                conn.execute("UPDATE gate_reading SET prompt_id='editor_reading.v4', rules_hash=? WHERE candidate_id=2",
                             (gate.current_rules_hash(),))
                conn.execute("UPDATE gate_reading SET prompt_id='editor_reading.v1' WHERE candidate_id=3")
            finally:
                conn.close()
            self.assertEqual(self.export_ids(), [4, 5, 6])
            self.read([1, 2, 3])                                        # a new reading under the current prompt
            self.assertEqual(self.export_ids(), ids)
            rows = {r['candidate_id']: r['prompt_id'] for r in self.rows('SELECT * FROM gate_reading ORDER BY reading_id')}
            self.assertEqual(set(rows.values()), {'editor_reading.v7'})

    def test_a_site_decision_records_the_reviewer_and_the_account_that_pulled_it(self):
        with lf.FakeModel(self.ctx) as fake:
            ids = self.prepared(fake)
            self.read(ids)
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
            self.read(ids)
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


class ReadingV5(Base):
    """editor_reading.v5: one call per candidate, the full revised line of every tier on `revise`; no span checks."""

    def candidates(self, fake):
        _p, res = self.generate(fake)
        return res['candidateIDs']

    def test_one_call_per_candidate_and_a_revision_holds_every_tier_in_full(self):
        with lf.FakeModel(self.ctx) as fake:
            ids = self.candidates(fake)
            fake.reading = lambda c: {1: {'verdict': 'revise'}, 3: {'verdict': 'reject'}}.get(c['candidateID'])
            out = gate.read_candidates(self.ctx, ids, lf.M16_GAME)
            reads = [c for c in fake.calls if c[0] == 'editor_reading']
        self.assertEqual(len(reads), 6)                                  # not one call for the event
        self.assertEqual((out['failures'], out['unread']), (0, []))
        by = {r['candidate_id']: r for r in self.rows('SELECT * FROM gate_reading')}
        self.assertEqual({r['prompt_id'] for r in by.values()}, {'editor_reading.v7'})
        self.assertEqual({r['rules_hash'] for r in by.values()}, {None})      # it reads no editing rules
        self.assertEqual(by[1]['verdict'], 'revise')
        self.assertIn('무겁네요', by[1]['revision_json'])
        self.assertIn(by[1]['revision_check'], ('pass', 'warn'))                 # the revision is voice-checked again
        self.assertIsNone(by[1]['proposal_json'])
        self.assertEqual(by[3]['verdict'], 'reject')
        self.assertEqual({by[i]['verdict'] for i in (2, 4, 5, 6)}, {'pass'})

    def test_side_by_side_calls_give_the_same_readings(self):
        with lf.FakeModel(self.ctx) as fake:
            ids = self.candidates(fake)
            out = gate.read_candidates(self.ctx, ids, lf.M16_GAME, workers=3)
        self.assertEqual(sorted(out['verdicts']), ids)

    def test_there_is_no_span_check_and_no_overedit_fallback(self):
        """A revision that changes a whole sentence is kept (the pre-local-edit behaviour); only the shape is checked."""
        packet = {'candidateID': 1, 'candidateLines': {'polite': '네, 알겠어요.', 'casual': '응, 알겠어.'}}
        ok = {'outputSchemaVersion': 5, 'kind': 'editor_reading', 'packetHash': 'h', 'candidateID': 1,
              'reading': '다시 쓴다.', 'verdict': 'revise',
              'revision': {'polite': '아니요, 오늘은 다른 일이 있어요.', 'casual': '아니, 오늘은 다른 일이 있어.'}}
        got = gate.validate_reading_v5(json.dumps(ok, ensure_ascii=False), packet, 'h')
        self.assertEqual((got['status'], got['revision']), ('revise', ok['revision']))
        from db.tools.agentq.hashing import FormatError
        for patch, code in (({'revision': {'polite': '네.'}}, 'E009'),                       # a tier is missing
                            ({'revision': {'polite': '네, 알겠어요.', 'casual': '응, 알겠어.'}}, 'E010'),   # equals the draft
                            ({'revision': {'polite': ' ', 'casual': '응.'}}, 'E009'),
                            ({'verdict': 'pass'}, 'E008'),                                  # a pass has no revision
                            ({'packetHash': 'x'}, 'E004'), ({'outputSchemaVersion': 3}, 'E003')):
            with self.assertRaises(FormatError) as cm:
                gate.validate_reading_v5(json.dumps(dict(ok, **patch), ensure_ascii=False), packet, 'h')
            self.assertEqual(cm.exception.code, code, patch)
        self.assertEqual(gate.validate_reading_v5(json.dumps(dict(ok, verdict='reject', revision=None), ensure_ascii=False),
                                                  packet, 'h')['status'], 'reject')

    def test_a_second_pass_is_cached_and_a_failed_reply_leaves_the_candidate_unread(self):
        with lf.FakeModel(self.ctx) as fake:
            ids = self.candidates(fake)
            gate.read_candidates(self.ctx, ids, lf.M16_GAME)
            again = gate.read_candidates(self.ctx, ids, lf.M16_GAME)
            self.assertEqual((again['runs'], sorted(again['cached'])), (0, sorted(ids)))
        conn = self.env.conn()
        try:
            conn.execute('DELETE FROM gate_reading')
        finally:
            conn.close()
        with lf.FakeModel(self.ctx) as fake:
            fake.reading = lambda c: {'verdict': 'revise_same'} if c['candidateID'] == 2 else None
            out = gate.read_candidates(self.ctx, ids, lf.M16_GAME)
        self.assertEqual((out['failures'], out['unread']), (1, [2]))     # E010: the revision equals the draft


class ReviewV2(Base):
    """manuscript_gate.v3 (v2 plus criteria per score class): the natural axis, and review score <= 3 asks for a human
    check (`needs_human`)."""

    ROUTE = 'claude:claude-opus-5-5:xhigh'

    def setUp(self):
        super().setUp()
        with lf.FakeModel(self.ctx) as fake:
            _p, res = self.generate(fake)
        self.ids = res['candidateIDs']              # b1: a +5, b -5, c 0; b2: a -5, b +5, c 0
        conn = self.env.conn()
        try:
            gate.ensure_tables(conn)
        finally:
            conn.close()

    def review(self, fake, route=None, ids=None, **kw):
        ctx = dataclasses.replace(self.ctx, execution=runner_route(route)) if route else self.ctx
        return gate.cmd_review(ctx, ids or self.ids, lf.M16_GAME, **kw)

    def state(self, cid):
        conn = self.env.conn()
        try:
            cand = store.require_candidate(conn, cid)
            st = gate.review_state(conn, cand)
            return None if st is None else (st['status'], [r['score'] for r in st['reviews']])
        finally:
            conn.close()

    def test_the_review_prompt_has_the_natural_axis_and_the_parser_accepts_it(self):
        text = (pathlib.Path(self.ctx.prompt_path).with_name(gate.PROMPT_ID + '.md')).read_text(encoding='utf-8')
        self.assertEqual(gate.PROMPT_ID, 'manuscript_gate.v3')
        self.assertIn('- natural:', text)
        self.assertIn('"natural"', text)
        self.assertIn('natural', linereview.GATE_AXES)
        v1 = (pathlib.Path(self.ctx.prompt_path).with_name('manuscript_gate.v1.md')).read_text(encoding='utf-8')
        self.assertNotIn('natural', v1)                                    # the v1 file is untouched

    def test_a_natural_misfit_fails_the_line_and_a_score_of_three_or_less_asks_for_a_human(self):
        with lf.FakeModel(self.ctx) as fake:
            fake.review = lambda provider, line: {'cand.1': ('pass', 5), 'cand.2': ('fail', 2, 'natural'),
                                                 'cand.3': ('pass', 3), 'cand.4': ('pass', 4),
                                                 'cand.5': ('pass', 4), 'cand.6': ('pass', 2)}[line]
            self.review(fake)
        flags = {r['candidate_id']: json.loads(r['flags_json']) for r in self.rows('SELECT * FROM gate_review')}
        self.assertEqual(flags[2][0]['axis'], 'natural')
        self.assertEqual(self.state(1), ('pass', [5]))
        self.assertEqual(self.state(2), ('fail', [2]))                       # a natural misfit is a fail
        self.assertEqual(self.state(3), ('needs_human', [3]))                # 0 line, pass at score 3
        self.assertEqual(self.state(6), ('needs_human', [2]))
        self.assertEqual({r['prompt_id'] for r in self.rows('SELECT * FROM gate_review')}, {'manuscript_gate.v3'})

    def test_for_minus_five_the_lower_score_of_the_two_routes_counts_after_the_second_route(self):
        with lf.FakeModel(self.ctx) as fake:
            fake.review = lambda provider, line: ('pass', 4 if provider == 'grok' else 3)
            self.review(fake)
            self.assertEqual(self.state(2), ('needs_second_review', [4]))      # -5 waits for Claude first
            self.assertEqual(self.state(1), ('pass', [4]))
            self.review(fake, route=self.ROUTE, ids=[2, 4], needs_second=True)
        self.assertEqual(self.state(2), ('needs_human', [4, 3]))               # then the lower score decides
        self.assertEqual(self.state(4), ('needs_human', [4, 3]))
        conn = self.env.conn()
        try:
            conn.execute("DELETE FROM gate_review WHERE candidate_id=2 AND provider='claude'")
        finally:
            conn.close()
        with lf.FakeModel(self.ctx) as fake:
            fake.review = lambda provider, line: ('pass', 5)
            self.review(fake, route=self.ROUTE, ids=[2], needs_second=True)
        self.assertEqual(self.state(2), ('pass', [4, 5]))

    def test_needs_human_is_resolved_by_the_human_decision_and_never_blocks_it(self):
        with lf.FakeModel(self.ctx) as fake:
            fake.review = lambda provider, line: ('pass', 3)
            self.review(fake)
            self.review(fake, route=self.ROUTE, ids=[2, 4], needs_second=True)
            self.assertEqual(self.state(1), ('needs_human', [3]))
            gate.read_candidates(self.ctx, self.ids, lf.M16_GAME)
        conn = self.env.conn()
        try:
            with store.transaction(conn):
                gate.record_decision(self.ctx, conn, 1, 'pass')                # no --over-auto needed
        finally:
            conn.close()
        out = gate.cmd_promote(self.ctx, [1], write_manuscript=True)
        self.assertEqual(out, 0)
        conn = self.env.conn()
        try:
            from db.tools.agentq import review as reviewmod
            self.assertEqual(reviewmod.verify_seed(conn, self.env.seed, self.env.overrides, self.env.lines), [])
            item = [i for i in gate.queue(self.ctx)]
        finally:
            conn.close()
        self.assertEqual({i['candidateID']: i['auto']['verdict'] for i in item}, {i: 'needs_human' for i in (2, 3, 4, 5, 6)})
        self.assertTrue(all(i['auto']['score'] <= 3 for i in item))

    def test_only_reviews_of_the_current_prompt_count_and_a_decision_keeps_its_own(self):
        """Older reviews stay stored; the status asks the current prompt (a candidate with only a v1 review has none
        and is not exported until it is reviewed again). A decision made on a v1 review is checked with the v1 rules:
        a v1 score of 3 never makes `needs_human` there."""
        conn = self.env.conn()
        try:
            cand = store.require_candidate(conn, 3)
            sha = gate.lines_sha(gate.effective_lines(cand))
            conn.execute('INSERT INTO gate_review (candidate_id, lines_sha256, host, provider, model, effort, run_id, '
                         'input_hash, output_sha256, verdict, auto_status, score, flags_json, note, reviewed_at) '
                         "VALUES (3,?,'h','grok','grok-4.6','xhigh','r','i','o','pass','pass',3,'[]','v1 review','t')", (sha,))
            self.assertIsNone(gate.review_state(conn, cand))                          # v2 asks, v1 is not current
            old = gate.review_state(conn, cand, prompt='manuscript_gate.v1')
            self.assertEqual(old['status'], 'pass')                                   # score 3 does not matter for v1
            self.assertEqual(gate.review_prompt(old['latest']), 'manuscript_gate.v1')
        finally:
            conn.close()
        with lf.FakeModel(self.ctx) as fake:
            fake.review = lambda provider, line: ('pass', 5)
            self.review(fake, ids=[3])
        rows = self.rows('SELECT prompt_id, score FROM gate_review WHERE candidate_id=3 ORDER BY review_id')
        self.assertEqual(rows, [{'prompt_id': None, 'score': 3}, {'prompt_id': 'manuscript_gate.v3', 'score': 5}])
        self.assertEqual(self.state(3), ('pass', [5]))

    OLD_REVIEW_TABLE = """
    CREATE TABLE candidate (candidate_id INTEGER PRIMARY KEY);
    CREATE TABLE gate_review (
      review_id INTEGER PRIMARY KEY, candidate_id INTEGER NOT NULL REFERENCES candidate(candidate_id),
      lines_sha256 TEXT NOT NULL, host TEXT NOT NULL, provider TEXT NOT NULL, model TEXT NOT NULL, effort TEXT NOT NULL,
      run_id TEXT NOT NULL, input_hash TEXT NOT NULL, output_sha256 TEXT NOT NULL, reported_model TEXT,
      verdict TEXT NOT NULL CHECK (verdict IN ('pass','fail')), auto_status TEXT NOT NULL CHECK (auto_status IN ('pass','fail')),
      score INTEGER NOT NULL CHECK (score BETWEEN 1 AND 5), flags_json TEXT NOT NULL CHECK (json_valid(flags_json)),
      note TEXT NOT NULL, reviewed_at TEXT NOT NULL);
    CREATE UNIQUE INDEX gate_review_once ON gate_review(candidate_id, lines_sha256, provider, model, effort);
    INSERT INTO candidate VALUES (1);
    INSERT INTO gate_review (candidate_id, lines_sha256, host, provider, model, effort, run_id, input_hash, output_sha256,
      verdict, auto_status, score, flags_json, note, reviewed_at)
      VALUES (1, 's', 'h', 'grok', 'm', 'e', 'r', 'i', 'o', 'pass', 'pass', 3, '[]', 'n', 't');
    """

    def test_a_queue_from_before_the_prompt_column_keeps_its_reviews_as_v1(self):
        with tempfile.TemporaryDirectory() as tmp:
            conn = sqlite3.connect(str(pathlib.Path(tmp) / 'q.db'))
            conn.isolation_level = None
            conn.row_factory = sqlite3.Row
            conn.executescript(self.OLD_REVIEW_TABLE)
            self.assertNotIn('prompt_id', [r[1] for r in conn.execute('PRAGMA table_info(gate_review)')])
            gate.ensure_tables(conn)
            gate.ensure_tables(conn)                                                   # idempotent
            self.assertIn('prompt_id', [r[1] for r in conn.execute('PRAGMA table_info(gate_review)')])
            row = conn.execute('SELECT * FROM gate_review').fetchone()
            self.assertEqual(gate.review_prompt(row), 'manuscript_gate.v1')
            index = conn.execute("SELECT sql FROM sqlite_master WHERE name='gate_review_once'").fetchone()[0]
            self.assertIn('prompt_id', index)
            # a review under the new prompt for the same lines and route is a new row; the v1 row stays
            conn.execute('INSERT INTO gate_review (candidate_id, lines_sha256, host, provider, model, effort, run_id, '
                         'input_hash, output_sha256, verdict, auto_status, score, flags_json, note, reviewed_at, prompt_id) '
                         "VALUES (1,'s','h','grok','m','e','r2','i','o','pass','pass',4,'[]','n','t','manuscript_gate.v3')")
            self.assertEqual(conn.execute('SELECT count(*) FROM gate_review').fetchone()[0], 2)
            conn.close()


def runner_route(text):
    return runner.parse_route(text)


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


class GenerationInputs(Base):
    """Final revision (Founder 2026-11-29): the generation prompt is the v5 text exactly; independent drafts of one input
    (sample_index 0-2) have their own input hash; an option without a rule score is not in the packet; the prompts
    of the review (per score class) and the reading (never weaken the emotion)."""

    def prompt(self, name):
        return pathlib.Path(self.ctx.prompt_path).with_name(name + '.md').read_text(encoding='utf-8')

    def test_the_default_generation_prompt_is_v5_exactly_and_v8_stays_as_history(self):
        from db.tools.agentq import beatgen
        self.assertEqual(packetmod.SCENE_PROMPT_TEMPLATE_ID, 'heroine_reaction.v5')
        prep = beatgen.prepare(self.ctx, lf.M16_GAME, 'p3.m16.meet.b1', CAST, draft=0)
        self.assertNotIn('A -5 line must show its hurt in the line itself', prep['promptText'])
        self.assertIn('Never mention scores, affection,', prep['promptText'])
        self.assertTrue((pathlib.Path(self.ctx.prompt_path).with_name('heroine_reaction.v8.md')).is_file())
        with self.assertRaises(AgentqError):                     # v8 can no longer be loaded as a generation template
            packetmod.load_prompt(self.ctx, 'heroine_reaction.v8')

    def test_drafts_of_one_input_have_their_own_hash_and_sample_index_and_the_same_prompt_text(self):
        import re
        from db.tools.agentq import beatgen
        preps = [beatgen.prepare(self.ctx, lf.M16_GAME, 'p3.m16.meet.b1', CAST, draft=n) for n in range(3)]
        self.assertEqual(len({p['inputHash'] for p in preps}), 3)
        doc = [json.loads(p['packetPath'].read_text(encoding='utf-8')) for p in preps]
        self.assertEqual([d['sampleIndex'] for d in doc], [0, 1, 2])
        self.assertEqual([d['bundle']['draft'] for d in doc], [0, 1, 2])
        self.assertEqual(len({re.sub(r'[0-9a-f]{64}', '#', p['promptText']) for p in preps}), 1)
        self.assertEqual(len({p['packetPath'] for p in preps}), 3)          # each draft writes its own packet folder

    def test_an_option_without_a_rule_score_is_left_out_of_the_packet_and_the_replies_are_checked_against_that(self):
        from db.tools.agentq import beatgen
        rng = packetmod.stage_range_row(self.ctx, lf.SUMMER_GAME, 'p3.common.m07.b2', 'cast.01')
        full, _ = packetmod.build_packet_object(packetmod.open_content(self.ctx.content_db), lf.SUMMER_GAME,
                                                'p3.common.m07.b2', 'cast.01', stage_range=rng)
        self.assertEqual(len(full['options']), 3)
        self.assertEqual([o['ruleDelta'] for o in full['options']][0], None)       # b2 a: a memory option
        prep = beatgen.prepare(self.ctx, lf.SUMMER_GAME, 'p3.common.m07.b2', 'cast.01', draft=0)
        packet = prep['packet']
        self.assertEqual([o['optionID'].rsplit('.', 1)[-1] for o in packet['options']], ['b', 'c'])
        self.assertTrue(all(o['ruleDelta'] is not None for o in packet['options']))
        self.assertNotIn('choice.a', json.dumps(packet['sceneContext']['otherSpeakersByOption']))
        self.assertTrue(packetmod.is_scored_only(packet))
        packetmod.check_packet_against_content(self.ctx, packet)                 # the ingest preflight builds the same packet
        self.assertFalse(packetmod.is_scored_only(full))                          # a packet with every option still checks against the full build
        packetmod.check_packet_against_content(self.ctx, full)
        self.assertEqual(sorted(beatgen.scored_options(packet)), sorted(o['optionID'] for o in packet['options']))

    def test_the_review_prompt_v3_has_the_criteria_of_each_score_class(self):
        text = self.prompt('manuscript_gate.v3')
        self.assertIn('ruleDelta +5:', text)
        self.assertIn('ruleDelta 0:', text)
        self.assertIn('ruleDelta -5:', text)
        self.assertIn('not by naming the feeling', text)
        self.assertIn('속상해요, 아파요, 서운해요', text)
        self.assertIn('is at least `weak`', text)
        self.assertIn('A bare acceptance', text)
        self.assertIn('not generic thanks', text)
        self.assertIn('not cold', text)
        for axis in ('- mood:', '- tone:', '- flow:', '- speech:', '- natural:'):
            self.assertIn(axis, text)
        self.assertIn('Do not compare candidates with each other', text)           # alternative drafts are not repetition
        self.assertIn('natural', self.prompt('manuscript_gate.v2'))                 # v2 is kept, untouched
        self.assertNotIn('ruleDelta -5:', self.prompt('manuscript_gate.v2'))

    def test_the_default_reading_prompt_is_the_v1_wording_with_a_revision_per_tier(self):
        import difflib
        self.assertEqual(gate.DEFAULT_READING_PROMPT, 'editor_reading.v7')
        # editor_reading.v8 (generation frame PR 5) is the reading of the line-context lines; v7 stays for the rest
        self.assertEqual(gate.CURRENT_READING_PROMPTS, ('editor_reading.v7', 'editor_reading.v8', 'manuscript_gate.v6',
                                                        'manuscript_gate.v7'))   # F176: the review is the editor
        v1, v7 = self.prompt('editor_reading.v1'), self.prompt('editor_reading.v7')
        changed = [l for l in difflib.unified_diff(v1.splitlines(), v7.splitlines(), lineterm='', n=0)
                   if l[:1] in '+-' and not l.startswith(('---', '+++'))]
        self.assertEqual(len(changed), 8)                  # four lines: the title and the three lines that describe the reply
        self.assertTrue(all(('editor_reading' in l or 'revision' in l or '`revise`' in l or 'revise' in l) for l in changed), changed)
        self.assertNotIn('weaken', v7)                     # no guidance sentence was added
        self.assertEqual(len(v7.splitlines()), len(v1.splitlines()))
        self.assertIn('"outputSchemaVersion": 7', v7)
        self.assertNotIn('A revision never weakens', v7)
        sentence = 'A revision never weakens the emotion direction of the draft'
        self.assertIn(sentence, self.prompt('editor_reading.v6'))      # v6 stays for the record
        self.assertNotIn(sentence, self.prompt('editor_reading.v5'))

    def test_the_v7_reply_gives_a_revision_for_every_tier_a_candidate_has(self):
        packet = {'candidateID': 7, 'candidateLines': {'casual': '응, 알겠어.', 'polite': '네, 알겠어요.'}}
        h = 'a' * 64
        ok = json.dumps({'outputSchemaVersion': 7, 'kind': 'editor_reading', 'packetHash': h, 'candidateID': 7,
                         'reading': '「알겠어」가 건조하다.', 'verdict': 'revise',
                         'revision': {'casual': '응, 그럴게.', 'polite': '네, 그럴게요.'}}, ensure_ascii=False)
        got = gate.validate_reading_v5(ok, packet, h, gate.READING_SCHEMA_V7)
        self.assertEqual(got['revision'], {'casual': '응, 그럴게.', 'polite': '네, 그럴게요.'})
        one_tier = json.dumps({'outputSchemaVersion': 7, 'kind': 'editor_reading', 'packetHash': h, 'candidateID': 7,
                               'reading': 'x', 'verdict': 'revise', 'revision': {'casual': '응, 그럴게.'}}, ensure_ascii=False)
        with self.assertRaises(FormatError) as e:                      # a candidate with two tiers needs both
            gate.validate_reading_v5(one_tier, packet, h, gate.READING_SCHEMA_V7)
        self.assertEqual(e.exception.code, 'E009')
        with self.assertRaises(FormatError) as e:                      # a v5 reply is not a v7 reply
            gate.validate_reading_v5(ok.replace('"outputSchemaVersion": 7', '"outputSchemaVersion": 5'), packet, h,
                                     gate.READING_SCHEMA_V7)
        self.assertEqual(e.exception.code, 'E003')


if __name__ == '__main__':
    unittest.main()

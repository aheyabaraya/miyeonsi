#!/usr/bin/env python3
"""The line graph end to end (LangGraph; python3.14 on this Mac), offline.

Every model answer is a synthetic fixture built from the packet inside the prompt (linegraph_fakes.FakeModel) and runs
through the real parsers and checks, the real LangGraph graph and its SQLite checkpointer. What is tested is the
control flow: the calls per node, caching, resume, the retry and regeneration budgets, the human interrupt, and the
promotion with its records.

Run: PYTHONPATH=. python3.14 db/tests/test_line_graph.py
"""
import json, pathlib, sqlite3, sys, tempfile, unittest

TESTS = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))
sys.path.insert(0, str(TESTS.parent.parent))

try:
    import langgraph  # noqa: F401
    HAVE_LANGGRAPH = True
except ImportError:
    HAVE_LANGGRAPH = False

import linegraph_fakes as lf  # noqa: E402

if HAVE_LANGGRAPH:
    from db.tools.agentq import gate, graph as G, graphdb, graphnodes, review, store  # noqa: E402


def quiet(*_a, **_k):
    pass


@unittest.skipUnless(HAVE_LANGGRAPH, 'LangGraph is not installed for this Python (use python3.14)')
class GraphCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.env = lf.LineEnv(self.tmp.name)
        self.ctx = self.env.ctx()
        self.cfg = graphnodes.Config(finish_steps=(), workers=1)
        self.graph_db = pathlib.Path(self.tmp.name) / 'graph.db'

    def run_graph(self, event=lf.M16, **kw):
        return G.run_graph(self.ctx, self.cfg, event, graph_db=self.graph_db, printer=quiet, **kw)

    def calls(self, fake, kind=None, provider=None):
        return [c for c in fake.calls if (kind is None or c[0] == kind) and (provider is None or c[1] == provider)]

    def node_calls(self, result):
        conn = self.env.conn()
        try:
            return {n: v['calls'] for n, v in graphdb.calls_by_node(conn, result['graphRunID']).items() if v['calls']}
        finally:
            conn.close()

    def rows(self, sql, *args):
        conn = self.env.conn()
        try:
            return [dict(r) for r in conn.execute(sql, args)]
        finally:
            conn.close()

    def verify(self):
        conn = self.env.conn()
        try:
            return review.verify_seed(conn, self.env.seed, self.env.overrides, self.env.lines)
        finally:
            conn.close()


class HeroineShortEvent(GraphCase):
    def test_the_event_runs_to_the_human_interrupt_in_four_calls(self):
        with lf.FakeModel(self.ctx) as fake:
            result = self.run_graph()
        self.assertEqual(result['status'], 'waiting_human')
        self.assertEqual(len(fake.calls), 4)
        self.assertEqual([c[0] for c in fake.calls], ['heroine_reaction_batch', 'manuscript_gate', 'manuscript_gate',
                                                      'editor_reading_batch'])
        self.assertEqual([c[1] for c in fake.calls], ['grok', 'grok', 'claude', 'grok'])    # the second route is Claude
        self.assertEqual(self.node_calls(result), {'generate': 1, 'review': 1, 'review_second': 1, 'read': 1})
        state = result['state']
        self.assertEqual(len(state['candidates']), 6)
        self.assertEqual(len(state['export']['ids']), 6)
        self.assertTrue(pathlib.Path(state['export']['path']).is_file())
        run = self.rows('SELECT * FROM graph_run')[0]
        self.assertEqual((run['status'], run['event_id'], run['unit_kind']), ('waiting_human', lf.M16_GAME, 'reaction'))
        self.assertEqual(self.rows('SELECT count(*) n FROM graph_candidate')[0]['n'], 6)
        steps = {r['node'] for r in self.rows('SELECT node FROM graph_step')}
        self.assertEqual(steps, {'context', 'generate', 'checks', 'review', 'review_second', 'read', 'export', 'human'})
        self.assertEqual(self.verify(), [])
        # nothing was decided, approved or promoted
        self.assertEqual(self.rows('SELECT count(*) n FROM gate_decision')[0]['n'], 0)
        self.assertEqual(self.rows("SELECT count(*) n FROM candidate WHERE review_status<>'pending'")[0]['n'], 0)

    def test_only_minus_five_lines_wait_for_the_second_route(self):
        with lf.FakeModel(self.ctx) as fake:
            result = self.run_graph()
        second = [r for r in self.rows("SELECT candidate_id, rule_delta FROM candidate")]
        reviewed = self.rows("SELECT candidate_id FROM gate_review WHERE provider='claude'")
        self.assertEqual(sorted(r['candidate_id'] for r in reviewed),
                         sorted(r['candidate_id'] for r in second if r['rule_delta'] == -5))
        states = self.rows('SELECT counts_json FROM graph_step WHERE node=?', 'review_second')
        self.assertEqual(json.loads(states[0]['counts_json'])['lines'], 2)
        self.assertEqual(result['status'], 'waiting_human')

    def test_a_rerun_with_the_same_inputs_costs_no_model_call(self):
        with lf.FakeModel(self.ctx) as fake:
            first = self.run_graph()
            n = len(fake.calls)
            again = self.run_graph(fresh=True)            # a new thread: every node runs, every cache hits
            self.assertEqual(len(fake.calls), n)
        self.assertEqual(again['status'], 'waiting_human')
        self.assertNotEqual(first['thread'], again['thread'])
        self.assertEqual(self.node_calls(again), {})
        self.assertEqual(len(self.rows("SELECT * FROM agent_run WHERE format_status='ok'")), 1)

    def test_the_same_thread_waits_at_the_interrupt_without_running_anything(self):
        with lf.FakeModel(self.ctx) as fake:
            self.run_graph()
            n = len(fake.calls)
            again = self.run_graph()
        self.assertEqual((again['status'], len(fake.calls)), ('waiting_human', n))

    def test_a_node_that_stops_the_run_is_resumed_at_that_node(self):
        with lf.FakeModel(self.ctx) as fake:
            real = fake._read
            fake._read = lambda *a: {'outputSchemaVersion': 4, 'kind': 'editor_reading_batch', 'packetHash': 'x',
                                     'readings': []}
            held = self.run_graph()
            self.assertEqual(held['status'], 'failed')
            self.assertIn('read', held['error'])
            before = len(fake.calls)
            fake._read = real
            result = self.run_graph()
            after = fake.calls[before:]
        self.assertEqual(result['status'], 'waiting_human')
        self.assertEqual([c[0] for c in after], ['editor_reading_batch'])       # only the node that stopped ran again
        self.assertEqual(self.rows('SELECT status FROM graph_run')[0]['status'], 'waiting_human')

    def test_a_format_error_is_retried_once_for_that_beat_only(self):
        with lf.FakeModel(self.ctx) as fake:
            fake.gen_break = lambda cast, n: {'p3.m16.meet.b2'} if n == 1 else set()
            result = self.run_graph()
            self.assertEqual(len(self.calls(fake, 'heroine_reaction_batch')), 2)
        self.assertEqual(self.node_calls(result)['retry_format'], 1)
        self.assertEqual(len(result['state']['candidates']), 6)
        retry = self.rows("SELECT counts_json FROM graph_step WHERE node='retry_format'")[0]
        self.assertEqual(json.loads(retry['counts_json'])['beats'], 1)

    def test_a_second_format_failure_is_not_retried_again(self):
        with lf.FakeModel(self.ctx) as fake:
            fake.gen_break = lambda cast, n: {'p3.m16.meet.b2'}
            result = self.run_graph()
            self.assertEqual(len(self.calls(fake, 'heroine_reaction_batch')), 2)
        self.assertEqual(len(result['state']['candidates']), 3)          # beat b1 only; the report names the gap
        self.assertEqual(result['status'], 'waiting_human')


class Regeneration(GraphCase):
    def test_a_reading_reject_regenerates_that_line_once_and_goes_back_through_the_checks(self):
        with lf.FakeModel(self.ctx) as fake:
            fake.reading = lambda c: {'verdict': 'reject'} if c['candidateID'] == 1 else None
            result = self.run_graph()
        counts = self.node_calls(result)
        self.assertEqual(counts['regen_line'], 1)
        self.assertEqual(counts['generate'], 1)
        self.assertEqual(counts['read'], 2)             # the first reading, then the regenerated line only
        old = self.rows('SELECT * FROM candidate WHERE candidate_id=1')[0]
        self.assertEqual(old['review_status'], 'rejected')
        log = self.rows("SELECT * FROM review_log WHERE candidate_id=1")[0]
        self.assertEqual((log['action'], log['actor']), ('reject', 'line-graph'))
        new = self.rows('SELECT * FROM candidate WHERE candidate_id=7')[0]
        self.assertEqual((new['beat_id'], new['option_id']), (old['beat_id'], old['option_id']))
        self.assertEqual(new['review_status'], 'pending')
        self.assertEqual(sorted(result['state']['export']['ids']), [2, 3, 4, 5, 6, 7])
        self.assertEqual(self.verify(), [])

    def test_a_line_is_regenerated_at_most_once(self):
        with lf.FakeModel(self.ctx) as fake:
            fake.reading = lambda c: {'verdict': 'reject'} if c['candidateID'] in (1, 7) else None
            result = self.run_graph()
        self.assertEqual(self.node_calls(result)['regen_line'], 1)
        self.assertEqual(self.rows('SELECT count(*) n FROM candidate')[0]['n'], 7)
        self.assertNotIn(7, result['state']['export']['ids'])           # still rejected: it stays out of the export

    def test_a_voice_failure_is_regenerated_before_the_models_see_it(self):
        with lf.FakeModel(self.ctx) as fake:
            fake.gen_text = lambda cast, beat, option, tier, attempt: (
                'VOICEFAIL 이상한 말투예요.' if attempt == 1 and option.endswith('b1.choice.b') else None)
            result = self.run_graph()
        counts = self.node_calls(result)
        self.assertEqual((counts['generate'], counts['regen_line'], counts['review'], counts['read']), (1, 1, 1, 1))
        bad = self.rows("SELECT * FROM candidate WHERE voice_status='fail'")[0]
        self.assertEqual(bad['review_status'], 'rejected')
        reviewed = {r['candidate_id'] for r in self.rows('SELECT candidate_id FROM gate_review')}
        self.assertNotIn(bad['candidate_id'], reviewed)                 # never reviewed
        self.assertEqual(len(result['state']['export']['ids']), 6)
        note = self.rows("SELECT note FROM review_log WHERE candidate_id=?", bad['candidate_id'])[0]['note']
        self.assertIn('voice check failed', note)


class CommonEvent(GraphCase):
    def test_three_heroines_take_six_calls(self):
        with lf.FakeModel(self.ctx) as fake:
            result = self.run_graph(lf.SUMMER)
        self.assertEqual(result['status'], 'waiting_human')
        counts = self.node_calls(result)
        self.assertEqual(counts, {'generate': 3, 'review': 1, 'review_second': 1, 'read': 1})
        self.assertEqual(len(fake.calls), 6)
        # 4 beats x 3 options x 3 heroines, less the option the rule table gives no score (b2.a, a memory option);
        # the fifth beat (b5) is stage-split: the manuscript and the seed have no slot for a stage, so it is not asked for
        self.assertEqual(len(result['state']['candidates']), 33)
        plan = result['state']['plan']
        self.assertEqual(plan['lines'], 33)
        self.assertEqual(plan['byDelta'].get('-5', 0) > 0, True)
        self.assertIn('p3.common.m07.b5', plan['notGenerated']['cast.01'])
        self.assertIn('p3.common.m07.b2.choice.a', plan['notGenerated']['cast.01'])
        casts = {r['cast_id'] for r in self.rows('SELECT DISTINCT cast_id FROM candidate')}
        self.assertEqual(casts, {'cast.01', 'cast.04', 'cast.08'})
        self.assertEqual(self.verify(), [])

    def test_a_heroine_whose_call_gave_no_reply_is_asked_once_more_and_the_others_are_kept(self):
        with lf.FakeModel(self.ctx) as fake:
            fake.gen_fail = lambda cast, n: cast == 'cast.04' and n == 1
            result = self.run_graph(lf.SUMMER)
            batches = [c for c in fake.calls if c[0] == 'heroine_reaction_batch']
        self.assertEqual(len(batches), 3)              # cast.01 and cast.08 once, cast.04 once more (the first gave nothing)
        self.assertEqual(len(result['state']['candidates']), 33)
        steps = self.rows("SELECT node, scope, status FROM graph_step WHERE node IN ('generate','retry_format')")
        self.assertEqual(sorted((s['node'], s['scope'], s['status']) for s in steps),
                         [('generate', 'cast.01', 'ok'), ('generate', 'cast.04', 'failed'), ('generate', 'cast.08', 'ok'),
                          ('retry_format', 'cast.04', 'ok')])

    def test_heroines_can_be_chosen(self):
        self.cfg.heroines = ['cast.04']
        with lf.FakeModel(self.ctx) as fake:
            result = self.run_graph(lf.SUMMER)
        self.assertEqual(len(self.calls(fake, 'heroine_reaction_batch')), 1)
        self.assertEqual(len(result['state']['candidates']), 11)        # 4 beats x 3 options, less the no-score option
        with self.assertRaises(Exception):
            graphnodes.heroines_of(self.ctx, lf.SUMMER_GAME, ['cast.99'])


class HumanAndPromotion(GraphCase):
    def decide(self, cid, decision, reviewer='창작자 희연'):
        conn = self.env.conn()
        try:
            with store.transaction(conn):
                gate.record_decision(self.ctx, conn, cid, decision, source='collab', source_ref=f'b:{cid}',
                                     reviewer=reviewer)
        finally:
            conn.close()

    def test_resume_waits_until_the_exported_lines_are_decided(self):
        with lf.FakeModel(self.ctx) as fake:
            first = self.run_graph()
            self.decide(first['state']['export']['ids'][0], 'reject')
            still = self.run_graph(resume={})
        self.assertEqual(still['status'], 'waiting_human')
        self.assertEqual(self.rows("SELECT status FROM graph_run")[0]['status'], 'waiting_human')
        human = self.rows("SELECT status, counts_json FROM graph_step WHERE node='human' ORDER BY step_id DESC")[0]
        self.assertEqual(human['status'], 'waiting')
        self.assertEqual(json.loads(human['counts_json'])['undecided'], 5)

    def test_decisions_then_resume_promotes_and_runs_the_finishing_steps(self):
        import sys as _sys
        self.cfg.finish_steps = (('noop', ['-c', 'pass']),)
        with lf.FakeModel(self.ctx) as fake:
            first = self.run_graph()
            ids = first['state']['export']['ids']
            self.decide(ids[0], 'pass')
            for cid in ids[1:]:
                self.decide(cid, 'reject')
            done = self.run_graph(resume={})
        self.assertEqual(done['status'], 'done')
        job = self.rows('SELECT * FROM graph_run')[0]
        self.assertEqual(job['status'], 'done')
        self.assertIsNotNone(job['approval_job_id'])
        approval = self.rows('SELECT * FROM approval_job WHERE job_id=?', job['approval_job_id'])[0]
        self.assertEqual((approval['kind'], approval['state']), ('manuscript_promote', 'done'))
        promote = self.rows("SELECT * FROM graph_step WHERE node='promote'")[0]
        self.assertEqual(json.loads(promote['counts_json'])['finish'], {'noop': 'PASS'})
        promoted = self.rows("SELECT candidate_id FROM candidate WHERE review_status='approved'")
        self.assertEqual([r['candidate_id'] for r in promoted], [ids[0]])
        doc = json.loads((self.env.lines / 'ev.2024-04.m16.meet.json').read_text(encoding='utf-8'))
        gens = [i['generated'] for s in doc['scenes'] for o in s.get('options', []) for i in o.get('reactions', [])
                if 'generated' in i]
        self.assertEqual([(g['decidedBy'], g['pulledBy']) for g in gens], [('창작자 희연', 'tester')])
        self.assertEqual(self.verify(), [])

    def test_a_finishing_step_that_fails_holds_the_run_at_promote(self):
        self.cfg.finish_steps = (('broken', ['-c', 'raise SystemExit(3)']),)
        with lf.FakeModel(self.ctx):
            first = self.run_graph()
            ids = first['state']['export']['ids']
            self.decide(ids[0], 'pass')
            for cid in ids[1:]:
                self.decide(cid, 'reject')
            held = self.run_graph(resume={})
        self.assertEqual(held['status'], 'failed')
        self.assertIn('promote', held['error'])
        self.assertEqual(self.rows('SELECT status FROM graph_run')[0]['status'], 'failed')


CANNED = lf.REPO / 'db/tests/fixtures/agentq_canned'


MANIFEST = CANNED / 'line-graph-runs.json'      # written by `graph run --record` / `graph manifest`


@unittest.skipUnless(HAVE_LANGGRAPH, 'LangGraph is not installed for this Python (use python3.14)')
class RecordedRuns(unittest.TestCase):
    """Offline replay of the live runs recorded for the line graph PR (grok-4.6 xhigh; Claude for the second route).

    The recordings belong to the repository inputs and the queue they were made against (the packets of the review and
    the reading carry candidate IDs and the manuscript as it was), so the replay starts from a copy of the repository
    seed and manuscript and a queue whose first candidate ID is the recorded one. When an input changed since (a
    promotion, a rule, a prompt), a recording is stale: the test skips and names the hash to record again."""

    def replay(self, design_event, game_event, expect_replays):
        runs = json.loads(MANIFEST.read_text(encoding='utf-8'))['runs'] if MANIFEST.is_file() else {}
        if design_event not in runs:
            self.skipTest('no recorded run for ' + design_event)
        first = runs[design_event]['firstCandidateID']
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        env = lf.LineEnv(tmp.name, repo_state=True)
        conn = env.conn()
        try:       # a queue that already holds candidates 1..first-1, as the live queue did (none of them in play)
            conn.execute("INSERT INTO agent_run VALUES ('dummy','h',0,'{}',3,'p','s','a','1','s','v','1','s','h','p','m',"
                         "'e',NULL,NULL,NULL,NULL,0,'x','x',3,'ok','[]','t')")
            for n in range(1, first):
                conn.execute("INSERT INTO candidate (candidate_id, run_id, event_id, beat_id, option_id, cast_id, flow, "
                             "reaction_class, agent_delta, rule_delta, score_status, tag_status, lines_json, "
                             "rationale_json, voice_status, review_status) VALUES (?,'dummy','e','b',?,'c','end_event',"
                             "'neutral',0,0,'match','ok','{}','[]','pass','superseded')", (n, f'o{n}'))
        finally:
            conn.close()
        ctx = env.ctx(voice_fn=None)                 # the real voice checker, as in the live run
        cfg = graphnodes.Config(finish_steps=(), workers=1, canned=str(CANNED))
        from db.tools.agentq.hashing import AgentqError
        import contextlib, io
        printed = io.StringIO()
        try:
            with contextlib.redirect_stdout(printed):
                result = G.run_graph(ctx, cfg, design_event, graph_db=pathlib.Path(tmp.name) / 'graph.db', printer=quiet)
        except AgentqError as e:
            if e.code == 'G001':
                self.skipTest(f'recording is stale for the current inputs ({e.message[-80:]}); record again with --record')
            raise
        if result['status'] == 'failed' and 'no canned output' in printed.getvalue():
            self.skipTest('a recording is missing or stale for the current inputs; record again with --record: ' + ' '.join(l for l in printed.getvalue().splitlines() if 'no canned' in l)[:300])
        conn = env.conn()
        try:
            calls = graphdb.calls_by_node(conn, result['graphRunID'])
            verify = graphdb.verify(conn)     # the repository's promoted lines belong to the live queue, not this one
        finally:
            conn.close()
        self.assertEqual(result['status'], 'waiting_human')
        self.assertEqual({n: v['replays'] for n, v in calls.items() if v['replays']}, expect_replays)
        self.assertEqual(sum(v['calls'] for v in calls.values()), 0)         # nothing went to a model
        self.assertEqual(verify, [])
        return result

    def test_moa_first_meeting(self):
        result = self.replay(lf.M16, lf.M16_GAME, {'generate': 1, 'review': 1, 'review_second': 1, 'read': 1})
        self.assertEqual(len(result['state']['candidates']), 6)

    def test_summer_three_heroines(self):
        result = self.replay(lf.SUMMER, lf.SUMMER_GAME, {'generate': 3, 'review': 1, 'review_second': 1, 'read': 1})
        self.assertGreaterEqual(len(result['state']['candidates']), 33)


if __name__ == '__main__':
    unittest.main()

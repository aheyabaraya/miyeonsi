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
        self.cfg = graphnodes.Config(finish_steps=(), workers=1)    # the default chain: one draft; BestOfThree uses three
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
    def test_the_event_runs_to_the_human_interrupt_one_call_per_beat_and_per_line(self):
        with lf.FakeModel(self.ctx) as fake:
            result = self.run_graph()
        self.assertEqual(result['status'], 'waiting_human')
        kinds = [c[0] for c in fake.calls]
        self.assertEqual(sorted(kinds), ['editor_reading'] * 6 + ['heroine_reaction'] * 2 + ['manuscript_gate'] * 2)
        self.assertEqual(sorted(c[1] for c in fake.calls if c[0] == 'manuscript_gate'), ['claude', 'grok'])
        self.assertFalse([k for k in kinds if k.endswith('_batch')])           # nothing is batched
        self.assertEqual(self.node_calls(result), {'generate': 2, 'review': 1, 'review_second': 1, 'read': 6})
        state = result['state']
        self.assertEqual(len(state['candidates']), 6)
        self.assertEqual(len(state['export']['ids']), 6)
        self.assertTrue(pathlib.Path(state['export']['path']).is_file())
        run = self.rows('SELECT * FROM graph_run')[0]
        self.assertEqual((run['status'], run['event_id'], run['unit_kind'], run['graph_version']),
                         ('waiting_human', lf.M16_GAME, 'reaction', 'line_graph.v4'))
        self.assertEqual(self.rows('SELECT count(*) n FROM graph_candidate')[0]['n'], 6)
        steps = {r['node'] for r in self.rows('SELECT node FROM graph_step')}
        self.assertEqual(steps, {'context', 'generate', 'checks', 'review', 'review_second', 'select', 'read', 'export', 'human'})
        self.assertEqual(self.verify(), [])
        # the prompts: generation is the v5 text exactly (no editing-rules block, no -5 sentence), the reading v6, the review v3
        gen = [t for label, t in fake.prompts if label.startswith('beat.')][0]
        self.assertNotIn('modelContext', gen)
        self.assertNotIn('A -5 line must show its hurt in the line itself', gen)
        self.assertEqual({r['prompt_template_id'] for r in self.rows('SELECT * FROM agent_run')}, {'heroine_reaction.v5'})
        self.assertEqual({r['prompt_id'] for r in self.rows('SELECT * FROM gate_reading')}, {'editor_reading.v7'})
        self.assertEqual({r['prompt_id'] for r in self.rows('SELECT * FROM gate_review')}, {'manuscript_gate.v3'})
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

    def test_a_review_score_of_three_asks_for_a_human_check_and_nothing_is_regenerated(self):
        with lf.FakeModel(self.ctx) as fake:
            fake.review = lambda provider, line: ('pass', 3) if line in ('cand.1', 'cand.3') else ('pass', 4)
            result = self.run_graph()
        summary = result['state']['export']['summary']
        self.assertEqual(summary['auto'], {'needs_human': 2, 'pass': 4})
        self.assertNotIn('regen_line', self.node_calls(result))                    # a label, not a machine reject
        self.assertEqual(self.rows("SELECT count(*) n FROM candidate WHERE review_status='rejected'")[0]['n'], 0)
        items = json.loads(pathlib.Path(result['state']['export']['path']).read_text(encoding='utf-8'))['items']
        self.assertEqual({i['candidateID']: i['auto']['verdict'] for i in items if i['auto']['verdict'] != 'pass'},
                         {1: 'needs_human', 3: 'needs_human'})
        report = G.report(self.ctx, result['graphRunID'])
        self.assertEqual(sorted(l['candidateID'] for l in report['lines'] if l['status'] == 'needs_human'), [1, 3])
        self.assertEqual(len(report['lines']), 6)

    def test_a_rerun_with_the_same_inputs_costs_no_model_call(self):
        with lf.FakeModel(self.ctx) as fake:
            first = self.run_graph()
            n = len(fake.calls)
            again = self.run_graph(fresh=True)            # a new thread: every node runs, every cache hits
            self.assertEqual(len(fake.calls), n)
        self.assertEqual(again['status'], 'waiting_human')
        self.assertNotEqual(first['thread'], again['thread'])
        self.assertEqual(self.node_calls(again), {})
        self.assertEqual(len(self.rows("SELECT * FROM agent_run WHERE format_status='ok'")), 2)

    def test_the_same_thread_waits_at_the_interrupt_without_running_anything(self):
        with lf.FakeModel(self.ctx) as fake:
            self.run_graph()
            n = len(fake.calls)
            again = self.run_graph()
        self.assertEqual((again['status'], len(fake.calls)), ('waiting_human', n))

    def test_a_node_that_stops_the_run_is_resumed_at_that_node(self):
        with lf.FakeModel(self.ctx) as fake:
            fake.reading = lambda c: {'verdict': 'revise_same'} if c['candidateID'] == 2 else None   # E010, twice
            held = self.run_graph()
            self.assertEqual(held['status'], 'failed')
            self.assertIn('read', held['error'])
            before = len(fake.calls)
            fake.reading = None
            result = self.run_graph()
            after = fake.calls[before:]
        self.assertEqual(result['status'], 'waiting_human')
        self.assertEqual([c[0] for c in after], ['editor_reading'])        # only the one unread candidate is read again
        self.assertEqual(self.rows('SELECT status FROM graph_run')[0]['status'], 'waiting_human')

    def test_a_reading_that_failed_once_is_asked_again_and_the_report_counts_it(self):
        seen = []

        def reading(c):
            if c['candidateID'] == 2 and not seen:
                seen.append(1)
                return {'verdict': 'revise_same'}         # the first reply fails the check (E010)
            return None

        with lf.FakeModel(self.ctx) as fake:
            fake.reading = reading
            result = self.run_graph()
        self.assertEqual(result['status'], 'waiting_human')
        eff = G.report(self.ctx, result['graphRunID'])['efficiency']
        self.assertEqual((eff['reReads'], eff['nodes']['read']['reReads'], eff['nodes']['read']['calls']), (1, 1, 7))

    def test_a_format_error_is_retried_once_for_that_call_with_the_error(self):
        with lf.FakeModel(self.ctx) as fake:
            fake.gen_break = lambda cast, beat, n: beat.endswith('b2') and n == 1
            result = self.run_graph()
            self.assertEqual(len(self.calls(fake, 'heroine_reaction')), 3)
            retry_prompt = [t for label, t in fake.prompts if label.startswith('beat-retry.')][0]
        self.assertIn('Correction: your previous reply to this packet was rejected by the format check (F005', retry_prompt)
        self.assertEqual(self.node_calls(result)['retry_format'], 1)
        self.assertEqual(len(result['state']['candidates']), 6)
        retry = self.rows("SELECT scope FROM graph_step WHERE node='retry_format'")[0]
        self.assertEqual(retry['scope'], 'cast.16|p3.m16.meet.b2|d0')

    def test_a_second_format_failure_is_not_retried_again(self):
        with lf.FakeModel(self.ctx) as fake:
            fake.gen_break = lambda cast, beat, n: beat.endswith('b2')
            result = self.run_graph()
            self.assertEqual(len(self.calls(fake, 'heroine_reaction')), 3)
        self.assertEqual(len(result['state']['candidates']), 3)          # beat b1 only; the report names the gap
        self.assertEqual(result['status'], 'waiting_human')


class Regeneration(GraphCase):
    def test_a_reading_reject_regenerates_that_line_once_and_goes_back_through_the_checks(self):
        with lf.FakeModel(self.ctx) as fake:
            fake.reading = lambda c: {'verdict': 'reject'} if c['candidateID'] == 1 else None
            result = self.run_graph()
            regen_prompt = [t for label, t in fake.prompts if label.startswith('beat-regen.')][0]
        counts = self.node_calls(result)
        self.assertEqual((counts['regen_line'], counts['generate']), (1, 2))
        self.assertEqual(counts['review'], 2)           # the six lines, then the regenerated one
        self.assertEqual(counts['read'], 7)             # six readings, then the regenerated line
        self.assertIn('Rewrite: your previous drafts for the options below were rejected', regen_prompt)
        old = self.rows('SELECT * FROM candidate WHERE candidate_id=1')[0]
        self.assertEqual(old['review_status'], 'rejected')
        log = self.rows("SELECT * FROM review_log WHERE candidate_id=1")[0]
        self.assertEqual((log['action'], log['actor']), ('reject', 'line-graph'))
        new = self.rows('SELECT * FROM candidate WHERE candidate_id=7')[0]
        self.assertEqual((new['beat_id'], new['option_id']), (old['beat_id'], old['option_id']))
        self.assertEqual(new['review_status'], 'pending')
        # only the rejected option was queued from the regeneration call (its other two replies are discarded)
        self.assertEqual(self.rows('SELECT count(*) n FROM candidate WHERE run_id=?', new['run_id'])[0]['n'], 1)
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
        self.assertEqual((counts['generate'], counts['regen_line'], counts['review'], counts['read']), (2, 1, 1, 6))
        bad = self.rows("SELECT * FROM candidate WHERE voice_status='fail'")[0]
        self.assertEqual(bad['review_status'], 'rejected')
        reviewed = {r['candidate_id'] for r in self.rows('SELECT candidate_id FROM gate_review')}
        self.assertNotIn(bad['candidate_id'], reviewed)                 # never reviewed
        self.assertEqual(len(result['state']['export']['ids']), 6)
        note = self.rows("SELECT note FROM review_log WHERE candidate_id=?", bad['candidate_id'])[0]['note']
        self.assertIn('voice check failed', note)


class CommonEvent(GraphCase):
    def test_three_heroines_take_one_call_per_beat_and_per_line(self):
        with lf.FakeModel(self.ctx) as fake:
            result = self.run_graph(lf.SUMMER)
        self.assertEqual(result['status'], 'waiting_human')
        counts = self.node_calls(result)
        self.assertEqual(counts, {'generate': 12, 'review': 1, 'review_second': 1, 'read': 33})     # one draft: one review call
        self.assertEqual(len(fake.calls), 47)
        # 4 beats x 3 options x 3 heroines, less the option the rule table gives no score (b2.a, a memory option);
        # the fifth beat (b5) is stage-split: the manuscript and the seed have no slot for a stage, so it is not asked for
        self.assertEqual(len(result['state']['candidates']), 33)
        plan = result['state']['plan']
        self.assertEqual((plan['lines'], plan['calls']), (33, 12))
        self.assertEqual(plan['byDelta'].get('-5', 0) > 0, True)
        self.assertIn('p3.common.m07.b5', plan['notGenerated']['cast.01'])
        self.assertIn('p3.common.m07.b2.choice.a', plan['notGenerated']['cast.01'])
        casts = {r['cast_id'] for r in self.rows('SELECT DISTINCT cast_id FROM candidate')}
        self.assertEqual(casts, {'cast.01', 'cast.04', 'cast.08'})
        # the no-score option of b2 is not in the packet the model gets (so it cannot answer a score that does not
        # exist, F005), and it has no candidate
        b2 = [t for label, t in fake.prompts if label.startswith('beat.') and '.b2.' in label][0]
        packet = lf._prompt_json(b2, 'packet=')
        self.assertEqual([o['optionID'].rsplit('.', 1)[-1] for o in packet['options']], ['b', 'c'])
        self.assertNotIn('choice.a', json.dumps(packet['sceneContext']['otherSpeakersByOption']))
        self.assertEqual(self.rows("SELECT count(*) n FROM candidate WHERE option_id LIKE '%b2.choice.a'")[0]['n'], 0)
        self.assertEqual(self.verify(), [])

    def test_workers_run_the_calls_side_by_side_with_the_same_result(self):
        self.cfg.workers = 4
        with lf.FakeModel(self.ctx) as fake:
            result = self.run_graph(lf.SUMMER)
        self.assertEqual(len(result['state']['candidates']), 33)
        self.assertEqual(self.node_calls(result), {'generate': 12, 'review': 1, 'review_second': 1, 'read': 33})

    def test_a_call_that_gave_no_reply_is_asked_once_more_and_the_others_are_kept(self):
        with lf.FakeModel(self.ctx) as fake:
            fake.gen_fail = lambda cast, beat, n: cast == 'cast.04' and beat.endswith('b2') and n == 1
            result = self.run_graph(lf.SUMMER)
            beat_calls = [c for c in fake.calls if c[0] == 'heroine_reaction']
        self.assertEqual(len(beat_calls), 12)           # the failed call left no reply; the retry made it
        self.assertEqual(len(result['state']['candidates']), 33)
        steps = self.rows("SELECT node, scope, status FROM graph_step WHERE node IN ('generate','retry_format') "
                          "AND (status='failed' OR node='retry_format')")
        self.assertEqual([(s['node'], s['scope'], s['status']) for s in steps],
                         [('generate', 'cast.04|p3.common.m07.b2|d0', 'failed'),
                          ('retry_format', 'cast.04|p3.common.m07.b2|d0', 'ok')])

    def test_heroines_can_be_chosen(self):
        self.cfg.heroines = ['cast.04']
        with lf.FakeModel(self.ctx) as fake:
            result = self.run_graph(lf.SUMMER)
        self.assertEqual(len(self.calls(fake, 'heroine_reaction')), 4)
        self.assertEqual(len(result['state']['candidates']), 11)        # 4 beats x 3 options, less the no-score option
        with self.assertRaises(Exception):
            graphnodes.heroines_of(self.ctx, lf.SUMMER_GAME, ['cast.99'])


class FinalChain(GraphCase):
    """The v5-era chain: one draft per heroine and beat, the review only filters (a failed line is written again once, a
    score of 3 or lower asks for a human), the reading's revision is the proposed line, and the measurements."""

    def test_the_review_fails_a_line_which_is_written_again_once_and_it_is_never_a_choice_between_drafts(self):
        with lf.FakeModel(self.ctx) as fake:
            fake.review = lambda provider, line: ('fail', 2, 'tone') if line == 'cand.2' else ('pass', 4)
            result = self.run_graph()
            regen = [t for label, t in fake.prompts if label.startswith('beat-regen.')]
        counts = self.node_calls(result)
        self.assertEqual((counts['generate'], counts['regen_line']), (2, 1))
        self.assertIn('the reviewer failed it', regen[0])
        old = self.rows('SELECT review_status FROM candidate WHERE candidate_id=2')[0]['review_status']
        self.assertEqual(old, 'rejected')
        log = self.rows("SELECT note FROM review_log WHERE candidate_id=2")[0]['note']
        self.assertIn('regenerated', log)
        sel = json.loads(self.rows("SELECT counts_json FROM graph_step WHERE node='select'")[0]['counts_json'])
        self.assertEqual((sel['mode'], sel['reviewFailed']), ('filter', 1))       # it names the failed line; it chooses nothing
        self.assertEqual(self.rows("SELECT count(*) n FROM candidate WHERE review_status='superseded'")[0]['n'], 0)
        self.assertEqual(len(result['state']['export']['ids']), 6)

    def test_a_line_that_fails_the_review_twice_is_not_written_a_third_time(self):
        with lf.FakeModel(self.ctx) as fake:
            fake.review = lambda provider, line: ('fail', 2, 'tone') if line in ('cand.2', 'cand.7') else ('pass', 4)
            result = self.run_graph()
        self.assertEqual(self.node_calls(result)['regen_line'], 1)
        self.assertIn(7, result['state']['export']['ids'])           # the second failure goes to the site as a failure
        self.assertEqual(self.rows('SELECT review_status FROM candidate WHERE candidate_id=7')[0]['review_status'], 'pending')

    def test_the_default_chain_runs_one_draft_and_a_fresh_base_asks_for_new_ones(self):
        with lf.FakeModel(self.ctx) as fake:
            first = self.run_graph()
            n = len(self.calls(fake, 'heroine_reaction'))
            self.cfg.draft_base = 3
            again = self.run_graph()
            m = len(self.calls(fake, 'heroine_reaction'))
        self.assertEqual((n, m - n), (2, 2))                          # the new base is a new input: two new calls
        runs = self.rows('SELECT sample_index FROM agent_run ORDER BY sample_index')
        self.assertEqual([r['sample_index'] for r in runs][:2], [0, 0])
        self.assertEqual(sorted({r['sample_index'] for r in runs}), [0, 3])
        self.assertEqual(again['status'], 'waiting_human')

    def test_a_route_failure_is_asked_again_with_the_identical_input_and_counted_apart_from_a_format_failure(self):
        with lf.FakeModel(self.ctx) as fake:
            fake.gen_incomplete = lambda cast, beat, n: beat.endswith('b1') and n == 1          # a network failure, once
            fake.gen_break = lambda cast, beat, n: beat.endswith('b2') and n == 1                # a format failure, once
            result = self.run_graph()
            prompts = {label: t for label, t in fake.prompts}
        steps = self.rows("SELECT scope, status, counts_json FROM graph_step WHERE node IN ('generate','retry_format') "
                          "AND (status='failed' OR node='retry_format') ORDER BY step_id")
        reasons = [(r['scope'].rsplit('.', 1)[-1], json.loads(r['counts_json']).get('reason')) for r in steps
                   if r['status'] == 'ok']
        self.assertEqual(sorted(x for _s, x in reasons), ['format', 'route'])
        failed = [r for r in steps if r['status'] == 'failed']
        self.assertEqual(json.loads(failed[0]['counts_json'])['failure'], 'route')
        route_retry = [t for label, t in prompts.items() if label.startswith('beat-retry.') and '.b1' in label][0]
        first_try = [t for label, t in prompts.items() if label.startswith('beat.') and '.b1' in label][0]
        self.assertEqual(route_retry, first_try)                      # identical input, no correction paragraph
        self.assertNotIn('Correction:', route_retry)
        format_retry = [t for label, t in prompts.items() if label.startswith('beat-retry.') and '.b2' in label][0]
        self.assertIn('Correction:', format_retry)
        self.assertEqual(len(result['state']['candidates']), 6)

    def test_every_step_records_the_call_times_the_tokens_the_routes_report_and_the_cache_hits(self):
        with lf.FakeModel(self.ctx) as fake:
            result = self.run_graph()
            again = self.run_graph(fresh=True)
        steps = {r['node']: json.loads(r['counts_json']) for r in self.rows(
            "SELECT node, counts_json FROM graph_step WHERE graph_run_id=? ORDER BY step_id", result['graphRunID'])}
        read = steps['read']
        self.assertEqual(read['tokensReportedFor'], '6/6')
        self.assertEqual(read['tokens']['input_tokens'], 6000)
        self.assertEqual(read['tokens']['reasoning_tokens'], 900)           # the grok route reports it in its events
        self.assertEqual(len(read['callDetail']), 6)
        self.assertGreater(read['modelSeconds'], 0)
        second = steps['review_second']
        self.assertEqual(second['tokens']['cache_read_input_tokens'], 100)    # the claude route reports it in its receipt
        self.assertEqual(steps['context']['workers'], 1)
        # a rerun of the same inputs: no call, every result is a cache hit
        rerun = {r['node']: json.loads(r['counts_json']) for r in self.rows(
            "SELECT node, counts_json FROM graph_step WHERE graph_run_id=? ORDER BY step_id", again['graphRunID'])}
        self.assertEqual(rerun['review']['cacheHits'], 6)
        self.assertEqual(rerun['read']['cacheHits'], 6)
        self.assertEqual(self.rows("SELECT count(*) n FROM graph_step WHERE graph_run_id=? AND status='cached'",
                                   again['graphRunID'])[0]['n'], 2)         # the two generation calls
        report = G.report(self.ctx, result['graphRunID'])
        self.assertEqual(report['efficiency']['nodes']['read']['tokens']['input_tokens'], 6000)
        self.assertGreaterEqual(report['efficiency']['serialSeconds'], 0)

    def test_the_reading_revision_is_the_proposed_line_beside_the_draft_on_the_site(self):
        with lf.FakeModel(self.ctx) as fake:
            fake.reading = lambda c: {'verdict': 'revise'} if c['candidateID'] == 1 else None
            result = self.run_graph()
        items = json.loads(pathlib.Path(result['state']['export']['path']).read_text(encoding='utf-8'))['items']
        item = next(i for i in items if i['candidateID'] == 1)
        self.assertEqual(item['reading']['verdict'], 'revise')
        self.assertEqual(list(item['reading']['revision']), [l['tier'] for l in item['lines']])   # a revision for each tier
        self.assertNotEqual(list(item['reading']['revision'].values()), [l['text'] for l in item['lines']])
        self.assertEqual(self.rows('SELECT count(*) n FROM gate_decision')[0]['n'], 0)  # the human still decides


class BestOfThree(GraphCase):
    """Three independent drafts per heroine and beat (sample_index 0-2), the review judges all of them, `select` keeps the
    best of each cell by review status, then score, then the grok score, then the lower draft number."""

    def setUp(self):
        super().setUp()
        self.cfg.drafts = 3

    @staticmethod
    def draft_of(cid):          # M16 with one worker: candidates come in call order, three options per draft
        return ((cid - 1) // 3) % 3

    def test_three_drafts_per_beat_are_reviewed_and_the_best_of_each_cell_is_read_and_exported(self):
        with lf.FakeModel(self.ctx) as fake:
            # draft 1 of every cell is the best; draft 2 is a little weaker; draft 0 is the weakest
            fake.review = lambda provider, line: ('pass', {0: 3, 1: 5, 2: 4}[self.draft_of(int(line.split('.')[1]))])
            result = self.run_graph()
        self.assertEqual(self.node_calls(result), {'generate': 6, 'review': 1, 'review_second': 1, 'read': 6})
        rows = self.rows('SELECT c.candidate_id, c.review_status, c.beat_id, c.option_id, r.sample_index, r.input_hash '
                         'FROM candidate c JOIN agent_run r ON r.run_id=c.run_id ORDER BY c.candidate_id')
        self.assertEqual(len(rows), 18)
        self.assertEqual({r['sample_index'] for r in rows}, {0, 1, 2})
        self.assertEqual(len({r['input_hash'] for r in rows}), 6)                 # six calls, six different hashes
        kept = [r for r in rows if r['review_status'] == 'pending']
        self.assertEqual(sorted(r['sample_index'] for r in kept), [1] * 6)
        self.assertEqual([r['review_status'] for r in rows if r['sample_index'] != 1], ['superseded'] * 12)
        # the others are superseded with the reason in the review log; the kept ones go on to be read and exported
        log = self.rows("SELECT note FROM review_log WHERE action='supersede' AND actor='line-graph' ORDER BY log_id")
        self.assertEqual(len(log), 12)
        self.assertIn('best of 3 drafts kept #', log[0]['note'])
        self.assertEqual(sorted(result['state']['export']['ids']), sorted(r['candidate_id'] for r in kept))
        read = {r['candidate_id'] for r in self.rows('SELECT candidate_id FROM gate_reading')}
        self.assertEqual(read, {r['candidate_id'] for r in kept})                # only the kept drafts are read
        choice = self.rows("SELECT counts_json FROM graph_step WHERE node='select'")[0]['counts_json']
        counts = json.loads(choice)
        self.assertEqual((counts['cells'], counts['kept'], counts['superseded']), (6, 6, 12))
        self.assertEqual(sorted(len(c['drafts']) for c in counts['choices']), [3] * 6)
        self.assertEqual(self.verify(), [])

    def test_the_prompt_text_is_the_same_for_every_draft_only_the_hash_differs(self):
        import re
        with lf.FakeModel(self.ctx) as fake:
            self.run_graph()
        b1 = [t for label, t in fake.prompts if label.startswith('beat.') and '.b1' in label]
        self.assertEqual(len(b1), 3)
        self.assertEqual(len({t for t in b1}), 3)                                  # the hash is in the text
        self.assertEqual(len({re.sub(r'[0-9a-f]{64}', '#', t) for t in b1}), 1)    # and nothing else differs
        self.assertEqual(len({r['input_hash'] for r in self.rows('SELECT input_hash FROM agent_run')}), 6)

    def test_all_equal_goes_to_the_lower_draft_number(self):
        with lf.FakeModel(self.ctx) as fake:
            fake.review = lambda provider, line: ('pass', 4)
            self.run_graph()
        kept = self.rows("SELECT c.candidate_id, r.sample_index FROM candidate c JOIN agent_run r ON r.run_id=c.run_id "
                         "WHERE c.review_status='pending'")
        self.assertEqual({r['sample_index'] for r in kept}, {0})

    def test_a_better_grok_score_breaks_a_tie_of_the_lower_route_score(self):
        with lf.FakeModel(self.ctx) as fake:
            def review(provider, line):
                cid = int(line.split('.')[1])
                d = self.draft_of(cid)
                if provider == 'grok':
                    return ('pass', {0: 4, 1: 5, 2: 4}[d])        # draft 1 has the better grok score
                return ('pass', 4)                                 # Claude: all equal
            fake.review = review
            self.run_graph()
        minus = self.rows("SELECT c.candidate_id, r.sample_index FROM candidate c JOIN agent_run r ON r.run_id=c.run_id "
                          "WHERE c.review_status='pending' AND c.rule_delta=-5")
        self.assertEqual({r['sample_index'] for r in minus}, {1})                # the lower route score ties at 4; grok decides
        plus = self.rows("SELECT r.sample_index FROM candidate c JOIN agent_run r ON r.run_id=c.run_id "
                         "WHERE c.review_status='pending' AND c.rule_delta<>-5")
        self.assertEqual({r['sample_index'] for r in plus}, {1})                 # one route: the grok score decides

    def test_a_pass_beats_a_higher_scored_fail_and_the_status_decides_before_the_score(self):
        with lf.FakeModel(self.ctx) as fake:
            # draft 0 fails with a misfit (score 2... and a 5 would not matter), draft 1 is a pass at 4, draft 2 needs a human (3)
            def review(provider, line):
                d = self.draft_of(int(line.split('.')[1]))
                return {0: ('fail', 2), 1: ('pass', 4), 2: ('pass', 3)}[d]
            fake.review = review
            self.run_graph()
        kept = self.rows("SELECT r.sample_index FROM candidate c JOIN agent_run r ON r.run_id=c.run_id "
                         "WHERE c.review_status='pending' AND c.rule_delta<>-5")
        self.assertEqual({r['sample_index'] for r in kept}, {1})

    def test_a_draft_that_fails_a_check_is_rejected_and_costs_no_regeneration_when_another_passes(self):
        with lf.FakeModel(self.ctx) as fake:
            fake.gen_text = lambda cast, beat, option, tier, attempt: (
                'VOICEFAIL 이상한 말투예요.' if attempt == 1 and option.endswith('b1.choice.b') else None)
            result = self.run_graph()
        counts = self.node_calls(result)
        self.assertNotIn('regen_line', counts)
        bad = self.rows("SELECT candidate_id FROM candidate WHERE voice_status='fail'")[0]['candidate_id']
        self.assertEqual(self.rows('SELECT review_status FROM candidate WHERE candidate_id=?', bad)[0]['review_status'], 'rejected')
        self.assertNotIn(bad, {r['candidate_id'] for r in self.rows('SELECT candidate_id FROM gate_review')})
        note = self.rows("SELECT note FROM review_log WHERE candidate_id=?", bad)[0]['note']
        self.assertIn('a check refused it', note)
        self.assertEqual(len(result['state']['export']['ids']), 6)

    def test_a_cell_whose_three_drafts_all_fail_a_check_is_regenerated_once(self):
        with lf.FakeModel(self.ctx) as fake:
            fake.gen_text = lambda cast, beat, option, tier, attempt: (
                'VOICEFAIL 이상한 말투예요.' if attempt <= 3 and option.endswith('b1.choice.b') else None)
            result = self.run_graph()
        counts = self.node_calls(result)
        self.assertEqual((counts['generate'], counts['regen_line']), (6, 1))
        regen = self.rows("SELECT c.candidate_id FROM candidate c WHERE c.option_id LIKE '%b1.choice.b' AND c.review_status<>'rejected'")
        self.assertEqual(len(regen), 1)
        self.assertEqual(len(result['state']['export']['ids']), 6)

    def test_the_selection_is_a_graph_step_and_a_rerun_costs_nothing(self):
        with lf.FakeModel(self.ctx) as fake:
            first = self.run_graph()
            n = len(fake.calls)
            again = self.run_graph(fresh=True)
            self.assertEqual(len(fake.calls), n)
        self.assertEqual(again['status'], 'waiting_human')
        report = G.report(self.ctx, first['graphRunID'])
        self.assertEqual(len(report['selection'][0]), 6)
        self.assertIn('chosen', report['selection'][0][0])
        self.assertEqual(len(report['lines']), 6)                            # the report shows the kept lines


class UnscoredOptions(GraphCase):
    def test_an_option_without_a_rule_score_is_not_in_the_packet_and_is_listed_as_not_generated(self):
        self.cfg.heroines = ['cast.01']
        with lf.FakeModel(self.ctx) as fake:
            result = self.run_graph(lf.SUMMER)
        plan = result['state']['plan']
        self.assertEqual(plan['notGenerated']['cast.01']['p3.common.m07.b2.choice.a'], 'no rule score for this option')
        for label, text in fake.prompts:
            if label.startswith('beat.') and '.b2.' in label:
                options = lf._prompt_json(text, 'packet=')['options']
                self.assertEqual([o['optionID'].rsplit('.', 1)[-1] for o in options], ['b', 'c'])
        self.assertNotIn('retry_format', self.node_calls(result))                       # no F005
        self.assertEqual(len(result['state']['candidates']), 11)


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
            still = self.run_graph(resume={'allowPartial': False})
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
            done = self.run_graph(resume={'allowPartial': False})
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
            held = self.run_graph(resume={'allowPartial': False})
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

    def replay(self, design_event, game_event, expect_replays, draft_base=3):
        runs = json.loads(MANIFEST.read_text(encoding='utf-8'))['runs'] if MANIFEST.is_file() else {}
        if design_event not in runs:
            self.skipTest('no recorded run for ' + design_event)
        first = runs[design_event]['firstCandidateID']
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        env = lf.LineEnv(tmp.name, repo_state=True)
        self.last_env = env
        conn = env.conn()
        try:       # a queue that already holds candidates 1..first-1, as the live queue did (none of them in play)
            conn.execute("INSERT INTO agent_run VALUES ('dummy','h',0,'{}',3,'p','s','a','1','s','v','1','s','h','p','m',"
                         "'e',NULL,NULL,NULL,NULL,0,'x','x',3,'ok','[]','t',NULL)")      # last: relation_read
            for n in range(1, first):
                conn.execute("INSERT INTO candidate (candidate_id, run_id, event_id, beat_id, option_id, cast_id, flow, "
                             "reaction_class, agent_delta, rule_delta, score_status, tag_status, lines_json, "
                             "rationale_json, voice_status, review_status) VALUES (?,'dummy','e','b',?,'c','end_event',"
                             "'neutral',0,0,'match','ok','{}','[]','pass','superseded')", (n, f'o{n}'))
        finally:
            conn.close()
        ctx = env.ctx(voice_fn=None)                 # the real voice checker, as in the live run
        # the recorded runs asked for fresh drafts (draft base 3: new inputs, not the approved runs cached in the queue)
        cfg = graphnodes.Config(finish_steps=(), workers=1, canned=str(CANNED), draft_base=draft_base)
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
        if 'no canned output' in printed.getvalue():     # a call found no recording (a failed call is only a printed line)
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
        # the v5-era chain: two beats x one draft (a fresh draft base), one review run and one Claude run (the -5 lines);
        # the review failed one line, which was written again once (one regeneration) and reviewed again (the other
        # five reviews were cached by input hash); then six readings, whose revisions are the proposed lines
        result = self.replay(lf.M16, lf.M16_GAME, {'generate': 2, 'review': 2, 'review_second': 2, 'regen_line': 1,
                                                  'read': 6})
        self.assertEqual(len(result['state']['candidates']), 7)        # six cells and the one rewritten line
        first = json.loads(MANIFEST.read_text(encoding='utf-8'))['runs'][lf.M16]['firstCandidateID']
        conn = self.last_env.conn()
        try:
            kept = conn.execute("SELECT count(*) FROM candidate WHERE review_status='pending' AND candidate_id>=?", (first,)).fetchone()[0]
            superseded = conn.execute("SELECT count(*) FROM candidate WHERE review_status='superseded' AND candidate_id>=?", (first,)).fetchone()[0]
            rejected = conn.execute("SELECT count(*) FROM candidate WHERE review_status='rejected' AND candidate_id>=?", (first,)).fetchone()[0]
            proposals = conn.execute("SELECT count(*) FROM gate_reading WHERE verdict='revise' AND revision_check IN ('pass','warn') "
                                     "AND prompt_id='editor_reading.v7' AND candidate_id>=?", (first,)).fetchone()[0]
        finally:
            conn.close()
        self.assertEqual((kept, superseded, rejected), (6, 0, 1))      # one draft per cell: nothing to choose between
        self.assertEqual(proposals, 5)                                 # five readings carry a proposed line

    def test_july_common_event(self):
        # three heroines x four beats x one draft; the review failed one -5 line (it only shrugged), written again once
        # and reviewed again (the other 32 reviews cached); 33 readings
        result = self.replay(lf.SUMMER, lf.SUMMER_GAME, {'generate': 12, 'review': 2, 'review_second': 2,
                                                        'regen_line': 1, 'read': 33})
        self.assertEqual(len(result['state']['candidates']), 34)       # 33 cells and the one rewritten line
        first = json.loads(MANIFEST.read_text(encoding='utf-8'))['runs'][lf.SUMMER]['firstCandidateID']
        conn = self.last_env.conn()
        try:
            counts = dict(conn.execute("SELECT review_status, count(*) FROM candidate WHERE candidate_id>=? "
                                       "GROUP BY review_status", (first,)).fetchall())
            reading = dict(conn.execute("SELECT verdict, count(*) FROM gate_reading WHERE candidate_id>=? AND "
                                        "prompt_id='editor_reading.v7' GROUP BY verdict", (first,)).fetchall())
        finally:
            conn.close()
        self.assertEqual(counts, {'pending': 33, 'rejected': 1})
        self.assertEqual(reading, {'pass': 16, 'revise': 17})


if __name__ == '__main__':
    unittest.main()

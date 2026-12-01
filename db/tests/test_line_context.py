#!/usr/bin/env python3
"""Generation-frame PR 4: line context v10, one heroine x one whole event, offline.

A fake model route answers each call from its request block (synthetic Korean lines). The test runs the real path on a
scratch queue with test-approved cards: the cell list (empty cells only, held options, memory options, stage and given
variants, first meeting), the seven blocks and their hashes, the heroine order and the earlier heroines' drafts in the
later script, the reply checks, the candidate rows (unit kind, slot, variant key, stage mirror) and relation_read, the
cache, and the A/B groupings. The real agent.db is never opened.
"""
import contextlib, io, json, pathlib, re, shutil, sys, tempfile, types, unittest, uuid
from unittest import mock

TESTS = pathlib.Path(__file__).resolve().parent
ROOT = TESTS.parents[1]
sys.path.insert(0, str(TESTS))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from db.tools.agentq import cards, linegen, runner, store  # noqa: E402
from db.tools.agentq.hashing import FormatError  # noqa: E402
import test_card_stage as cs  # noqa: E402

JULY, MOA = cs.JULY, cs.MOA


def fake_lines(prompt_text, bad=None):
    request = json.loads(prompt_text.split('## 7 요청\n', 1)[1].split('\n\ninputHash=', 1)[0])
    h = re.search(r'^inputHash=(\S+)$', prompt_text, re.M).group(1)
    persona = re.search(r'persona\.type\.[A-Z]{4}', prompt_text).group(0)
    beats = {}
    for c in request['cells']:
        cell = {'unitKind': c['unitKind'], 'slot': c['slot'], 'variantKey': c['variantKey'],
                'lines': [('……' if c.get('given', 0) < 0 else '응, 그래.') + ('요' if t == 'polite' else '')
                          for t in c['tiers']],
                'form': 'silence' if c.get('given', 0) < 0 else None, 'rationale': [f'persona:{persona}#s3']}
        if c['unitKind'] == 'reaction':
            cell.update(reactionClass='neutral', affectionDelta=c['given'], emotionTag=None)
        beats.setdefault(c['beatID'], []).append(cell)
    return {'outputSchemaVersion': 5, 'packetHash': h, 'castID': request['castID'], 'eventID': request['eventID'],
            'relationRead': bad or '한 걸음 떨어진 자리에서 먼저 상대의 기분을 살핀다.',
            'beats': [{'beatID': b, 'cells': cl} for b, cl in beats.items()]}


class LineRoute(cs.FakeRoute):
    def __init__(self, runs_dir, bad_read=None):
        super().__init__(runs_dir)
        self.bad_read, self.prompts = bad_read, []

    def __call__(self, prompt_text, key, label, execution, repo_root, runs_dir, **kw):
        if not prompt_text.startswith('# 사건 하나의 역할극'):
            return super().__call__(prompt_text, key, label, execution, repo_root, runs_dir, **kw)
        self.prompts.append((label, prompt_text))
        reply = fake_lines(prompt_text, self.bad_read)
        run_id = str(uuid.uuid4())
        d = self.runs_dir / run_id
        d.mkdir(parents=True)
        (d / 'events.jsonl').write_text(json.dumps({'type': 'text', 'data': json.dumps(reply, ensure_ascii=False)},
                                                   ensure_ascii=False) + '\n', encoding='utf-8')
        receipt = dict(cs.EXECUTION, run_id=run_id, status='provider_completed', exit_code=0)
        (d / 'receipt.json').write_text(json.dumps(receipt), encoding='utf-8')
        self.calls.append(label)
        runner.CALLS.append({'label': label, 'mode': 'live', 'run_id': run_id, 'elapsed': 0.0, 'usage': None,
                             'status': 'provider_completed'})
        return run_id, receipt


class LineContext(unittest.TestCase):
    setUpClass = classmethod(cs.CardStage.setUpClass.__func__)
    tearDownClass = classmethod(cs.CardStage.tearDownClass.__func__)

    def setUp(self):
        cs.CardStage.setUp(self)
        self.ctx.voice_stub = True
        with mock.patch.object(runner, 'run', cs.FakeRoute(self.ctx.runs_dir)), \
                contextlib.redirect_stdout(io.StringIO()):
            from db.tools.agentq import cardgen
            cardgen.cmd_card_gen(self.ctx, [JULY, MOA])
        conn = store.open_agent_db(self.ctx.agent_db)
        try:
            for r in conn.execute("SELECT card_id FROM card_candidate WHERE review_status='pending' ORDER BY "
                                  "kind, card_id").fetchall():        # event cards first
                cards.decide(conn, r['card_id'], 'approve', 'test-approved-copy')
        finally:
            conn.close()

    def lines(self, events, route, **kw):
        out = io.StringIO()
        report = pathlib.Path(self.work.name) / 'lines.json'
        with mock.patch.object(runner, 'run', route), mock.patch('db.tools.agentq.driver.refresh_inputs'), \
                contextlib.redirect_stdout(out):
            code = linegen.cmd_linegen(self.ctx, events, report=report, **kw)
        return code, out.getvalue(), json.loads(report.read_text(encoding='utf-8'))

    def test_cells_order_and_candidates(self):
        route = LineRoute(self.ctx.runs_dir)
        code, out, rep = self.lines([JULY, MOA], route)
        self.assertEqual(code, 0, out)
        july = rep['results'][JULY]
        self.assertEqual(july['order'], ['cast.01', 'cast.04', 'cast.08'])
        self.assertEqual([r['castID'] for r in july['results']], ['cast.01', 'cast.04', 'cast.08'])
        skipped = {(s['slot'], s['why']) for s in july['skipped']['cast.08']}
        self.assertIn(('p3.common.m07.b3.choice.b', 'option card fit tangled: held'), skipped)
        self.assertIn(('p3.common.m07.b2.choice.a', 'no single rule score (memory option)'), skipped)
        moa = rep['results'][MOA]['results'][0]
        self.assertEqual(moa['cells'], 3)                                    # only the empty conclusions
        conn = store.open_agent_db(self.ctx.agent_db)
        try:
            rows = list(conn.execute("SELECT * FROM candidate WHERE event_id=? AND cast_id='cast.08'", (JULY,)))
            self.assertTrue(rows)
            keys = {(r['unit_kind'], r['slot_id'], r['variant_key'], r['stage']) for r in rows}
            self.assertIn(('reaction', 'p3.common.m07.b5.choice.b', 'stage=40|given=0', 40), keys)
            given = next(r for r in rows if r['variant_key'] == 'given=0' and r['slot_id'].endswith('b5.choice.b'))
            self.assertEqual((given['rule_delta'], given['agent_delta'], given['score_status']), (0, 0, 'match'))
            reads = [r['relation_read'] for r in conn.execute("SELECT relation_read FROM agent_run WHERE "
                                                              "prompt_template_id='heroine_reaction.v11'")]
            self.assertEqual(len(reads), 4)
            self.assertTrue(all(reads))
            concl = list(conn.execute("SELECT unit_kind, slot_id, beat_id FROM candidate WHERE event_id=?", (MOA,)))
            self.assertEqual(sorted(r['slot_id'] for r in concl), ['bad', 'good', 'same'])
        finally:
            conn.close()
        # first meeting (F151): no stage variant for 모아 even with every cell asked
        frame = linegen.event_frame(self.ctx, MOA)
        cells, _ = linegen.requested_cells(self.ctx, frame, 'cast.16', all_cells=True)
        self.assertFalse([c for c in cells if 'stage=' in c['variantKey']])
        self.assertTrue(all(c['relation'] == ['처음 보는 사이'] for c in cells if c['unitKind'] == 'reaction'))
        # the same request again is a cache hit
        route2 = LineRoute(self.ctx.runs_dir)
        code, out, rep = self.lines([JULY], route2)
        self.assertEqual((code, route2.calls), (0, []))

    def test_later_heroine_reads_the_earlier_drafts(self):
        route = LineRoute(self.ctx.runs_dir)
        code, out, rep = self.lines([JULY], route, all_cells=True, beats=['b2'])
        self.assertEqual(code, 0, out)
        prompts = dict(route.prompts)
        luas = prompts['line.ev.2024-07.summer.cast.04']
        script = luas.split('## 6 대본\n', 1)[1].split('## 7 요청', 1)[0]
        # 새얀's manuscript reaction to b2 b is replaced by her draft of this run; 루아's own lines are not shown
        self.assertIn('새얀: 응, 그래.', script)
        self.assertNotIn('음, 국물은 괜찮은데', script)
        self.assertIn('(루아의 차례 · 요지:', script)
        results = {r['castID']: r for r in rep['results'][JULY]['results']}
        self.assertEqual(results['cast.01']['contextHash'] == results['cast.04']['contextHash'], False)
        self.assertNotEqual(results['cast.01']['scriptHash'], results['cast.04']['scriptHash'])

    def test_blocks_and_hashes(self):
        frame = linegen.event_frame(self.ctx, JULY)
        cells, _ = linegen.requested_cells(self.ctx, frame, 'cast.04', all_cells=True)
        from db.tools.agentq import packet
        assets = packet.load_cast_assets(self.ctx, 'cast.04')
        a = linegen.build_blocks(self.ctx, frame, 'cast.04', cells, {}, assets)
        b = linegen.build_blocks(self.ctx, frame, 'cast.04', cells, {('cast.01', 'p3.common.m07.b2.choice.b'): 'x'}, assets)
        self.assertEqual(linegen.context_hash(a, 's'), linegen.context_hash(b, 's'))      # the script is not context
        self.assertNotEqual(linegen.script_hash(a), linegen.script_hash(b))
        self.assertEqual(set(a['relation']['heroine']), {'castID', 'relation', 'month', 'stageRange'})
        self.assertEqual(a['relation']['heroine']['relation'], 'senior')
        self.assertEqual(a['eventCard']['carryIn']['heroines'][0]['castID'], 'cast.04')   # her carryIn first
        # her part of option_card.v2 (F173): the rule facts with the score that gives the direction
        self.assertTrue(all(set(o['her']) == {'asks', 'ruleDelta', 'emotion', 'reachableEmotions', 'why'}
                            for bc in a['optionCards'] for o in bc['options']))
        b3a = next(o for bc in a['optionCards'] if bc['beatID'].endswith('.b3') for o in bc['options']
                   if o['optionID'].endswith('choice.a'))
        self.assertEqual((b3a['her']['ruleDelta'], b3a['her']['emotion']), (-5, 'none'))     # 루아: -5, no emotion

        # a stage-beat cell is one stage's line: it asks only for the tier she uses at that stage
        b5 = [c for c in cells if c['unitKind'] == 'reaction' and c['beatID'].endswith('.b5')]
        self.assertTrue(b5)
        self.assertTrue(all(len(c['tiers']) == 1 for c in b5), {c['variantKey']: c['tiers'] for c in b5})
        groups = linegen._groups(cells, 'event', 'split')
        self.assertEqual([g[2] for g in groups], [None, 40, 60, 80])
        self.assertTrue(all(g[0] is None for g in groups))
        self.assertEqual(len(linegen._groups(cells, 'beat', 'same')), len({c['beatID'] for c in cells}))

    def test_a_v1_option_card_holds_the_lines(self):
        conn = store.open_agent_db(self.ctx.agent_db)
        try:
            row = conn.execute("SELECT * FROM card_candidate WHERE kind='option_card' AND review_status='approved' "
                               'LIMIT 1').fetchone()
            card = json.loads(row['draft_json'])
            card['contract'] = 'option_card.v1'
            conn.execute('UPDATE card_candidate SET contract=?, draft_json=? WHERE card_id=?',
                         ('option_card.v1', json.dumps(card, ensure_ascii=False), row['card_id']))
            conn.commit()
        finally:
            conn.close()
        with self.assertRaises(linegen.LineHold) as cm:
            linegen.event_frame(self.ctx, row['event_id'])
        self.assertEqual(cm.exception.code, 'L002')

    def test_reply_checks(self):
        for bad in ('ENFP라서 들뜬다', '호감이 60이라 가깝다', '두 줄\n이다', ''):
            with self.assertRaises(FormatError):
                linegen.check_relation_read(bad)
        route = LineRoute(self.ctx.runs_dir, bad_read='점수가 높아 가깝다')
        code, out, rep = self.lines([MOA], route)
        self.assertEqual(code, 1)
        self.assertIn('L101', rep['results'][MOA]['results'][0]['error'])


if __name__ == '__main__':
    unittest.main()

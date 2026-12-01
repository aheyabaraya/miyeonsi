#!/usr/bin/env python3
"""Generation-frame PR 3: the card stage (event card -> body plan -> option cards -> card review), offline.

A fake model route answers each call from its packet (synthetic Korean text, never a real model), so the test runs the
real call path: input-hash cache in agent_run, reply checks, card assembly, contract and repository checks, review
flags as hold findings, the human stop, and the line graph's card gate (GraphHold until the cards are approved). It
runs on a scratch queue and a scratch content.db; the real agent.db is never opened.
"""
import contextlib, io, json, pathlib, re, shutil, sys, tempfile, types, unittest, uuid
from unittest import mock

TESTS = pathlib.Path(__file__).resolve().parent
ROOT = TESTS.parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from db.tools.agentq import cardgen, cards, graphnodes, runner, store  # noqa: E402
from db.tools.agentq.hashing import AgentqError  # noqa: E402
from db.tools.yeardb import cards as contract  # noqa: E402

EXECUTION = {'host': 'native-grok', 'provider': 'grok', 'model': 'grok-4.6', 'effort': 'xhigh'}
JULY, MOA = 'p3.common.m07', 'p3.m16.meet'
B2, B3 = f'{JULY}.b2', f'{JULY}.b3'


def fake_reply(prompt_text, flags=None):
    """A valid answer for the prompt's packet: what a model would return, with synthetic text."""
    packet = json.loads(re.search(r'^packet=(.*)$', prompt_text, re.M).group(1))
    h = re.search(r'^inputHash=(\S+)$', prompt_text, re.M).group(1)
    head = {'outputSchemaVersion': 1, 'packetHash': h}
    if prompt_text.startswith('# Event card'):
        return dict(head, kind='event_card', carryInSummary='지난 사건이 끝난 모습을 이어 받는다.',
                    progression=[{'beatID': b['beatID'], 'happens': '자리를 옮긴다.',
                                  'handsOff': '' if n == len(packet['beats']) - 1 else '다음 장소로 넘어간다.'}
                                 for n, b in enumerate(packet['beats'])],
                    purpose='방학 앞의 거리를 다시 잰다.', senses=['매미 소리', '뜨거운 햇빛'],
                    heroines=[{'castID': x['castID'], 'state': '더위에 지쳐 있다.', 'wants': '그늘에 들어가고 싶다.'}
                              for x in packet['heroines']])
    if prompt_text.startswith('# Event body plan'):
        plan = []
        for entry in packet['manuscriptTurns']:
            beat = entry['beatID']
            for t in entry['turns']:
                plan.append({'turnID': t['turnID'], 'beatID': beat, 'speaker': t['speaker'],
                             'gist': t['text'][:20] or '서술'})
                if beat == B2 and t['turnID'].endswith('.t40'):
                    plan.append({'turnID': f'{beat}.t50', 'beatID': beat, 'speaker': 'narrator',
                                 'gist': '사진을 찍는 동안 모두 기다린다'})
        narration = [{'turnID': t['turnID'], 'text': '{slot:@main}이 휴대폰을 내렸다.'}
                     for t in plan if t['turnID'].endswith('.t50')]
        return dict(head, kind='event_body_plan', speechPlan=plan, narration=narration, optionText=[])
    if prompt_text.startswith('# Option cards'):
        beats = []
        for b in packet['beats']:
            opts = []
            for o in b['options']:
                tangled = o['optionID'] == f'{B3}.choice.b'
                heroines = {}
                for cid, f in o['rule'].items():
                    assert {'emotion', 'reachableEmotions'} <= set(f)          # the rules' emotion is a given fact
                    heroines[cid] = {'asks': '같이 할지 묻는다.', 'why': '그 자리에서 그렇다.'}
                opts.append({'optionID': o['optionID'], 'playerAct': '모두에게 말한다.',
                             'fit': 'tangled' if tangled else 'ok',
                             'fitReason': '셋이 있는 자리에서 「우리」가 누구인지 모호하다.' if tangled else None,
                             'heroines': heroines})
            beats.append({'beatID': b['beatID'], 'options': opts})
        assert [e['id'] for e in packet['emotionDefinitions']][-1] == 'none'
        return dict(head, outputSchemaVersion=2, kind='option_cards', beats=beats)
    if prompt_text.startswith('# Card review'):
        out = [{'card': 'event', 'verdict': 'pass', 'issues': []}]
        for oc in packet['optionCards']:
            issue = (flags or {}).get(oc['beatID'])
            out.append({'card': oc['beatID'], 'verdict': 'flag' if issue else 'pass',
                        'issues': [{'where': 'options[0].heroines', 'kind': 'other', 'issue': issue}] if issue else []})
        return dict(head, kind='card_review', cards=out)
    raise AssertionError('unknown prompt')


class FakeRoute:
    def __init__(self, runs_dir, flags=None, break_kind=None):
        self.runs_dir, self.flags, self.break_kind, self.calls = pathlib.Path(runs_dir), flags, break_kind, []

    def __call__(self, prompt_text, key, label, execution, repo_root, runs_dir, **kw):
        reply = fake_reply(prompt_text, self.flags)
        if self.break_kind and reply['kind'] == self.break_kind:
            reply = dict(reply, packetHash='0' * 64)
        run_id = str(uuid.uuid4())
        d = self.runs_dir / run_id
        d.mkdir(parents=True)
        (d / 'events.jsonl').write_text(json.dumps({'type': 'text', 'data': json.dumps(reply, ensure_ascii=False)},
                                                   ensure_ascii=False) + '\n', encoding='utf-8')
        receipt = dict(EXECUTION, run_id=run_id, status='provider_completed', exit_code=0, reported_model_ids=['grok-4.6'],
                       exact_model_match=True)
        (d / 'receipt.json').write_text(json.dumps(receipt), encoding='utf-8')
        self.calls.append(label)
        runner.CALLS.append({'label': label, 'mode': 'live', 'run_id': run_id, 'provider': 'grok', 'model': 'grok-4.6',
                             'effort': 'xhigh', 'elapsed': 0.0, 'usage': None, 'status': 'provider_completed'})
        return run_id, receipt


class CardStage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        root = pathlib.Path(cls.tmp.name)
        import yeardb
        yeardb.main(['--db', str(root / 'content.db'), 'build'])
        cls.content = root / 'content.db'

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.addCleanup(self.work.cleanup)
        w = pathlib.Path(self.work.name)
        (w / 'runs').mkdir()
        self.ctx = types.SimpleNamespace(agent_db=w / 'agent.db', content_db=self.content, seed_dir=ROOT / 'db/seed',
                                         repo_root=ROOT, runs_dir=w / 'runs', prompt_path=ROOT / 'db/prompts/x.md',
                                         registry_path=ROOT / 'db/agent_registry.json', execution=None,
                                         stage_ranges_path=None, inject_fail=None, actor='tester')

    def gen(self, events, route, **kw):
        out = io.StringIO()
        with mock.patch.object(runner, 'run', route), contextlib.redirect_stdout(out):
            code = cardgen.cmd_card_gen(self.ctx, events, report=pathlib.Path(self.work.name) / 'report.json', **kw)
        rep = json.loads((pathlib.Path(self.work.name) / 'report.json').read_text(encoding='utf-8'))
        return code, out.getvalue(), rep

    def test_two_events_side_by_side(self):
        route = FakeRoute(self.ctx.runs_dir, flags={B3: '선택지 b의 행동이 누구를 향하는지 다시 보라.'})
        code, out, rep = self.gen([JULY, MOA], route)
        self.assertEqual(code, 0, out)
        self.assertEqual(sorted(route.calls), sorted(f'card.{e}.{k}' for e in ('ev.2024-07.summer', 'ev.2024-04.m16.meet')
                                                     for k in ('event', 'plan', 'options', 'review')))
        july = rep['results'][JULY]
        self.assertEqual(july['status'], 'ok')
        self.assertEqual(july['held'], [{'beatID': B3, 'optionID': f'{B3}.choice.b', 'fit': 'tangled',
                                         'fitReason': '셋이 있는 자리에서 「우리」가 누구인지 모호하다.'}])
        self.assertEqual(july['optionStatus'][B3], 'hold')
        self.assertEqual([t['speaker'] for t in july['leadIn'][B2]], ['@main', '@a'])
        self.assertIn('잠깐, 먹기 전에', july['leadIn'][B2][0]['gist'])          # 새얀's photo turn reaches leadIn
        self.assertEqual(july['newTurns'], [f'{B2}.t50'])
        conn = store.open_agent_db(self.ctx.agent_db)
        try:
            rows = list(conn.execute('SELECT kind, event_id, beat_id, check_status, review_status, check_findings_json '
                                     'FROM card_candidate ORDER BY card_id'))
            self.assertEqual(len(rows), 1 + 5 + 1 + 2)
            self.assertTrue(all(r['review_status'] == 'pending' for r in rows))
            b3 = next(r for r in rows if r['beat_id'] == B3)
            codes = {f['code'] for f in json.loads(b3['check_findings_json'])}
            self.assertEqual(codes, {'C007', 'K101'})                           # fit hold + the review's flag
            ev = cards.card_of(conn.execute("SELECT * FROM card_candidate WHERE kind='event_card' AND event_id=?",
                                            (JULY,)).fetchone())
            self.assertEqual(ev['provenance']['turnSources'][f'{B2}.t50'], 'new')
            self.assertEqual(ev['provenance']['narration'][0]['turnID'], f'{B2}.t50')
            moa = cards.card_of(conn.execute("SELECT * FROM card_candidate WHERE kind='event_card' AND event_id=?",
                                             (MOA,)).fetchone())
            self.assertEqual(moa['carryIn']['heroines']['cast.16']['relationRange']['relationKo'], ['처음 보는 사이'])
            self.assertEqual(conn.execute("SELECT count(*) FROM agent_run WHERE persona_id='-'").fetchone()[0], 8)
        finally:
            conn.close()
        # the same inputs again: every call is a cache hit, no model call, a second set of pending drafts
        route2 = FakeRoute(self.ctx.runs_dir)
        code, out, rep = self.gen([JULY], route2)
        self.assertEqual((code, route2.calls), (0, []))
        self.assertEqual(rep['results'][JULY]['cached'], [True, True, True, True])

    def test_graph_holds_until_the_cards_are_approved(self):
        self.gen([JULY], FakeRoute(self.ctx.runs_dir))
        with self.assertRaises(graphnodes.GraphHold) as cm:
            graphnodes.card_gate(self.ctx, JULY)
        self.assertIn('event card of p3.common.m07', str(cm.exception))
        conn = store.open_agent_db(self.ctx.agent_db)
        try:
            ids = {(r['kind'], r['beat_id']): r['card_id'] for r in conn.execute('SELECT * FROM card_candidate')}
            self.assertIn(('event_card', None), ids, ids)
            cards.decide(conn, ids[('event_card', None)], 'approve', 'tester')
        finally:
            conn.close()
        with self.assertRaises(graphnodes.GraphHold) as cm:
            graphnodes.card_gate(self.ctx, JULY)
        self.assertIn(f'option card of {JULY}.b1', str(cm.exception))
        conn = store.open_agent_db(self.ctx.agent_db)
        try:
            for (kind, beat), card_id in ids.items():
                if kind == 'option_card':
                    cards.decide(conn, card_id, 'approve', 'tester')
        finally:
            conn.close()
        state = graphnodes.card_gate(self.ctx, JULY)
        self.assertTrue(state['ready'])
        self.assertEqual([h['optionID'] for h in state['held']], [f'{B3}.choice.b'])
        cfg = graphnodes.Config(require_cards=True, refresh=False)
        with mock.patch.object(graphnodes.batch.driver, 'refresh_inputs'):
            info = graphnodes.build_context(self.ctx, cfg, JULY)
        self.assertIn('cards', info['pins'])
        held = {o for v in info['plan']['notGenerated'].values() for o, why in v.items() if 'fit tangled' in why}
        self.assertEqual(held, {f'{B3}.choice.b'})

    def test_a_reply_that_fails_its_check_is_asked_once_more_then_stops_the_event(self):
        route = FakeRoute(self.ctx.runs_dir, break_kind='option_cards')
        code, out, rep = self.gen([JULY], route)
        self.assertEqual(code, 1)
        self.assertIn('K211', rep['errors'][JULY])
        self.assertEqual([c for c in route.calls if 'options' in c],
                         ['card.ev.2024-07.summer.options', 'card.ev.2024-07.summer.options.retry'])
        self.assertIn('CARD_RETRY', out)
        conn = store.open_agent_db(self.ctx.agent_db)
        try:
            self.assertEqual(conn.execute('SELECT count(*) FROM card_candidate').fetchone()[0], 0)
            self.assertEqual(conn.execute("SELECT count(*) FROM agent_run WHERE format_status='failed'").fetchone()[0], 2)
        finally:
            conn.close()
        code, out, rep = self.gen([JULY], FakeRoute(self.ctx.runs_dir))      # a rerun calls the failed step again
        self.assertEqual(code, 0)
        self.assertEqual(rep['results'][JULY]['cached'], [True, True, False, False])
        once = FakeRoute(self.ctx.runs_dir, break_kind='option_cards')
        once.break_kind = None
        conn = store.open_agent_db(self.ctx.agent_db)
        try:
            before = conn.execute('SELECT count(*) FROM card_candidate').fetchone()[0]
        finally:
            conn.close()
        code, out, rep = self.gen([JULY], once)                           # same content: no duplicate drafts
        conn = store.open_agent_db(self.ctx.agent_db)
        try:
            self.assertEqual(conn.execute('SELECT count(*) FROM card_candidate').fetchone()[0], before)
        finally:
            conn.close()

    def test_beats_and_fresh(self):
        """card gen --beats: only those option cards, against the approved event card (no new event card draft);
        --fresh: the same input calls the model again as a new sample and the cached run stays."""
        code, out, _rep = self.gen([JULY], FakeRoute(self.ctx.runs_dir))
        conn = store.open_agent_db(self.ctx.agent_db)
        try:
            ev = conn.execute("SELECT card_id FROM card_candidate WHERE kind='event_card' AND event_id=?", (JULY,)).fetchone()
            cards.decide(conn, ev['card_id'], 'approve', 'tester')
            before = conn.execute('SELECT count(*) FROM card_candidate').fetchone()[0]
        finally:
            conn.close()
        route = FakeRoute(self.ctx.runs_dir)
        code, out, rep = self.gen([JULY], route, beats=['b4', 'b5'])
        self.assertEqual(code, 0, out)
        self.assertEqual(route.calls, ['card.ev.2024-07.summer.options', 'card.ev.2024-07.summer.review'])
        self.assertEqual(sorted(rep['results'][JULY]['optionStatus']), [f'{JULY}.b4', f'{JULY}.b5'])
        route = FakeRoute(self.ctx.runs_dir)
        self.gen([JULY], route, beats=['b4', 'b5'])
        self.assertEqual(route.calls, [])                                   # the same request again: cached
        route = FakeRoute(self.ctx.runs_dir)
        code, out, rep = self.gen([JULY], route, beats=['b4', 'b5'], fresh=True)
        self.assertEqual((code, route.calls), (0, ['card.ev.2024-07.summer.options', 'card.ev.2024-07.summer.review']))
        conn = store.open_agent_db(self.ctx.agent_db)
        try:
            kinds = [r[0] for r in conn.execute('SELECT kind FROM card_candidate WHERE card_id > ?', (before,))]
            self.assertNotIn('event_card', kinds)                         # the approved event card is kept
            samples = sorted(r[0] for r in conn.execute("SELECT sample_index FROM agent_run WHERE prompt_template_id='option_card.v3'"))
            self.assertIn(1, samples)                                       # the fresh call is a new sample
            self.assertIn(0, samples)                                       # the cached run stays
        finally:
            conn.close()
        code, out, _rep = self.gen([MOA], FakeRoute(self.ctx.runs_dir), beats=['b1'])   # no approved event card
        self.assertEqual(code, 1)
        self.assertIn('K260', out)

    def test_reply_checks(self):
        ec = cardgen.event_context(self.ctx, JULY)
        packet = cardgen.event_packet(ec)
        validate = cardgen.check_event_card_reply(packet)
        reply = fake_reply('# Event card\npacket=' + json.dumps(packet, ensure_ascii=False) + '\ninputHash=h\n')
        self.assertEqual(validate(reply, 'h')['kind'], 'event_card')
        for broken in (dict(reply, progression=reply['progression'][:-1]), dict(reply, heroines=reply['heroines'][:1]),
                       dict(reply, extra=1), dict(reply, purpose=' ')):
            with self.assertRaises(cardgen.FormatError):
                validate(broken, 'h')
        partial = cardgen.assemble_event_card(ec, reply)
        ppacket = cardgen.body_plan_packet(ec, packet, partial)
        vplan = cardgen.check_body_plan_reply(ec, packet, ppacket)
        plan = fake_reply('# Event body plan\npacket=' + json.dumps(ppacket, ensure_ascii=False) + '\ninputHash=h\n')
        vplan(plan, 'h')
        dropped = dict(plan, speechPlan=[t for t in plan['speechPlan'] if not t['turnID'].endswith('b2.t40')])
        with self.assertRaises(cardgen.FormatError):                 # a manuscript turn may not disappear
            vplan(dropped, 'h')
        moved = json.loads(json.dumps(plan))
        moved['speechPlan'][0]['speaker'] = '@b'
        with self.assertRaises(cardgen.FormatError):
            vplan(moved, 'h')
        self.assertEqual(cardgen.parse_reply('설명 한 줄\n{"a": 1}'), {'a': 1})
        with self.assertRaises(cardgen.FormatError):
            cardgen.parse_reply('{"a": 1} 뒤에 글')
        self.assertEqual(cardgen.parse_reply('{"a": {"b": 1}}\n}'), {'a': {'b': 1}})      # a stray closing brace
        with self.assertRaises(cardgen.FormatError):
            cardgen.parse_reply('{"a": 1} {"b": 2}')


if __name__ == '__main__':
    unittest.main()

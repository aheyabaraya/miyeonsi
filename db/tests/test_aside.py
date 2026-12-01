#!/usr/bin/env python3
"""Generation-frame PR 8: asides (한마디) of one heroine in one call, through the same check, review and reading, offline.

A fake route writes the asides from the request and answers the gate prompts (test_gate_context.GateRoute). The test
runs the real path on a scratch queue: the aside list (emotion x stage, memory, stage tail) and its tiers, the blocks
(1-3 and empty 4-6) and their hashes, the reply checks, the candidate rows (unit kind aside, no event, slot = aside ID)
and their voice context, then the review (manuscript_gate.v4, one call for her asides) and the reading
(editor_reading.v8, per candidate and per heroine) with the same contextHash, the hold when her persona changed, and the
queue item. The real agent.db is never opened.
"""
import contextlib, io, json, pathlib, re, sys, unittest, uuid
from unittest import mock

TESTS = pathlib.Path(__file__).resolve().parent
ROOT = TESTS.parents[1]
sys.path.insert(0, str(TESTS))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from db.tools.agentq import asidegen, gate, gatectx, linegen, runner, store  # noqa: E402
from db.tools.agentq.hashing import FormatError  # noqa: E402
import test_card_stage as cs  # noqa: E402
import test_gate_context as gc  # noqa: E402

SAEYAN = 'cast.01'


def fake_asides(prompt):
    request = json.loads(prompt.split('## 7 요청\n', 1)[1].split('\n\ninputHash=', 1)[0])
    h = re.search(r'^inputHash=(\S+)$', prompt, re.M).group(1)
    persona = re.search(r'persona\.type\.[A-Z]{4}', prompt).group(0)
    cells = [{'unitKind': 'aside', 'slot': c['slot'], 'variantKey': '',
              'lines': ['응.' + ('요' if t == 'polite' else '') for t in c['tiers']],
              'form': 'silence' if c.get('result') == -5 else None, 'rationale': [f'persona:{persona}#s3']}
             for c in request['cells']]
    return {'outputSchemaVersion': 6, 'packetHash': h, 'castID': request['castID'], 'cells': cells}


class AsideRoute(gc.GateRoute):
    def __init__(self, runs_dir, **kw):
        super().__init__(runs_dir, **kw)
        self.aside_prompts = []

    def __call__(self, prompt_text, key, label, execution, repo_root, runs_dir, **kw):
        if not prompt_text.startswith('# 한마디 (aside_context'):
            return super().__call__(prompt_text, key, label, execution, repo_root, runs_dir, **kw)
        self.aside_prompts.append((label, prompt_text))
        reply = fake_asides(prompt_text)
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


class Asides(cs.CardStage):
    # the card tests run in test_card_stage; this class reuses only its fixture
    test_two_events_side_by_side = test_graph_holds_until_the_cards_are_approved = None
    test_a_reply_that_fails_its_check_is_asked_once_more_then_stops_the_event = None

    def setUp(self):
        super().setUp()
        self.ctx.voice_stub = True

    def run_asides(self, route=None, **kw):
        route = route or AsideRoute(self.ctx.runs_dir)
        out = io.StringIO()
        report = pathlib.Path(self.work.name) / 'asides.json'
        with mock.patch.object(runner, 'run', route), mock.patch('db.tools.agentq.driver.refresh_inputs'), \
                contextlib.redirect_stdout(out):
            code = asidegen.cmd_aside(self.ctx, [SAEYAN], report=report, **kw)
        return code, out.getvalue(), json.loads(report.read_text(encoding='utf-8')), route

    def gate(self, fn, *args, route=None, **kw):
        route = route or AsideRoute(self.ctx.runs_dir)
        out = io.StringIO()
        with mock.patch.object(runner, 'run', route), contextlib.redirect_stdout(out):
            got = fn(self.ctx, *args, **kw)
        return got, out.getvalue(), route

    def test_cells_blocks_and_rows(self):
        cells = asidegen.cells(self.ctx, SAEYAN)
        kinds = [c['asideKind'] for c in cells]
        self.assertEqual(kinds.count('emotion'), 2 * 5)    # F178: only hurt and flutter are on (emotion.enabled)
        self.assertEqual(kinds.count('stage'), 5 * 3)
        self.assertGreaterEqual(kinds.count('memory'), 1)
        self.assertEqual(kinds, sorted(kinds, key=['emotion', 'memory', 'stage'].index))
        mem = next(c for c in cells if c['asideKind'] == 'memory')
        self.assertTrue(mem['memory']['event'] and mem['memory']['playerSaid'])
        self.assertTrue(all(c['tiers'] == ['casual'] for c in cells))        # 새얀: 반말 at every stage (F35)
        code, out, rep, route = self.run_asides()
        self.assertEqual(code, 0, out)
        self.assertEqual(len(route.aside_prompts), 1)                        # one call for all of her asides
        r = rep[SAEYAN]
        prompt = route.aside_prompts[0][1]
        self.assertIn('## 3 관계', prompt)
        self.assertNotIn('## 4 사건 카드', prompt)
        conn = store.open_agent_db(self.ctx.agent_db)
        try:
            rows = list(conn.execute("SELECT * FROM candidate WHERE unit_kind='aside' ORDER BY candidate_id"))
            self.assertEqual(len(rows), len(cells))
            self.assertTrue(all(x['event_id'] is None and x['beat_id'] is None and x['variant_key'] == '' and
                                x['context_hash'] == r['contextHash'] for x in rows))
            self.assertEqual([x['slot_id'] for x in rows], [c['slot'] for c in cells])
            run = conn.execute('SELECT * FROM agent_run WHERE run_id=?', (r['runID'],)).fetchone()
            self.assertEqual((run['prompt_template_id'], run['output_schema_version']), ('heroine_aside.v1', 6))
        finally:
            conn.close()
        vctx = asidegen.voice_ctx(self.ctx, SAEYAN, {'slot': 'emotion.hurt.s40'})
        self.assertEqual((vctx['lineKind'], vctx['asideKind'], vctx['emotion'], vctx['affectionStage']),
                         ('aside', 'emotion', 'hurt', [40]))
        self.assertEqual(asidegen.voice_ctx(self.ctx, SAEYAN, {'slot': 'stage.s80.r-5'})['affectionStage'], [80])
        self.assertEqual(asidegen.voice_ctx(self.ctx, SAEYAN, {'slot': mem['slot']})['affectionStage'], [0, 20, 40, 60, 80])
        # same request again: cache
        code, out, rep, route = self.run_asides()
        self.assertEqual((code, route.aside_prompts), (0, []))

    def test_review_and_reading_on_the_same_context(self):
        code, out, rep, _r = self.run_asides()
        self.assertEqual(code, 0, out)
        ids = rep[SAEYAN]['candidateIDs']
        code, out, route = self.gate(gate.cmd_review, ids=ids)
        self.assertEqual(code, 0, out)
        self.assertEqual([l for l, _p in route.gate_prompts], [f'gate4.aside.{SAEYAN}'])   # one call for her asides
        items = gc._candidates(route.gate_prompts[0][1])
        self.assertEqual(len(items), len(ids))
        self.assertTrue(all(i['unitKind'] == 'aside' and i['asideKo'] for i in items))
        got, out, route = self.gate(gate.read_candidates, ids=ids[:2], unit='candidate')   # two lines re-read
        self.assertEqual((got['runs'], got['failures']), (2, 0), out)
        got, out, route = self.gate(gate.read_candidates, ids=ids, unit='event')
        self.assertEqual((got['runs'], got['failures']), (0, 0), out)       # F176: review v6 is the editor
        self.assertIn('READ_SKIPPED', out)
        conn = store.open_agent_db(self.ctx.agent_db)
        try:
            gen = {r['candidate_id']: r['context_hash'] for r in conn.execute(
                f'SELECT candidate_id, context_hash FROM candidate WHERE candidate_id IN ({",".join(map(str, ids))})')}
            for table in ('gate_review', 'gate_reading'):
                rows = list(conn.execute(f'SELECT candidate_id, context_hash FROM {table}'))
                self.assertTrue(rows)
                self.assertTrue(all(r['context_hash'] == gen[r['candidate_id']] for r in rows), table)
            cand = conn.execute('SELECT * FROM candidate WHERE candidate_id=?', (ids[0],)).fetchone()
            self.assertEqual(gate.review_state(conn, cand)['status'], 'pass')
        finally:
            conn.close()
        self.ctx.lines_dir = ROOT / 'docs/design/scene-fill/lines'
        items = [i for i in gate.queue(self.ctx) if i['unitKind'] == 'aside']
        self.assertEqual(len(items), len(ids))
        self.assertIsNone(items[0]['chapter'])

    def test_changed_persona_holds(self):
        code, out, rep, _r = self.run_asides()
        ids = rep[SAEYAN]['candidateIDs']
        real = asidegen.packetmod.load_cast_assets

        def changed(ctx, cid):
            a = real(ctx, cid)
            a['persona'] = dict(a['persona'], text=a['persona']['text'] + '\n')
            return a
        with mock.patch.object(asidegen.packetmod, 'load_cast_assets', changed):
            code, out, route = self.gate(gate.cmd_review, ids=ids)
        self.assertEqual(code, 1, out)
        self.assertIn('CONTEXT_MISMATCH', out)
        self.assertEqual(route.gate_prompts, [])

    def test_reply_checks(self):
        cells = asidegen.cells(self.ctx, SAEYAN, kinds=('stage',))
        from db.tools.agentq import packet, output
        assets = packet.load_cast_assets(self.ctx, SAEYAN)
        inv = output.persona_inventory(assets['persona']['text'], str(assets['persona']['path']))
        pid = assets['persona']['id']
        ok = {'outputSchemaVersion': 6, 'packetHash': 'h', 'castID': SAEYAN,
              'cells': [{'unitKind': 'aside', 'slot': c['slot'], 'variantKey': '', 'lines': {'casual': '응.'},
                         'form': None, 'rationale': []} for c in cells]}
        self.assertEqual(len(asidegen.validate_reply(json.loads(json.dumps(ok)), 'h', SAEYAN, cells, pid, inv)),
                         len(cells))
        bad_cells = [dict(ok['cells'][0], lines={'casual': '{cast:cast.04|이} 있잖아.'})] + ok['cells'][1:]
        for bad in (dict(ok, cells=ok['cells'][::-1]), dict(ok, castID='cast.04'), dict(ok, cells=bad_cells),
                    dict(ok, cells=[dict(ok['cells'][0], form='shout')] + ok['cells'][1:])):
            with self.assertRaises(FormatError):
                asidegen.validate_reply(json.loads(json.dumps(bad)), 'h', SAEYAN, cells, pid, inv)


if __name__ == '__main__':
    unittest.main()

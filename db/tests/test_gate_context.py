#!/usr/bin/env python3
"""Generation-frame PR 5: the review (manuscript_gate.v4) and the reading (editor_reading.v8) read the context the line
was written under, offline.

A fake route writes the v10 lines (test_line_context.LineRoute) and answers the gate prompts. The test runs the real
path on a scratch queue with test-approved cards: one review call per heroine x event, the review and reading rows
carrying the generation's contextHash and the script hash they read, the hold when the context changed
(CONTEXT_MISMATCH), the script change that is flagged but not held, the two reading units of the A/B, the reply checks
and the queue item for the site. The real agent.db is never opened.
"""
import contextlib, io, json, pathlib, re, sys, unittest, uuid
from unittest import mock

TESTS = pathlib.Path(__file__).resolve().parent
ROOT = TESTS.parents[1]
sys.path.insert(0, str(TESTS))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from db.tools.agentq import gate, gatectx, linegen, runner, store  # noqa: E402
from db.tools.agentq.hashing import FormatError, canonical  # noqa: E402
import test_card_stage as cs  # noqa: E402
import test_line_context as lc  # noqa: E402

JULY, MOA = cs.JULY, cs.MOA
GATE_HEAD = '# Manuscript review gate on the line context'
READ_HEAD = '# 편집자 읽기 (editor_reading.v8'


def _candidates(prompt):
    body = prompt.split('## candidates\n', 1)[1]
    return json.loads(body.split('\n\ninputHash=', 1)[0].strip())


def fake_review(prompt, fail_ids=()):
    h = re.search(r'^inputHash=(\S+)$', prompt, re.M).group(1)
    ev, cid = re.search(r'"eventID":"([^"]+)","castID":"([^"]+)"', prompt).groups()
    cands = _candidates(prompt)
    flags = [{'lineID': c['lineID'], 'axis': 'situation', 'fit': 'misfit', 'reason': '묻는 것에 답하지 않는다.'}
             for c in cands if c['candidateID'] in fail_ids]
    verdicts = [{'lineID': c['lineID'], 'verdict': 'fail' if c['candidateID'] in fail_ids else 'pass',
                 'score': 2 if c['candidateID'] in fail_ids else 4, 'note': '시험용 판정.', 'revision': None} for c in cands]
    cells = json.loads(prompt.split('## emotionCells\n', 1)[1].split('\n\n## emotionDefinitions', 1)[0])
    emotions = [{'optionID': c['optionID'], 'verdict': 'keep', 'emotion': c['emotion'], 'reason': '장면과 맞는다.'}
                for c in cells]
    return {'outputSchemaVersion': 6, 'kind': 'manuscript_gate', 'packetHash': h, 'eventID': ev, 'castID': cid,
            'flowNote': '흐름이 이어진다.', 'flags': flags, 'verdicts': verdicts, 'emotions': emotions}


def fake_reading(prompt, revise_ids=()):
    h = re.search(r'"packetHash": "([0-9a-f]+)"', prompt).group(1)
    out = []
    for c in _candidates(prompt):
        if c['candidateID'] in revise_ids:
            out.append({'candidateID': c['candidateID'], 'reading': '조금 다듬는다.', 'verdict': 'revise',
                        'revision': {t: x + ' 정말.' for t, x in c['lines'].items()}})
        else:
            out.append({'candidateID': c['candidateID'], 'reading': '흐름 속에서 자연스럽다.', 'verdict': 'pass',
                        'revision': None})
    return {'outputSchemaVersion': 8, 'kind': 'editor_reading', 'packetHash': h, 'readings': out}


class GateRoute(lc.LineRoute):
    def __init__(self, runs_dir, fail_ids=(), revise_ids=()):
        super().__init__(runs_dir)
        self.fail_ids, self.revise_ids, self.gate_prompts = set(fail_ids), set(revise_ids), []

    def __call__(self, prompt_text, key, label, execution, repo_root, runs_dir, **kw):
        if prompt_text.startswith(GATE_HEAD):
            reply = fake_review(prompt_text, self.fail_ids)
        elif prompt_text.startswith(READ_HEAD):
            reply = fake_reading(prompt_text, self.revise_ids)
        else:
            return super().__call__(prompt_text, key, label, execution, repo_root, runs_dir, **kw)
        self.gate_prompts.append((label, prompt_text))
        run_id = str(uuid.uuid4())
        d = self.runs_dir / run_id
        d.mkdir(parents=True)
        (d / 'events.jsonl').write_text(json.dumps({'type': 'text', 'data': json.dumps(reply, ensure_ascii=False)},
                                                   ensure_ascii=False) + '\n', encoding='utf-8')
        receipt = dict(cs.EXECUTION, run_id=run_id, status='provider_completed', exit_code=0)
        (d / 'receipt.json').write_text(json.dumps(receipt), encoding='utf-8')
        self.calls.append(label)
        return run_id, receipt


class GateContext(lc.LineContext):
    # the generation tests run in test_line_context; this class reuses only its fixture
    test_cells_order_and_candidates = test_later_heroine_reads_the_earlier_drafts = None
    test_blocks_and_hashes = test_reply_checks = None

    def setUp(self):
        super().setUp()
        route = lc.LineRoute(self.ctx.runs_dir)
        code, out, self.gen = self.lines([JULY], route, all_cells=True, beats=['b2'])
        self.assertEqual(code, 0, out)
        self.gen_prompts = dict(route.prompts)

    def run_gate(self, fn, *args, route=None, **kw):
        route = route or GateRoute(self.ctx.runs_dir)
        out = io.StringIO()
        with mock.patch.object(runner, 'run', route), contextlib.redirect_stdout(out):
            got = fn(self.ctx, *args, **kw)
        return got, out.getvalue(), route

    def rows(self, sql, *args):
        conn = store.open_agent_db(self.ctx.agent_db)
        try:
            gate.ensure_tables(conn)
            return [dict(r) for r in conn.execute(sql, args)]
        finally:
            conn.close()

    def test_decide_reads_the_v10_review(self):
        """A v10 line's human decision reads the review made with its own gate prompt, not the v1-v9 one."""
        code, out, _route = self.run_gate(gate.cmd_review, event=JULY)
        self.assertEqual(code, 0, out)
        cid = self.rows("SELECT candidate_id FROM gate_review WHERE verdict='pass' ORDER BY review_id LIMIT 1")[0]['candidate_id']
        conn = store.open_agent_db(self.ctx.agent_db)
        try:
            with store.transaction(conn):
                gate.record_decision(self.ctx, conn, cid, 'pass', note='test')
            row = conn.execute('SELECT decision FROM gate_decision WHERE candidate_id=?', (cid,)).fetchone()
        finally:
            conn.close()
        self.assertEqual(row['decision'], 'pass')

    def test_review_reads_the_generation_context(self):
        code, out, route = self.run_gate(gate.cmd_review, event=JULY)
        self.assertEqual(code, 0, out)
        self.assertEqual(sorted(l for l, _p in route.gate_prompts),
                         [f'gate4.ev.2024-07.summer.{c}' for c in ('cast.01', 'cast.04', 'cast.08')])   # heroine x event
        reviews = self.rows('SELECT r.*, c.context_hash AS gen_ch, c.script_hash AS gen_sh, c.cast_id FROM gate_review r '
                            'JOIN candidate c ON c.candidate_id=r.candidate_id')
        self.assertTrue(reviews)
        self.assertEqual({r['prompt_id'] for r in reviews}, {'manuscript_gate.v7'})   # F176 + the word-choice rule
        self.assertTrue(all(r['context_hash'] == r['gen_ch'] and r['script_hash'] == r['gen_sh'] for r in reviews))
        # the review prompt carries the same script and the same context blocks the generation read
        prompts = dict(route.gate_prompts)
        for cid in ('cast.01', 'cast.04'):
            gen = self.gen_prompts[f'line.ev.2024-07.summer.{cid}']
            rev = prompts[f'gate4.ev.2024-07.summer.{cid}']
            self.assertEqual(gen.split('## 6 대본\n', 1)[1].split('## 7 요청', 1)[0].strip(),
                             rev.split('## 6 대본\n', 1)[1].split('## emotionCells', 1)[0].strip())
            self.assertEqual(gen.split('## 3 관계\n', 1)[1].split('## 6 대본', 1)[0],
                             rev.split('## 3 관계\n', 1)[1].split('## 6 대본', 1)[0])
        items = _candidates(prompts['gate4.ev.2024-07.summer.cast.04'])
        self.assertTrue(all(i['relationRead'] for i in items))
        self.assertIn('silence', {i['form'] for i in items})              # the form the writer named
        self.assertTrue(any(i['replacesText'] for i in items if i['unitKind'] == 'reaction'))   # all-cells: filled
        # the status of a v10 candidate is computed from its v4 reviews
        conn = store.open_agent_db(self.ctx.agent_db)
        try:
            cand = conn.execute('SELECT * FROM candidate WHERE rule_delta=0 LIMIT 1').fetchone()
            self.assertEqual(gate.current_review_prompt(conn, cand), 'manuscript_gate.v7')
            self.assertEqual(gate.review_state(conn, cand)['status'], 'pass')
        finally:
            conn.close()
        # again: nothing to do (cached on this route and prompt)
        code, out, route = self.run_gate(gate.cmd_review, event=JULY)
        self.assertEqual((code, route.gate_prompts), (0, []))

    def test_changed_context_holds_the_gate(self):
        forms = linegen.REACTION_FORMS + [{'id': 'new_form', 'ko': '새 형태', 'source': 'test'}]
        with mock.patch.object(linegen, 'REACTION_FORMS', forms):
            code, out, route = self.run_gate(gate.cmd_review, event=JULY)
            self.assertEqual(code, 1, out)
            self.assertEqual(route.gate_prompts, [])
            self.assertIn('GATE_HOLD p3.common.m07 cast.01 CONTEXT_MISMATCH', out)
            got, out, route = self.run_gate(gate.read_candidates, event=JULY, unit='candidate')
            self.assertEqual((got['runs'], route.gate_prompts), (0, []))
            self.assertIn('READ_HOLD', out)
        self.assertEqual(self.rows('SELECT count(*) AS n FROM gate_review')[0]['n'], 0)

    def test_script_change_is_flagged_not_held(self):
        conn = store.open_agent_db(self.ctx.agent_db)
        try:
            first = conn.execute("SELECT * FROM candidate WHERE cast_id='cast.01' AND unit_kind='reaction' AND "
                                 "variant_key='' ORDER BY candidate_id LIMIT 1").fetchone()
            with store.transaction(conn):        # a human edit of 새얀's line: 루아's and 나츠's scripts change
                conn.execute("UPDATE candidate SET edited_lines_json=?, edited_voice_status='pass' WHERE candidate_id=?",
                             (canonical({'casual': '다르게 고친 새얀의 줄.'}), first['candidate_id']))
        finally:
            conn.close()
        code, out, route = self.run_gate(gate.cmd_review, event=JULY)
        self.assertEqual(code, 0, out)
        prompts = dict(route.gate_prompts)
        self.assertIn('새얀: 다르게 고친 새얀의 줄.', prompts['gate4.ev.2024-07.summer.cast.04'])
        rows = self.rows('SELECT c.cast_id, r.script_hash, c.script_hash AS gen_sh, r.context_hash, '
                         'c.context_hash AS gen_ch FROM gate_review r JOIN candidate c USING (candidate_id)')
        by = {}
        for r in rows:
            by.setdefault(r['cast_id'], set()).add(r['script_hash'] == r['gen_sh'])
        self.assertEqual(by['cast.01'], {True})            # nobody before her
        self.assertEqual(by['cast.04'], {False})           # 대본 바뀜: reviewed anyway
        self.assertTrue(all(r['context_hash'] == r['gen_ch'] for r in rows))
        items = [i for i in gate.queue(self.ctx) if i['castID'] == 'cast.04']
        self.assertTrue(items)
        self.assertTrue(all(i['scriptHash'] != i['currentScriptHash'] for i in items))
        it = items[0]
        self.assertTrue({'unitKind', 'slot', 'variantKey', 'relationRead', 'form', 'auto', 'lines'} <= set(it))

    def test_reading_units(self):
        """F176: review v6 is the editor for v10 lines, so the heroine x event reading is not run; reading one disputed
        line (`unit` candidate) still works and its reading is the current one."""
        ids = [r['candidate_id'] for r in self.rows("SELECT candidate_id FROM candidate WHERE cast_id='cast.04' AND "
                                                     "unit_kind='reaction' ORDER BY candidate_id")]
        self.assertGreater(len(ids), 1)
        got, out, route = self.run_gate(gate.read_candidates, ids=ids)
        self.assertEqual((got['runs'], len(route.gate_prompts)), (0, 0), out)
        self.assertIn('READ_SKIPPED', out)
        got2, out2, route2 = self.run_gate(gate.read_candidates, ids=ids[:1], unit='candidate',
                                           route=GateRoute(self.ctx.runs_dir, revise_ids=ids[:1]))
        self.assertEqual((got2['runs'], got2['failures']), (1, 0), out2)            # one disputed line, read again
        rows = self.rows('SELECT r.*, c.context_hash AS gen_ch FROM gate_reading r JOIN candidate c USING (candidate_id)')
        self.assertEqual(sorted({(r['read_unit'], r['prompt_id']) for r in rows}), [('candidate', 'editor_reading.v8')])
        self.assertTrue(all(r['context_hash'] == r['gen_ch'] for r in rows))
        revised = [r for r in rows if r['verdict'] == 'revise']
        self.assertEqual(len(revised), 1)
        self.assertIn(revised[0]['revision_check'], ('pass', 'warn', 'fail'))
        conn = store.open_agent_db(self.ctx.agent_db)
        try:
            cand = conn.execute('SELECT * FROM candidate WHERE candidate_id=?', (ids[0],)).fetchone()
            self.assertEqual(gate._latest_reading(conn, ids[0], gate.lines_sha(gate.effective_lines(cand)),
                                                  current=True)['read_unit'], 'candidate')
        finally:
            conn.close()

    def test_reply_checks(self):
        packet = {'eventID': JULY, 'castID': 'cast.01',
                  'candidates': [{'lineID': 'cand.1', 'candidateID': 1, 'lines': {'casual': '응.'}},
                                 {'lineID': 'cand.2', 'candidateID': 2, 'lines': {'casual': '그래.'}}]}
        good = {'outputSchemaVersion': 6, 'kind': 'manuscript_gate', 'packetHash': 'h', 'eventID': JULY,
                'castID': 'cast.01', 'flowNote': '이어진다.', 'emotions': [],
                'flags': [{'lineID': 'cand.1', 'axis': 'relation', 'fit': 'weak', 'reason': '조금 멀다.'}],
                'verdicts': [{'lineID': 'cand.1', 'verdict': 'pass', 'score': 3, 'note': '약함.', 'revision': {'casual': '응, 그래.'}},
                             {'lineID': 'cand.2', 'verdict': 'pass', 'score': 4, 'note': '좋음.', 'revision': None}]}
        gatectx.validate_review(json.dumps(good), packet, 'h')
        for bad in (dict(good, castID='cast.04'), dict(good, outputSchemaVersion=2),
                    dict(good, flags=[dict(good['flags'][0], axis='taste')]),
                    dict(good, flags=[dict(good['flags'][0], fit='misfit')])):       # misfit but verdict pass
            with self.assertRaises(FormatError):
                gatectx.validate_review(json.dumps(bad), packet, 'h')
        reading = {'outputSchemaVersion': 8, 'kind': 'editor_reading', 'packetHash': 'h',
                   'readings': [{'candidateID': 1, 'reading': '좋다.', 'verdict': 'pass', 'revision': None},
                                {'candidateID': 2, 'reading': '다듬는다.', 'verdict': 'revise',
                                 'revision': {'casual': '그래, 좋아.'}}]}
        got = gatectx.validate_reading(json.dumps(reading), packet, 'h')
        self.assertEqual(got[2]['revision'], {'casual': '그래, 좋아.'})
        # a short line before the object is read like a generation reply (seen live: 새얀's heroine x event reading)
        got = gatectx.validate_reading('후보를 맞춰 본 뒤 고치겠습니다.' + json.dumps(reading, ensure_ascii=False), packet, 'h')
        self.assertEqual(sorted(got), [1, 2])
        gatectx.validate_review('검토합니다.' + json.dumps(good, ensure_ascii=False), packet, 'h')
        for bad in (dict(reading, readings=reading['readings'][::-1]),
                    dict(reading, readings=[reading['readings'][0],
                                            dict(reading['readings'][1], revision={'polite': '네.'})]),
                    dict(reading, readings=[reading['readings'][0],
                                            dict(reading['readings'][1], revision={'casual': '그래.'})])):
            with self.assertRaises(FormatError):
                gatectx.validate_reading(json.dumps(bad), packet, 'h')

    def test_prompts_keep_the_v3_and_v7_wording(self):
        """v4 and v8 change the context, not the guidance (README 10): every line of v3's axes and score criteria that
        does not name the old packet stays word for word in v4, and v7's check items and verdict lines stay in v8."""
        prompts = ROOT / 'db/prompts'
        v3 = (prompts / 'manuscript_gate.v3.md').read_text(encoding='utf-8')
        v4 = (prompts / 'manuscript_gate.v4.md').read_text(encoding='utf-8')
        kept = ['- natural: the Korean does not read naturally as speech.',
                'ruleDelta +5: the line reads as genuinely pleased or warm',
                'A line that names the feeling outright (속상해요, 아파요, 서운해요, 실망했어요 and the like) is at least `weak`',
                'A bare acceptance (agreeing, "okay then", doing as told, with no sign of hurt) is `misfit`',
                'Use fit "misfit" for a clear contradiction', 'A candidate with any `weak` flag scores 3 or lower']
        for line in kept:
            self.assertIn(line.split('ruleDelta +5: ')[-1], v3)
            self.assertIn(line.split('ruleDelta +5: ')[-1], v4)
        self.assertIn('in one of the reaction forms of block 1, not by naming the feeling', v4)   # the -5 list
        v5 = (prompts / 'manuscript_gate.v5.md').read_text(encoding='utf-8')    # F175: v4 + emotion verdicts only
        for line in kept:
            self.assertIn(line.split('ruleDelta +5: ')[-1], v5)
        self.assertIn('in one of the reaction forms of block 1, not by naming the feeling', v5)
        self.assertIn('## emotionCells', v5)
        self.assertNotIn('(hesitation, pulling back, a small push-back, a changed plan, going quiet)', v4)
        v7 = (prompts / 'editor_reading.v7.md').read_text(encoding='utf-8')
        v8 = (prompts / 'editor_reading.v8.md').read_text(encoding='utf-8')
        for line in v7.splitlines():
            if line.startswith(('1. 흐름', '2. 동사와 어휘', '- pass:', '- reject:')):
                self.assertIn(line, v8)
        self.assertNotIn('weaken', v8)

    def test_backfill_of_an_older_queue(self):
        conn = store.open_agent_db(self.ctx.agent_db)
        try:
            want = {r['candidate_id']: (r['context_hash'], r['script_hash'])
                    for r in conn.execute('SELECT * FROM candidate')}
            self.assertTrue(all(all(v) for v in want.values()))
            conn.execute('UPDATE candidate SET context_hash=NULL, script_hash=NULL')
            conn.commit()
        finally:
            conn.close()
        import sqlite3
        raw = sqlite3.connect(str(self.ctx.agent_db))          # a queue from before the columns
        raw.execute('ALTER TABLE candidate DROP COLUMN context_hash')
        raw.execute('ALTER TABLE candidate DROP COLUMN script_hash')
        raw.commit()
        raw.close()
        conn = store.open_agent_db(self.ctx.agent_db)
        try:
            got = {r['candidate_id']: (r['context_hash'], r['script_hash'])
                   for r in conn.execute('SELECT * FROM candidate')}
        finally:
            conn.close()
        self.assertEqual(got, want)


if __name__ == '__main__':
    unittest.main()

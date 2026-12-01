#!/usr/bin/env python3
"""Manuscript review gate (2026-11-28): relation source, packet base tier, gate output parser, decision and
promotion into the manuscript under a DB-06 job (rollback, revert, verify), collab locking, site guard and the
collab pull path for review decisions. Offline: reviewer answers here are synthetic test fixtures.

Run: python3 db/tests/test_review_gate.py

F127 (two reviewers): a -5 candidate (here Lua's option a) is auto pass only when both the Grok and the Claude route
passed; `review_state` computes that in one place and list/export/decide/promote/verify read it.
"""
import contextlib, io, json, pathlib, shutil, sys, tempfile, unittest, uuid


def mark_read(agent_db):
    """Editor reading (Founder 2026-11-28): a current pass reading for every candidate, so the site export carries
    them. The reading row is written directly; the model step itself is covered by test_gate_reading."""
    from db.tools.agentq import gate, store
    conn = store.open_agent_db(agent_db)
    try:
        gate.ensure_tables(conn)
        with store.transaction(conn):
            for c in conn.execute("SELECT * FROM candidate WHERE review_status IN ('pending','approved')").fetchall():
                conn.execute('INSERT OR REPLACE INTO gate_reading (candidate_id, lines_sha256, provider, model, effort, '
                             'prompt_id, run_id, input_hash, output_sha256, reported_model, verdict, reading, '
                             'revision_json, revision_check, read_at, rules_hash) '
                             'VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                             (c['candidate_id'], gate.lines_sha(gate.effective_lines(c)), 'grok', 'grok-4.6', 'xhigh',
                              gate.DEFAULT_READING_PROMPT, 'test-read', 'test-read', 'test-read', None, 'pass',
                              'test reading', None, None, '2026-11-28T00:00:00Z', None))
    finally:
        conn.close()

TESTS = pathlib.Path(__file__).resolve().parent
REPO = TESTS.parent.parent
sys.path.insert(0, str(TESTS))
sys.path.insert(0, str(REPO))
import test_generation_pipeline as gp  # noqa: E402  (Env, canned helpers, CLI)
import test_local_edit as LOCAL  # noqa: E402  (edit entries with the action statement)

EVENT, BEAT, LUA, SAEYAN = gp.EVENT, gp.BEAT, gp.LUA, gp.SAEYAN
OPTS = gp.OPTS
LUA_LINES = {OPTS[0]: {'casual': '응, 상자부터 하자. 장식은 내가 따로 모아 둘게.',
                       'polite': '네, 상자부터 해요. 장식은 제가 따로 모아 둘게요.'},
             OPTS[1]: {'casual': '고마워. 이 장식, 같이 살려 보자.', 'polite': '고마워요. 이 장식, 같이 살려 봐요.'},
             OPTS[2]: {'casual': '응, 다녀와. 여기는 내가 볼게.', 'polite': '네, 다녀와요. 여기는 제가 볼게요.'}}
LINES_FILE = 'ev.2024-05.festival.json'
CLAUDE_ROUTE = 'claude:claude-opus-5-5:xhigh'


def fake_reviewer(verdicts, by_provider=None):
    """Replace runner.run with a synthetic reviewer: verdicts {candidateID: (verdict, score)}; `by_provider`
    {'claude': {...}} overrides them for one route family. `run.calls` lists (provider, candidate IDs) per run."""
    runner = gp.sub('runner')
    calls = []

    def run(prompt_text, key, label, execution, repo_root, runs_dir, canned=None, record_dir=None, timeout=None,
            meta=None):
        run_id = str(uuid.uuid4())
        d = pathlib.Path(runs_dir) / run_id
        d.mkdir(parents=True)
        ids = meta['candidateIDs']
        calls.append((execution['provider'], list(ids)))
        here = (by_provider or {}).get(execution['provider'], verdicts)
        design = gp.sub('gate').DESIGN_EVENT[meta['eventID']]
        flags = [{'lineID': f'cand.{i}', 'axis': 'tone', 'fit': 'misfit', 'reason': '점수와 어조가 반대다.'}
                 for i in ids if here.get(i, ('pass', 4))[0] == 'fail']
        out = {'outputSchemaVersion': 2, 'kind': 'manuscript_gate', 'packetHash': key, 'eventID': design,
               'flowNote': '흐름은 이어진다.', 'flags': flags,
               'verdicts': [{'lineID': f'cand.{i}', 'verdict': here.get(i, ('pass', 4))[0],
                             'score': here.get(i, ('pass', 4))[1], 'note': '시험용 판정.'} for i in ids]}
        body = json.dumps(out, ensure_ascii=False)
        event = {'type': 'result', 'result': body} if execution['provider'] == 'claude' else {'type': 'text', 'data': body}
        (d / 'events.jsonl').write_text(json.dumps(event, ensure_ascii=False) + '\n', encoding='utf-8')
        receipt = {'run_id': run_id, 'provider': execution['provider'], 'model': execution['model'],
                   'effort': execution['effort'], 'status': 'provider_completed', 'exit_code': 0,
                   'reported_model_ids': ['synthetic'], 'elapsed_seconds': 0.1}
        (d / 'receipt.json').write_text(json.dumps(receipt), encoding='utf-8')
        return run_id, receipt
    run.calls = calls
    return runner, run


class GateEnv(gp.Env):
    def __init__(self, root):
        super().__init__(root)
        # self.lines: the sibling manuscript copy (the gate's promotion target), authored lines only (Env makes it)


class RelationSource(unittest.TestCase):
    def test_check_agrees(self):
        from db.tools.voice import relations
        self.assertEqual(relations.check(), [])

    def test_timeline(self):
        from db.tools.voice import relations
        self.assertEqual(relations.spec('cast.04', '2024-03', False)['baseTier'], 'polite')
        self.assertEqual(relations.spec('cast.04', '2024-05', False)['baseTier'], 'casual')
        self.assertEqual(relations.spec('cast.04', '2024-05', False)['relation'], 'senior')
        self.assertEqual(relations.spec('cast.08', '2024-03', True)['baseTier'], 'polite')
        self.assertEqual(relations.spec('cast.01', '2024-03', False)['baseTier'], 'casual')
        self.assertEqual(relations.order_tiers(['polite', 'casual'], 'casual'), ['casual', 'polite'])
        with self.assertRaises(relations.RelationGap):
            relations.spec('cast.99', '2024-05', False)

    def test_seed_mirror_mismatch_is_reported(self):
        from db.tools.voice import relations
        data = json.loads(relations.PATH.read_text(encoding='utf-8'))
        data['casts'][1]['relation'] = 'peer'
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / 'relations.json'
            path.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
            problems = relations.check(path)
        self.assertTrue(any('seed cast.relation senior != relation source peer' in p for p in problems), problems)


class PacketRelation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.env = gp.Env(cls.tmp.name)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_lua_may_base_is_casual(self):
        pkt = self.env.packet_doc(LUA)['bundle']['packet']
        self.assertEqual(pkt['speechTiers'], ['casual', 'polite'])
        rel = pkt['sceneContext']['relation']
        self.assertEqual((rel['relation'], rel['baseTier'], rel['beforeFirstMeeting']), ('senior', 'casual', False))

    def test_natsu_march_before_meeting(self):
        code, out, err = self.env.run('generate', '--event', 'p3.common.m03', '--cast', 'cast.08', '--beats',
                                      'p3.common.m03.b4', '--stage-ranges', str(self.env.ranges), '--dry-run')
        self.assertEqual(code, 0, err)
        doc = json.loads((self.env.agent_db.parent / 'packets/p3.common.m03.b4.cast.08/packet.json').read_text())
        rel = doc['bundle']['packet']['sceneContext']['relation']
        self.assertEqual((rel['baseTier'], rel['beforeFirstMeeting']), ('polite', True))
        self.assertEqual(doc['bundle']['packet']['speechTiers'], ['polite'])


class GateOutput(unittest.TestCase):
    PACKET = {'eventID': 'ev.2024-05.festival', 'candidates': [{'lineID': 'cand.1'}, {'lineID': 'cand.2'}]}

    def out(self, **over):
        obj = {'outputSchemaVersion': 2, 'kind': 'manuscript_gate', 'packetHash': 'h', 'eventID': 'ev.2024-05.festival',
               'flowNote': '이어진다.', 'flags': [{'lineID': 'cand.2', 'axis': 'speech', 'fit': 'misfit', 'reason': '반말.'}],
               'verdicts': [{'lineID': 'cand.1', 'verdict': 'pass', 'score': 4, 'note': '좋다.'},
                            {'lineID': 'cand.2', 'verdict': 'fail', 'score': 2, 'note': '말투.'}]}
        obj.update(over)
        return json.dumps(obj, ensure_ascii=False)

    def test_valid(self):
        lr = gp.sub('linereview')
        obj = lr.validate_review(self.out(), self.PACKET, 'h', kind=lr.GATE_KIND)
        self.assertEqual(len(obj['verdicts']), 2)

    def test_verdict_must_match_misfit(self):
        lr = gp.sub('linereview')
        bad = self.out(verdicts=[{'lineID': 'cand.1', 'verdict': 'pass', 'score': 4, 'note': '좋다.'},
                                 {'lineID': 'cand.2', 'verdict': 'pass', 'score': 3, 'note': '음.'}])
        with self.assertRaises(gp.fx.FormatError if hasattr(gp.fx, 'FormatError') else Exception) as cm:
            lr.validate_review(bad, self.PACKET, 'h', kind=lr.GATE_KIND)
        self.assertEqual(getattr(cm.exception, 'code', None), 'L011')

    def test_missing_verdict_and_unknown_id(self):
        lr = gp.sub('linereview')
        with self.assertRaises(Exception) as cm:
            lr.validate_review(self.out(verdicts=[{'lineID': 'cand.1', 'verdict': 'pass', 'score': 4, 'note': 'x'}],
                                        flags=[]), self.PACKET, 'h', kind=lr.GATE_KIND)
        self.assertEqual(getattr(cm.exception, 'code', None), 'L011')
        with self.assertRaises(Exception) as cm:
            lr.validate_review(self.out(flags=[{'lineID': 'p3.x', 'axis': 'tone', 'fit': 'weak', 'reason': 'x'}]),
                               self.PACKET, 'h', kind=lr.GATE_KIND)
        self.assertEqual(getattr(cm.exception, 'code', None), 'L007')

    def test_line_review_v1_unchanged(self):
        lr = gp.sub('linereview')
        packet = {'eventID': 'ev', 'lines': [{'lineID': 'l1'}]}
        text = json.dumps({'outputSchemaVersion': 1, 'kind': 'line_review', 'packetHash': 'h', 'eventID': 'ev',
                           'flowNote': '흐름.', 'flags': []})
        self.assertEqual(lr.validate_review(text, packet, 'h')['flags'], [])


class Promotion(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = GateEnv(self.tmp.name)
        self.env.can(LUA, LUA_LINES)
        code, out, err = self.env.generate(LUA, extra=('--canned', str(self.env.canned)))
        self.assertEqual(code, 0, err + out)
        self.runner, fake = fake_reviewer({2: ('fail', 2)})
        self.saved = self.runner.run
        self.runner.run = fake
        self.manuscript = (self.env.lines / LINES_FILE).read_bytes()

    def tearDown(self):
        self.runner.run = self.saved
        self.tmp.cleanup()

    def review(self):
        code, out, err = self.env.run('gate', 'review')
        self.assertEqual(code, 0, err + out)
        return out

    def second_review(self):
        """The Claude route for the -5 candidate (candidate 1) that waits for it."""
        code, out, err = self.env.run('--route', CLAUDE_ROUTE, 'gate', 'review', '--needs-second')
        self.assertEqual(code, 0, err + out)
        return out

    def test_review_decide_promote_verify_revert(self):
        out = self.review()
        self.assertIn('GATE_REVIEW 1 model=pass auto=pass', out)
        self.assertIn('GATE_REVIEW 2 model=fail auto=fail', out)
        self.second_review()                                            # candidate 1 is -5: both routes
        code, out, err = self.env.run('gate', 'decide', '1', 'pass')
        self.assertEqual(code, 0, err)
        code, out, err = self.env.run('gate', 'promote', '1')          # preview writes nothing
        self.assertEqual(code, 0, err)
        self.assertIn('PROMOTE_PREVIEW 1 replace', out)
        self.assertEqual((self.env.lines / LINES_FILE).read_bytes(), self.manuscript)
        code, out, err = self.env.run('gate', 'promote', '1', '--write-manuscript')
        self.assertEqual(code, 0, err + out)
        self.assertIn('PROMOTED 1', out)
        doc = json.loads((self.env.lines / LINES_FILE).read_text(encoding='utf-8'))
        opt = next(s for s in doc['scenes'] if s['sceneID'] == 'm05.b3')['options'][0]
        item = next(r for r in opt['reactions'] if r['speaker'] == 'lua')
        self.assertEqual(item['text'], LUA_LINES[OPTS[0]]['casual'])            # register (relation base) = casual
        self.assertEqual(item['generated']['tiers'], {'polite': LUA_LINES[OPTS[0]]['polite']})
        self.assertEqual(item['generated']['decision'], 'pass')
        self.assertIsNotNone(item['generated']['replaced'])
        seed = {json.loads(l)['line_id']: json.loads(l) for l in (self.env.seed / 'event_line.jsonl').read_text().splitlines()}
        row = seed[f'{OPTS[0]}.line.003']
        self.assertEqual((row['speaker_id'], row['text'], row['base_tier']), ('lua', item['text'], 'casual'))
        variants = [json.loads(l) for l in (self.env.seed / 'line_variant.jsonl').read_text().splitlines()]
        self.assertIn({'line_id': f'{OPTS[0]}.line.003', 'speech_tier': 'polite', 'text': LUA_LINES[OPTS[0]]['polite'],
                       'text_key': f'{OPTS[0]}.line.003'}, variants)
        code, out, err = self.env.run('review', 'verify')
        self.assertEqual((code, out), (0, 'OK\n'), err)
        before = {p.name: p.read_bytes() for p in self.env.seed.glob('*.jsonl')}
        from db.tools.eventsys import scene_seed
        scene_seed.build(seed_dir=self.env.seed, overrides_path=self.env.overrides, lines_dir=self.env.lines)
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.env.seed.glob('*.jsonl')})   # manuscript alone
        code, out, err = self.env.run('gate', 'revert', '1', '--write-manuscript')
        self.assertEqual(code, 0, err + out)
        self.assertEqual((self.env.lines / LINES_FILE).read_bytes(), self.manuscript)
        code, out, err = self.env.run('review', 'verify')
        self.assertEqual((code, out), (0, 'OK\n'), err)

    def test_auto_fail_needs_over_auto(self):
        self.review()
        self.env.run('gate', 'decide', '2', 'pass')
        code, out, err = self.env.run('gate', 'promote', '2')
        self.assertEqual(code, 1)
        self.assertIn('G042', err)
        self.env.run('gate', 'decide', '2', 'pass', '--over-auto', '--note', 'Founder keeps it')
        code, out, err = self.env.run('gate', 'promote', '2')
        self.assertEqual(code, 0, err)

    def test_edit_pass_and_crash_rollback(self):
        self.review()
        code, out, err = self.env.run('gate', 'decide', '3', 'edit-pass', '--tier', 'casual', '--text',
                                      '다녀와. 장식은 여기 상자 옆에 모아 둘게.')
        self.assertEqual(code, 1)                      # one tier edited: the tiers no longer say the same thing
        self.assertIn('G034', err)
        code, out, err = self.env.run('gate', 'decide', '3', 'edit-pass', '--tier', 'casual', '--text',
                                      '다녀와. 장식은 여기 상자 옆에 모아 둘게.', '--tier', 'polite', '--text',
                                      '다녀와요. 장식은 여기 상자 옆에 모아 둘게요.')
        self.assertEqual(code, 0, err)
        seed_before = {p.name: p.read_bytes() for p in self.env.seed.glob('*.jsonl')}
        code, out, err = self.env.run('gate', 'promote', '3', '--write-manuscript', inject_fail='job_before_queue_commit')
        self.assertEqual(code, 1)
        self.assertIn('J900', err)
        self.assertNotEqual((self.env.lines / LINES_FILE).read_bytes(), self.manuscript)   # files written, queue not
        code, out, err = self.env.run('review', 'recover')
        self.assertEqual(code, 0, err)
        self.assertEqual((self.env.lines / LINES_FILE).read_bytes(), self.manuscript)
        self.assertEqual(seed_before, {p.name: p.read_bytes() for p in self.env.seed.glob('*.jsonl')})
        code, out, err = self.env.run('gate', 'promote', '3', '--write-manuscript')
        self.assertEqual(code, 0, err + out)
        doc = json.loads((self.env.lines / LINES_FILE).read_text(encoding='utf-8'))
        opt = next(s for s in doc['scenes'] if s['sceneID'] == 'm05.b3')['options'][2]
        self.assertEqual(next(r for r in opt['reactions'] if r['speaker'] == 'lua')['text'], '다녀와. 장식은 여기 상자 옆에 모아 둘게.')
        code, out, err = self.env.run('review', 'verify')
        self.assertEqual((code, out), (0, 'OK\n'), err)

    def test_override_row_moves_into_manuscript(self):
        code, out, err = self.env.run('review', 'approve', '1', '--write-seed')
        self.assertEqual(code, 0, err + out)
        self.assertTrue(self.env.overrides.read_text().strip())
        self.review()
        self.second_review()
        self.env.run('gate', 'decide', '1', 'pass')
        code, out, err = self.env.run('gate', 'promote', '1', '--write-manuscript')
        self.assertEqual(code, 0, err + out)
        self.assertEqual(self.env.overrides.read_text(), '')          # one writer per slot: moved, not copied
        code, out, err = self.env.run('review', 'verify')
        self.assertEqual((code, out), (0, 'OK\n'), err)

    def test_withdraw_makes_a_reject_of_an_approved_line_take_effect(self):
        """Founder 2026-11-28 (#1): a line approved before the gate is live through the override source, and a reject
        decision alone leaves it there (the candidate stays approved). Withdraw removes the row and rejects it."""
        code, out, err = self.env.run('review', 'approve', '1', '--write-seed')
        self.assertEqual(code, 0, err + out)
        self.review()
        code, out, err = self.env.run('gate', 'decide', '1', 'reject', '--note', 'Founder chat review')
        self.assertEqual(code, 0, err + out)
        self.assertTrue(self.env.overrides.read_text().strip())              # still live after the decision
        before = self.env.overrides.read_text()
        code, out, err = self.env.run('gate', 'withdraw', '1')              # preview: writes nothing
        self.assertEqual(code, 0, err + out)
        self.assertIn('WITHDRAW_PREVIEW 1 override row removed', out)
        self.assertEqual(self.env.overrides.read_text(), before)
        code, out, err = self.env.run('gate', 'withdraw', '1', '--write-manuscript')
        self.assertEqual(code, 0, err + out)
        self.assertIn('WITHDRAWN 1', out)
        self.assertEqual(self.env.overrides.read_text(), '')
        conn = self.env.conn()
        self.assertEqual(conn.execute('SELECT review_status FROM candidate WHERE candidate_id=1').fetchone()[0], 'rejected')
        conn.close()
        code, out, err = self.env.run('review', 'verify')
        self.assertEqual((code, out), (0, 'OK\n'), err)
        code, out, err = self.env.run('gate', 'withdraw', '1')              # nothing left to withdraw for it
        self.assertEqual(code, 1)
        self.assertIn('G070', err)

    def test_withdraw_refuses_a_candidate_without_a_reject_decision(self):
        self.review()
        code, out, err = self.env.run('gate', 'withdraw', '2')
        self.assertEqual(code, 1)
        self.assertIn('G070', err)

    def test_export_queue(self):
        self.review()
        mark_read(self.env.agent_db)
        out = pathlib.Path(self.tmp.name) / 'queue.json'
        code, _o, err = self.env.run('gate', 'export', '--out', str(out))
        self.assertEqual(code, 0, err)
        items = json.loads(out.read_text(encoding='utf-8'))['items']
        self.assertEqual([i['candidateID'] for i in items], [1, 2, 3])
        first = items[0]
        self.assertEqual((first['relationKo'], first['lines'][0]['tier'], first['ruleDelta']), ('선배', 'casual', first['ruleDelta']))
        self.assertTrue(first['manuscriptText'])
        # Generation frame PR 7: the cell and its variant key travel to the site, which reads them as the F134
        # relationship name; relationRead / scriptHash stay None until generation PR 4-5 store them.
        self.assertEqual({k: first[k] for k in ('unitKind', 'variantKey', 'relationRead', 'scriptHash')},
                         {'unitKind': 'reaction', 'variantKey': '', 'relationRead': None, 'scriptHash': None})
        self.assertTrue(first['slot'].endswith('.' + first['optionKey']))
        self.assertTrue(first['stages'] and all(s in (0, 20, 40, 60, 80) for s in first['stages']))
        from db.tools.collab import site
        from db.tools.collab.site_guard import _walk
        shown = site.review_items(out)
        self.assertTrue(shown[0]['variantKo'].startswith('관계: '))
        errors = []
        _walk({'review': shown}, 'root', 'site', errors)
        self.assertEqual(errors, [])


class TwoRouteReview(unittest.TestCase):
    """F127: a -5 candidate (Lua option a = candidate 1) is auto pass only when the Grok and the Claude route both
    passed; candidates 2 and 3 (rule 0) keep the single latest review. Reviewer answers are synthetic."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = GateEnv(self.tmp.name)
        self.env.can(LUA, LUA_LINES)
        code, out, err = self.env.generate(LUA, extra=('--canned', str(self.env.canned)))
        self.assertEqual(code, 0, err + out)
        self.runner = gp.sub('runner')
        self.saved = self.runner.run
        self.use({})
        self.manuscript = (self.env.lines / LINES_FILE).read_bytes()

    def tearDown(self):
        self.runner.run = self.saved
        self.tmp.cleanup()

    def use(self, verdicts, by_provider=None):
        _runner, self.fake = fake_reviewer(verdicts, by_provider)
        self.runner.run = self.fake

    def gate(self, *args, route=None):
        return self.env.run(*(['--route', route] if route else []), 'gate', *args)

    def grok(self):
        code, out, err = self.gate('review')
        self.assertEqual(code, 0, err + out)
        return out

    def claude(self, *extra):
        code, out, err = self.gate('review', '--needs-second', *extra, route=CLAUDE_ROUTE)
        self.assertEqual(code, 0, err + out)
        return out

    def auto(self):
        """{candidate ID: auto column of `gate list`}."""
        code, out, err = self.gate('list')
        self.assertEqual(code, 0, err)
        return {int(line.split('\t')[0]): line.split('\t')[5] for line in out.splitlines()}

    def ctx(self):
        package = gp.CLI._package()
        return package._ctx_from_args(package._build_parser().parse_args(self.env.argv('gate', 'list')))

    def test_minus5_waits_for_the_second_route_everywhere(self):
        out = self.grok()
        self.assertRegex(out, r'GATE_REVIEW 1 model=pass auto=pass .* status=needs_second_review')
        self.assertRegex(out, r'GATE_REVIEW 2 model=pass auto=pass .* status=pass')       # rule 0: one route is enough
        self.assertRegex(out, r'GATE_REVIEW 3 model=pass auto=fail .* status=fail')       # its voice check fails
        self.assertEqual(self.auto(), {1: 'auto=needs_second_review(4)', 2: 'auto=pass(4)', 3: 'auto=fail(4)'})
        queue = pathlib.Path(self.tmp.name) / 'queue.json'
        mark_read(self.ctx().agent_db)
        self.assertEqual(self.gate('export', '--out', str(queue))[0], 0)
        first = json.loads(queue.read_text(encoding='utf-8'))['items'][0]
        self.assertEqual((first['candidateID'], first['auto']['verdict']), (1, 'needs_second_review'))
        self.assertIn('second review missing: claude', first['auto']['reviewer'])
        code, _out, err = self.gate('decide', '1', 'pass')
        self.assertEqual(code, 1)
        self.assertIn('G036', err)
        self.assertIn('needs_second_review', err)
        code, _out, err = self.gate('promote', '1')
        self.assertEqual(code, 1)
        self.assertIn('G040', err)                      # no pass decision could be recorded

    def test_needs_second_runs_exactly_the_waiting_candidates(self):
        self.grok()
        self.assertEqual(self.fake.calls, [('grok', [1, 2, 3])])
        code, out, err = self.gate('review', '--needs-second')       # default route is Grok: nothing waits for Grok
        self.assertEqual(code, 0, err)
        self.assertIn('GATE_NEEDS_SECOND none for route grok/', out)
        self.assertIn('wait for claude', out)
        self.assertEqual(len(self.fake.calls), 1)
        out = self.claude()
        self.assertEqual(self.fake.calls[1:], [('claude', [1])])      # not 2 or 3: their rule delta is 0
        self.assertRegex(out, r'GATE_REVIEW 1 model=pass auto=pass .* status=pass')
        self.assertEqual(self.auto()[1], 'auto=pass(4)')
        self.assertIn('GATE_NEEDS_SECOND none', self.claude())
        self.assertEqual(len(self.fake.calls), 2)

    def test_both_pass_promotes_records_both_reviews_and_verify_checks_them(self):
        self.grok()
        self.claude()
        self.assertEqual(self.gate('decide', '1', 'pass')[0], 0)
        code, out, err = self.gate('promote', '1', '--write-manuscript')
        self.assertEqual(code, 0, err + out)
        doc = json.loads((self.env.lines / LINES_FILE).read_text(encoding='utf-8'))
        opt = next(s for s in doc['scenes'] if s['sceneID'] == 'm05.b3')['options'][0]
        generated = next(r for r in opt['reactions'] if r['speaker'] == 'lua')['generated']
        self.assertIn('grok/', generated['reviewedBy'])
        self.assertIn('claude/', generated['reviewedBy'])
        self.assertEqual((generated['reviewVerdict'], generated['reviewScore']), ('pass', 4))
        self.assertEqual(self.env.run('review', 'verify'), (0, 'OK\n', ''))
        conn = self.env.conn()                                       # a promoted -5 line left with one route only
        conn.execute("DELETE FROM gate_review WHERE provider='grok' AND candidate_id=1")
        conn.commit()
        conn.close()
        code, out, err = self.env.run('review', 'verify')
        self.assertEqual(code, 1)
        self.assertIn('MISMATCH promoted_auto_not_pass 1 needs_second_review', out)

    def test_a_failing_second_route_makes_it_fail(self):
        self.use({}, {'claude': {1: ('fail', 2)}})
        self.grok()
        self.claude()
        self.assertEqual(self.auto()[1], 'auto=fail(2)')
        self.assertEqual(self.gate('decide', '1', 'pass')[0], 0)       # a human may still decide; promotion refuses
        code, _out, err = self.gate('promote', '1')
        self.assertEqual(code, 1)
        self.assertIn('G042', err)

    def test_collab_decision_waits_then_goes_stale_with_a_new_review(self):
        gate = gp.sub('gate')
        self.grok()
        ctx = self.ctx()
        waiting = next(i for i in gate.queue(ctx) if i['candidateID'] == 1)
        rows = lambda key: [{'id': 1, 'batch_id': 'b', 'author': '검토자',
                             'new_value': {'candidateID': 1, 'gateKey': key, 'decision': 'pass'}}]
        result = gate.apply_collab(ctx, rows(waiting['gateKey']), accept=True)
        self.assertEqual([r['ok'] for r in result], [False])
        self.assertTrue(result[0]['message'].startswith('G036'), result)
        self.claude()
        ready = next(i for i in gate.queue(ctx) if i['candidateID'] == 1)
        self.assertNotEqual(ready['gateKey'], waiting['gateKey'])
        self.assertTrue(gate.apply_collab(ctx, rows(waiting['gateKey']))[0]['message'].startswith('G060'))
        self.assertTrue(gate.apply_collab(ctx, rows(ready['gateKey']))[0]['message'].startswith('PENDING_CONFIRM'))

    def test_over_auto_overrides_a_missing_second_review_and_reject_needs_none(self):
        self.grok()
        code, _out, err = self.gate('decide', '1', 'pass', '--over-auto', '--note', 'Founder keeps it')
        self.assertEqual(code, 0, err)
        code, out, err = self.gate('promote', '1', '--write-manuscript')
        self.assertEqual(code, 0, err + out)
        self.assertEqual(self.env.run('review', 'verify'), (0, 'OK\n', ''))   # a recorded override, not a mismatch
        code, _out, err = self.gate('decide', '3', 'reject', '--note', 'no thanks')
        self.assertEqual(code, 0, err)

    def test_candidates_that_are_not_minus5_keep_the_latest_single_review(self):
        self.grok()
        self.use({}, {'claude': {2: ('fail', 2)}})
        code, _out, err = self.gate('review', '--ids', '2', route=CLAUDE_ROUTE)
        self.assertEqual(code, 0, err)
        self.assertEqual(self.auto()[2], 'auto=fail(2)')               # the latest review decides, as before F127
        self.assertEqual(self.gate('decide', '2', 'pass')[0], 0)       # no second review is ever asked for


class ReadFlow(unittest.TestCase):
    """gate read end to end with synthetic model answers. The default prompt is editor_reading.v7 (one call per candidate,
    the full revised line of every tier). editor_reading.v3 stays reachable with `--reading-prompt` for the old readings:
    span edits for every tier, each with its action statement build the revision, a tier left out or an over-edit keeps
    the draft with status revise_rejected_overedit, and the kept draft still reaches the site export with the reading's
    note (only while v3 is a current prompt; it is not any more, see test_a_read_reaches_the_site...)."""

    V3 = ('--reading-prompt', 'editor_reading.v3')
    ANSWERS_V5 = {
        1: {'verdict': 'revise', 'reading': '「따로 모아 둘게」가 어색하다. 「따로 챙겨 둘게」로 고친다.',
            'revision': {'casual': '응, 상자부터 하자. 장식은 내가 따로 챙겨 둘게.',
                         'polite': '네, 상자부터 해요. 장식은 제가 따로 챙겨 둘게요.'}},
        2: {'verdict': 'revise', 'reading': '「같이 살려 보자」가 어색하다. 말을 바꿔 다시 쓴다.',
            'revision': {'casual': '고마워. 이 장식, 함께 살려 보자.', 'polite': '고마워요. 이 장식, 함께 살려 봐요.'}},
        3: {'verdict': 'pass', 'reading': '앞 줄에 자연스럽게 이어진다.', 'revision': None},
    }

    ANSWERS = {
        1: {'verdict': 'revise', 'reading': '「따로 모아 둘게」가 어색하다. 같은 뜻으로 「따로 챙겨 둘게」로 고친다.',
            'edits': {'casual': [LOCAL.edit('따로 모아 둘게', '따로 챙겨 둘게')],
                      'polite': [LOCAL.edit('따로 모아 둘게요', '따로 챙겨 둘게요')]}},
        2: {'verdict': 'revise', 'reading': '「같이 살려 보자」가 어색하다.',
            'edits': {'casual': [LOCAL.edit('같이 살려 보자', '함께 살려 보자')]}},      # the polite tier is left out
        3: {'verdict': 'pass', 'reading': '앞 줄에 자연스럽게 이어진다.', 'edits': None},
    }

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = GateEnv(self.tmp.name)
        self.env.can(LUA, LUA_LINES)
        code, out, err = self.env.generate(LUA, extra=('--canned', str(self.env.canned)))
        self.assertEqual(code, 0, err + out)
        self.runner = gp.sub('runner')
        self.saved = self.runner.run
        _runner, review = fake_reviewer({})
        self.reads = []
        self.read_prompts = []

        def run(prompt_text, key, label, execution, repo_root, runs_dir, canned=None, record_dir=None, timeout=None,
                meta=None):
            if meta.get('kind') != 'editor_reading':
                return review(prompt_text, key, label, execution, repo_root, runs_dir, canned, record_dir, timeout, meta)
            cid = meta['candidateID']
            self.reads.append(cid)
            self.read_prompts.append(prompt_text)
            run_id = str(uuid.uuid4())
            d = pathlib.Path(runs_dir) / run_id
            d.mkdir(parents=True)
            v5 = '"outputSchemaVersion": 5' in prompt_text or '"outputSchemaVersion": 7' in prompt_text
            schema = 7 if '"outputSchemaVersion": 7' in prompt_text else 5 if v5 else 3
            body = json.dumps(dict({'outputSchemaVersion': schema, 'kind': 'editor_reading', 'packetHash': key,
                                    'candidateID': cid}, **(self.ANSWERS_V5 if v5 else self.ANSWERS)[cid]),
                              ensure_ascii=False)
            (d / 'events.jsonl').write_text(json.dumps({'type': 'text', 'data': body}, ensure_ascii=False) + '\n',
                                            encoding='utf-8')
            receipt = {'run_id': run_id, 'provider': execution['provider'], 'model': execution['model'],
                       'effort': execution['effort'], 'status': 'provider_completed', 'exit_code': 0,
                       'reported_model_ids': ['synthetic'], 'elapsed_seconds': 0.1}
            (d / 'receipt.json').write_text(json.dumps(receipt), encoding='utf-8')
            return run_id, receipt
        self.runner.run = run

    def tearDown(self):
        self.runner.run = self.saved
        self.tmp.cleanup()

    def rows(self):
        conn = self.env.conn()
        try:
            return {r['candidate_id']: dict(r) for r in conn.execute('SELECT * FROM gate_reading')}
        finally:
            conn.close()

    def test_every_tier_edited_keeps_the_revision_and_a_missing_tier_keeps_the_draft(self):
        code, out, err = self.env.run('gate', 'read', *self.V3)
        self.assertEqual(code, 0, err + out)
        self.assertIn('READ 2 verdict=revise_rejected_overedit', out)
        self.assertIn('tier_missing', out)
        rows = self.rows()
        self.assertEqual({k: r['prompt_id'] for k, r in rows.items()}, {1: 'editor_reading.v3', 2: 'editor_reading.v3',
                                                                        3: 'editor_reading.v3'})
        self.assertEqual(rows[1]['verdict'], 'revise')
        self.assertEqual(json.loads(rows[1]['revision_json']),
                         {'casual': '응, 상자부터 하자. 장식은 내가 따로 챙겨 둘게.',
                          'polite': '네, 상자부터 해요. 장식은 제가 따로 챙겨 둘게요.'})
        self.assertIn(rows[1]['revision_check'], ('pass', 'warn'))
        self.assertEqual((rows[2]['verdict'], rows[2]['revision_json']), ('revise_rejected_overedit', None))
        self.assertEqual({f['code'] for f in json.loads(rows[2]['proposal_json'])['findings']}, {'tier_missing'})
        self.assertEqual((rows[3]['verdict'], rows[3]['proposal_json']), ('pass', None))

    def test_the_reading_prompt_carries_the_pinned_editing_rules(self):
        import hashlib
        source = REPO / 'docs/design/model-context/editing-rules.md'
        self.env.run('gate', 'read', *self.V3)
        self.assertEqual(len(self.read_prompts), 3)
        for text in self.read_prompts:
            self.assertIn('## E3 Never swap one action for another', text)
            self.assertIn(hashlib.sha256(source.read_bytes()).hexdigest(), text)
            self.assertNotIn('{{', text)

    def test_the_default_reading_prompt_reads_no_editing_rules_and_asks_for_full_lines(self):
        code, out, err = self.env.run('gate', 'read')
        self.assertEqual(code, 0, err + out)
        self.assertEqual(len(self.read_prompts), 3)
        for text in self.read_prompts:
            self.assertNotIn('modelContext', text)
            self.assertNotIn('## E3', text)
            self.assertIn('`candidateLines`의 판마다 고친 줄 하나씩', text)      # v7: the v1 wording, a revised line per tier
            self.assertNotIn('{{', text)
        rows = self.rows()
        self.assertEqual({r['prompt_id'] for r in rows.values()}, {'editor_reading.v7'})
        self.assertEqual(json.loads(rows[1]['revision_json']), self.ANSWERS_V5[1]['revision'])
        self.assertIn(rows[1]['revision_check'], ('pass', 'warn'))              # the revision is voice-checked again
        self.assertEqual({r['verdict'] for r in rows.values()}, {'revise', 'pass'})     # no overedit fallback any more

    def test_a_read_is_cached_per_prompt_and_reaches_the_site(self):
        self.env.run('gate', 'read')
        self.assertEqual(sorted(self.reads), [1, 2, 3])
        code, out, err = self.env.run('gate', 'read')
        self.assertEqual(code, 0, err + out)
        self.assertEqual(sorted(self.reads), [1, 2, 3])                      # nothing re-read
        self.assertIn('READ_CACHED 2', out)
        code, out, err = self.env.run('gate', 'review')
        self.assertEqual(code, 0, err + out)
        queue = pathlib.Path(self.tmp.name) / 'queue.json'
        self.assertEqual(self.env.run('gate', 'export', '--out', str(queue))[0], 0)
        items = {i['candidateID']: i for i in json.loads(queue.read_text(encoding='utf-8'))['items']}
        self.assertEqual(sorted(items), [1, 2, 3])
        self.assertEqual(items[2]['reading']['verdict'], 'revise')
        self.assertEqual(set(items[1]['reading']['revision']), {'casual', 'polite'})
        # a span-edit (v3) reading is no longer a current reading: the site shows only v5 readings
        self.env.run('gate', 'read', *self.V3)
        conn = self.env.conn()
        try:
            conn.execute("DELETE FROM gate_reading WHERE prompt_id='editor_reading.v7'")
            conn.commit()
        finally:
            conn.close()
        self.assertEqual(self.env.run('gate', 'export', '--out', str(queue))[0], 0)
        left = json.loads(queue.read_text(encoding='utf-8'))['items']
        self.assertEqual([(i['candidateID'], i['reading']) for i in left], [])


class TrialReplay(unittest.TestCase):
    """The multi-model trial (5 generation routes x 3 packets, 2 reviewer routes) replays offline from the
    recordings and reproduces the committed report data (the shared-queue `prod` rows need a queue copy)."""

    def test_trial_replays_from_recordings(self):
        committed = json.loads((REPO / 'docs/design/voice/reports/generation-trial.json').read_text(encoding='utf-8'))
        with tempfile.TemporaryDirectory() as tmp:
            tmp = pathlib.Path(tmp)
            content = tmp / 'content.db'
            gp.fx.yeardb.build(content, REPO / 'db/seed').close()
            from db.tools.eventsys import ranges
            rng = tmp / 'stage_ranges.jsonl'
            rng.write_text(ranges.render_jsonl(ranges.rows()), encoding='utf-8')
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = gp.CLI.main(['--content-db', str(content), '--runs-dir', str(tmp / 'runs'), '--actor', 'tester',
                                    'trial', '--out-dir', str(tmp / 'q'), '--stage-ranges', str(rng),
                                    '--canned', str(REPO / 'db/tests/fixtures/agentq_canned_trial'),
                                    '--report-dir', str(tmp / 'reports')])
            if 'G001' in err.getvalue():
                # The recordings are keyed by the packet input hash, and that hash covers every voice profile and the
                # scene lines. PR #59 added 13 voice profiles and PR #57/#59 promoted generated lines, so the 2026-11-28
                # recordings no longer match the repository. Same convention as the other recorded-run tests: skip with
                # the hash to re-record (`agentq trial --record`, 31 live runs), never pass silently.
                self.skipTest('trial recordings are stale for the current inputs: ' + err.getvalue().strip().splitlines()[-1][:160])
            self.assertEqual(code, 0, err.getvalue())
            self.assertEqual(out.getvalue().count('mode=canned'), 31)
            got = json.loads((tmp / 'reports/generation-trial.json').read_text(encoding='utf-8'))
        keep = lambda rows: [r for r in rows if r['queue'] != 'prod']
        self.assertEqual(keep(got['generation']), keep(committed['generation']))
        self.assertEqual(keep(got['reviewRuns']), keep(committed['reviewRuns']))


class CollabSide(unittest.TestCase):
    def test_promoted_line_is_locked(self):
        from db.tools.collab import __main__ as core
        doc = json.loads((REPO / 'docs/design/scene-fill/lines' / LINES_FILE).read_text(encoding='utf-8'))
        old = next(s for s in doc['scenes'] if s['sceneID'] == 'm05.b3')
        old['options'][0]['reactions'][1] = {'speaker': 'lua', 'text': '응, 상자부터.', 'generated': {
            'tiers': {'polite': '네, 상자부터요.'}, 'candidateID': 1, 'runID': 'r', 'inputHash': 'h',
            'approvedAt': 't', 'emotionTag': None}}
        present = ['@main', '@a', '@b']
        core.validate_lines(json.loads(json.dumps(old)), old, present)            # unchanged: fine
        edited = json.loads(json.dumps(old))
        edited['options'][0]['reactions'][1]['text'] = '손댄 문장.'
        with self.assertRaises(core.CheckFailure) as cm:
            core.validate_lines(edited, old, present)
        self.assertEqual(cm.exception.code, 'PROMOTED_LINE')
        from db.tools.collab.common import text_rows
        rows = [r for r in text_rows(old) if r['path'].startswith('/options/0/reactions/1')]
        self.assertEqual([(r['path'], r['locked']) for r in rows], [('/options/0/reactions/1/text', True)])

    def test_guard_allows_review_and_rejects_extra_keys(self):
        from db.tools.collab.site_guard import _walk
        item = {'candidateID': 1, 'gateKey': 'k', 'chapter': 'ev.2024-05.festival', 'scene': 'm05.b3', 'optionKey': 'a',
                'optionText': 'x', 'castID': 'cast.04', 'nameKo': '루아', 'manuscriptText': 'y', 'manuscriptTier': 'casual',
                'lines': [{'tier': 'casual', 'tierKo': '반말', 'text': 'z'}], 'ruleDelta': -5, 'ruleTagKo': None,
                'relationKo': '선배', 'speechKo': '기본 반말',
                'auto': {'verdict': 'pass', 'score': 4, 'note': 'n', 'reviewer': 'r', 'flags': []}, 'decision': None}
        errors = []
        _walk({'review': [item]}, 'root', 'site', errors)
        self.assertEqual(errors, [])
        item['auto']['persona'] = 'leak'
        _walk({'review': [item]}, 'root', 'site', errors)
        self.assertEqual(errors, ['site/review/0/auto/persona: forbidden key'])

    def test_pull_lists_review_decisions_until_accepted(self):
        from db.tools.collab import pull

        class Client:
            marks = []

            def mark(self, *a):
                self.marks.append(a)

        class Gate:
            @staticmethod
            def apply_collab(ctx, rows, accept=False):
                return [{'row': r['id'], 'batch': r['batch_id'], 'ok': True, 'applied': accept, 'message': 'm'} for r in rows]

        class Args:
            dry_run = no_apply = reject_failed = False
            accept_reviews = False
        rows = [{'id': 7, 'batch_id': 'b', 'op': 'review.decision', 'author': '검토자', 'note': '원고 검토',
                 'new_value': {'op': 'review.decision', 'candidateID': 1, 'gateKey': 'k', 'decision': 'pass'}}]
        client = Client()
        result = pull.review_batch(rows, Args, client, ctx=object(), gate=Gate)
        self.assertFalse(result['applied'])
        self.assertIn('confirm', result)
        self.assertEqual(client.marks, [])
        Args.accept_reviews = True
        result = pull.review_batch(rows, Args, client, ctx=object(), gate=Gate)
        self.assertTrue(result['applied'])
        self.assertEqual(client.marks, [('collab_changes', 'b', 'delivered', 'gate')])
        mixed = rows + [{'id': 8, 'batch_id': 'b', 'op': 'line.set', 'author': 'x', 'new_value': {}}]
        with self.assertRaises(ValueError):
            pull.review_batch(mixed, Args, client, ctx=object(), gate=Gate)


if __name__ == '__main__':
    unittest.main(verbosity=2)

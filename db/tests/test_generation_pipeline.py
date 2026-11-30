#!/usr/bin/env python3
"""Generation pipeline (2026-11-27): persona digest, rule adapter, packet v3, driver with canned runs,
DB-03 lines-only approval through the override source + seed-scenes, DB-06 job recovery, scene drafts,
and the automated line review. Offline: every model answer here is a synthetic canned fixture.

Run: python3 db/tests/test_generation_pipeline.py
"""
import contextlib, io, json, pathlib, shutil, sqlite3, sys, tempfile, unittest

TESTS = pathlib.Path(__file__).resolve().parent
REPO = TESTS.parent.parent
sys.path.insert(0, str(TESTS))
sys.path.insert(0, str(REPO))
import agentq_fixture as fx  # noqa: E402  (loads the agentq CLI package and yeardb)
import agentq_canned  # noqa: E402

CLI = fx.CLI
CANNED = REPO / 'db/tests/fixtures/agentq_canned'
EVENT, BEAT, SAEYAN, LUA, NATSU = 'p3.common.m05', 'p3.common.m05.b3', 'cast.01', 'cast.04', 'cast.08'
OPTS = [f'{BEAT}.choice.{k}' for k in 'abc']
SAEYAN_LINES = {OPTS[0]: {'casual': '상자부터? 음, 맞는 말이긴 한데 장식이 좀 아깝다.'},
                OPTS[1]: {'casual': '좋아, 장식부터! 테이프 내가 찾아올게.'},
                OPTS[2]: {'casual': '응, 다녀와. 그동안 젤은 내가 다 주워 둘게.'}}


def sub(name):
    return sys.modules['agentq.' + name] if 'agentq.' + name in sys.modules else __import__('agentq.' + name, fromlist=['x'])


class Env:
    """Temp seed copy, content.db, stage ranges, queue, runs, canned and override files."""

    def __init__(self, root):
        self.root = pathlib.Path(root)
        self.seed = self.root / 'seed'
        shutil.copytree(REPO / 'db/seed', self.seed)
        self.overrides = self.root / 'agent-approved.jsonl'
        # Start from the authored lines only: approved lines in the repository belong to the real agent.db.
        from db.tools.eventsys import scene_seed
        self.lines = self.root / 'lines'     # sibling manuscript copy (the gate's promotion target), authored lines only
        fx.authored_manuscript(REPO / 'docs/design/scene-fill/lines', self.lines)
        scene_seed.build(seed_dir=self.seed, overrides_path=self.overrides, lines_dir=self.lines)
        self.content = self.root / 'content.db'
        fx.yeardb.build(self.content, self.seed).close()
        from db.tools.eventsys import ranges
        self.ranges = self.root / 'stage_ranges.jsonl'
        self.ranges.write_text(ranges.render_jsonl(ranges.rows()), encoding='utf-8')
        self.agent_db = self.root / 'q' / 'agent.db'
        self.runs = self.root / 'runs'
        self.canned = self.root / 'canned'
        self.overrides = self.root / 'agent-approved.jsonl'

    registry = None

    def argv(self, *args):
        extra = ['--registry', str(self.registry)] if self.registry else []
        return ['--agent-db', str(self.agent_db), '--content-db', str(self.content), '--seed-dir', str(self.seed),
                '--runs-dir', str(self.runs), '--overrides', str(self.overrides), '--actor', 'tester', *extra, *args]

    def use_recorded_binding(self, kind, **match):
        """Point the registry at the binding a recorded live run used (it may predate a binding change)."""
        for meta_path in sorted(CANNED.glob('*/meta.json')):
            meta = json.loads(meta_path.read_text(encoding='utf-8'))
            if meta.get('kind') == kind and all(meta.get(k) == v for k, v in match.items()):
                receipt = json.loads((meta_path.parent / 'receipt.json').read_text(encoding='utf-8'))
                reg = json.loads((REPO / 'db/agent_registry.json').read_text(encoding='utf-8'))
                reg['execution'].update(model=receipt['model'], effort=receipt['effort'], provider=receipt['provider'])
                self.registry = self.root / 'registry.json'
                self.registry.write_text(json.dumps(reg, ensure_ascii=False), encoding='utf-8')
                return reg['execution']
        return None

    def run(self, *args, inject_fail=None):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = CLI.main(self.argv(*args), inject_fail=inject_fail) or 0
        return code, out.getvalue(), err.getvalue()

    def generate(self, cast, beats=BEAT, extra=()):
        return self.run('generate', '--event', EVENT, '--cast', cast, '--beats', beats,
                        '--stage-ranges', str(self.ranges), *extra)

    def packet_doc(self, cast, beat=BEAT):
        code, out, err = self.generate(cast, beat, ('--dry-run',))
        assert code == 0, err
        path = self.agent_db.parent / 'packets' / f'{beat}.{cast}' / 'packet.json'
        return json.loads(path.read_text(encoding='utf-8'))

    def can(self, cast, lines, tags=None, beat=BEAT, text=None):
        doc = self.packet_doc(cast, beat)
        text = text if text is not None else agentq_canned.reaction_output(doc, lines, tags)
        agentq_canned.write_run(self.canned, doc['inputHash'], text, doc['bundle']['execution'])
        return doc

    def conn(self):
        c = sqlite3.connect(str(self.agent_db))
        c.row_factory = sqlite3.Row
        return c


class PersonaAndRule(unittest.TestCase):
    def test_persona_digests_current_and_anchored(self):
        persona = sub('persona')
        output = sub('output')
        reg = json.loads((REPO / 'db/agent_registry.json').read_text(encoding='utf-8'))
        self.assertEqual(reg['persona'], persona.expected_registry(REPO))
        for cid, mbti in persona.TYPES.items():
            text = (REPO / persona.digest_path(mbti)).read_text(encoding='utf-8')
            self.assertEqual(text, persona.build_digest(REPO, mbti), f'stale digest for {mbti}; run persona build')
            self.assertEqual(output.persona_inventory(text, mbti), {'s' + n for n in persona.SECTIONS})

    def test_rule_adapter_equals_seed_effects(self):
        from db.tools.eventsys import agent_rule
        effects = [json.loads(l) for l in (REPO / 'db/seed/effect.jsonl').read_text().splitlines() if l.strip()]
        seeded = {json.loads(l)['option_id'] for l in
                  (REPO / 'db/seed/choice_option.jsonl').read_text().splitlines() if l.strip()}
        checked = 0
        for (beat, key, cid), cell in agent_rule.cells().items():
            if cell['delta'] is None:
                continue
            oid = f'{beat}.choice.{key}'
            if oid not in seeded:
                continue   # a registered event (db.tools.register event) has rule cells before its scene draft is seeded
            seed = sum(e['amount'] for e in effects if e['option_id'] == oid and e['cast_id'] == cid and e['kind'] == 'affection')
            self.assertEqual(cell['delta'], seed, (oid, cid))
            checked += 1
        self.assertGreater(checked, 150)
        self.assertEqual(agent_rule.rule_delta('p3.common.m05.b2.choice.a', SAEYAN, 'p3.common.m05.b2', {}), (None, None))
        self.assertEqual(agent_rule.rule_delta('ev.synthetic.choice.a', 'cast.synthetic', 'ev.synthetic.b0', {}), (None, None))
        self.assertEqual(agent_rule.rule_delta(OPTS[0], SAEYAN, BEAT, {'x': 1}), (None, None))

    def test_default_rule_is_the_adapter(self):
        contracts = sub('contracts')
        fn = contracts.resolve_rule(None)
        self.assertEqual(fn(OPTS[0], SAEYAN, BEAT, {}), (-5, None))


class LinesPipeline(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.env = Env(self.tmp.name)

    def test_packet_v3_scene_context(self):
        doc = self.env.packet_doc(LUA)
        pkt = doc['bundle']['packet']
        self.assertEqual(pkt['packetSchemaVersion'], 3)
        self.assertEqual(doc['bundle']['prompt']['templateID'], 'heroine_reaction.v5')
        self.assertEqual(pkt['castBinding'], {'@a': LUA, '@b': NATSU, '@main': SAEYAN})
        self.assertEqual(pkt['sceneContext']['sceneID'], 'm05.b3')
        self.assertNotIn('{slot:@', json.dumps(pkt, ensure_ascii=False))
        self.assertEqual([o['ruleDelta'] for o in pkt['options']], [-5, 0, 0])
        self.assertEqual(pkt['speechTiers'], ['casual', 'polite'])   # relation source: 5월 루아 base = casual (F42)
        self.assertEqual(pkt['sceneContext']['relation']['relation'], 'senior')
        self.assertTrue(all(r['speaker'] != 'lua' for rows in pkt['sceneContext']['otherSpeakersByOption'].values() for r in rows))

    def test_the_default_packet_does_not_carry_the_editing_rules(self):
        """Line graph PR revision (2026-11-29): the default prompt (heroine_reaction.v5, exactly; the -5 sentence of v8 was dropped)
        reads no editing rules, so the scene packet has no `modelContext` block. The v6 packet (rules block) can still be
        built and checked, and the prompt id follows the packet."""
        from db.tools.agentq import packet as packetmod
        pkt = self.env.packet_doc(LUA)['bundle']['packet']
        self.assertNotIn('modelContext', pkt['sceneContext'])
        self.assertEqual(packetmod.prompt_id_for(pkt), 'heroine_reaction.v5')
        with_rules = dict(pkt, sceneContext=dict(pkt['sceneContext'], modelContext={}))
        self.assertEqual(packetmod.prompt_id_for(with_rules), 'heroine_reaction.v6')

    def test_the_v8_prompt_is_kept_as_history_and_is_the_v5_text_plus_one_sentence(self):
        import pathlib
        prompts = pathlib.Path(__file__).resolve().parents[1] / 'prompts'
        v5 = (prompts / 'heroine_reaction.v5.md').read_text(encoding='utf-8')
        v8 = (prompts / 'heroine_reaction.v8.md').read_text(encoding='utf-8')
        sentence = ' A -5 line must show its hurt in the line itself, in her own voice, never a bare acceptance.'
        self.assertEqual(v8, v5.replace(' Never mention scores, affection,', sentence + ' Never mention scores, affection,', 1))
        self.assertNotIn('modelContext', v8)
        self.assertNotIn('editing rules', v8)

    def test_generate_canned_queue_and_cache(self):
        self.env.can(SAEYAN, SAEYAN_LINES)
        code, out, err = self.env.generate(SAEYAN, extra=('--canned', str(self.env.canned)))
        self.assertEqual(code, 0, err + out)
        self.assertIn('INGESTED', out)
        c = self.env.conn()
        rows = c.execute('SELECT * FROM candidate ORDER BY candidate_id').fetchall()
        self.assertEqual([r['rule_delta'] for r in rows], [-5, 0, 0])
        self.assertEqual({r['voice_status'] for r in rows}, {'pass'})
        self.assertEqual({r['score_status'] for r in rows}, {'match'})
        c.close()
        code, out, err = self.env.generate(SAEYAN, extra=('--canned', str(self.env.canned)))
        self.assertIn('CACHED', out)

    def test_recorded_live_reaction_replays(self):
        """The real Grok reaction run recorded on 2026-11-27 replays offline through ingest."""
        if not self.env.use_recorded_binding('heroine_reaction', castID=SAEYAN, beatID=BEAT):
            self.skipTest('no recorded reaction run')
        doc = self.env.packet_doc(SAEYAN)
        canned = CANNED
        if not (canned / doc['inputHash']).is_dir():
            self.skipTest(f'recording is stale for the current inputs ({doc["inputHash"][:12]}); re-record with --record')
        code, out, err = self.env.generate(SAEYAN, extra=('--canned', str(canned)))
        self.assertEqual(code, 0, err + out)
        self.assertIn('mode=canned', out)
        self.assertIn('INGESTED', out)

    def test_slot_token_in_line_is_F021(self):
        lines = dict(SAEYAN_LINES)
        lines[OPTS[0]] = {'casual': '{slot:@b|이} 벌써 고치고 있네.'}
        self.env.can(SAEYAN, lines)
        code, out, err = self.env.generate(SAEYAN, extra=('--canned', str(self.env.canned)))
        self.assertEqual(code, 1)
        self.assertIn('F021', out)

    def test_canned_missing_is_G001(self):
        code, out, err = self.env.generate(SAEYAN, extra=('--canned', str(self.env.canned)))
        self.assertEqual(code, 1)
        self.assertIn('G001', err)

    def _approved(self):
        self.env.can(SAEYAN, SAEYAN_LINES)
        code, out, err = self.env.generate(SAEYAN, extra=('--canned', str(self.env.canned)))
        self.assertEqual(code, 0, err)

    def test_lines_only_write_seed_and_rebuild(self):
        self._approved()
        code, out, err = self.env.run('review', 'approve', '1', '--write-seed')
        self.assertEqual(code, 0, err + out)
        self.assertIn('JOB ', out)
        lines = {json.loads(l)['line_id']: json.loads(l) for l in (self.env.seed / 'event_line.jsonl').read_text().splitlines()}
        row = lines[f'{OPTS[0]}.line.002']
        self.assertEqual((row['speaker_id'], row['text'], row['base_tier']), ('saeyan', SAEYAN_LINES[OPTS[0]]['casual'], 'casual'))
        self.assertIsNotNone(row['condition_id'])          # presence guard of the authored sibling kept
        effects = (self.env.seed / 'effect.jsonl').read_bytes()
        self.assertEqual(effects, (REPO / 'db/seed/effect.jsonl').read_bytes())   # lines only: no score rows
        prov = [json.loads(l) for l in (self.env.seed / 'content_provenance.jsonl').read_text().splitlines()]
        self.assertEqual([p['candidate_id'] for p in prov], [1])
        code, out, err = self.env.run('review', 'verify')
        self.assertEqual((code, out), (0, 'OK\n'), err)
        before = {p.name: p.read_bytes() for p in self.env.seed.glob('*.jsonl')}
        from db.tools.eventsys import scene_seed
        scene_seed.build(seed_dir=self.env.seed, overrides_path=self.env.overrides, lines_dir=self.env.lines)   # a rebuild keeps the line
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.env.seed.glob('*.jsonl')})

    def test_ev35_third_speaker_refused(self):
        lines = {o: {'polite': '경첩부터 하죠.', 'casual': '경첩부터 하자.'} for o in OPTS}
        self.env.can(NATSU, lines)
        code, out, err = self.env.generate(NATSU, extra=('--canned', str(self.env.canned)))
        self.assertEqual(code, 0, err)
        c = self.env.conn()
        ok = [r['candidate_id'] for r in c.execute("SELECT * FROM candidate WHERE voice_status<>'fail' AND tag_status='ok'")]
        c.close()
        code, out, err = self.env.run('review', 'approve', str(ok[0]), '--write-seed')
        self.assertEqual(code, 1)
        self.assertIn('third speaking heroine', err)

    def test_job_crash_then_recover(self):
        self._approved()
        before = {p.name: p.read_bytes() for p in self.env.seed.glob('*.jsonl')}
        code, out, err = self.env.run('review', 'approve', '1', '--write-seed', inject_fail='job_before_queue_commit')
        self.assertEqual(code, 1)
        self.assertIn('J900', err)
        c = self.env.conn()
        self.assertEqual(c.execute('SELECT review_status FROM candidate WHERE candidate_id=1').fetchone()[0], 'pending')
        self.assertEqual(c.execute('SELECT state FROM approval_job').fetchone()[0], 'files_written')
        c.close()
        self.assertTrue(self.env.overrides.exists())
        code, out, err = self.env.run('review', 'verify')
        self.assertEqual(code, 1)
        self.assertIn('open_job', out)
        code, out, err = self.env.run('review', 'recover')
        self.assertEqual(code, 0, err)
        self.assertIn('RECOVER_OK rolled_back=1', out)
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.env.seed.glob('*.jsonl')})
        self.assertFalse(self.env.overrides.exists())
        code, out, err = self.env.run('review', 'verify')
        self.assertEqual((code, out), (0, 'OK\n'))
        code, out, err = self.env.run('review', 'approve', '1', '--write-seed')
        self.assertEqual(code, 0, err)

    def test_job_recover_refuses_foreign_edit(self):
        self._approved()
        self.env.run('review', 'approve', '1', '--write-seed', inject_fail='job_before_queue_commit')
        self.env.overrides.write_text('edited by hand\n', encoding='utf-8')
        code, out, err = self.env.run('review', 'recover')
        self.assertEqual(code, 1)
        self.assertIn('J002', err)


class SceneDraft(unittest.TestCase):
    EV = 'ev.2024-05.festival'

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.env = Env(self.tmp.name)
        self.repo = self.env.root / 'repo'
        for rel in ('docs/design/scene-fill/scenes.json', 'docs/sources/derived/임유진_창작게임_기획서_두근두근새내기.extracted.txt'):
            (self.repo / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(REPO / rel, self.repo / rel)

    def run_cli(self, *args, inject_fail=None):
        return self._run(['--repo-root', str(self.repo), *self.env.argv(*args)], inject_fail)

    def _run(self, argv, inject_fail):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = CLI.main(argv, inject_fail=inject_fail) or 0
        return code, out.getvalue(), err.getvalue()

    def draft_text(self, mutate=None):
        scenegen = sub('scenegen')
        packet = scenegen.build_packet(self.repo, self.EV)
        from agentq.packet import load_registry
        exe = {k: load_registry(REPO / 'db/agent_registry.json')['execution'][k] for k in ('host', 'provider', 'model', 'effort')}
        bundle, h = scenegen.bundle_for(self.repo, packet, (REPO / 'db/prompts/scene_draft.v1.md').read_bytes(), exe)
        event = next(e for e in json.loads((REPO / 'docs/design/scene-fill/scenes.json').read_text())['events']
                     if e['eventID'] == self.EV)
        scenes = [{k: v for k, v in s.items() if k != 'choiceAxis'} for s in event['scenes']]
        obj = {'outputSchemaVersion': 1, 'kind': 'scene_draft', 'packetHash': h, 'eventID': self.EV,
               'title': event['title'], 'flowBasis': event['flowBasis'], 'scenes': scenes}
        if mutate:
            mutate(obj)
        agentq_canned.write_run(self.env.canned, h, json.dumps(obj, ensure_ascii=False), exe)
        return h

    def test_choice_axis_derived_matches_scenes_json(self):
        scenegen = sub('scenegen')
        existing = {s['sceneID']: s.get('choiceAxis') for e in json.loads((REPO / 'docs/design/scene-fill/scenes.json').read_text())['events']
                    for s in e['scenes']}
        for ev in ('ev.2024-03.opening', 'ev.2024-05.festival', 'ev.2024-07.summer', 'ev.2024-10.exam'):
            for b in scenegen.build_packet(REPO, ev)['template']['beats']:
                self.assertEqual(b['choiceAxis'], existing[b['beatID']], b['beatID'])

    def test_scene_gen_validates_and_queues(self):
        self.draft_text()
        code, out, err = self.run_cli('scene-gen', '--event', self.EV, '--canned', str(self.env.canned))
        self.assertEqual(code, 0, err + out)
        self.assertIn('check=pass', out)
        self.assertIn('CALCULATOR R1=PASS', out)
        code, out, err = self.run_cli('scenes', 'approve', '1')
        self.assertEqual(code, 0, err + out)
        self.assertIn('SCENE_PREVIEW', out)

    def test_recorded_live_scene_draft_replays(self):
        """The real Grok run recorded on 2026-11-27 replays offline through the same checks."""
        scenegen = sub('scenegen')
        exe = self.env.use_recorded_binding('scene_draft', eventID=self.EV)
        if not exe:
            self.skipTest('no recorded scene draft run')
        _b, h = scenegen.bundle_for(self.repo, scenegen.build_packet(self.repo, self.EV),
                                    (REPO / 'db/prompts/scene_draft.v1.md').read_bytes(), exe)
        canned = CANNED
        if not (canned / h).is_dir():
            self.skipTest(f'recording is stale for the current inputs ({h[:12]}); re-record with scene-gen --record')
        code, out, err = self.run_cli('scene-gen', '--event', self.EV, '--canned', str(canned))
        self.assertEqual(code, 0, err + out)
        self.assertIn('mode=canned', out)
        self.assertIn('check=pass', out)

    def test_scene_gen_location_outside_registry_is_D009(self):
        def bad(obj):
            obj['scenes'][1]['location'] = dict(obj['scenes'][1]['location'], id='loc.moon')
        self.draft_text(bad)
        code, out, err = self.run_cli('scene-gen', '--event', self.EV, '--canned', str(self.env.canned))
        self.assertEqual(code, 2)
        self.assertIn('D009', out)

    def test_scene_check_problem_fails(self):
        def autumn(obj):
            obj['scenes'][2]['season'] = 'autumn'
        self.draft_text(autumn)
        code, out, err = self.run_cli('scene-gen', '--event', self.EV, '--canned', str(self.env.canned))
        self.assertEqual(code, 0, err)
        self.assertIn('SCENE_PROBLEM S009', out)
        self.assertIn('check=fail', out)


class LineReview(unittest.TestCase):
    def test_no_model_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = Env(tmp)
            code, out, err = env.run('line-review', '--no-model', '--out', tmp)
            self.assertEqual(code, 0, err)
            data = json.loads((pathlib.Path(tmp) / 'line-review.json').read_text(encoding='utf-8'))
            # The four common events hold the 350 prototype lines; the event table adds the heroine events' lines.
            common = [l for l in data['lines'] if l['eventID'] in
                      ('ev.2024-03.opening', 'ev.2024-05.festival', 'ev.2024-07.summer', 'ev.2024-10.exam')]
            self.assertEqual(len(common), 350)
            self.assertGreater(data['summary']['lines'], 350)
            self.assertEqual(data['summary']['moodNotRun'], data['summary']['lines'])
            self.assertEqual(data['summary']['both'], 0)

    def test_validate_review(self):
        linereview = sub('linereview')
        from agentq.hashing import FormatError
        packet = {'eventID': 'ev.x', 'lines': [{'lineID': 'l1'}]}
        good = {'outputSchemaVersion': 1, 'kind': 'line_review', 'packetHash': 'h', 'eventID': 'ev.x', 'flowNote': '흐름은 이어진다.',
                'flags': [{'lineID': 'l1', 'axis': 'mood', 'fit': 'misfit', 'reason': '노을의 아쉬움과 달리 지나치게 들떠 있다.'}]}
        self.assertEqual(linereview.validate_review(json.dumps(good, ensure_ascii=False), packet, 'h')['flags'][0]['lineID'], 'l1')
        bad = dict(good, flags=[dict(good['flags'][0], lineID='l9')])
        with self.assertRaises(FormatError) as cm:
            linereview.validate_review(json.dumps(bad, ensure_ascii=False), packet, 'h')
        self.assertEqual(cm.exception.code, 'L007')


if __name__ == '__main__':
    unittest.main()

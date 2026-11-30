"""The scene-script context (experiment, heroine_reaction.v9): what it renders, what it leaves out, and that the default
generation input does not change."""
import pathlib, sys, tempfile, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import linegraph_fakes as lf  # noqa: E402

from db.tools.agentq import packet as packetmod, scriptgen, beatgen  # noqa: E402

SUMMER = lf.SUMMER_GAME
B2, B3 = f'{SUMMER}.b2', f'{SUMMER}.b3'
M16_B1 = f'{lf.M16_GAME}.b1'


class ScriptContext(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.env = lf.LineEnv(cls.tmp.name, repo_state=True)
        cls.ctx = cls.env.ctx()

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def prep(self, event, beat, cast, **kw):
        return beatgen.prepare(self.ctx, event, beat, cast, **kw)

    def script_of(self, prep):
        text = prep['promptText']
        return text[text.index('## 대본'):text.index('persona=')]

    def test_josa_follows_the_last_syllable(self):
        self.assertEqual((scriptgen.josa('새얀', '은/는'), scriptgen.josa('루아', '은/는'), scriptgen.josa('나츠', '이/가')),
                         ('은', '는', '가'))

    def test_the_default_generation_input_is_unchanged(self):
        v5 = self.prep(lf.SUMMER_GAME, B2, 'cast.08')
        v9 = self.prep(lf.SUMMER_GAME, B2, 'cast.08', script=True)
        self.assertNotEqual(v5['packetPath'], v9['packetPath'])      # a script run never overwrites a v5 packet
        doc5 = packetmod.load_packet_doc(v5['packetPath'])[0]['bundle']
        doc9 = packetmod.load_packet_doc(v9['packetPath'])[0]['bundle']
        self.assertNotIn('context', doc5)
        self.assertEqual(doc5['prompt']['templateID'], 'heroine_reaction.v5')
        self.assertEqual((doc9['prompt']['templateID'], doc9['context']), ('heroine_reaction.v9', scriptgen.CONTEXT_ID))
        self.assertNotEqual(v5['inputHash'], v9['inputHash'])
        self.assertEqual(doc5['packet'], doc9['packet'])          # same scene packet v3: only the context text differs
        self.assertIn('{{packet}}', packetmod.load_prompt(self.ctx, 'heroine_reaction.v5')['text'])
        self.assertNotIn('{{packet}}', packetmod.load_prompt(self.ctx, 'heroine_reaction.v9')['text'])

    def test_a_heroine_without_an_authored_line_has_her_turn_after_every_authored_line_and_no_pole(self):
        prep = self.prep(lf.SUMMER_GAME, B2, 'cast.08', script=True, skip_authored=True)
        self.assertEqual([o['optionID'] for o in prep['packet']['options']],
                         [f'{B2}.choice.b', f'{B2}.choice.c'])           # option a has no rule score
        script = self.script_of(prep)
        branch = script[script.index('### 갈래 2'):]
        order = [branch.index(x) for x in ('플레이어: (대답 없이 휴대폰만 본다.)', '지문: {cast:cast.08|은} 말없이',
                                           '새얀: 어, 듣고 있어?', '루아: 아니야. 별 얘기 아니었어.', '(나츠의 차례)')]
        self.assertEqual(order, sorted(order))
        self.assertIn('기준 점수 −5', branch)
        self.assertIn('지문: 학생식당은 방학이라', script)             # the beat body comes before the branches
        self.assertLess(script.index('지문: 학생식당은'), script.index('### 갈래 1'))
        self.assertNotIn('"pole"', prep['promptText'])
        self.assertNotIn('{{', prep['promptText'])

    def test_with_the_skip_off_her_own_authored_line_is_hidden_and_her_turn_sits_at_its_place(self):
        prep = self.prep(lf.SUMMER_GAME, B2, 'cast.01', script=True, skip_authored=False)
        script = self.script_of(prep)
        branch = script[script.index('### 갈래 2'):]
        self.assertNotIn('어, 듣고 있어?', branch)                         # her own authored line is not shown to her
        self.assertNotIn('아니야. 별 얘기 아니었어.', branch)              # 루아 speaks after her: not said yet
        self.assertIn('지문: {cast:cast.08|은} 말없이', branch)
        self.assertTrue(branch.rstrip().endswith('(새얀의 차례)'))

    def test_the_skip_rule_leaves_out_what_a_heroine_already_has_and_names_it(self):
        prep = self.prep(lf.SUMMER_GAME, B3, 'cast.04', script=True, skip_authored=True)
        self.assertTrue(prep['empty'])                                   # 루아 has an authored line for every b3 option
        self.assertEqual(prep['packet']['sceneContext']['authoredSkipped'], [f'{B3}.choice.{x}' for x in 'abc'])
        m = self.prep(lf.M16_GAME, M16_B1, 'cast.16', script=True, skip_authored=True)
        self.assertTrue(m['empty'])                                      # the promoted lines of the earlier round
        n = self.prep(lf.SUMMER_GAME, B3, 'cast.08', script=True, skip_authored=True)
        self.assertEqual((n.get('empty'), n['packet']['sceneContext']['authoredSkipped']), (None, []))
        self.assertEqual(len(n['packet']['options']), 3)

    def test_a_skip_packet_passes_the_ingest_preflight(self):
        prep = self.prep(lf.SUMMER_GAME, B2, 'cast.08', script=True, skip_authored=True)
        pkt = packetmod.load_packet_doc(prep['packetPath'])[0]['bundle']['packet']
        packetmod.check_packet_against_content(self.ctx, pkt)
        self.assertTrue(packetmod.is_skip_authored(pkt))
        self.assertFalse(packetmod.is_skip_authored(self.prep(lf.SUMMER_GAME, B2, 'cast.08')['packet']))


if __name__ == '__main__':
    unittest.main()

"""Model-context pack (Founder 2026-11-28): the editing-rules source, the packet block and the prompts that point at it.

Offline, no model. The pack is hash-pinned; the editing rules are the one source of the rules the editor reading and
the reaction generation keep, so the prompts must point at it instead of repeating it, and the examples in it must be
invented (the model recognizes the Founder's flagged lines and answers "same as the forbidden example")."""
import json, pathlib, unittest
from unittest import mock

from db.tools import modelctx

REPO = pathlib.Path(__file__).resolve().parents[2]
RULES = REPO / 'docs/design/model-context/editing-rules.md'
READING_PROMPT = REPO / 'db/prompts/editor_reading.v3.md'
GENERATION_PROMPT = REPO / 'db/prompts/heroine_reaction.v6.md'

# Founder-flagged or Founder-reviewed generated lines (new-heroine cycle review 2026-11-28): never an example.
FLAGGED = ('맞춰 볼게', '주울게', '고치는 동안 젤', '노래방은 다음에', '문구가 뒤에 남네', '같이 주워 주시는', '색깔별로 마저',
           '엽서마다 다른 이야기가 붙는', '손이 꼬일', '간격을 덜 봤나',
           # Founder-flagged option-card nouns (2026-12-01, word-choice rule)
           '노래방 간판', '냉면 그릇', '빈 달력')
WORD_CHOICE = REPO / 'docs/design/model-context/word-choice.md'
# The generation-frame prompts that write or check Korean text: each renders the one word-choice rule (2026-12-01).
WORD_CHOICE_PROMPTS = ('event_card.v2', 'event_body_plan.v2', 'option_card.v3', 'card_review.v4',
                       'heroine_reaction.v11', 'manuscript_gate.v7')


class Pack(unittest.TestCase):
    def test_the_pack_is_current_and_pins_the_editing_rules(self):
        self.assertEqual(modelctx.check(), [])
        doc = json.loads(modelctx.INDEX.read_text(encoding='utf-8'))
        self.assertEqual(len(doc['sources']), 30)
        entry = next(e for e in doc['sources'] if e['id'] == 'editing-rules')
        self.assertEqual((entry['group'], entry['path']), ('rules.editing', 'docs/design/model-context/editing-rules.md'))

    def test_the_block_is_text_plus_pins(self):
        block = modelctx.block(('rules.editing',))
        self.assertEqual(block['groups'], ['rules.editing'])
        self.assertEqual(block['rules'], {'editing-rules': RULES.read_text(encoding='utf-8')})
        self.assertEqual([p['id'] for p in block['pinned']], ['editing-rules'])
        self.assertRegex(block['packHash'], r'^[0-9a-f]{64}$')

    def test_a_drifted_source_stops_the_block(self):
        with mock.patch.object(modelctx, '_sha', return_value='0' * 64), self.assertRaises(SystemExit):
            modelctx.block(('rules.editing',))

    def test_the_source_states_the_founder_rules(self):
        text = RULES.read_text(encoding='utf-8')
        for heading in ('## E1 A revision is a local edit of the draft', '## E2 Keep what the draft says',
                        '## E3 Never swap one action for another', '## E4 Every speech tier gets the same edit',
                        '## E5 Prefer the draft', '## E6 Word choice', '## E7 Say it before you change it',
                        '## E8 A -5 line shows the hurt'):
            self.assertIn(heading, text)
        self.assertIn('the SAME action', text)
        self.assertIn('never to another object', text)


class WordChoice(unittest.TestCase):
    """Founder 2026-12-01: nouns are the ones people say (not stage-direction props), common loanwords count. One
    source (`word-choice`), read by every generation-frame prompt that writes or checks Korean text; E6 points at it."""

    def test_one_pinned_source_and_e6_points_at_it(self):
        doc = json.loads(modelctx.INDEX.read_text(encoding='utf-8'))
        entry = next(e for e in doc['sources'] if e['id'] == 'word-choice')
        self.assertEqual((entry['group'], entry['path']), ('rules.wording', 'docs/design/model-context/word-choice.md'))
        rule = modelctx.rule(modelctx.WORD_CHOICE)
        self.assertEqual((rule['id'], rule['sha256']), ('word-choice', entry['sha256']))
        self.assertEqual(rule['text'], WORD_CHOICE.read_text(encoding='utf-8'))
        e6 = RULES.read_text(encoding='utf-8').split('## E6 Word choice', 1)[1].split('## E7', 1)[0]
        self.assertIn('word-choice.md', e6)
        self.assertNotIn('the object that is on the table', e6)      # the old E6 sentence that pulled props into speech

    def test_every_frame_prompt_renders_the_rule_and_does_not_restate_it(self):
        for name in WORD_CHOICE_PROMPTS:
            text = (REPO / 'db/prompts' / (name + '.md')).read_text(encoding='utf-8')
            with self.subTest(name):
                self.assertEqual(text.count('{{wordChoice}}'), 1)
                for restated in ('the concrete word for what the scene shows', 'scene objects squeezed',
                                 'names a prop because the scene has one', 'common loanword'):
                    self.assertNotIn(restated, text)

    def test_the_code_sends_the_rule_with_each_prompt(self):
        from db.tools.agentq import cardgen, gatectx, linegen
        self.assertEqual(sorted(cardgen.PROMPTS.values()), sorted(WORD_CHOICE_PROMPTS[:4]))
        self.assertEqual((linegen.PROMPT_ID, gatectx.GATE_ID), WORD_CHOICE_PROMPTS[4:])
        rule = cardgen.word_choice()
        bundle, _h = cardgen.bundle_for('event_card', {}, b'x', {'host': 'h'}, rule)
        self.assertEqual(bundle['wordChoice'], {'id': 'word-choice', 'sha256': rule['sha256']})


class Prompts(unittest.TestCase):
    def test_both_prompts_point_at_the_pack_and_do_not_repeat_it(self):
        reading = READING_PROMPT.read_text(encoding='utf-8')
        generation = GENERATION_PROMPT.read_text(encoding='utf-8')
        self.assertIn('modelContext.rules["editing-rules"]', reading)
        self.assertIn('sceneContext.modelContext.rules["editing-rules"]', generation)
        # Sentences that lived in the prompts before the pack took them over.
        for repeated in ('Never replace the action or an object with another one', 'Change at most two words or phrases per tier',
                         'must make the hurt visible in the line itself', 'Vary the wording from line to line'):
            self.assertNotIn(repeated, reading)
            self.assertNotIn(repeated, generation)

    def test_the_default_prompts_read_no_editing_rules(self):
        """Line graph PR revision (2026-11-29): the rules block made the lines read worse, so the default generation
        prompt (v5, exactly) and the default reading prompt (v7, the v1 wording, a revised line per tier) do not point at
        the pack. v6 and v3 still do, for the old readings and the old runs."""
        for name in ('heroine_reaction.v5.md', 'heroine_reaction.v8.md', 'editor_reading.v5.md', 'editor_reading.v6.md',
                     'editor_reading.v7.md'):
            text = (REPO / 'db/prompts' / name).read_text(encoding='utf-8')
            self.assertNotIn('modelContext', text)
            self.assertNotIn('editing-rules', text)

    def test_no_flagged_line_is_an_example_anywhere_the_model_reads(self):
        for path in (RULES, WORD_CHOICE, *(REPO / 'db/prompts' / (n + '.md') for n in WORD_CHOICE_PROMPTS),
                     READING_PROMPT, GENERATION_PROMPT, REPO / 'db/prompts/heroine_reaction.v8.md',
                     REPO / 'db/prompts/editor_reading.v5.md', REPO / 'db/prompts/editor_reading.v6.md',
                     REPO / 'db/prompts/manuscript_gate.v2.md', REPO / 'db/prompts/manuscript_gate.v3.md'):
            text = path.read_text(encoding='utf-8')
            for line in FLAGGED:
                with self.subTest(path.name, line=line):
                    self.assertNotIn(line, text)


if __name__ == '__main__':
    unittest.main()

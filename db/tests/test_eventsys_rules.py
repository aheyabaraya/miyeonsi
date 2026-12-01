import unittest
from unittest import mock

from db.tools.eventsys import rules
from db.tools.eventsys.model import ModelError, events, validate
import copy


def every_emotion_on():
    """The rule machinery of all seven emotions, as when each is on (emotion.enabled); the seed lights only hurt and
    flutter since 2026-12-01, and these tests keep the others ready to be turned back on."""
    return mock.patch.object(rules, 'enabled_emotions', lambda: frozenset(rules.data()[1]))


class SwitchTests(unittest.TestCase):
    """Founder 2026-12-01: only 서운함 (hurt) and 설렘 (flutter) light; a tag of an emotion that is off is none."""

    def test_the_seed_turns_on_hurt_and_flutter_only(self):
        self.assertEqual(rules.enabled_emotions(), frozenset({'hurt', 'flutter'}))
        self.assertEqual(len(rules.data()[1]), 7)          # the five others stay defined

    def test_an_emotion_that_is_off_lights_nothing(self):
        relationship = {'choiceKind': 'relationship'}
        sulk = rules.score({'family': 'authored', 'authored': {'@main': -5}}, relationship, '@main', 'ENFP',
                           {'affection': 50, 'emotion': None})
        self.assertEqual((sulk['given'], sulk['tag'], sulk['emotion']), (-5, None, None))
        moved = rules.score({'family': 'authored', 'authored': {'@main': 5}, 'emotionOverride': {'@main': 'moved'}},
                            relationship, '@main', 'ENFP', {'affection': 50, 'emotion': None})
        self.assertEqual((moved['given'], moved['tag'], moved['emotion']), (5, None, None))
        flutter = rules.score({'family': 'authored', 'authored': {'@main': 5}, 'emotionTag': 'flutter'}, {}, '@main',
                              'ENFP', {'affection': 50, 'emotion': None})
        self.assertEqual(flutter['emotion'], 'flutter')

    def test_an_active_emotion_that_is_off_shifts_nothing(self):
        pos = {'family': 'authored', 'authored': {'@main': 5}}
        self.assertEqual(rules.score(pos, {}, '@main', 'ENFP', {'affection': 50, 'emotion': 'sulk'})['given'], 5)
        self.assertEqual(rules.score(pos, {}, '@main', 'ENFP', {'affection': 50, 'emotion': 'hurt'})['given'], 0)


class ScoreTests(unittest.TestCase):
    def setUp(self):
        patch = every_emotion_on()
        patch.start()
        self.addCleanup(patch.stop)

    def score(self, option, old=50, emotion=None, beat=None, slot='@main', mbti='ENFP'):
        return rules.score(option, beat or {}, slot, mbti, {'affection': old, 'emotion': emotion})

    def test_poles(self):
        self.assertEqual(self.score({'family': 'personality', 'appeal': 'E'})['given'], 5)
        self.assertEqual(self.score({'family': 'personality', 'appeal': 'I'})['given'], -5)
        self.assertEqual(self.score({'family': 'personality', 'appeal': None})['given'], 0)

    def test_favors(self):
        option = {'family': 'personality', 'appeal': 'E', 'favors': '@a'}
        self.assertEqual(self.score(option)['given'], 0)
        self.assertEqual(self.score(option, slot='@a')['given'], 5)
        dynamic = {'family': 'authored', 'authored': {'@a': 5, '@b': 5}, 'favors': '@d'}
        self.assertIsNone(self.score(dynamic, slot='@a')['given'])
        self.assertEqual(rules.score(dynamic, {}, '@a', 'INFP',
                                     {'affection': 50, 'driftSlot': '@a'})['given'], 5)

    def test_soothe(self):
        option = {'family': 'authored', 'authored': {'@main': 5}, 'sootheFor': 'sulk'}
        result = self.score(option, emotion='sulk')
        self.assertEqual((result['given'], result['emotion']), (5, 'moved'))

    def test_emotion_shifts(self):
        pos = {'family': 'authored', 'authored': {'@main': 5}}
        zero = {'family': 'authored', 'authored': {'@main': 0}}
        neg = {'family': 'authored', 'authored': {'@main': -5}}
        for emotion in ('sulk', 'hurt', 'disappointment'):
            with self.subTest(emotion=emotion):
                self.assertEqual(self.score(pos, emotion=emotion)['given'], 0)
        self.assertEqual(self.score(zero, emotion='jealousy')['given'], -5)
        for emotion in ('flutter', 'moved'):
            self.assertEqual(self.score(neg, emotion=emotion)['given'], 0)
        self.assertEqual(self.score(neg, emotion='wariness')['given'], -5)

    def test_hurt_once(self):
        first = self.score({'family': 'personality', 'appeal': None}, emotion='hurt')
        self.assertIsNone(first['emotion'])
        self.assertEqual(self.score({'family': 'personality', 'appeal': 'E'}, emotion=first['emotion'])['given'], 5)

    def test_clamp_and_preclamp(self):
        option = {'family': 'personality', 'appeal': 'E'}
        self.assertEqual((self.score(option, old=100)['given'], self.score(option, old=100)['affection']), (5, 100))
        option['appeal'] = 'I'
        self.assertEqual((self.score(option, old=0)['given'], self.score(option, old=0)['affection']), (-5, 0))

    def test_trap_replaces_authored(self):
        option = {'family': 'authored', 'intent': 'join_crowd', 'authored': {'@main': 5}}
        result = self.score(option, beat={'situation': 'after_crowd_peak'})
        self.assertEqual(result['given'], -5)
        self.assertEqual(result['trap'], 'trap.ENFP.after_crowd_peak.join_crowd')

    def test_type_tag_and_memory(self):
        self.assertEqual(self.score({'family': 'personality', 'appeal': 'E'})['emotion'], 'flutter')
        option = {'family': 'memory', 'recall': ['walk']}
        self.assertEqual(rules.score(option, {}, '@main', 'ENFP', {'affection': 20, 'memories': ['walk']})['given'], 5)

    def test_relationship_negative_sulks(self):
        option = {'family': 'authored', 'authored': {'@main': -5}}
        self.assertEqual(self.score(option, beat={'choiceKind': 'relationship'})['emotion'], 'sulk')
        option = {'family': 'authored', 'authored': {'@main': 5}, 'emotionTag': 'moved'}
        self.assertEqual(self.score(option, beat={'choiceKind': 'relationship'})['emotion'], 'moved')

    def test_first_reaction_wariness(self):
        result = rules.score({'family': 'personality', 'appeal': 'P'}, {}, '@main', 'INFP',
                             {'affection': 0, 'emotion': None, 'firstReaction': True})
        self.assertEqual(result['emotion'], 'wariness')

    def test_soothe_moved_and_high_expectation(self):
        soothed = self.score({'family': 'authored', 'authored': {'@main': 5}, 'sootheFor': 'sulk'},
                             emotion='sulk', beat={'choiceKind': 'relationship'})
        self.assertEqual((soothed['given'], soothed['emotion']), (5, 'moved'))
        neutral = {'family': 'personality', 'appeal': None}
        self.assertEqual(self.score(neutral, beat={'highExpectation': True})['emotion'], 'disappointment')
        self.assertIsNone(self.score(neutral)['emotion'])

    def test_type_relationship_and_display_only(self):
        option = {'family': 'authored', 'authored': {'@main': -5}, 'reactionKind': '통제'}
        enfp = self.score(option, beat={'choiceKind': 'relationship'})
        istp = self.score(option, beat={'choiceKind': 'relationship'}, mbti='ISTP')
        self.assertEqual((enfp['tag'], enfp['emotion']), ('anger', 'sulk'))
        self.assertEqual((istp['tag'], istp['emotion']), ('sulk', 'sulk'))
        idea = {'family': 'authored', 'authored': {'@main': 5}, 'reactionKind': '아이디어를 진지하게 받아'}
        self.assertEqual(self.score(idea, beat={'choiceKind': 'relationship'})['emotion'], 'flutter')
        display = {'family': 'authored', 'authored': {'@main': 5}, 'emotionTag': 'flustered'}
        self.assertEqual(self.score(display, emotion='wariness')['emotion'], 'wariness')

    def test_jealousy_seed_threshold(self):
        option = {'family': 'personality', 'appeal': 'E', 'favors': '@a'}
        threshold = rules.jealousy_minimum()
        self.assertNotEqual(self.score(option, old=threshold - 1)['emotion'], 'jealousy')
        self.assertEqual(self.score(option, old=threshold)['emotion'], 'jealousy')

    def test_invalid_authored_tag(self):
        fixture = copy.deepcopy(events())
        fixture[0]['beats'][0]['options'][1]['emotionTag'] = 'moved'
        with self.assertRaisesRegex(ModelError, 'E_EMOTION_DELTA'):
            validate(fixture)
        fixture = copy.deepcopy(events())
        fixture[0]['beats'][0]['options'][1]['emotionTag'] = 'anger'
        with self.assertRaisesRegex(ModelError, 'E_EMOTION_DELTA'):
            validate(fixture)

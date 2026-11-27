import unittest

from db.tools.eventsys import rules
from db.tools.eventsys.model import ModelError, events, validate
import copy


class ScoreTests(unittest.TestCase):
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


class AffectionCapTests(unittest.TestCase):
    """F83: one cap implementation (game/affection_cap.py), re-exported by rules.py."""
    FAR = {'value': 75, 'months': 6, 'releaseBy': '2099-01-01'}

    def test_single_implementation(self):
        self.assertIs(rules.release_date, rules.affection_cap.release_date)
        self.assertIs(rules.upper_bound, rules.affection_cap.upper_bound)
        self.assertTrue(rules.affection_cap.__file__.endswith('renpy/phase3-year-runtime/game/affection_cap.py'))

    def test_seed_rule(self):
        self.assertEqual(rules.cap_rule(), {'value': 75, 'months': 6, 'releaseBy': '2024-09-20'})

    def test_release_month_arithmetic(self):
        self.assertEqual(rules.release_date('2024-03-08', self.FAR), '2024-09-08')
        self.assertEqual(rules.release_date('2024-03-31', self.FAR), '2024-09-30')   # day clamps to month end
        self.assertEqual(rules.release_date('2024-08-31', self.FAR), '2025-02-28')   # into the next year
        self.assertEqual(rules.release_date('2023-08-31', self.FAR), '2024-02-29')   # leap February
        self.assertEqual(rules.release_date('2024-12-15', self.FAR), '2025-06-15')

    def test_release_by_bounds_and_unmet(self):
        rule = rules.cap_rule()
        self.assertEqual(rules.release_date('2024-03-08', rule), '2024-09-08')
        self.assertEqual(rules.release_date('2024-03-29', rule), '2024-09-20')     # 09-29 -> released by 09-20
        self.assertEqual(rules.release_date(None, rule), '2024-09-20')             # not met yet

    def test_upper_bound(self):
        rule = rules.cap_rule()
        self.assertEqual(rules.upper_bound(70, '2024-03-08', '2024-08-23', rule), 75)
        self.assertEqual(rules.upper_bound(80, '2024-03-08', '2024-08-23', rule), 80)  # never lowered
        self.assertEqual(rules.upper_bound(70, '2024-03-08', '2024-09-08', rule), 100)  # release day itself
        self.assertEqual(rules.upper_bound(70, None, '2024-09-19', rule), 75)
        self.assertEqual(rules.upper_bound(70, None, '2024-09-20', rule), 100)
        self.assertEqual(rules.upper_bound(70, '2024-03-08', '2024-08-23', None), 100)
        self.assertTrue(rules.is_capped(75, '2024-03-29', '2024-09-19', rule))
        self.assertFalse(rules.is_capped(74, '2024-03-29', '2024-09-19', rule))
        self.assertFalse(rules.is_capped(75, '2024-03-29', '2024-09-20', rule))

    def test_rule_shape(self):
        problem = rules.affection_cap.rule_problem
        self.assertIsNone(problem(rules.cap_rule()))
        self.assertIsNotNone(problem({'value': 75, 'months': 6}))
        self.assertIsNotNone(problem({'value': 101, 'months': 6, 'releaseBy': '2024-09-20'}))
        self.assertIsNotNone(problem({'value': 75, 'months': -1, 'releaseBy': '2024-09-20'}))
        self.assertIsNotNone(problem({'value': 75, 'months': 6, 'releaseBy': '2024-9-20'}))

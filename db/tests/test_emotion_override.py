"""F175 emotion override (generation frame PR 10): the batch review's correction is data the rules read.

- rules.score: an override wins over the trap, type-table and fallback tags; an explicit 'none' suppresses them; the
  score never changes; an emotion still lights only at a score it allows.
- emotion_override.annotate puts seed rows on the calculator events every rule caller loads, so the score table
  (score_table.cell) and the game export (score_table.shift_rows -> emotionShift) both see it. The card facts
  (reach.cells, the C012 source) are tested on the review side (test_emotion_review.py), where they exist.
- unplaced() names a row that matches no option x bound heroine.
- migration 019 adds the empty table and refuses an unknown emotion.
"""
import importlib.util
import json
import os
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from db.tools.eventsys import emotion_override, model, rules, score_table  # noqa: E402

LUA_B = 'p3.common.m07.b4.choice.b'      # 7월 b4 b: the relationship-choice fallback lights 루아 (+5) as moved
MOA_A = 'p3.m16.meet.b2.choice.a'        # 모아 b2 a: the type table lights a T answer as hurt (-5)


def _row(option, cast, emotion, run='run-test', reason='test reason'):
    return {'option_id': option, 'cast_id': cast, 'emotion_id': emotion, 'run_id': run, 'reason': reason,
            'applied_at': '2026-12-01T00:00:00Z'}


class OverrideSeed:
    """A temporary seed dir holding only emotion_override.jsonl, named by MIYEONSI_SEED_DIR."""

    def __init__(self, rows):
        self.rows = rows

    def __enter__(self):
        self.tmp = tempfile.TemporaryDirectory()
        path = pathlib.Path(self.tmp.name) / 'emotion_override.jsonl'
        path.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in self.rows), encoding='utf-8')
        self.old = os.environ.get(emotion_override.ENV)
        os.environ[emotion_override.ENV] = self.tmp.name
        return self

    def __exit__(self, *exc):
        if self.old is None:
            os.environ.pop(emotion_override.ENV, None)
        else:
            os.environ[emotion_override.ENV] = self.old
        self.tmp.cleanup()


def _cell(rows, option, cast):
    return next(r for r in rows if r['optionID'] == option and r['castID'] == cast)


def _fixture_option(event_id, beat_suffix, key):
    event = next(e for e in model.registered_events() if e['eventID'] == event_id)
    beat = next(b for b in event['beats'] if b['beatID'].endswith('.' + beat_suffix))
    return event, beat, next(o for o in beat['options'] if o['key'] == key)


def every_emotion_on():
    """The override machinery with all seven emotions on (emotion.enabled; the seed lights hurt and flutter only)."""
    from unittest import mock
    return mock.patch.object(rules, 'enabled_emotions', lambda: frozenset(rules.data()[1]))


class RuleTest(unittest.TestCase):
    STATE = {'affection': 50, 'emotion': None, 'memories': [], 'driftSlot': '@a'}

    def setUp(self):
        patch = every_emotion_on()
        patch.start()
        self.addCleanup(patch.stop)

    def test_an_override_to_an_emotion_that_is_off_lights_nothing(self):
        self.addCleanup(lambda: None)
        beat = {'focus': {'mode': 'shared', 'open': ['@main']}}
        option = {'family': 'authored', 'authored': {'@main': 5}, 'emotionOverride': {'@main': 'moved'}}
        from unittest import mock
        with mock.patch.object(rules, 'enabled_emotions', lambda: frozenset({'hurt', 'flutter'})):
            off = rules.score(option, beat, '@main', 'ESFJ', dict(self.STATE, driftSlot='@main'))
        self.assertEqual((off['given'], off['tag'], off['emotion']), (5, None, None))

    def test_override_wins_and_none_suppresses_the_fallback(self):
        beat = {'choiceKind': 'relationship', 'focus': {'mode': 'shared', 'open': ['@main', '@a', '@b']}}
        option = {'family': 'authored', 'authored': {'@a': 5}}
        plain = rules.score(option, beat, '@a', 'INFP', dict(self.STATE))
        self.assertEqual((plain['given'], plain['tag'], plain['emotion']), (5, 'moved', 'moved'))
        changed = rules.score(dict(option, emotionOverride={'@a': 'flutter'}), beat, '@a', 'INFP', dict(self.STATE))
        self.assertEqual((changed['given'], changed['tag'], changed['emotion']), (5, 'flutter', 'flutter'))
        none = rules.score(dict(option, emotionOverride={'@a': 'none'}), beat, '@a', 'INFP', dict(self.STATE))
        self.assertEqual((none['given'], none['tag'], none['emotion']), (5, None, None))
        other_slot = rules.score(dict(option, emotionOverride={'@b': 'none'}), beat, '@a', 'INFP', dict(self.STATE))
        self.assertEqual(other_slot['tag'], 'moved')

    def test_override_beats_the_type_table_and_keeps_the_allowed_scores(self):
        beat = {'focus': {'mode': 'shared', 'open': ['@main']}}
        option = {'family': 'personality', 'appeal': 'T'}
        plain = rules.score(option, beat, '@main', 'ESFJ', dict(self.STATE, driftSlot='@main'))
        self.assertEqual((plain['given'], plain['tag']), (-5, 'hurt'))
        none = rules.score(dict(option, emotionOverride={'@main': 'none'}), beat, '@main', 'ESFJ',
                           dict(self.STATE, driftSlot='@main'))
        self.assertEqual((none['given'], none['tag'], none['emotion']), (-5, None, None))
        # flutter allows only +5: at -5 the tag is kept but lights nothing (reach.lit and the active emotion agree)
        wrong = rules.score(dict(option, emotionOverride={'@main': 'flutter'}), beat, '@main', 'ESFJ',
                            dict(self.STATE, driftSlot='@main'))
        self.assertEqual((wrong['given'], wrong['emotion']), (-5, None))


class AnnotateTest(unittest.TestCase):
    def setUp(self):
        patch = every_emotion_on()
        patch.start()
        self.addCleanup(patch.stop)

    def _cells(self):
        out = {}
        for event_id, suffix, key, cast in (('ev.2024-07.summer', 'b4', 'b', 'cast.04'),
                                            ('ev.2024-04.m16.meet', 'b2', 'a', 'cast.16'),
                                            ('ev.2024-07.summer', 'b4', 'a', 'cast.08')):
            event, beat, option = _fixture_option(event_id, suffix, key)
            casts = model.cast_data(event)
            slot = next(s for s, c in casts['slots'].items() if c == cast)
            out[(key, cast)] = score_table.cell(beat, option, slot, casts['mbti'][cast])[1]
        return out

    def test_score_table_sees_the_override(self):
        before = self._cells()
        self.assertEqual(before[('b', 'cast.04')]['tag'], 'moved')
        self.assertEqual(before[('a', 'cast.16')]['tag'], 'hurt')
        with OverrideSeed([_row(LUA_B, 'cast.04', 'flutter'), _row(MOA_A, 'cast.16', None)]):
            after = self._cells()
            self.assertEqual(emotion_override.unplaced(), [])
        self.assertEqual(after[('b', 'cast.04')]['tag'], 'flutter')
        self.assertEqual(after[('a', 'cast.16')]['tag'], None)
        self.assertEqual(after[('a', 'cast.08')], before[('a', 'cast.08')])       # another cell is untouched
        for k in before:
            self.assertEqual(after[k]['given'], before[k]['given'])                # the score never changes

    def test_export_rows_see_the_override(self):
        def rows():
            event, beat, option = _fixture_option('ev.2024-07.summer', 'b4', 'b')
            slot = next(s for s, c in model.cast_data(event)['slots'].items() if c == 'cast.04')
            return score_table.shift_rows(beat, option, slot, model.cast_data(event)['mbti']['cast.04'])
        before = {r.get('emotion') for r in rows() if 'from' not in r}
        with OverrideSeed([_row(LUA_B, 'cast.04', 'flutter')]):
            after = {r.get('emotion') for r in rows() if 'from' not in r}
        self.assertIn('moved', before)
        self.assertIn('flutter', after)
        self.assertNotIn('moved', after)

    def test_unplaced_names_a_stale_row(self):
        with OverrideSeed([_row(LUA_B, 'cast.16', 'flutter')]):     # 모아 is not bound in July
            self.assertEqual(emotion_override.unplaced(), [(LUA_B, 'cast.16')])


class MigrationTest(unittest.TestCase):
    def _module(self):
        path = ROOT / 'db/migrations/019_emotion_override.py'
        spec = importlib.util.spec_from_file_location('m019', path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    def test_adds_the_table_and_refuses_an_unknown_emotion(self):
        mod = self._module()
        self.assertEqual((mod.FROM_VERSION, mod.TO_VERSION), (19, 20))
        out = mod.migrate({'emotion': [{'emotion_id': 'hurt'}]}, None)
        self.assertEqual(out['emotion_override'], [])
        kept = mod.migrate({'emotion': [{'emotion_id': 'hurt'}], 'emotion_override': [_row(MOA_A, 'cast.16', None)]},
                           None)
        self.assertEqual(len(kept['emotion_override']), 1)
        with self.assertRaises(ValueError):
            mod.migrate({'emotion': [{'emotion_id': 'hurt'}],
                         'emotion_override': [_row(MOA_A, 'cast.16', 'joy')]}, None)


if __name__ == '__main__':
    unittest.main()

import copy
import sys
import unittest
from pathlib import Path

from db.tools.eventsys import conclude

GAME = Path(__file__).resolve().parents[2] / 'renpy/phase3-year-runtime/game'
sys.path.insert(0, str(GAME))
import p2_core


class ParityTests(unittest.TestCase):
    def test_end_emotion(self):
        self.assertEqual(conclude.end_emotion('sulk'), {'endemo': 'sulk', 'emotion': None})

    def test_outcomes(self):
        catalog = {'rules': {'eventOutcome': {'goodMinSum': 5, 'badMaxSum': -5}}}
        for value in (-10, -5, -1, 0, 1, 5, 10):
            self.assertEqual(conclude.outcome(value), p2_core.outcome_for(value, catalog))

    def test_conclusion_table(self):
        catalog = {'casts': {'cast.01': {}, 'cast.04': {}}, 'rules':
                   {'eventOutcome': {'goodMinSum': 5, 'badMaxSum': -5}, 'dropout': {'floorAfterReached': 20}}}
        cases = [
            ({'cast.01': -5}, {'introduced': True}, 30, None),
            ({'cast.01': -5}, {'introduced': True, 'trend.down1': True}, 30, None),
            ({'cast.01': 5}, {'introduced': True, 'trend.down1': True}, 30, None),
            ({'cast.01': 0}, {'introduced': True, 'trend.down1': True}, 30, None),
            ({}, {'introduced': True, 'reached20': True}, 0, None),
            ({}, {'introduced': True}, 19, {'keepMin': 20, 'contenderMin': None}),
            ({}, {'introduced': True}, 60, {'keepMin': 40, 'contenderMin': 60}),
            ({}, {'introduced': True, 'contender': True}, 39, {'keepMin': 40, 'contenderMin': 60}),
        ]
        for tracked, flags, affection, checkpoint in cases:
            with self.subTest(tracked=tracked, flags=flags, affection=affection):
                relationships = {'cast.01': {'affection': affection, 'flags': copy.deepcopy(flags)},
                                 'cast.04': {'affection': 20, 'flags': {}}}
                ours = copy.deepcopy(relationships)
                theirs = {'relationships': copy.deepcopy(relationships)}
                event = {'id': 'sample', 'conclusion': True, 'checkpoint': checkpoint}
                occurrence = {'track': {cid: {'deltaSum': value, 'outcome': conclude.outcome(value)}
                                        for cid, value in tracked.items()}}
                dropped = []
                p2_core._apply_conclusion_rules(theirs, catalog, event, occurrence, dropped)
                result = conclude.settle(ours, 'sample', tracked, checkpoint)
                self.assertEqual(ours, theirs['relationships'])
                self.assertEqual(result['newlyDropped'], dropped)

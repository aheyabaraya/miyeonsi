import copy
import unittest
from unittest import mock

from db.tools.eventsys import budget, scenes
from db.tools.eventsys.model import events, unresolved


class SceneFillTests(unittest.TestCase):
    def test_scene_data_matches_fixtures(self):
        problems, summary = scenes.check()
        self.assertEqual(problems, [])
        self.assertEqual(summary['events'], len(__import__('db.tools.eventsys.event_table', fromlist=['x']).drafted_entries()))   # a registered skeleton has no scene draft yet
        self.assertEqual(summary['scenes'], sum(len(e['scenes']) for e in __import__('db.tools.eventsys.event_table', fromlist=['x']).load_scenes()['events']))

    def test_no_undecided_values_left(self):
        self.assertEqual(unresolved(events()), [])

    def test_scene_block_contract(self):
        block = scenes.scene_block('m05.b4')
        self.assertEqual(block['sceneContextVersion'], 1)
        self.assertEqual(block['choiceAxis']['situationTag'], 'practical_social_task')
        self.assertEqual([p['slot'] for p in block['present']], ['@main', '@a', '@b'])
        self.assertEqual(block['earlierInEvent'][0]['sceneID'], 'ev.2024-05.festival.entry')
        self.assertEqual(len(block['writerRules']), 6)
        with self.assertRaises(KeyError):
            scenes.scene_block('m99.b1')

    def test_checker_reports_broken_scene(self):
        data, registry = scenes.load()
        broken = copy.deepcopy(data)
        scene = broken['events'][1]['scenes'][2]
        scene['weather'] = 'storm'
        scene['season'] = 'winter'
        scene['present'] = ['@main']
        with mock.patch.object(scenes, 'load', return_value=(broken, registry)):
            problems, _ = scenes.check()
        codes = {p.split(':')[0] for p in problems}
        self.assertTrue({'S001', 'S003', 'S009'} <= codes, problems)

    def test_trap_cap_counts_trap_slots_only(self):
        caps = budget.calculate()['R2']['bands']['0']['caps']
        # Score focus (PR #50): a trap beat whose heroine is absent is skipped, so in no calendar run does one
        # heroine stand in both of her trap beats before October (Saeyan: m03.b1 and m07.b4, which opens to Lua).
        self.assertEqual(caps['beforeOctoberPerHeroine']['known'], 1)
        self.assertEqual(caps['perEventPerHeroine']['known'], 1)


if __name__ == '__main__':
    unittest.main()

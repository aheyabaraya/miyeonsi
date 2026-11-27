import unittest
import copy
import json
from unittest.mock import patch

from db.tools.eventsys import budget, simulate
from db.tools.eventsys.model import cast_data, events


class BudgetTests(unittest.TestCase):
    def test_r1_band_passes_both_bounds(self):
        row = budget.calculate()['R1']['bands']['40']
        self.assertEqual(row['status'], 'PASS')
        self.assertTrue(all(row['boundary'].values()))
        self.assertIsNotNone(row['playerMBTI'])

    def test_null_value_bounds_flip_verdict(self):
        fixture = copy.deepcopy(events())
        fixture[0]['beats'] = [{'beatID': 'synthetic.null', 'slots': ['@main'],
                                'options': [{'key': 'a', 'family': 'authored', 'authored': {'@main': None}},
                                            {'key': 'b', 'family': 'authored', 'authored': {'@main': 0}},
                                            {'key': 'c', 'family': 'authored', 'authored': {'@main': 0}}]}]
        main = cast_data()['slots']['@main']
        lower = simulate.run_between_events('letter', main, 40, 'pessimistic', fixture)['checkpoints']['3월'][main]['affection']
        upper = simulate.run_between_events('letter', main, 40, 'optimistic', fixture)['checkpoints']['3월'][main]['affection']
        self.assertLess(lower, upper)
        self.assertEqual(simulate.bound_verdict(lower >= lower, upper >= lower), 'PASS')
        self.assertEqual(simulate.bound_verdict(lower >= upper, upper >= upper), 'UNKNOWN')
        self.assertEqual(simulate.bound_verdict(lower >= upper + 5, upper >= upper + 5), 'FAIL')

    def test_budget_bands_and_missing_representative(self):
        report = budget.calculate()
        self.assertEqual(set(report['R1']['bands']), {'0', '10', '20', '30', '40'})
        self.assertIsNone(report['representatives']['cast.01']['10'])
        self.assertEqual(report['R1']['bands']['10']['status'], 'N/A')
        self.assertEqual(report['R2']['bands']['0']['caps']['beforeOctoberPerHeroine']['includingPending'], 2)

    def test_na_cells_are_excluded_from_aggregation(self):
        self.assertEqual(budget._aggregate({'a': {'status': 'N/A'}, 'b': {'status': 'PASS'}}), 'PASS')
        self.assertEqual(budget._aggregate({'a': {'status': 'N/A'}}), 'N/A')

    def test_trap_caps_from_fixture_rules(self):
        with patch.object(budget.model, 'trap_caps', return_value={
                'perBeat': 0, 'perEventPerHeroine': 1, 'beforeOctoberPerHeroine': 2}):
            result = budget.calculate()
        self.assertEqual(result['R2']['bands']['0']['caps']['perBeat']['status'], 'FAIL')
        self.assertEqual(result['R2']['status'], 'FAIL')

    def test_f27_cut_counts_and_f26_known_item_is_stable(self):
        first = budget.calculate()
        second = budget.calculate()
        self.assertEqual(json.dumps(first, sort_keys=True), json.dumps(second, sort_keys=True))
        self.assertEqual(first['R5']['decision'], 'F27')
        self.assertEqual(first['R5']['bands']['10']['status'], 'PASS')
        # 나츠 under `min` is cut at the May checkpoint (F27). Scene-fill briefly showed `dropped` because the
        # calendar run also applied and settled the year.json copies of the common-event beats; they are skipped now.
        self.assertEqual(first['R5']['bands']['10']['ended']['pessimistic']['cast.08'], ['cut'])
        # F83 replaces the F26 "early 80 accepted" known item (and EV10) with the cap rule.
        self.assertEqual(first['knownItems'][0]['decision'], 'F83')
        self.assertEqual(first['knownItems'][0]['replaces'], ['F26', 'EV10'])
        self.assertEqual(first['knownItems'][0]['releaseDates'],
                         {'cast.01': ['2024-09-08'], 'cast.04': ['2024-09-08'], 'cast.08': ['2024-09-20']})
        self.assertIn('byPolicyBand', first['simultaneous100AtBoundary'])


class F83BudgetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = budget.calculate()

    def test_r1_to_r9_pass(self):
        for name in (f'R{i}' for i in range(1, 10)):
            with self.subTest(rule=name):
                self.assertEqual(self.report[name]['status'], 'PASS')

    def test_r3_no_first_80_before_release(self):
        self.assertEqual(self.report['R3']['decision'], 'F83')
        for band, row in self.report['R3']['bands'].items():
            self.assertEqual(row['tooEarly'], {'pessimistic': [], 'optimistic': []}, band)
        run = {'status': 'COMPLETE', 'first80': {'cast.01': '2024-08-23', 'cast.04': '2024-09-20'},
               'release': {'cast.01': '2024-09-08', 'cast.04': '2024-09-08'}}
        self.assertEqual(budget._too_early(run), ['cast.01'])

    def test_r9_every_heroine_reaches_80_by_october(self):
        release = self.report['knownItems'][0]['releaseDates']
        for cast in ('cast.01', 'cast.04', 'cast.08'):
            with self.subTest(cast=cast):
                row = self.report['R9']['heroines'][cast]
                self.assertEqual(row['status'], 'PASS')
                earliest = row['earliest']['pessimistic']
                self.assertLessEqual(earliest, budget.REACH_BY)
                self.assertGreaterEqual(earliest, release[cast][0])
        # Saeyan's first 80 is the first calendar day on/after her 2024-09-08 release.
        self.assertEqual(self.report['R9']['heroines']['cast.01']['earliest']['pessimistic'], '2024-09-20')
        with patch.object(budget, 'REACH_BY', '2024-09-01'):
            self.assertEqual(budget.calculate()['R9']['status'], 'FAIL')

    def test_runs_respect_the_cap(self):
        main = cast_data()['slots']['@main']
        run = simulate.run_between_events('opt', main, 40, 'pessimistic')
        self.assertEqual(run['metOn'], {'cast.01': '2024-03-08', 'cast.04': '2024-03-08', 'cast.08': '2024-03-29'})
        for month in ('3월', '5월', '7월'):
            for cid, point in run['checkpoints'][month].items():
                self.assertLessEqual(point['affection'], 75, (month, cid))
        with patch.object(simulate.rules, 'cap_rule', return_value=None):
            uncapped = simulate.run_between_events('opt', main, 40, 'pessimistic')
        self.assertLess(uncapped['first80'][main], run['first80'][main])

    def test_october_plus5_slots(self):
        october = self.report['octoberPlus5']
        self.assertEqual(october['status'], 'PASS')
        self.assertEqual(set(october['heroines']), {'cast.01', 'cast.04', 'cast.08'})
        # EV16: Saeyan keeps exactly two +5 beats in October.
        self.assertEqual(october['heroines']['cast.01']['beats'], ['m10.b4', 'm10.b6'])
        fixture = copy.deepcopy(events(check_trap_caps=False))
        event = next(item for item in fixture if item['monthKey'] == '2024-10')
        for beat in event['beats']:
            if beat['beatID'] in ('m10.b4', 'm10.b6'):
                beat['capSlots'] = sorted(set(beat.get('capSlots', [])) | {'@main'})
        changed = budget.october_plus5(fixture)
        self.assertEqual(changed['status'], 'FAIL')
        self.assertEqual(changed['heroines']['cast.01']['beats'], [])

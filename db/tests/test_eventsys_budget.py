import unittest
import copy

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
        self.assertEqual(report['R2']['bands']['0']['caps']['beforeOctoberPerHeroine']['includingPending'], 2)

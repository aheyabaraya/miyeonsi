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
        self.assertEqual(first['knownItems'][0]['decision'], 'F26')
        self.assertEqual(first['knownItems'][0]['fixWith'], 'EV16')
        self.assertIn('byPolicyBand', first['simultaneous100AtBoundary'])

import unittest

from db.tools.eventsys import open as availability, window
from db.tools.eventsys.model import prototype_data


class WindowTests(unittest.TestCase):
    """F83 design-time window (db/tools/eventsys/window.py): first met + 6 months, all open by 2024-09-20."""

    def test_add_months_clamps_to_month_end(self):
        self.assertEqual(window.add_months('2024-03-08', 6), '2024-09-08')
        self.assertEqual(window.add_months('2024-08-31', 1), '2024-09-30')
        self.assertEqual(window.add_months('2024-11-15', 3), '2025-02-15')

    def test_window_opens_by_latest(self):
        self.assertEqual((window.MONTHS, window.LATEST), (6, '2024-09-20'))
        self.assertEqual(window.opens('2024-03-08'), '2024-09-08')
        self.assertEqual(window.opens('2024-03-29'), '2024-09-20')   # 9/29 -> capped at 9/20
        self.assertEqual(window.opens(None), '2024-09-20')

    def test_too_early(self):
        self.assertTrue(window.too_early('2024-08-23', '2024-03-08'))
        self.assertFalse(window.too_early('2024-09-20', '2024-03-08'))
        self.assertFalse(window.too_early('2024-09-20', '2024-03-29'))
        self.assertTrue(window.too_early('2024-07-19', '2024-03-29'))
        self.assertFalse(window.too_early(None, '2024-03-08'))

    def test_not_a_game_rule(self):
        # The game has no ceiling: the runtime never imports the window.
        from pathlib import Path
        game = Path(window.__file__).resolve().parents[3] / 'renpy/phase3-year-runtime/game'
        for path in game.glob('*.py'):
            text = path.read_text(encoding='utf-8')
            with self.subTest(path=path.name):
                self.assertNotIn('affection_cap', text)
                self.assertNotIn('affectionCap', text)


class LadderPacingTests(unittest.TestCase):
    """F83 ladder pacing data: rung thresholds, earliest dates, minimum gap, beats per rung."""

    def test_fixture_values(self):
        ladder = prototype_data()['ladder']
        self.assertEqual(ladder['thresholds'], [20, 35, 55])
        self.assertEqual(ladder['beatsPerRung'], [2, 1, 3])
        self.assertEqual(ladder['earliest'], ['2024-04-19', '2024-06-21', '2024-09-20'])
        self.assertEqual(ladder['minGapDays'], 28)

    def test_earliest_and_gap(self):
        self.assertFalse(availability.ladder(1, 30, 0, date='2024-03-29'))
        self.assertTrue(availability.ladder(1, 30, 0, date='2024-04-19'))
        self.assertTrue(availability.ladder(1, 0, 0, walk=True, date='2024-04-19'))
        self.assertFalse(availability.ladder(2, 40, 1, date='2024-05-24', last='2024-04-19'))
        self.assertTrue(availability.ladder(2, 40, 1, date='2024-06-21', last='2024-04-19'))
        self.assertFalse(availability.ladder(2, 30, 1, date='2024-06-21', last='2024-04-19'))
        self.assertFalse(availability.ladder(3, 60, 2, date='2024-08-23', last='2024-06-21'))
        self.assertTrue(availability.ladder(3, 60, 2, date='2024-09-20', last='2024-06-21'))
        # Without a date (older callers) only thresholds and order apply.
        self.assertTrue(availability.ladder(2, 40, 1))


if __name__ == '__main__':
    unittest.main()

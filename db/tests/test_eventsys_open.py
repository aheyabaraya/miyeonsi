import unittest

from db.tools.eventsys import open as availability


class OpenTests(unittest.TestCase):
    def test_ladder_and_checkpoint(self):
        self.assertTrue(availability.ladder(1, 0, 0, walk=True))
        self.assertFalse(availability.ladder(2, 40, 0))
        self.assertTrue(availability.ladder(2, 40, 1))
        self.assertEqual([availability.checkpoint(month)['presenceFloor'] for month in ('5월', '7월', '10월')], [20, 40, 75])

    def test_presence_and_boundary(self):
        rows = {cid: {'affection': value, 'flags': {}} for cid, value in
                [('cast.01', 80), ('cast.04', 45), ('cast.08', 42)]}
        self.assertEqual(availability.presence(rows, {}, '5월'), ['cast.01', 'cast.04', 'cast.08'])
        self.assertEqual(availability.focus(rows, {'cast.04': 1, 'cast.08': 1}), 'cast.04')
        self.assertTrue(availability.boundary(rows['cast.01']))
        rows['cast.01']['flags']['cut'] = True
        self.assertFalse(availability.boundary(rows['cast.01']))

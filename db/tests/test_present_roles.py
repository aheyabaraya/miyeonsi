#!/usr/bin/env python3
"""Scene `present` roles reach the stage (Founder play check 2026-11-27: m03.b6 showed nobody)."""
import json, pathlib, sys, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'tools'))
from yeardb import core  # noqa: E402

B6 = 'p3.common.m03.b6'


class PresentRoleTests(unittest.TestCase):
    def setUp(self):
        self.conn = core.build()
        self.addCleanup(self.conn.close)

    def _roles(self, beat_id):
        extra = self.conn.execute('SELECT extra_json FROM template_beat WHERE beat_id=?', (beat_id,)).fetchone()[0]
        return json.loads(extra).get('presentRoles') or []

    def test_focus_beat_resolves_from_the_walk_choice(self):
        self.assertEqual(self._roles(B6), ['@focus'])
        by_choice, unresolved = core.resolve_present_roles(self.conn, 'p3.common.m03', B6, ['@focus'])
        self.assertEqual(unresolved, [])
        self.assertEqual(by_choice, [
            {'optionID': 'p3.common.m03.b5.choice.a', 'castIDs': ['cast.01']},
            {'optionID': 'p3.common.m03.b5.choice.b', 'castIDs': ['cast.04']},
            {'optionID': 'p3.common.m03.b5.choice.c', 'castIDs': ['cast.08']}])

    def test_prototype_scenes_have_no_unresolved_role(self):
        self.assertEqual(core.check_present_roles(self.conn, {}), [])
        with_roles = [row[0] for row in self.conn.execute('SELECT beat_id FROM template_beat ORDER BY beat_id')
                      if self._roles(row[0])]
        self.assertEqual(with_roles, [B6])

    def test_export_writes_active_cast_by_choice(self):
        year = core.db_to_year(self.conn)
        event = next(e for e in year['events'] if e['id'] == 'p3.common.m03')
        b6 = next(b for b in event['beatChain'] if b['id'] == B6)
        self.assertEqual(b6['activeCastIDs'], [])
        self.assertNotIn('presentRoles', b6)
        self.assertEqual([row['castIDs'] for row in b6['activeCastByChoice']], [['cast.01'], ['cast.04'], ['cast.08']])

    def test_unresolvable_role_fails_unless_listed_with_reason(self):
        self.conn.execute("UPDATE choice_option SET favors_slot=NULL WHERE beat_id='p3.common.m03.b5'")
        problems = core.check_present_roles(self.conn, {})
        self.assertEqual(problems, [f'present_roles_unresolved: {B6} present role @focus resolves to no cast'])
        listed = {'present_roles_unresolved': {'entries': [{'beatID': B6, 'role': '@focus', 'reason': 'test deferral'}]}}
        self.assertEqual(core.check_present_roles(self.conn, listed), [])
        no_reason = {'present_roles_unresolved': {'entries': [{'beatID': B6, 'role': '@focus', 'reason': ' '}]}}
        self.assertTrue(any('without a reason' in p for p in core.check_present_roles(self.conn, no_reason)))

    def test_unknown_slot_and_stale_exception_fail(self):
        extra = json.dumps({'activeCastIDs': [], 'presentRoles': ['@c']})
        self.conn.execute("UPDATE template_beat SET extra_json=? WHERE beat_id='p3.common.m05.b1'", (extra,))
        problems = core.check_present_roles(self.conn, {
            'present_roles_unresolved': {'entries': [{'beatID': B6, 'role': '@focus', 'reason': 'old deferral'}]}})
        self.assertIn('present_roles_unresolved: p3.common.m05.b1 present role @c resolves to no cast', problems)
        self.assertIn(f'present_roles_unresolved: {B6} @focus resolves now; remove it from the pending file', problems)


if __name__ == '__main__':
    unittest.main()

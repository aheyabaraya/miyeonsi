#!/usr/bin/env python3
"""Event table (2026-11-28): the one registry of the events the generation pipeline handles.

Offline. Checks the registry contract and that the four common events still read exactly what the tools used to
hard-code (IDs, owned prefixes, calendar slots), so moving the list into data changed no output."""
import json
import pathlib
import sys
import unittest

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
from db.tools.eventsys import event_table, model, scene_seed  # noqa: E402

LEGACY_COMMON = {
    'ev.2024-03.opening': ('p3.common.m03', 'm03', 'p3.cal.2024-03-29'),
    'ev.2024-05.festival': ('p3.common.m05', 'm05', 'p3.cal.2024-05-24'),
    'ev.2024-07.summer': ('p3.common.m07', 'm07', 'p3.cal.2024-07-19'),
    'ev.2024-10.exam': ('p3.common.m10', 'm10', 'p3.cal.2024-10-24'),
}


class Table(unittest.TestCase):
    def test_common_events_keep_their_legacy_ids(self):
        for eid, (game, prefix, entry) in LEGACY_COMMON.items():
            row = event_table.entry(eid)
            self.assertEqual((row['gameEventID'], row['prefix'], row['calendar']['entryID'], row['kind']),
                             (game, prefix, entry, 'common_slots'))
            self.assertEqual(row['calendar']['where'], 'after')

    def test_owned_prefixes_keep_the_legacy_five(self):
        owned = event_table.owned_prefixes()
        self.assertEqual(owned[:4], ('p3.common.m03', 'p3.common.m05', 'p3.common.m07', 'p3.common.m10'))
        self.assertIn('p3.common.opening_gate', owned)
        self.assertEqual(scene_seed.OWNED_PREFIXES, owned)

    def test_every_row_points_at_real_files(self):
        for row in event_table.entries():
            self.assertTrue((REPO / row['linesFile']).is_file(), row['linesFile'])
            self.assertTrue(event_table.scene_path(row).is_file(), row['sceneFile'])
            self.assertTrue(any(row['gameEventID'].startswith(p) for p in row['ownedPrefixes']))
            if row['kind'] == 'heroine_short':
                self.assertTrue((REPO / row['templateFile']).is_file())

    def test_scene_events_are_all_registered_and_in_table_order(self):
        merged = event_table.load_scenes()
        self.assertEqual([e['eventID'] for e in merged['events']],
                         [r['eventID'] for r in event_table.entries() if r['eventID'] in
                          {e['eventID'] for e in merged['events']}])

    def test_game_beat_ids(self):
        row = event_table.entry('ev.2024-05.festival')
        self.assertEqual(event_table.game_beat_id(row, 'ev.2024-05.festival.entry', 'entry'), 'p3.common.m05.entry')
        self.assertEqual(event_table.game_beat_id(row, 'm05.b3', 'beat'), 'p3.common.m05.b3')
        self.assertEqual(event_table.game_beat_id(row, 'ev.2024-05.festival.ending', 'ending'), 'p3.common.m05.end')
        self.assertEqual(event_table.design_of('p3.common.m07.b2.choice.a'), 'ev.2024-07.summer')
        self.assertIsNone(event_table.design_of('p3.saeyan.a01'))

    def test_slots_by_kind(self):
        self.assertEqual(event_table.slot_cast(event_table.entry('ev.2024-03.opening')),
                         {'@main': 'cast.01', '@a': 'cast.04', '@b': 'cast.08'})
        for row in event_table.entries('heroine_short'):
            self.assertEqual(list(event_table.slot_cast(row)), ['@main'])

    def test_heroine_templates_are_valid_and_always_shown(self):
        for event in model.heroine_events():
            self.assertEqual(list(event['slotCandidates']), ['@main'])
            for beat in event['beats']:
                self.assertEqual(beat['focus'], {'mode': 'shared', 'open': ['@main']})
        self.assertEqual([e['eventID'] for e in model.events()],
                         [e['eventID'] for e in model.registered_events()][:4])

    def test_change_store_constraints_accept_every_table_event(self):
        """The Supabase change store checks chapter and scene IDs in SQL; the latest migration must accept every
        event and scene of the table (the first site decision for ev.2024-03.m12.meet failed on the old list)."""
        import re
        sql = (REPO / 'tools/collab-site/supabase/migrations/20261128010000_event_table_chapters.sql').read_text(encoding='utf-8')
        chapter = re.search(r"chapter ~ '([^']+)'", sql).group(1).replace('[.]', '\\.')
        scene = re.search(r"scene_id ~ '([^']+)'", sql).group(1).replace('[.]', '\\.')
        for event in event_table.load_scenes()['events']:
            self.assertRegex(event['eventID'], chapter)
            for item in event['scenes']:
                sid = item['sceneID']
                self.assertRegex(sid, scene)
                belongs = (sid.startswith(event['eventID'] + '.') or sid[1:3] == event['eventID'][8:10]
                           or '.' + sid.split('.')[0] + '.' in event['eventID'])
                self.assertTrue(belongs, (event['eventID'], sid))

    def test_a_malformed_row_is_refused(self):
        import tempfile
        data = json.loads((REPO / 'docs/design/scene-fill/event-table.json').read_text(encoding='utf-8'))
        bad = json.loads(json.dumps(data))
        bad['events'][0]['kind'] = 'unknown'
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / 'event-table.json'
            path.write_text(json.dumps(bad), encoding='utf-8')
            with self.assertRaises(event_table.EventTableError):
                event_table.load(path)
            bad = json.loads(json.dumps(data))
            bad['events'].append(dict(bad['events'][0]))
            path.write_text(json.dumps(bad), encoding='utf-8')
            with self.assertRaises(event_table.EventTableError):
                event_table.load(path)


if __name__ == '__main__':
    unittest.main()

#!/usr/bin/env python3
"""F16 runtime: main-build saves taken inside or after the 30 scene events open in the merged game.

The states in tests/phase9/f16-main-saves were made by playing the main build (df2e682) with
tests/phase9/make_f16_main_saves.py (see its docstring). They are save-compatibility fixtures, not balance
witnesses: their affection values are whatever that build produced. Policy (save contract 21.2, RC2):
- the whole day done -> history merged into one completed event, nothing re-judged;
- inside a merged event before any choice in it -> back to the event start (rewound), no effect twice;
- inside a merged event after a choice in it -> not moved (incompatible, safe-point reason; RC27 opens
  the latest good save of the same run);
- the original save object is never changed.
"""
import copy, json, pathlib, unittest
import save_lib as L
from save_lib import core, save_contract

FIX = pathlib.Path(__file__).parent / 'f16-main-saves'
NEW = L.format5()

def with_added_casts(old):
    """Affection of a loaded old save: what the save had, plus the casts PR #59 added (the 13 generated heroines) at the
    save's initial-profile value (migration policy `add`, reviewed in save_migrations.json). Nothing else changes."""
    initial = NEW['raw']['initialProfiles'][old['initialStateProfile']]['affection']
    expected = {c: r['affection'] for c, r in old['relationships'].items()}
    expected.update({c: v for c, v in initial.items() if c not in expected})
    return expected

MAIN_SAEYAN = '96e5b67ec9c7d8bfd43d6f3753b46c75d9d198ae1d928dc37be1b1933a1ba15d'


def saved(name):
    return json.loads((FIX / (name + '.json')).read_text(encoding='utf-8'))


class EventMerge(unittest.TestCase):
    def load(self, name):
        old = saved(name)
        self.assertEqual(old['structureFingerprint'], MAIN_SAEYAN)
        original = copy.deepcopy(old)
        result = core.prepare_load(old, NEW)
        self.assertEqual(old, original, 'Loading must leave the source save untouched')
        return original, result

    def test_march_night_merges_history(self):
        old, (status, loaded, reason) = self.load('march-night')
        self.assertEqual(status, save_contract.MIGRATED, reason)
        self.assertEqual(loaded['completedEvents'].count('p3.common.m03'), 1)
        self.assertFalse(any(e.startswith('p3.common.m03.') for e in loaded['completedEvents']))
        occurrence = loaded['occurrences']['p3.cal.2024-03-29/p3.common.m03/1']
        self.assertTrue(occurrence['completed'])
        self.assertTrue(all(row['outcome'] is None for row in occurrence['track'].values()))
        parts = [o for o in old['occurrences'].values() if (o['eventID'] or '').startswith('p3.common.m03.')]
        for cid, row in occurrence['track'].items():
            self.assertEqual(row['deltaSum'], sum(o['track'][cid]['deltaSum'] for o in parts if cid in o['track']))
        self.assertEqual(loaded['calendar']['mandatoryIndex'],
                         len(NEW['calendar']['p3.cal.2024-03-29']['mandatoryEvents']))
        self.assertEqual({c: r['affection'] for c, r in loaded['relationships'].items()}, with_added_casts(old))
        for cid in ('cast.01', 'cast.04', 'cast.08'):    # past judgments are not replayed
            flags = loaded['relationships'][cid]['flags']
            self.assertFalse(any(f.startswith('concl.') or f in ('trend.down1', 'dropped', 'cut') for f in flags))
        core.validate_state(loaded, NEW)

    def test_march_b1_before_choice_rewinds_without_duplicate_effect(self):
        old, (status, loaded, reason) = self.load('march-b1-choice')
        self.assertEqual(status, save_contract.REWOUND, reason)
        self.assertEqual(loaded['cursor']['eventID'], 'p3.common.m03')
        self.assertEqual(core.current_node(loaded, NEW)['beat'], 'p3.common.m03.entry')
        self.assertEqual({c: r['affection'] for c, r in loaded['relationships'].items()}, with_added_casts(old))
        live = loaded['occurrences']['p3.cal.2024-03-29/p3.common.m03/1']
        self.assertFalse(live['completed'])
        self.assertTrue(all(row['deltaSum'] == 0 for row in live['track'].values()))
        self.assertFalse(any(e.startswith('p3.common.m03') for e in loaded['completedEvents']))
        # The rewound save plays on with real commands.
        _after, status = core.execute(loaded, NEW, core.command_for(loaded, 'advance'))
        self.assertEqual(status, 'Committed')

    def test_entry_scene_rewinds(self):
        _old, (status, loaded, reason) = self.load('march-entry')
        self.assertEqual(status, save_contract.REWOUND, reason)
        self.assertEqual(loaded['cursor']['eventID'], 'p3.common.m03')
        self.assertEqual(core.current_node(loaded, NEW)['beat'], 'p3.common.m03.entry')

    def test_march_b2_after_b1_choice_needs_safe_point(self):
        _old, (status, loaded, reason) = self.load('march-b2')
        self.assertEqual(status, save_contract.INCOMPATIBLE)
        self.assertIsNone(loaded)
        self.assertEqual(reason, save_contract.SAFE_POINT_REASON)

    def test_october_24_night_opens(self):
        _old, (status, loaded, reason) = self.load('october-night')
        self.assertEqual(status, save_contract.MIGRATED, reason)
        for month in ('m03', 'm05', 'm07', 'm10'):
            self.assertEqual(loaded['completedEvents'].count('p3.common.' + month), 1)
            self.assertFalse(any(e.startswith('p3.common.%s.' % month) for e in loaded['completedEvents']))
        self.assertEqual(loaded['calendar']['entryID'], 'p3.cal.2024-10-24')
        after, status = core.execute(loaded, NEW, core.command_for(loaded, 'next_day'))
        self.assertEqual(status, 'Committed')
        self.assertEqual(after['calendar']['entryID'], 'p3.cal.2024-10-25')


if __name__ == '__main__':
    unittest.main()

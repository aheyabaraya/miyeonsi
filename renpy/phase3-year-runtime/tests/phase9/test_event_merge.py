"""F16 save migration against frozen df2e682 format-5 game data.

The fixture files were copied with ``git show df2e682:<game/data path>``.
This module is written for the separate test runner; it is not a generated save.
"""
import copy
import json
import pathlib
import unittest

import save_lib as L
from save_lib import core, save_contract


FIXTURES = pathlib.Path(__file__).parent / 'fixtures'
OLD = L.content_loader.build_catalog(
    json.loads((FIXTURES / 'main-story.json').read_text(encoding='utf-8')),
    json.loads((FIXTURES / 'main-text.ko.json').read_text(encoding='utf-8')))
NEW = L.format5()


def advance(state):
    mode = state['mode']
    if mode == 'calendar':
        kind, item = 'begin', None
    elif mode == 'night':
        kind, item = 'next_day', None
    elif mode == 'agenda':
        kind, item = 'rest', None
    elif mode == 'story':
        node = core.current_node(state, OLD)
        if node['kind'] == 'choice':
            kind = 'choose'
            item = next(option['id'] for option in node['options']
                        if core.evaluate(option.get('requires'), state, OLD))
        else:
            kind, item = 'advance', None
    else:
        raise AssertionError('Unexpected old-catalog mode: ' + mode)
    next_state, result = core.execute(state, OLD, core.command_for(state, kind, item))
    assert result == 'Committed'
    return next_state


def old_state(stop, run_id):
    state = core.new_run(OLD, '검수', run_id, profile_id='qa.initial.0', comparison='gt')
    for _ in range(5000):
        if stop(state):
            return state
        state = advance(state)
    raise AssertionError('Old-catalog position not reached')


class EventMerge(unittest.TestCase):
    def load(self, old):
        original = copy.deepcopy(old)
        result = core.prepare_load(old, NEW)
        self.assertEqual(old, original, 'Loading must leave the source save untouched')
        return result

    def test_march_night_merges_history(self):
        old = old_state(lambda s: s['mode'] == 'night' and s['calendar']['entryID'] == 'p3.cal.2024-03-29',
                        'f16-march-night')
        status, loaded, reason = self.load(old)
        self.assertEqual(status, save_contract.MIGRATED, reason)
        self.assertEqual(loaded['completedEvents'].count('p3.common.m03'), 1)
        self.assertFalse(any(e.startswith('p3.common.m03.') for e in loaded['completedEvents']))
        occurrence = loaded['occurrences']['p3.cal.2024-03-29/p3.common.m03/1']
        self.assertTrue(occurrence['completed'])
        self.assertTrue(all(row['outcome'] is None for row in occurrence['track'].values()))
        self.assertEqual(loaded['calendar']['mandatoryIndex'],
                         len(NEW['calendar']['p3.cal.2024-03-29']['mandatoryEvents']))

    def test_march_b1_before_choice_rewinds_without_duplicate_effect(self):
        old = old_state(lambda s: s['mode'] == 'story' and s['cursor']['eventID'] == 'p3.common.m03.b1'
                        and core.current_node(s, OLD)['kind'] == 'choice', 'f16-march-b1')
        before_affection = {cid: row['affection'] for cid, row in old['relationships'].items()}
        status, loaded, reason = self.load(old)
        self.assertEqual(status, save_contract.REWOUND, reason)
        self.assertEqual(loaded['cursor']['eventID'], 'p3.common.m03')
        self.assertEqual(loaded['cursor']['nodeID'], NEW['events']['p3.common.m03']['start'])
        self.assertEqual({cid: row['affection'] for cid, row in loaded['relationships'].items()}, before_affection)
        self.assertEqual(loaded['occurrences']['p3.cal.2024-03-29/p3.common.m03/1']['track']['cast.01']['deltaSum'], 0)

    def test_march_b2_after_b1_choice_needs_safe_point(self):
        old = old_state(lambda s: s['mode'] == 'story' and s['cursor']['eventID'] == 'p3.common.m03.b2',
                        'f16-march-b2')
        status, loaded, reason = self.load(old)
        self.assertEqual(status, save_contract.INCOMPATIBLE)
        self.assertIsNone(loaded)
        self.assertEqual(reason, save_contract.SAFE_POINT_REASON)

    def test_entry_scene_rewinds(self):
        old = old_state(lambda s: s['mode'] == 'story' and s['cursor']['eventID'] == 'p3.common.m03.entry',
                        'f16-march-entry')
        status, loaded, reason = self.load(old)
        self.assertEqual(status, save_contract.REWOUND, reason)
        self.assertEqual(loaded['cursor']['eventID'], 'p3.common.m03')
        self.assertEqual(loaded['cursor']['nodeID'], NEW['events']['p3.common.m03']['start'])

    def test_october_24_night_opens(self):
        old = old_state(lambda s: s['mode'] == 'night' and s['calendar']['entryID'] == 'p3.cal.2024-10-24',
                        'f16-october-night')
        status, loaded, reason = self.load(old)
        self.assertEqual(status, save_contract.MIGRATED, reason)
        self.assertIn('p3.common.m10', loaded['completedEvents'])
        self.assertEqual(loaded['calendar']['entryID'], 'p3.cal.2024-10-24')

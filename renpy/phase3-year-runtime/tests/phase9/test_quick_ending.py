"""Quick-ending departure path in the real format-5 catalog."""
import copy
import unittest

import save_lib as L
from save_lib import core, save_contract

CAT = L.format5()
JULY = 'p3.common.m07'


def step(state, kind='advance', item=None):
    after, status = core.execute(state, CAT, core.command_for(state, kind, item))
    assert status == 'Committed', status
    return after


def choose(node, favor_main=True):
    options = [o for o in node['options'] if core.evaluate(o.get('requires'), choose.state, CAT)]
    rank = max if favor_main else min
    return rank(options, key=lambda o: sum(e['amount'] for e in o.get('effects', [])
                                          if e['kind'] == 'affection' and e['gameCastID'] == 'cast.01'))['id']


def advance(state, stop, favor_main=True):
    for _ in range(6000):
        if stop(state):
            return state
        mode = state['mode']
        if mode == 'calendar':
            state = step(state, 'begin')
        elif mode == 'night':
            state = step(state, 'next_day')
        elif mode == 'agenda':
            state = step(state, 'rest')
        elif mode == 'story':
            node = core.current_node(state, CAT)
            choose.state = state
            state = step(state, 'choose', choose(node, favor_main)) if node['kind'] == 'choice' else step(state)
        else:
            raise AssertionError('unexpected mode: ' + mode)
    raise AssertionError('target not reached')


class QuickEndingFlow(unittest.TestCase):
    def july_close(self, lua, natsu, lua_flags=None, natsu_flags=None):
        state = core.new_run(CAT, '검수', 'quick-july', profile_id='qa.initial.0')
        state = advance(state, lambda s: s['mode'] == 'story' and s['cursor']['eventID'] == JULY)
        for cid, affection, flags in (('cast.01', 45, {'introduced': True, 'trend.down1': True}),
                                      ('cast.04', lua, {'introduced': True, **(lua_flags or {})}),
                                      ('cast.08', natsu, {'introduced': True, **(natsu_flags or {})})):
            state['relationships'][cid]['affection'] = affection
            present = state['relationships'][cid]['flags'].get('present')
            state['relationships'][cid]['flags'] = {**flags, **({'present': True} if present else {})}
        # Choose the low-scoring authored options so the second bad result causes departure.
        state = advance(state, lambda s: s['cursor']['eventID'] == JULY and
                        core.current_node(s, CAT)['kind'] == 'complete', favor_main=False)
        state['relationships']['cast.04']['affection'] = lua
        state['relationships']['cast.08']['affection'] = natsu
        self.assertLessEqual(state['occurrences'][state['cursor']['occurrenceID']]['track']['cast.01']['deltaSum'], -5)
        state = step(state)
        if state['mode'] == 'story' and state['cursor']['eventID'] != JULY:
            state = advance(state, lambda s: s['ending'] is not None, favor_main=False)
        return state

    def test_lua_and_completion(self):
        state = self.july_close(85, 60)
        self.assertEqual(state['ending']['endingID'], 'draft.guest.04.quick')
        self.assertEqual(state['ending']['reason'], 'all_departed')
        self.assertEqual(state['cursor']['eventID'], 'p3.lua.ending.quick')
        mid = advance(state, lambda s: s['cursor']['eventID'] == 'p3.lua.ending.quick' and
                      core.current_node(s, CAT)['kind'] == 'choice', favor_main=False)
        status, loaded, reason = core.prepare_load(copy.deepcopy(mid), CAT)
        self.assertEqual(status, save_contract.READY, reason)
        self.assertEqual(loaded['cursor'], mid['cursor'])
        finished = advance(mid, lambda s: s['mode'] == 'ending', favor_main=False)
        self.assertTrue(finished['endingSeen'])

    def test_natsu_tie_and_below_threshold(self):
        for lua, natsu, expected in ((60, 85, 'draft.guest.08.quick'),
                                     (85, 85, 'draft.guest.04.quick'),
                                     (70, 60, 'draft.common.early_close')):
            with self.subTest(lua=lua, natsu=natsu):
                self.assertEqual(self.july_close(lua, natsu)['ending']['endingID'], expected)

    def test_cut_guest_excluded(self):
        self.assertEqual(self.july_close(85, 60, {'cut': True})['ending']['endingID'],
                         'draft.common.early_close')
        checkpoint = self.july_close(35, 60)
        self.assertTrue(checkpoint['relationships']['cast.04']['flags'].get('cut'))
        self.assertEqual(checkpoint['ending']['endingID'], 'draft.common.early_close')

    def test_previous_structure_migrates(self):
        state = core.new_run(CAT, '검수', 'old-quick', profile_id='qa.initial.0')
        state['structureFingerprint'] = 'b30882ad780ff8b44cfc5e0f4234af4847dbba7195d745bdb5c989a0e71d246c'
        status, loaded, reason = core.prepare_load(state, CAT)
        self.assertEqual(status, save_contract.MIGRATED, reason)
        self.assertEqual(loaded['structureFingerprint'], CAT['structureFingerprint'])


if __name__ == '__main__':
    unittest.main()

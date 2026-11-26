#!/usr/bin/env python3
"""Scene-fill prototype events in the shipped catalog (one game event per scene).

Narrow flow checks with real commands on the exported year.json:
- March: walk with 루아 in b5 -> b6 plays only 루아's lines and scores only her (effect `when`).
- the March wrap-up shows exactly one conclusion line per heroine, matching the month sum
  (condition groupOutcome over the beat events).
- May b2 memory option: +5 only for the heroine with the March walk memory.
- every scene-fill event carries its scene background and badge sceneInfo.
"""
import json, pathlib, unittest
import save_lib as L
from save_lib import core

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCENES = json.loads((ROOT.parents[1] / 'docs/design/scene-fill/scenes.json').read_text())
CAT = core.compile_catalog(L.YEAR)


def step(state, kind='advance', item=None):
    after, status = core.execute(state, CAT, core.command_for(state, kind, item))
    assert status == 'Committed', status
    return after


def play_until(state, stop, choose):
    """Advance with real commands. `choose(node)` returns an option ID; rest on agenda."""
    for _ in range(4000):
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
            state = step(state, 'choose', choose(node, state)) if node['kind'] == 'choice' else step(state)
        else:
            raise AssertionError('stuck in ' + mode)
    raise AssertionError('stop not reached')


def shown(state, event_id):
    return [row['id'] for row in state['transcript'] if row['id'].startswith(event_id + '.')]


def neutral(node, state):
    """Saeyan-neutral available option: the scripted QA route stays as before; scene-fill picks are explicit."""
    return min([o for o in node['options'] if core.evaluate(o.get('requires'), state, CAT)], key=lambda o: (abs(sum(e['amount'] for e in o['effects']
                                                       if e['kind'] == 'affection' and e['gameCastID'] == 'cast.01')),
                                                o.get('displayOrder', 0)))['id']


class SceneFillFlow(unittest.TestCase):
    def test_march_walk_partner_drives_b6_and_wrap_up(self):
        picks = {'p3.common.m03.b5': 'p3.common.m03.b5.choice.b',     # walk with 루아
                 'p3.common.m03.b6': 'p3.common.m03.b6.choice.b'}     # library (I): 루아 INFP +5
        choose = lambda node, state: picks.get(node['eventID']) or neutral(node, state)
        state = core.new_run(CAT, '검수', 'scene-fill', profile_id='qa.initial.0', comparison='gt')
        before = play_until(state, lambda s: s['cursor'].get('eventID') == 'p3.common.m03.b6', choose)
        lua_before = core.affection(before, 'cast.04')
        state = play_until(before, lambda s: 'p3.common.m03.b6' in s['completedEvents'], choose)
        self.assertEqual(core.affection(state, 'cast.04'), lua_before + 5)
        self.assertEqual(core.affection(state, 'cast.01'), core.affection(before, 'cast.01'))
        lines = [CAT['nodes'][i] for i in shown(state, 'p3.common.m03.b6') if i in CAT['nodes']]
        speakers = {n.get('speaker') for n in lines}
        self.assertIn('lua', speakers)
        self.assertFalse({'saeyan', 'natsu'} & speakers)
        state = play_until(state, lambda s: 'p3.common.m03.end' in s['completedEvents'], choose)
        concl = [CAT['nodes'][i] for i in shown(state, 'p3.common.m03.end') if CAT['nodes'][i].get('condition', {}).get('kind') == 'groupOutcome']
        self.assertEqual(sorted(n['condition']['gameCastID'] for n in concl), ['cast.01', 'cast.04', 'cast.08'])
        for node in concl:
            self.assertEqual(core.group_outcome(state, CAT, 'p3.common.m03', node['condition']['gameCastID']), node['condition']['outcome'])
        self.assertEqual(core.group_outcome(state, CAT, 'p3.common.m03', 'cast.04'), 'good')

    def test_may_memory_option_rewards_only_the_walk_partner(self):
        picks = {'p3.common.m03.b5': 'p3.common.m03.b5.choice.b', 'p3.common.m05.b2': 'p3.common.m05.b2.choice.a'}
        choose = lambda node, state: picks.get(node['eventID']) or neutral(node, state)
        state = core.new_run(CAT, '검수', 'scene-fill-may', profile_id='qa.initial.0', comparison='gt')
        before = play_until(state, lambda s: s['cursor'].get('eventID') == 'p3.common.m05.b2' and s['mode'] == 'story'
                            and core.current_node(s, CAT)['kind'] == 'choice', choose)
        after = step(before, 'choose', 'p3.common.m05.b2.choice.a')
        delta = {c: core.affection(after, c) - core.affection(before, c) for c in ('cast.01', 'cast.04', 'cast.08')}
        self.assertEqual(delta, {'cast.01': 0, 'cast.04': 5, 'cast.08': 0})

    def test_every_scene_event_has_background_and_badge(self):
        ids = {s['sceneID']: s for e in SCENES['events'] for s in e['scenes']}
        events = [e for e in L.YEAR['events'] if e.get('sceneInfo')]
        self.assertEqual(len(events), 30)
        for event in events:
            scene = ids[event['sceneInfo']['sceneID']]
            self.assertEqual(event['scene'], scene['background'])
            self.assertIn(event['scene'], L.YEAR['scenes'])
            self.assertEqual(set(event['sceneInfo']), {'sceneID', 'date', 'weather', 'clock', 'place'})


if __name__ == '__main__':
    unittest.main()

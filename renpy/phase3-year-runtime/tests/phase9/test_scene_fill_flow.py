#!/usr/bin/env python3
"""F16 multi-beat prototype events in the shipped catalog (one game event per month).

Narrow flow checks with real commands on the exported year.json:
- each prototype event is ONE game event: entry -> beats (one 3-option decision each) -> wrap-up;
- March: walk with 루아 in b5 -> b6 plays only 루아's lines and scores only her (effect `when`);
- the March wrap-up shows exactly one conclusion line per present heroine, matching the event's own
  per-heroine total (condition eventOutcome), and the completion sets the conclusion flags;
- March b6 stands the heroine you walked with on stage (`@focus` -> beat `activeCastByChoice`, 2026-11-27);
- May b2 memory option: +5 only for the heroine with the March walk memory (no slot of the memory beat
  is capped since the 2026-11-27 play check, so 새얀 and 루아 walkers both get it);
- May checkpoint: a heroine under 20 is cut and is absent in July (no lines, no score);
- every beat carries its own background and badge sceneInfo.
"""
import copy, json, pathlib, unittest
import save_lib as L
from save_lib import core

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCENES = json.loads((ROOT.parents[1] / 'docs/design/scene-fill/scenes.json').read_text())
ART = json.loads((ROOT.parents[1] / 'docs/design/scene-fill/art.json').read_text())['scenes']
CAT = core.compile_catalog(L.YEAR)
MERGED = ('p3.common.m03', 'p3.common.m05', 'p3.common.m07', 'p3.common.m10')
HEROINES = ('cast.01', 'cast.04', 'cast.08')


def step(state, kind='advance', item=None):
    after, status = core.execute(state, CAT, core.command_for(state, kind, item))
    assert status == 'Committed', status
    return after


def beat_of(node):
    return node.get('beat') or node['eventID']


def at_beat(state, beat, kind=None):
    if state['mode'] != 'story':
        return False
    node = core.current_node(state, CAT)
    return beat_of(node) == beat and (kind is None or node['kind'] == kind)


def play_until(state, stop, choose):
    """Advance with real commands. `choose(node, state)` returns an option ID; rest on agenda."""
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
            state = step(state, 'choose', choose(node, state)) if node['kind'] == 'choice' else step(state)
        else:
            raise AssertionError('stuck in ' + mode)
    raise AssertionError('stop not reached')


def shown_nodes(state, beat):
    return [CAT['nodes'][row['id']] for row in state['transcript']
            if row['id'] in CAT['nodes'] and beat_of(CAT['nodes'][row['id']]) == beat]


def outcome_leaf(condition):
    if not condition:
        return None
    if condition['kind'] == 'eventOutcome':
        return condition
    for child in condition.get('conditions', []):
        found = outcome_leaf(child)
        if found:
            return found
    return None


def neutral(node, state):
    """Saeyan-neutral available option: the scripted QA route stays as before; scene-fill picks are explicit."""
    return min([o for o in node['options'] if core.evaluate(o.get('requires'), state, CAT)],
               key=lambda o: (abs(sum(e['amount'] for e in o['effects']
                                      if e['kind'] == 'affection' and e['gameCastID'] == 'cast.01')),
                              o.get('displayOrder', 0)))['id']


def picker(picks):
    return lambda node, state: picks.get(beat_of(node)) or neutral(node, state)


def new_run(run_id, affection=None):
    state = core.new_run(CAT, '검수', run_id, profile_id='qa.initial.0', comparison='gt')
    for cid, value in (affection or {}).items():
        state['relationships'][cid]['affection'] = value
    return state


class MultiBeatEvents(unittest.TestCase):
    def test_one_game_event_per_month_with_beats_in_order(self):
        events = {e['id']: e for e in L.YEAR['events']}
        for eid in MERGED:
            chain = events[eid]['beatChain']
            self.assertEqual(chain[0]['id'], eid + '.entry')
            self.assertEqual(chain[-1]['id'], eid + '.end')
            self.assertEqual([b['order'] for b in chain], sorted(b['order'] for b in chain))
            decisions = [b for b in chain if b.get('choice')]
            self.assertTrue(all(len(b['choice']['options']) == 3 for b in decisions), eid)
            self.assertFalse(chain[0].get('choice') or chain[-1].get('choice'))
            self.assertTrue(events[eid]['conclusion'])
        self.assertFalse(any(e.startswith(MERGED[0] + '.') for e in events))
        self.assertNotIn('outcomeGroups', L.YEAR)
        self.assertIn('eventOutcome', L.YEAR['rules'])
        self.assertIn('dropout', L.YEAR['rules'])
        self.assertEqual(events['p3.common.m05']['checkpoint'], {'keepMin': 20, 'contenderMin': None})
        self.assertEqual(events['p3.common.m07']['checkpoint'], {'keepMin': 40, 'contenderMin': 60})

    def test_march_walk_partner_drives_b6_and_wrap_up(self):
        choose = picker({'p3.common.m03.b5': 'p3.common.m03.b5.choice.b',     # walk with 루아
                         'p3.common.m03.b6': 'p3.common.m03.b6.choice.b'})    # library (I): 루아 INFP +5
        state = new_run('scene-fill')
        before = play_until(state, lambda s: at_beat(s, 'p3.common.m03.b6'), choose)
        self.assertEqual(before['cursor']['eventID'], 'p3.common.m03')
        self.assertEqual(core.current_node(before, CAT)['activeCastIDs'], ['cast.04'])   # 루아 stands in b6
        lua_before, saeyan_before = core.affection(before, 'cast.04'), core.affection(before, 'cast.01')
        state = play_until(before, lambda s: at_beat(s, 'p3.common.m03.end'), choose)
        self.assertEqual(core.affection(state, 'cast.04'), lua_before + 5)
        self.assertEqual(core.affection(state, 'cast.01'), saeyan_before)
        speakers = {n.get('speaker') for n in shown_nodes(state, 'p3.common.m03.b6')}
        self.assertIn('lua', speakers)
        self.assertFalse({'saeyan', 'natsu'} & speakers)
        live = state['occurrences'][state['cursor']['occurrenceID']]
        totals = {cid: row['deltaSum'] for cid, row in live['track'].items()}
        state = play_until(state, lambda s: 'p3.common.m03' in s['completedEvents'], choose)
        self.assertEqual(state['completedEvents'].count('p3.common.m03'), 1)
        concl = [n for n in shown_nodes(state, 'p3.common.m03.end') if outcome_leaf(n.get('condition'))]
        self.assertEqual(sorted(outcome_leaf(n['condition'])['gameCastID'] for n in concl), list(HEROINES))
        done = state['occurrences']['p3.cal.2024-03-29/p3.common.m03/1']
        for node in concl:
            leaf = outcome_leaf(node['condition'])
            cid = leaf['gameCastID']
            self.assertEqual(done['track'][cid]['deltaSum'], totals[cid])
            self.assertEqual(done['track'][cid]['outcome'], leaf['outcome'])
            flags = state['relationships'][cid]['flags']
            for outcome in ('good', 'bad'):
                self.assertEqual(bool(flags.get('concl.p3.common.m03.' + outcome)), leaf['outcome'] == outcome, cid)
        self.assertEqual(done['track']['cast.04']['outcome'], 'good')

    def test_march_b6_stage_follows_the_walk_choice(self):
        # 2026-11-27 play check: b6 showed nobody. The beat's cast comes from the b5 option (data, no IDs in screens).
        for walk, cast in (('p3.common.m03.b5.choice.a', 'cast.01'), ('p3.common.m03.b5.choice.b', 'cast.04'),
                           ('p3.common.m03.b5.choice.c', 'cast.08')):
            with self.subTest(walk=walk):
                state = play_until(new_run('scene-fill-b6'), lambda s: at_beat(s, 'p3.common.m03.b6'),
                                   picker({'p3.common.m03.b5': walk}))
                self.assertEqual(core.current_node(state, CAT)['activeCastIDs'], [cast])

    def test_may_with_only_saeyan_shows_the_memory_beat_alone(self):
        # Score focus (PR #50, option 나): b1/b4 open to 루아, b3 to 나츠 and the concert b5 to the two of them
        # (past 새얀's May count). With both under the May floor only 새얀 is present: those beats are skipped
        # (no choice, no effects) and the event shows b2 alone, which keeps a winning option for her.
        state = new_run('scene-fill-solo', {'cast.01': 50, 'cast.04': 0, 'cast.08': 0})
        state = play_until(state, lambda s: s['cursor'].get('eventID') == 'p3.common.m05', neutral)
        self.assertEqual([c for c in HEROINES if state['relationships'][c]['flags'].get('present')], ['cast.01'])
        before = core.affection(state, 'cast.01')
        state = play_until(state, lambda s: 'p3.common.m05' in s['completedEvents'], neutral)
        chosen = [c for c in state['choicesMade'] if c.startswith('p3.common.m05.')]
        self.assertEqual(sorted({c.split('.choice.')[0] for c in chosen}), ['p3.common.m05.b2'])
        for beat in ('p3.common.m05.b1', 'p3.common.m05.b3', 'p3.common.m05.b4', 'p3.common.m05.b5'):
            self.assertEqual(shown_nodes(state, beat), [], beat)
        self.assertGreaterEqual(core.affection(state, 'cast.01'), before - 5)

    def test_save_inside_a_now_skipped_beat_moves_on_unless_a_choice_was_made(self):
        state = new_run('scene-fill-skip-save', {'cast.01': 50, 'cast.04': 50, 'cast.08': 50})
        state = play_until(state, lambda s: at_beat(s, 'p3.common.m05.b1', 'dialogue'), neutral)
        gone = copy.deepcopy(state)
        gone['relationships']['cast.04']['flags']['present'] = False    # b1 opens to 루아
        after = step(gone)
        self.assertNotEqual(beat_of(core.current_node(after, CAT)), 'p3.common.m05.b1')
        self.assertFalse(any(c.startswith('p3.common.m05.b1.') for c in after['choicesMade']))

    def test_casanova_eye_opens_for_natsu_after_march_wrap_up(self):
        # followups 2026-11-26: 나츠 (cast.08) is met on 3/29; the eye shows her from the wrap-up on.
        import p2_presentation as presentation
        state = new_run('eye-natsu')
        state = play_until(state, lambda s: s['cursor'].get('eventID') == 'p3.common.m03', neutral)
        rows = {row['gameCastID']: row for row in presentation.eye_rows(state, CAT)}
        # PR #59 added the 13 generated casts: the eye lists every cast, and the ones with no event are never visible.
        self.assertEqual(sorted(rows), sorted(CAT['casts']))
        self.assertTrue(all(not rows[c]['visible'] for c in rows if c not in HEROINES))
        self.assertTrue(rows['cast.01']['visible'] and rows['cast.04']['visible'])   # met on 3/8
        self.assertEqual((rows['cast.08']['visible'], rows['cast.08']['lockReason']), (False, 'not_introduced'))
        state = play_until(state, lambda s: at_beat(s, 'p3.common.m03.end'), neutral)
        self.assertFalse(core.casanova_eye(state, CAT, 'cast.08')['visible'])     # F39: met when the event ends
        state = play_until(state, lambda s: 'p3.common.m03' in s['completedEvents'], neutral)
        for cid, mbti in (('cast.01', 'ENFP'), ('cast.04', 'INFP'), ('cast.08', 'ISTP')):
            eye = core.casanova_eye(state, CAT, cid)
            self.assertTrue(eye['visible'], cid)
            self.assertEqual(eye['affection'], core.affection(state, cid))
            self.assertEqual(eye['affectionStage'], min(80, core.affection(state, cid) // 20 * 20))
            self.assertEqual(eye['mbti'], mbti)

    def test_may_memory_option_rewards_only_the_walk_partner(self):
        # Everyone well above the May presence floor (20) and the A/B pair rule (both >= 40).
        for walk, expected in (('p3.common.m03.b5.choice.a', {'cast.01': 5, 'cast.04': 0, 'cast.08': 0}),
                               # 2026-11-27 play check: no slot of a memory beat is capped (R11), so the
                               # heroine you walked with gets the memory +5, whoever she is.
                               ('p3.common.m03.b5.choice.b', {'cast.01': 0, 'cast.04': 5, 'cast.08': 0})):
            with self.subTest(walk=walk):
                choose = picker({'p3.common.m03.b5': walk, 'p3.common.m05.b2': 'p3.common.m05.b2.choice.a'})
                state = new_run('scene-fill-may', {'cast.01': 50, 'cast.04': 50, 'cast.08': 50})
                before = play_until(state, lambda s: at_beat(s, 'p3.common.m05.b2', 'choice'), choose)
                self.assertTrue(all(before['relationships'][c]['flags'].get('present') for c in HEROINES))
                after = step(before, 'choose', 'p3.common.m05.b2.choice.a')
                delta = {c: core.affection(after, c) - core.affection(before, c) for c in HEROINES}
                self.assertEqual(delta, expected)

    def test_may_checkpoint_cut_heroine_is_absent_in_july(self):
        state = new_run('scene-fill-cut', {'cast.01': 60, 'cast.04': 60, 'cast.08': 60})
        state = play_until(state, lambda s: at_beat(s, 'p3.common.m05.end'), neutral)
        state = copy.deepcopy(state)
        state['relationships']['cast.08']['affection'] = 10          # under the May keep floor (20)
        state = play_until(state, lambda s: 'p3.common.m05' in s['completedEvents'], neutral)
        flags = state['relationships']['cast.08']['flags']
        self.assertTrue(flags.get('cut') or flags.get('dropped'))   # gone either by the checkpoint or a second bad conclusion
        natsu = core.affection(state, 'cast.08')
        state = play_until(state, lambda s: s['cursor'].get('eventID') == 'p3.common.m07', neutral)
        self.assertFalse(state['relationships']['cast.08']['flags'].get('present'))
        self.assertNotIn('cast.08', state['occurrences'][state['cursor']['occurrenceID']]['track'])
        state = play_until(state, lambda s: 'p3.common.m07' in s['completedEvents'], neutral)
        spoken = [row for row in state['transcript'] if row['id'] in CAT['nodes']
                  and CAT['nodes'][row['id']]['eventID'] == 'p3.common.m07']
        self.assertTrue(spoken)
        self.assertFalse(any(CAT['nodes'][row['id']].get('speaker') == 'natsu' for row in spoken))
        self.assertEqual(core.affection(state, 'cast.08'), natsu)

    def test_every_beat_has_background_and_badge(self):
        ids = {s['sceneID']: s for e in SCENES['events'] for s in e['scenes']}
        beats = [b for e in L.YEAR['events'] if e['id'] in MERGED for b in e.get('beatChain', [])]
        self.assertEqual(len(beats), 30)
        for beat in beats:
            scene = ids[beat['sceneInfo']['sceneID']]
            self.assertEqual(beat['scene'], ART[scene['sceneID']]['background'])
            self.assertIn(beat['scene'], L.YEAR['scenes'])
            self.assertEqual(set(beat['sceneInfo']), {'sceneID', 'date', 'weather', 'clock', 'place'})
        # The shipped game catalog (format 5, built through the annual bundle) keeps every node's beat:
        # same beat, background and actors as the year.json compile.
        game = L.format5()
        for catalog in (CAT, game):
            for node in catalog['nodes'].values():
                if node['eventID'] in MERGED:
                    beat = next(b for b in beats if b['id'] == node['beat'])
                    self.assertEqual(node['scene'], beat['scene'], node['id'])
                    self.assertEqual(node['activeCastIDs'], beat['activeCastIDs'], node['id'])
        for eid in MERGED:
            self.assertEqual({n['beat'] for n in game['nodes'].values() if n['eventID'] == eid},
                             {b['id'] for e in L.YEAR['events'] if e['id'] == eid for b in e['beatChain']})


if __name__ == '__main__':
    unittest.main()

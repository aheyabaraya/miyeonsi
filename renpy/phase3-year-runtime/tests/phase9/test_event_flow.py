#!/usr/bin/env python3
"""Event-flow runtime (F16, design 15): presence, per-event records, eventOutcome,
conclusions, departure, checkpoints, farewell, all-departed, opening conditions,
boundary exclusion and schema 5 -> 6. The test catalog is built here from the
unchanged year.json; game data files are never edited.
"""
import copy, json, unittest
import save_lib as L
from save_lib import core, save_contract
import paths as P

PROLOGUE, ORIENT, MEET = 'p3.common.prologue', 'p3.common.orientation', 'p3.saeyan.meet'
FLOW_FLAGS = ['present', 'trend.down1', 'reached20', 'dropped', 'cut', 'contender']


def flag(cid, fid, value=True):
    return {'kind': 'flag', 'scope': 'relationship', 'gameCastID': cid, 'id': fid, 'value': value}


def present(cid):
    return {'kind': 'flag', 'scope': 'relationship', 'gameCastID': cid, 'id': 'present'}


def build(start=None, prologue_cast=('cast.01', 'cast.02', 'cast.03'), max_present=2, orient=None,
          farewell=('cast.01', 'cast.02'), checkpoint=None, extra=None):
    """Three heroines; prologue has presence + conclusion; optional orientation rules."""
    raw = copy.deepcopy(L.PROTOTYPE_YEAR)
    start = start or {'cast.01': 0, 'cast.02': 30, 'cast.03': 10}
    for n, (cid, name) in enumerate((('cast.02', '하나'), ('cast.03', '두리')), start=2):
        raw['members'].append({'canonicalMemberID': 'M9%d' % n})
        raw['casts'].append({'gameCastID': cid, 'canonicalMemberID': 'M9%d' % n, 'name': name, 'roleMBTI': ('ISFJ', 'ISTP')[n - 2],
                             'speakerID': 'sp%d' % n, 'actorID': 'actor.t%d' % n, 'assignmentStatus': 'pilot_provisional', 'displayOrder': n})
        raw['speakers']['sp%d' % n] = {'name': name, 'actorID': 'actor.t%d' % n}
    for profile in raw['initialProfiles'].values():
        profile['affection'].update({k: v for k, v in start.items() if k != 'cast.01' or 'cast.01' in start})
    raw['rules'].update(eventOutcome={'goodMinSum': 5, 'badMaxSum': -5}, dropout={'consecutiveBad': 2, 'floorAfterReached': 20},
                        presence={'lockedMax': 3})
    raw['relationshipFlags'] += FLOW_FLAGS + ['concl.%s.good' % PROLOGUE, 'concl.%s.bad' % PROLOGUE,
                                              'concl.%s.good' % ORIENT, 'concl.%s.bad' % ORIENT]
    events = {e['id']: e for e in raw['events']}
    pro = events[PROLOGUE]
    casts = ['cast.01', 'cast.02', 'cast.03']
    pro['effectTargets'] = casts
    pro['activeCastIDs'] = casts
    pro['presence'] = {'maxPresent': max_present, 'rankBy': ['affection'],
                       'candidates': [{'gameCastID': c, 'priority': i} for i, c in enumerate(prologue_cast)]}
    pro['conclusion'] = True
    pro['onComplete'] = pro['onComplete'] + [flag(c, 'introduced') for c in casts]
    practical, together = pro['choice']['options']
    practical['effects'] = [dict(kind='affection', gameCastID=c, amount=5, when=present(c)) for c in casts]
    together['effects'] = together['effects'] + [dict(kind='affection', gameCastID=c, amount=-5, when=present(c)) for c in casts]
    pro['after'] = [{'id': 'test.prologue.good02', 'speaker': 'narrator', 'text': '하나가 웃었다.', 'textKey': 'test.good02',
                     'condition': {'kind': 'eventOutcome', 'gameCastID': 'cast.02', 'outcome': 'good'}}] + pro['after']
    if orient:
        ori = events[ORIENT]
        ori['effectTargets'] = casts
        ori['presence'] = {'maxPresent': 3, 'rankBy': ['fixed'], 'candidates': [{'gameCastID': c, 'priority': i} for i, c in enumerate(orient)]}
        ori['conclusion'] = True
        ori['onEnter'] = [dict(kind='affection', gameCastID=c, amount=-5, when=present(c)) for c in casts]
    if checkpoint:
        events[ORIENT]['checkpoint'] = checkpoint
    raw['farewellEvents'] = {}
    for cid in farewell:
        eid = 'test.farewell.' + cid
        raw['events'].append({'id': eid, 'title': '이별', 'type': 'farewell', 'gameCastID': cid, 'effectTargets': [], 'activeCastIDs': [cid],
                              'repeatPolicy': 'once-per-run', 'scene': pro['scene'], 'onComplete': [], 'after': [], 'displayOrder': 0,
                              'lines': [{'id': eid + '.l1', 'speaker': 'narrator', 'text': '그녀는 떠났다.', 'textKey': eid + '.l1'}]})
        raw['manifest']['enabledEvents'].append(eid)
        raw['farewellEvents'][cid] = eid
    if extra:
        extra(raw)
    return L.with_compat(core.compile_catalog(raw))


def run(catalog, profile='qa.initial.0'):
    return core.new_run(catalog, '검수', 'flow', profile_id=profile, comparison='gt')


def step(state, catalog, kind='advance', item=None, **payload):
    after, status = core.execute(state, catalog, core.command_for(state, kind, item, **payload))
    assert status == 'Committed'
    return after


def until(state, catalog, predicate, choose=None, limit=400):
    """Advance with real commands; `choose` maps choice node ID -> option ID."""
    for _ in range(limit):
        if predicate(state):
            return state
        mode = state['mode']
        if mode == 'calendar':
            state = step(state, catalog, 'begin')
        elif mode == 'night':
            state = step(state, catalog, 'next_day')
        elif mode == 'agenda':
            state = step(state, catalog, 'rest')
        elif mode == 'story':
            node = core.current_node(state, catalog)
            if node['kind'] == 'choice':
                fallback = next(o['id'] for o in node['options'] if core.evaluate(o.get('requires'), state, catalog))
                state = step(state, catalog, 'choose', (choose or {}).get(node['id'], fallback))
            else:
                state = step(state, catalog)
        else:
            raise AssertionError('stuck in ' + mode)
    raise AssertionError('predicate not reached')


def node_kind(state, catalog):
    return state['mode'] == 'story' and core.current_node(state, catalog)['kind']


def completed(eid):
    return lambda s: eid in s['completedEvents']


PRACTICAL = 'p3.common.prologue.choice.practical'
TOGETHER = 'p3.common.prologue.choice.together'


class Presence(unittest.TestCase):
    def test_ranked_presence_and_stage_filter(self):
        cat = build()
        s = step(run(cat), cat, 'begin')
        flags = {c: s['relationships'][c]['flags'].get('present', False) for c in cat['casts']}
        self.assertEqual(flags, {'cast.01': False, 'cast.02': True, 'cast.03': True, 'cast.04': False, 'cast.08': False, 'cast.16': False})  # cast.04 Lua (PR 8), cast.08 Natsu (scene-fill), cast.16 (event-table first meeting): not in this synthetic event
        occ = s['occurrences'][s['cursor']['occurrenceID']]
        self.assertEqual(occ['track'], {'cast.02': {'start': 30, 'deltaSum': 0}, 'cast.03': {'start': 10, 'deltaSum': 0}})
        self.assertEqual(core.current_node(s, cat)['activeCastIDs'], ['cast.02', 'cast.03'])

    def test_departed_and_cut_never_appear(self):
        cat = build()
        s = run(cat)
        probe = copy.deepcopy(s)
        probe['relationships']['cast.02']['flags']['dropped'] = True
        probe['relationships']['cast.03']['flags']['cut'] = True
        self.assertEqual(core._decide_presence(probe, cat, cat['events'][PROLOGUE]), ['cast.01'])

    def test_route_lock_puts_route_heroine_first(self):
        cat = build(max_present=3)
        probe = copy.deepcopy(run(cat))
        probe['route']['chosenGameCastID'] = 'cast.01'
        chosen = core._decide_presence(probe, cat, dict(cat['events'][PROLOGUE], presence=dict(cat['events'][PROLOGUE]['presence'], maxPresent=5)))
        self.assertEqual(chosen[0], 'cast.01')
        self.assertEqual(len(chosen), 3)


class ConclusionAndRecord(unittest.TestCase):
    def test_good_conclusion_flags_record_and_live_condition(self):
        cat = build()
        s = until(run(cat), cat, completed(PROLOGUE), {'p3.common.prologue.decision': PRACTICAL})
        occ = s['occurrences'][next(o for o in s['occurrences'] if PROLOGUE in o)]
        self.assertEqual(occ['track']['cast.02'], {'start': 30, 'deltaSum': 5, 'end': 35, 'outcome': 'good'})
        self.assertEqual(occ['track']['cast.03'], {'start': 10, 'deltaSum': 5, 'end': 15, 'outcome': 'good'})
        self.assertTrue(s['relationships']['cast.02']['flags']['concl.%s.good' % PROLOGUE])
        self.assertNotIn('concl.%s.good' % PROLOGUE, s['relationships']['cast.01']['flags'])
        self.assertTrue(all('present' not in r['flags'] for r in s['relationships'].values()))
        self.assertIn('test.prologue.good02', [r['id'] for r in s['transcript']])

    def test_bad_conclusion_hides_good_line(self):
        cat = build()
        s = until(run(cat), cat, completed(PROLOGUE), {'p3.common.prologue.decision': TOGETHER})
        self.assertNotIn('test.prologue.good02', [r['id'] for r in s['transcript']])
        self.assertTrue(s['relationships']['cast.02']['flags']['concl.%s.bad' % PROLOGUE])
        self.assertTrue(s['relationships']['cast.02']['flags']['trend.down1'])

    def test_score_total_ignores_clamping(self):
        cat = build(start={'cast.01': 0, 'cast.02': 100, 'cast.03': 50})
        s = until(run(cat), cat, completed(PROLOGUE), {'p3.common.prologue.decision': PRACTICAL})
        row = s['occurrences'][next(o for o in s['occurrences'] if PROLOGUE in o)]['track']['cast.02']
        self.assertEqual((row['start'], row['deltaSum'], row['end'], row['outcome']), (100, 5, 100, 'good'))

    def test_retry_is_already_applied(self):
        cat = build()
        s = until(run(cat), cat, lambda x: node_kind(x, cat) == 'complete' and x['cursor']['eventID'] == PROLOGUE,
                  {'p3.common.prologue.decision': PRACTICAL})
        command = core.command_for(s, 'advance')
        after, status = core.execute(s, cat, command)
        again, retry = core.execute(after, cat, command)
        self.assertEqual((status, retry), ('Committed', 'AlreadyApplied'))
        self.assertEqual(again, after)

    def test_mid_event_save_keeps_record(self):
        cat = build()
        s = until(run(cat), cat, lambda x: node_kind(x, cat) == 'dialogue' and PRACTICAL in [r['id'] for r in x['transcript']],
                  {'p3.common.prologue.decision': PRACTICAL})
        saved = json.loads(json.dumps(s))
        status, loaded, reason = core.prepare_load(saved, cat)
        self.assertEqual(status, save_contract.READY, reason)
        self.assertEqual(loaded['occurrences'][loaded['cursor']['occurrenceID']]['track']['cast.02']['deltaSum'], 5)


class DepartureFarewellCheckpoint(unittest.TestCase):
    def test_two_bad_in_a_row_departs_then_farewell_then_schedule(self):
        cat = build(orient=['cast.02'])
        s = until(run(cat), cat, completed(ORIENT), {'p3.common.prologue.decision': TOGETHER})
        self.assertTrue(s['relationships']['cast.02']['flags']['dropped'])
        self.assertEqual(s['cursor']['eventID'], 'test.farewell.cast.02')
        self.assertEqual(s['cursor']['returnPoint']['mode'], 'farewell')
        s = until(s, cat, completed('test.farewell.cast.02'))
        self.assertEqual(s['cursor']['eventID'], MEET)
        self.assertEqual(s['calendar']['mandatoryIndex'], 1)
        probe = copy.deepcopy(s)
        self.assertNotIn('cast.02', core._decide_presence(probe, cat, cat['events'][PROLOGUE]))

    def test_good_clears_wavering(self):
        cat = build()
        probe = copy.deepcopy(run(cat))
        probe['relationships']['cast.02']['flags']['trend.down1'] = True
        occ = {'track': {'cast.02': {'start': 30, 'deltaSum': 5, 'outcome': 'good'}}}
        dropped = []
        core._apply_conclusion_rules(probe, cat, cat['events'][PROLOGUE], occ, dropped)
        self.assertNotIn('trend.down1', probe['relationships']['cast.02']['flags'])
        self.assertEqual(dropped, [])

    def test_fall_to_zero_after_reaching_floor_departs(self):
        cat = build()
        probe = copy.deepcopy(run(cat))
        probe['relationships']['cast.03'].update(affection=0, flags={'introduced': True, 'reached20': True})
        dropped = []
        core._apply_conclusion_rules(probe, cat, cat['events'][PROLOGUE], {'track': {}}, dropped)
        self.assertEqual(dropped, ['cast.03'])

    def test_checkpoint_cut_and_contender(self):
        cat = build(checkpoint={'keepMin': 20, 'contenderMin': 30})
        s = until(run(cat), cat, completed(ORIENT), {'p3.common.prologue.decision': PRACTICAL})
        f = {c: s['relationships'][c]['flags'] for c in cat['casts']}
        self.assertTrue(f['cast.03'].get('cut'))            # 15 < 20
        self.assertTrue(f['cast.02'].get('contender'))      # 35 >= 30
        self.assertTrue(f['cast.01'].get('cut'))            # introduced at 0 < 20

    def test_all_departed_closes_the_year_after_farewell(self):
        cat = build(start={'cast.01': 20, 'cast.02': 0, 'cast.03': 0}, prologue_cast=('cast.01',), max_present=1, orient=['cast.01'])
        s = until(run(cat), cat, completed(ORIENT), {'p3.common.prologue.decision': TOGETHER})
        self.assertEqual(s['cursor']['eventID'], 'test.farewell.cast.01')
        s = until(s, cat, completed('test.farewell.cast.01'))
        self.assertEqual(s['ending']['reason'], 'all_departed')
        self.assertEqual(s['ending']['endingID'], cat['rules']['commonCloseEndingID'])


class OpeningAndBoundary(unittest.TestCase):
    def test_opening_condition_gates_activity(self):
        def gate(raw):
            a01 = next(e for e in raw['events'] if e['id'] == 'p3.saeyan.a01')
            a01['availability']['requires'] = {'kind': 'affectionAtLeast', 'gameCastID': 'cast.01', 'value': 30}
        for profile, expected in (('qa.initial.0', False), ('qa.initial.40', True)):
            cat = build(start={'cast.02': 0, 'cast.03': 0}, extra=gate)
            # a01 opens on 2024-04-19 (F83 release re-plan)
            s = until(run(cat, profile), cat, lambda x: x['mode'] == 'agenda' and core.date_for(x, cat) >= '2024-04-19')
            self.assertEqual('p3.saeyan.a01' in [e['id'] for e in core.available_events(s, cat)], expected, profile)

    def test_mandatory_cannot_be_gated(self):
        def gate(raw):
            next(e for e in raw['events'] if e['id'] == ORIENT)['availability']['requires'] = {'kind': 'completedEvent', 'id': PROLOGUE}
        with self.assertRaisesRegex(core.RuleError, 'Mandatory events cannot have an opening condition'):
            build(extra=gate)

    def test_boundary_excludes_departed_and_cut(self):
        run_ = P.LegalRun(L.annual(), 'flow-gate', 0, 'gt', P.schedule_for(P.witness(0, 'gt')), 'happy')
        state = run_.run_until(lambda x: x['mode'] == 'boundary')
        for fid, code in (('dropped', 'Departed'), ('cut', 'Cut')):
            probe = copy.deepcopy(state)
            probe['relationships']['cast.01']['flags'][fid] = True
            result = core.query_route_candidates(probe, run_.catalog)
            self.assertEqual([r['reasonCode'] for r in result['unavailable']], [code])
            self.assertEqual(result['eligible'], [])


class CompileGuards(unittest.TestCase):
    def test_content_cannot_write_runtime_or_revive(self):
        for bad in (flag('cast.01', 'present'), flag('cast.01', 'concl.%s.good' % PROLOGUE), flag('cast.01', 'dropped', False), flag('cast.01', 'cut', False)):
            def put(raw, effect=bad):
                next(e for e in raw['events'] if e['id'] == MEET)['onComplete'].append(effect)
            with self.assertRaises(core.RuleError, msg=str(bad)):
                build(extra=put)

    def test_reading_one_way_flags_is_allowed(self):
        def gate(raw):
            next(e for e in raw['events'] if e['id'] == 'p3.saeyan.a01')['availability']['requires'] = {'kind': 'not', 'condition': present('cast.01') | {'id': 'dropped'}}
        self.assertTrue(build(extra=gate))

    def test_conclusion_needs_registered_flags(self):
        def unregister(raw):
            raw['relationshipFlags'].remove('concl.%s.bad' % PROLOGUE)
        with self.assertRaisesRegex(core.RuleError, 'conclusion needs relationship flags'):
            build(extra=unregister)


class Schema5To6(unittest.TestCase):
    def mid_meet(self, catalog):
        r = P.LegalRun(catalog, 'flow-v5', 40, 'gt', {}, 'bad', 'neutral', 'neutral')
        return r.run_until(lambda x: x['mode'] == 'story' and x['cursor']['eventID'] == MEET
                           and any(row['id'] in catalog['choiceIDs'] and row['id'].startswith(MEET) for row in x['transcript'])
                           and core.current_node(x, catalog)['kind'] == 'dialogue')

    def v5(self, state):
        old = copy.deepcopy(state)
        old['schemaVersion'] = 5
        for occ in old['occurrences'].values():
            occ.pop('track', None)
        return old

    def test_open_event_record_is_rebuilt_exactly(self):
        cat = L.annual()
        state = self.mid_meet(cat)
        status, loaded, reason = core.prepare_load(self.v5(state), cat)
        self.assertEqual(status, save_contract.CONVERTED, reason)
        self.assertEqual(loaded, state)

    def test_guarded_effects_mark_partial(self):
        cat = L.annual()
        state = self.mid_meet(cat)
        guarded = copy.deepcopy(cat)
        for option in guarded['optionsByID'].values():
            for effect in option.get('effects', []):
                effect['when'] = {'kind': 'bondAtLeast', 'value': 0}
        status, loaded, reason = core.prepare_load(self.v5(state), guarded)
        self.assertEqual(status, save_contract.CONVERTED, reason)
        row = loaded['occurrences'][loaded['cursor']['occurrenceID']]['track']['cast.01']
        self.assertEqual(row, {'start': state['relationships']['cast.01']['affection'], 'deltaSum': 0, 'partial': True})



def reactions(amounts, lines=('cast.01', 'cast.02', 'cast.03')):
    """Practical option: given affection per heroine (when present) and reaction lines."""
    def put(raw):
        raw['rules']['reactionSpeakers'] = 2
        pro = next(e for e in raw['events'] if e['id'] == PROLOGUE)
        practical = pro['choice']['options'][0]
        practical['effects'] = [dict(kind='affection', gameCastID=c, amount=a, when=present(c)) for c, a in amounts.items()]
        practical['response'] = practical['response'] + [
            {'id': 'test.react.' + c, 'speaker': 'narrator', 'text': c + ' 반응', 'textKey': 'test.react.' + c,
             'reactionOf': {'option': PRACTICAL, 'gameCastID': c}, 'emotionTag': 'flutter'} for c in lines]
    return put


def spoken(state):
    return [r['id'][len('test.react.'):] for r in state['transcript'] if r['id'].startswith('test.react.')]


class ReactionSpeakers(unittest.TestCase):
    """EV35 with RC13-RC15; EV36 faces."""

    def play(self, amounts, start=None, lines=('cast.01', 'cast.02', 'cast.03')):
        cat = build(start=start, max_present=3, extra=reactions(amounts, lines))
        s = until(run(cat), cat, completed(PROLOGUE), {'p3.common.prologue.decision': PRACTICAL})
        return cat, s

    def test_largest_change_first_then_rank(self):
        # |Δ| 5, 0, 5: cast.03 outranks cast.01 (affection 10 > 0), cast.02 stays silent.
        _, s = self.play({'cast.01': 5, 'cast.02': 0, 'cast.03': -5})
        self.assertEqual(set(spoken(s)), {'cast.01', 'cast.03'})
        occ = s['occurrences'][next(o for o in s['occurrences'] if PROLOGUE in o)]
        self.assertEqual(occ['reaction']['speakers'], ['cast.03', 'cast.01'])

    def test_all_zero_still_two_by_rank(self):
        _, s = self.play({'cast.01': 0, 'cast.02': 0, 'cast.03': 0})
        occ = s['occurrences'][next(o for o in s['occurrences'] if PROLOGUE in o)]
        self.assertEqual(occ['reaction']['speakers'], ['cast.02', 'cast.03'])

    def test_clamped_score_still_counts(self):
        _, s = self.play({'cast.01': 5, 'cast.02': 5, 'cast.03': 0}, start={'cast.01': 0, 'cast.02': 100, 'cast.03': 10})
        occ = s['occurrences'][next(o for o in s['occurrences'] if PROLOGUE in o)]
        self.assertEqual(occ['reaction']['speakers'], ['cast.02', 'cast.01'])

    def test_heroine_without_line_takes_no_place(self):
        _, s = self.play({'cast.01': 0, 'cast.02': 5, 'cast.03': 0}, lines=('cast.01', 'cast.03'))
        occ = s['occurrences'][next(o for o in s['occurrences'] if PROLOGUE in o)]
        self.assertEqual(occ['reaction']['speakers'], ['cast.03', 'cast.01'])

    def test_stage_rise_face_waits_for_next_line(self):
        cat = build(start={'cast.01': 0, 'cast.02': 35, 'cast.03': 10}, max_present=3,
                    extra=reactions({'cast.01': 0, 'cast.02': 5, 'cast.03': 0}))
        s = until(run(cat), cat, lambda x: x['mode'] == 'story' and x['cursor']['nodeID'] == 'test.react.cast.02',
                  {'p3.common.prologue.decision': PRACTICAL})
        self.assertEqual(core.affection(s, 'cast.02'), 40)
        self.assertEqual(core.face_for(s, cat)['cast.02'], {'stage': 20, 'emotion': 'flutter'})
        loaded = core.prepare_load(json.loads(json.dumps(s)), cat)[1]
        self.assertEqual(core.face_for(loaded, cat), core.face_for(s, cat))
        s = until(s, cat, lambda x: x['mode'] == 'story' and core.current_node(x, cat)['kind'] == 'dialogue'
                  and not core.current_node(x, cat).get('reactionOf'))
        self.assertEqual(core.face_for(s, cat)['cast.02'], {'stage': 40, 'emotion': None})

    def test_retry_keeps_same_speakers(self):
        cat = build(max_present=3, extra=reactions({'cast.01': 5, 'cast.02': 0, 'cast.03': -5}))
        s = until(run(cat), cat, lambda x: node_kind(x, cat) == 'choice')
        command = core.command_for(s, 'choose', PRACTICAL)
        after, _ = core.execute(s, cat, command)
        again, status = core.execute(after, cat, command)
        self.assertEqual((status, again), ('AlreadyApplied', after))

    def test_gallery_path_matching_skips_silent_lines(self):
        import narrative_replay
        cat, s = self.play({'cast.01': 5, 'cast.02': 0, 'cast.03': -5})
        lines = narrative_replay.event_lines(cat['events'][PROLOGUE], s, cat, core.evaluate, core.require)
        ids = [l.get('id') for l in lines]
        self.assertIn('test.react.cast.01', ids)
        self.assertNotIn('test.react.cast.02', ids)

    def test_reaction_line_must_belong_to_event(self):
        def bad(raw):
            reactions({'cast.01': 5})(raw)
            meet = next(e for e in raw['events'] if e['id'] == MEET)
            meet['lines'][0]['reactionOf'] = {'option': PRACTICAL, 'gameCastID': 'cast.01'}
        with self.assertRaises(core.RuleError):
            build(extra=bad)

if __name__ == '__main__':
    unittest.main(verbosity=1)

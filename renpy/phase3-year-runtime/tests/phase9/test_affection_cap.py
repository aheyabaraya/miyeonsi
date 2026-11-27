#!/usr/bin/env python3
"""F83 "too-early 80" affection cap in the runtime and the save (schema 7).

Rule (Founder 2026-11-27, replaces EV10): affection cannot rise above 75 until 6 months after
the date the heroine was first met (relationship flag `introduced`), released by 2024-09-20 at
the latest. The rule lives only in game/affection_cap.py; p2_core.apply_effect applies it.
- the cap holds at 75 before the release date and lifts on it;
- the event score total (deltaSum) still adds the full given amount (RC8);
- relationships[cid].metOn is recorded when an effect turns `introduced` on;
- schema-6 saves gain metOn on load (save_contract._convert_v6);
- eye_rows marks a capped heroine and the night summary shows one hint line.
"""
import copy, json, pathlib, unittest
import save_lib as L
from save_lib import core, save_contract
import paths as P
import p2_presentation as presentation
import affection_cap

CAT = L.format5()
FIX = pathlib.Path(__file__).parent / 'f16-main-saves'
SAEYAN_BEFORE = '1b49f6ac382e893aa74cc258bdf44c1e27fa0c87c3f5a04e2647a91eb96fa65f'
SAEYAN_F83 = 'f4d90b866adad1d9eb0f8bb634eb505040c1c703489af0bfcf83766aca44cf5f'
LUA_SLICE = '39166ae78c602b36bb394eb4c9ab23745559300ff7b0fdc517b924fb0cfcef53'
MARCH, SEPTEMBER = 'p3.cal.2024-03-29', 'p3.cal.2024-09-20'


def saeyan_event():
    return CAT['events']['p3.common.m03']   # effect targets cast.01, cast.04, cast.08


def at(entry_id, affection=75, met_on='2024-03-08', cid='cast.01'):
    state = core.new_run(CAT, '검수', 'cap-' + entry_id)
    state['calendar']['entryID'] = entry_id
    rel = state['relationships'][cid]
    rel['affection'] = affection
    rel['flags']['introduced'] = True
    if met_on:
        rel['metOn'] = met_on
    return state


def plus(state, amount=5, cid='cast.01'):
    core.apply_effect(state, {'kind': 'affection', 'gameCastID': cid, 'amount': amount}, CAT, saeyan_event())
    return state['relationships'][cid]['affection']


class Rule(unittest.TestCase):
    def test_catalog_carries_the_seed_rule(self):
        self.assertEqual(CAT['rules']['affectionCap'], {'value': 75, 'months': 6, 'releaseBy': '2024-09-20'})
        self.assertEqual(save_contract.classify('rules.affectionCap.value'), save_contract.STRUCTURE)

    def test_invalid_rule_is_rejected(self):
        for bad in ({'value': 75, 'months': 6}, {'value': 75, 'months': 6, 'releaseBy': 'soon'},
                    {'value': 120, 'months': 6, 'releaseBy': '2024-09-20'}):
            raw = copy.deepcopy(L.YEAR)
            raw['rules']['affectionCap'] = bad
            with self.assertRaisesRegex(core.RuleError, 'affectionCap'):
                core.compile_catalog(raw)

    def test_structures_and_migration_step(self):
        self.assertEqual(CAT['structureFingerprint'], SAEYAN_F83)
        lua = L.lua()
        self.assertNotIn('affectionCap', lua['rules'])
        self.assertEqual(lua['structureFingerprint'], LUA_SLICE)
        step = next(s for s in L.COMPAT['migrations'] if s['from'] == SAEYAN_BEFORE)
        self.assertEqual((step['to'], step['kind'], step['rulesPolicy']), (SAEYAN_F83, 'mapped', 'applyForward'))


class Clamp(unittest.TestCase):
    def test_cap_holds_before_release(self):
        state = at(MARCH, 75)
        self.assertEqual(plus(state), 75)
        self.assertEqual(state['lastChanges'][-1]['amount'], 0)
        self.assertEqual(plus(at(MARCH, 70)), 75)
        self.assertEqual(plus(at(MARCH, 75), -5), 70)

    def test_value_above_cap_is_kept_not_raised(self):
        state = at(MARCH, 80)
        self.assertEqual(plus(state), 80)
        self.assertEqual(plus(state, -5), 75)

    def test_cap_lifts_on_release(self):
        self.assertEqual(plus(at(SEPTEMBER, 75)), 80)
        # Met 2024-03-29: six months is 09-29, but the cap is released by 2024-09-20 anyway.
        self.assertEqual(plus(at(SEPTEMBER, 75, '2024-03-29', 'cast.08'), cid='cast.08'), 80)
        # Not met yet: the cap holds until releaseBy.
        self.assertEqual(plus(at(MARCH, 75, None)), 75)
        self.assertEqual(plus(at(SEPTEMBER, 75, None)), 80)

    def test_delta_sum_counts_the_given_amount(self):
        state = at(MARCH, 75)
        oid = MARCH + '/' + saeyan_event()['id'] + '/1'
        state['occurrences'][oid] = {'eventID': saeyan_event()['id'], 'entryID': MARCH, 'gameCastID': 'cast.01',
                                     'cost': 0, 'completed': False, 'track': {'cast.01': {'start': 75, 'deltaSum': 0}}}
        state['cursor']['occurrenceID'] = oid
        plus(state)
        plus(state)
        self.assertEqual(state['relationships']['cast.01']['affection'], 75)
        self.assertEqual(state['occurrences'][oid]['track']['cast.01']['deltaSum'], 10)

    def test_no_rule_means_no_cap(self):
        raw = copy.deepcopy(L.YEAR)
        raw['rules'].pop('affectionCap')
        catalog = core.compile_catalog(raw)
        state = core.new_run(catalog, '검수', 'cap-off')
        state['relationships']['cast.01']['affection'] = 75
        core.apply_effect(state, {'kind': 'affection', 'gameCastID': 'cast.01', 'amount': 5}, catalog,
                          catalog['events']['p3.common.m03'])
        self.assertEqual(state['relationships']['cast.01']['affection'], 80)


class MetOn(unittest.TestCase):
    def test_recorded_when_introduced(self):
        state = core.new_run(CAT, '검수', 'met')
        state['calendar']['entryID'] = MARCH
        event = CAT['events']['p3.common.m03']
        flag = {'kind': 'flag', 'scope': 'relationship', 'gameCastID': 'cast.08', 'id': 'introduced', 'value': True}
        core.apply_effect(state, flag, CAT, event)
        self.assertEqual(state['relationships']['cast.08']['metOn'], '2024-03-29')
        state['calendar']['entryID'] = SEPTEMBER
        core.apply_effect(state, flag, CAT, event)
        self.assertEqual(state['relationships']['cast.08']['metOn'], '2024-03-29')   # first meeting only

    def test_legal_play_records_first_meeting(self):
        run = P.LegalRun(CAT, 'cap-meet', 40, 'gte', {}, 'bad', 'neutral', 'neutral')
        state = run.run_until(lambda s: 'p3.common.m03' in s['completedEvents'] and s['mode'] != 'story')
        rels = state['relationships']
        self.assertEqual((rels['cast.01']['metOn'], rels['cast.04']['metOn'], rels['cast.08']['metOn']),
                         ('2024-03-08', '2024-03-08', '2024-03-29'))
        core.validate_state(json.loads(json.dumps(state)), CAT)

    def test_validation(self):
        state = core.new_run(CAT, '검수', 'met-bad')
        bad = copy.deepcopy(state)
        bad['relationships']['cast.01']['metOn'] = '2024-02-23'   # not introduced
        with self.assertRaisesRegex(core.RuleError, 'first-met'):
            core.validate_state(bad, CAT)
        bad = copy.deepcopy(state)
        bad['relationships']['cast.01']['flags']['introduced'] = True
        bad['relationships']['cast.01']['metOn'] = '2024-03-08'   # after the current date (02-23)
        with self.assertRaisesRegex(core.RuleError, 'first-met'):
            core.validate_state(bad, CAT)


class Schema6To7(unittest.TestCase):
    def test_main_build_saves_gain_met_dates(self):
        for name, current in (('march-night', '2024-03-29'), ('october-night', '2024-10-24')):
            with self.subTest(save=name):
                old = json.loads((FIX / (name + '.json')).read_text(encoding='utf-8'))
                self.assertEqual(old['schemaVersion'], 6)
                original = copy.deepcopy(old)
                status, loaded, reason = core.prepare_load(old, CAT)
                self.assertEqual(old, original)
                self.assertEqual(status, save_contract.MIGRATED, reason)
                self.assertEqual(loaded['schemaVersion'], core.SAVE_SCHEMA_VERSION)
                self.assertEqual(core.date_for(loaded, CAT), current)
                self.assertEqual({c: r.get('metOn') for c, r in loaded['relationships'].items()},
                                 {'cast.01': '2024-03-08', 'cast.04': '2024-03-08', 'cast.08': '2024-03-29'})
                # applyForward: past affection is never changed by the new rule.
                self.assertEqual({c: r['affection'] for c, r in loaded['relationships'].items()},
                                 {c: r['affection'] for c, r in original['relationships'].items()})

    def test_current_state_round_trips_through_schema6(self):
        run = P.LegalRun(CAT, 'cap-v6', 40, 'gte', {}, 'bad', 'neutral', 'neutral')
        state = run.run_until(lambda s: 'p3.common.m03' in s['completedEvents'] and s['mode'] == 'night')
        old = copy.deepcopy(state)
        old['schemaVersion'] = 6
        for rel in old['relationships'].values():
            rel.pop('metOn', None)
        status, loaded, reason = core.prepare_load(old, CAT)
        self.assertEqual(status, save_contract.CONVERTED, reason)
        self.assertEqual(loaded, state)

    def test_fallbacks_without_an_introducing_event(self):
        run = P.LegalRun(CAT, 'cap-v6-fallback', 40, 'gte', {}, 'bad', 'neutral', 'neutral')
        state = run.run_until(lambda s: 'p3.saeyan.meet' in s['completedEvents'] and s['mode'] != 'story')
        old = copy.deepcopy(state)
        old['schemaVersion'] = 6
        for rel in old['relationships'].values():
            rel.pop('metOn', None)
        old['relationships']['cast.08']['flags']['introduced'] = True   # no event introduced her yet
        dates = [CAT['calendar'][o['entryID']]['date'] for o in old['occurrences'].values() if 'cast.08' in o.get('track', {})]
        expected = min(dates) if dates else core.date_for(old, CAT)
        save_contract._convert_v6(old, CAT)
        self.assertEqual(old['schemaVersion'], 7)
        self.assertEqual(old['relationships']['cast.08']['metOn'], expected)
        self.assertEqual(old['relationships']['cast.01']['metOn'], '2024-03-08')
        self.assertEqual(old['relationships']['cast.04']['metOn'], '2024-03-08')


class Hint(unittest.TestCase):
    def rows(self, state):
        state['flags']['naingi_introduced'] = True
        return {row['gameCastID']: row for row in presentation.eye_rows(state, CAT)}

    def test_eye_rows_capped_flag(self):
        self.assertTrue(self.rows(at(MARCH, 75))['cast.01']['capped'])
        self.assertFalse(self.rows(at(MARCH, 70))['cast.01']['capped'])
        self.assertFalse(self.rows(at(SEPTEMBER, 75))['cast.01']['capped'])
        hidden = at(MARCH, 75)
        hidden['relationships']['cast.01']['flags'].pop('introduced')
        hidden['relationships']['cast.01'].pop('metOn')
        self.assertFalse(self.rows(hidden)['cast.01']['capped'])     # not shown for an unmet heroine
        self.assertTrue(core.affection_capped(at(MARCH, 75), CAT, 'cast.01'))
        self.assertEqual(core.affection_capped(at(MARCH, 75), CAT, 'cast.01'),
                         affection_cap.is_capped(75, '2024-03-08', '2024-03-29', CAT['rules']['affectionCap']))

    def test_night_summary_hint_line(self):
        source = (L.GAME / 'screens.rpy').read_text(encoding='utf-8')
        night = source[source.index('screen night_summary('):source.index('screen route_candidates(')]
        self.assertIn("if row['capped']:", night)
        self.assertIn('text "지금은 시간이 더 필요해 보인다" size 20 color "#c6c9ed"', night)


if __name__ == '__main__':
    unittest.main()

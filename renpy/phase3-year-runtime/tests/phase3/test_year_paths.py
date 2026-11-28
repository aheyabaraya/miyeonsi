"""Annual development B-policy legal reachability and bounded adversarial QA.

Run: python tests/phase3/test_year_paths.py
Evidence is generated only from completed execution, with separate counts for
fresh-start terminal paths, legal checkpoint option suffixes, and invalid input
probes. This is not exhaustive enumeration of all annual choice combinations.
"""
from __future__ import annotations

import copy
import hashlib
import json
import platform
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paths as p
from paths import core

START_TIME = time.monotonic()
INPUT_PATHS = [p.ROOT / 'game/p2_core.py', p.ROOT / 'game/data/year.json',
               p.DRAFT_ROOT / 'data/saeyan-year.draft.json', p.DRAFT_ROOT / 'qa/MBTI_BUDGET.json',
               Path(__file__).resolve(), Path(p.__file__).resolve()]


def hashes():
    return {str(path.relative_to(p.ROOT.parent)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in INPUT_PATHS}


START_HASHES = hashes() if all(path.exists() for path in INPUT_PATHS) else {}
PRIMARY = {}
SPECIAL = {}
INVALID_PROBES = []
MALFORMED_CATALOGS = []
SOURCE_FIELD_COUNT = 0


def reject_without_mutation(test, state, catalog, command, label):
    before = p.digest(state)
    with test.assertRaises(core.RuleError, msg=label):
        core.execute(state, catalog, command)
    test.assertEqual(p.digest(state), before, label + ': original state mutated')
    INVALID_PROBES.append(label)


class AnnualLegalPaths(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = p.load_catalog()
        cls.raw = json.loads((p.ROOT / 'game/data/year.json').read_text())

    def primary(self, initial, comparison, outcome):
        key = initial, comparison, outcome
        if key not in PRIMARY:
            row = p.witness(initial, comparison)
            schedule = p.schedule_for(row)
            main_policy, bond_policy = 'positive', 'positive'
            if outcome == 'early_close':
                schedule, main_policy, bond_policy = {}, 'neutral', 'neutral'
            elif outcome == 'bad':
                schedule = {date: [eid for eid in ids if not eid.startswith('p3.naingi.')]
                            for date, ids in schedule.items()}
                bond_policy = 'neutral'
            run = p.LegalRun(self.catalog, 'grid-%s-%s-%s' % key, initial, comparison, schedule,
                             outcome, main_policy, bond_policy, retain_choices=True)
            run.finish()
            PRIMARY[key] = run
        return PRIMARY[key]

    def test_000_immutable_authored_contract_and_explicit_B(self):
        global SOURCE_FIELD_COUNT
        # 51 draft events + 30 scene-fill events (seed-authored: 4 prototype events, one game event per scene)
        self.assertEqual(len(self.catalog['events']), 58)  # F16: 30 scene events merged into 4, + 2 quick endings (#52), + 1 heroine first meeting (event table)
        self.assertEqual(len(self.catalog['choiceIDs']), 101 + 66 + 12 + 6)  # + 12 quick-ending choices (#52) + 2 beats x 3 (event table)
        self.assertIn('p3.saeyan.project.choice.sound.lake', self.catalog['choiceIDs'])
        self.assertIn('p3.saeyan.project.choice.sound.library', self.catalog['choiceIDs'])
        self.assertEqual([self.catalog['calendar'][i]['date'] for i in self.catalog['calendarOrder']],
                         p.CALENDAR_DATES)
        self.assertEqual(sum(day['activityBudget'] for day in self.raw['calendarEntries']), 26)
        self.assertEqual(self.raw['calendarEntries'][-1]['activityBudget'], 0)
        self.assertEqual(self.raw['rules']['endingPolicy'], 'comparison-B-development-only')
        self.assertFalse(self.raw['manifest']['productionActivated'])
        self.assertEqual(self.raw['manifest']['officialEndingsComplete'], 0)
        self.assertTrue(all(value == 'pending' for key, value in
                            self.raw['manifest']['productionRuleApproval'].items()
                            if key in ('mbtiAxis', 'candidateComparison', 'newSaeyanEndingPolicy')))
        runtime_events = {e['id']: e for e in self.raw['events']}
        triad_authored = {'p3.saeyan.project', 'p3.saeyan.showing',
                          # db/seed-authored Lua guest appearance (castMappingVersion phase3.provisional.2)
                          'p3.saeyan.meet', 'p3.saeyan.overbook'}
        for event in p.DRAFT['events']:
            if event['id'] in triad_authored:
                self.assertEqual(runtime_events[event['id']]['id'], event['id'])
                continue
            for key, value in event.items():
                if event['id'] in p.RELEASE_F83 and key in ('availability', 'activity'):
                    # F83 release re-plan (Founder 2026-11-27, seed-authored): only notBefore differs.
                    value = dict(value, notBefore=p.RELEASE_F83[event['id']])
                with self.subTest(event=event['id'], field=key):
                    if (event['id'], key) == ('p3.saeyan.a06', 'lines'):
                        # PR #52 (prototype finish, F98): a06 opens in autumn now, so its first narrator line was
                        # rewritten (seed-authored). Same line IDs, speakers and conditions; only that text changed.
                        got = runtime_events[event['id']][key]
                        self.assertEqual([{k: v for k, v in row.items() if k != 'text'} for row in got],
                                         [{k: v for k, v in row.items() if k != 'text'} for row in value])
                        self.assertEqual([row['text'] for row in got[1:]], [row['text'] for row in value[1:]])
                        self.assertNotEqual(got[0]['text'], value[0]['text'])
                        SOURCE_FIELD_COUNT += 1
                        continue
                    self.assertEqual(runtime_events[event['id']][key], value)
                    SOURCE_FIELD_COUNT += 1
        self.assertEqual({eid: runtime_events[eid]['availability']['notBefore'] for eid in p.RELEASE_F83}, p.RELEASE_F83)
        # Raw authored draft stays rejected; adaptation is a separate catalog.
        with self.assertRaises(core.RuleError):
            core.compile_catalog(p.DRAFT)
        for initial in (0, 30, 40):
            for comparison in ('gt', 'gte'):
                state = core.new_run(self.catalog, '검수', 'initial-%s-%s' % (initial, comparison),
                                     profile_id='qa.initial.' + str(initial), comparison=comparison)
                self.assertEqual(state['candidateComparison'], comparison)
                self.assertEqual(core.affection(state, p.CAST), initial)
                self.assertEqual(state['buddy']['bond'], 0)
        for kwargs in ({'comparison': 'approved'}, {'profile_id': 'production'}, {'profile_id': True}):
            with self.assertRaises(core.RuleError):
                core.new_run(self.catalog, '검수', 'bad-input', **kwargs)

    def test_010_all_24_initial_comparison_terminal_combinations(self):
        for initial in (0, 30, 40):
            for comparison in ('gt', 'gte'):
                for outcome in ('happy', 'hidden', 'bad', 'early_close'):
                    with self.subTest(initial=initial, comparison=comparison, outcome=outcome):
                        run = self.primary(initial, comparison, outcome)
                        event = 'p3.common.ending.early_close' if outcome == 'early_close' else 'p3.saeyan.ending.' + outcome
                        self.assertEqual(run.state['ending']['eventID'], event)
                        if outcome != 'early_close':
                            self.assertEqual(core.affection(run.state, p.CAST), 100)
                            self.assertEqual(core.affection(run.gate_state, p.CAST), 85 if comparison == 'gt' else 80)
                            self.assertEqual(run.state['flags'].get('identity_revealed', False), outcome == 'happy')
                        if outcome == 'bad':
                            self.assertEqual(run.state['buddy']['bond'], 0)
                            shown = run.event_transcripts['p3.saeyan.ending.bad']
                            self.assertIn('p3.saeyan.ending.bad.high_relationship.001', shown)
                            self.assertNotIn('p3.saeyan.ending.bad.line.005', shown)
                        if outcome == 'early_close' and run.state['ending']['reason'] == 'all_departed':
                            # F16 runtime: the neutral walk leaves 새얀 under the May/July checkpoint (cut).
                            self.assertIsNone(run.gate_state)
                            self.assertTrue(run.state['relationships'][p.CAST]['flags'].get('cut') or
                                            run.state['relationships'][p.CAST]['flags'].get('dropped'))
                        elif outcome == 'early_close':
                            self.assertEqual(core.affection(run.gate_state, p.CAST), initial)
                            self.assertEqual(run.state['ending']['reason'], 'no_eligible_routes')
        worst = self.primary(0, 'gt', 'happy')
        # F83 release re-plan: 4 Saeyan activities before the gate (a01 4/19, a02 6/21, a03-a04 9/20) plus
        # 5 of her EV16 common-event +5 options (commonChoices) instead of 9 activities.
        self.assertEqual(len(worst.activities), 12)
        self.assertEqual(sum(date < p.GATE_DATE for date, _ in worst.activities), 11)
        self.assertEqual(core.affection(worst.gate_state, p.CAST), 85)

    def test_020_all_20_authored_numeric_witnesses_are_legal(self):
        groups = ('minimumCombinedWitnesses', 'conservativeCombinedWitnesses',
                  'allSevenBuddyPrimaryWitnesses', 'fullTwelveSaeyanConservativeWitnesses')
        count = 0
        for group in groups:
            for row in p.BUDGET[group]:
                count += 1
                label = 'witness-%s-%s-%s' % (group, row['initial'], row['comparison'])
                with self.subTest(witness=label):
                    policy = 'postneutral' if row['kind'] == 'conservative_zero_postgate_main_gain' else 'positive'
                    run = p.LegalRun(self.catalog, label, row['initial'], row['comparison'], p.schedule_for(row),
                                     'hidden', policy, retain_choices=True)
                    run.finish()
                    self.assertEqual(core.affection(run.gate_state, p.CAST), row['gateAffection'])
                    self.assertEqual(core.affection(run.state, p.CAST), row['finalAffection'])
                    self.assertEqual(run.state['buddy']['bond'], row['finalBond'])
                    self.assertEqual(len(run.activities), row['annualOptionalUsed'])
                    self.assertEqual(sum(date < p.GATE_DATE for date, _ in run.activities), row['preGateOptionalUsed'])
                    self.assertEqual(run.state['ending']['eventID'], 'p3.saeyan.ending.hidden')
                    for ledger in row['schedule']:
                        date = ledger['date']
                        if date == p.FINAL_DATE:
                            day_state = run.state
                        else:
                            # Next date starts after all mandatory/optional work on this date.
                            index = p.CALENDAR_DATES.index(date)
                            next_date = p.CALENDAR_DATES[index + 1]
                            entry = next(day for day in self.raw['calendarEntries'] if day['date'] == next_date)
                            event_id = entry['mandatoryEvents'][0]
                            if event_id.startswith('@selected.'):
                                event_id = self.raw['routes'][0]['milestones'][event_id.split('.', 1)[1]]
                            day_state = run.event_start_states[event_id]
                        # Ledger values before the final event remain valid because finale adds no points.
                        self.assertEqual(core.affection(day_state, p.CAST), ledger['affectionAfterDay'])
                        self.assertEqual(day_state['buddy']['bond'], ledger['bondAfterDay'])
                    if group == groups[-1]:
                        SPECIAL['full-' + row['comparison']] = run
                    if group == 'allSevenBuddyPrimaryWitnesses' and row['initial'] == 0:
                        SPECIAL['allbuddy-' + row['comparison']] = run
        self.assertEqual(count, 20)

    def test_030_negative_paths_low_affection_bad_and_eligible_decline(self):
        for initial in (0, 30, 40):
            for comparison in ('gt', 'gte'):
                row = p.witness(initial, comparison)
                for variant in ('negative_early', 'negative_postgate', 'explicit_decline'):
                    with self.subTest(initial=initial, comparison=comparison, variant=variant):
                        label = '%s-%s-%s' % (variant, initial, comparison)
                        run = p.LegalRun(self.catalog, label, initial, comparison,
                                         {} if variant == 'negative_early' else p.schedule_for(row),
                                         'happy' if variant == 'negative_postgate' and comparison == 'gt' else 'bad',
                                         'negative' if variant == 'negative_early' else
                                         ('postnegative' if variant == 'negative_postgate' else 'positive'),
                                         decline=variant == 'explicit_decline')
                        run.finish()
                        if variant == 'negative_early':
                            # F16 runtime: low choices now end the year at a departure (bad twice in a
                            # row, or the May/July checkpoint) before the gate.
                            self.assertEqual(run.state['ending']['reason'], 'all_departed')
                            flags = run.state['relationships'][p.CAST]['flags']
                            self.assertTrue(flags.get('cut') or flags.get('dropped'))
                            self.assertLess(core.date_for(run.state, self.catalog), p.GATE_DATE)
                        elif variant == 'negative_postgate':
                            self.assertLess(core.affection(run.state, p.CAST), 100)
                            self.assertEqual(run.state['ending']['eventID'], 'p3.saeyan.ending.bad')
                            self.assertIn('p3.saeyan.ending.bad.line.007', run.event_transcripts['p3.saeyan.ending.bad'])
                            self.assertNotIn('p3.saeyan.ending.bad.high_relationship.001', run.event_transcripts['p3.saeyan.ending.bad'])
                        else:
                            self.assertTrue(core.query_route_candidates(run.gate_state, self.catalog)['eligible'])
                            self.assertEqual(run.state['ending']['reason'], 'explicit_decline')

    def test_040_exact_80_is_rejected_only_by_strict_comparison(self):
        for initial in (0, 30, 40):
            with self.subTest(initial=initial):
                run = p.LegalRun(self.catalog, 'exact80-strict-%s' % initial, initial, 'gt',
                                 p.schedule_for(p.witness(initial, 'gte')), 'bad')
                run.finish()
                self.assertEqual(core.affection(run.gate_state, p.CAST), 80)
                candidates = core.query_route_candidates(run.gate_state, self.catalog)
                self.assertFalse(candidates['eligible'])
                self.assertEqual(candidates['unavailable'][0]['reasonCode'], 'BelowThreshold')
                self.assertEqual(run.state['ending']['eventID'], 'p3.common.ending.early_close')
                gte = self.primary(initial, 'gte', 'happy')
                self.assertEqual(core.affection(gte.gate_state, p.CAST), 80)
                self.assertTrue(core.query_route_candidates(gte.gate_state, self.catalog)['eligible'])

    def test_050_clue_prerequisites_ghost_timing_and_deadline(self):
        for prerequisites in ((), ('archive',), ('recording',)):
            label = 'missing-prerequisites-' + ('-'.join(prerequisites) or 'all')
            schedule = {date: [eid for eid in ids if eid.startswith('p3.saeyan.')]
                        for date, ids in p.schedule_for(p.witness(40, 'gt')).items()}
            if 'archive' in prerequisites:
                schedule['2024-02-23'] = ['p3.investigate.archive']
            if 'recording' in prerequisites:
                schedule['2024-03-29'] = ['p3.investigate.recording']
            run = p.LegalRun(self.catalog, label, 40, 'gt', schedule, 'bad', bond_policy='neutral')
            run.finish()
            november = run.day_states['2024-11-15']
            self.assertTrue(november['flags']['current_interference_observed'])
            self.assertFalse(november['flags'].get('identity_revealed', False))
            self.assertNotIn('p3.investigate.current', {e['id'] for e in core.available_events(november, self.catalog)})
            reject_without_mutation(self, november, self.catalog,
                                    core.command_for(november, 'activity', 'p3.investigate.current'), label + ': current unavailable')
            finale = run.finale_state
            reject_without_mutation(self, finale, self.catalog,
                                    core.command_for(finale, 'choose', 'p3.saeyan.finale.choice.identify'), label + ': disclosure unavailable')
            self.assertFalse(finale['flags'].get('identity_revealed', False))
            self.assertEqual(set(finale['mystery']['clues']), {'clue.ledger' if x == 'archive' else 'clue.recording' for x in prerequisites})
            final = run.event_start_states['p3.common.departure']
            self.assertEqual(core.activity_budget(final, self.catalog), 0)
            self.assertEqual(core.available_events(final, self.catalog), [])
            reject_without_mutation(self, final, self.catalog, core.command_for(final, 'activity', 'p3.investigate.archive'), label + ': no final activity')
            SPECIAL[label] = run
        both = self.primary(0, 'gt', 'happy')
        self.assertIn('p3.investigate.current', {e['id'] for e in core.available_events(both.day_states['2024-11-15'], self.catalog)})
        october = both.day_states['2024-10-25']
        self.assertFalse(october['flags'].get('current_interference_observed', False))
        reject_without_mutation(self, october, self.catalog, core.command_for(october, 'activity', 'p3.investigate.current'), 'ghost observation has not happened')
        first = both.day_states['2024-02-23']
        self.assertIn('p3.naingi.b01', {e['id'] for e in core.available_events(first, self.catalog)})
        reject_without_mutation(self, first, self.catalog, core.command_for(first, 'activity', 'p3.saeyan.a01'), 'Saeyan not yet introduced/unlocked')
        reject_without_mutation(self, first, self.catalog, core.command_for(first, 'activity', 'p3.naingi.b06'), 'buddy not yet unlocked')

    def test_060_conditional_memories_are_not_invented(self):
        missing = SPECIAL['missing-prerequisites-all']
        self.assertNotIn('p3.common.memory_review.line.005', missing.event_transcripts['p3.common.memory_review'])
        self.assertIn('p3.common.memory_review.line.006', missing.event_transcripts['p3.common.memory_review'])
        # F83: the all-12-Saeyan run has no room for b07 after 9/20, so the b07 memory is checked on the
        # all-seven-buddy witness and the full run takes the no-b07 line.
        full = SPECIAL['allbuddy-gt']
        short = self.primary(0, 'gt', 'hidden')
        self.assertIn('p3.saeyan.ending.hidden.line.013', full.event_transcripts['p3.saeyan.ending.hidden'])
        self.assertNotIn('p3.saeyan.ending.hidden.line.015', full.event_transcripts['p3.saeyan.ending.hidden'])
        twelve = SPECIAL['full-gt']
        self.assertIn('p3.saeyan.ending.hidden.line.015', twelve.event_transcripts['p3.saeyan.ending.hidden'])
        self.assertNotIn('p3.saeyan.ending.hidden.line.013', twelve.event_transcripts['p3.saeyan.ending.hidden'])
        self.assertIn('p3.saeyan.ending.hidden.line.015', short.event_transcripts['p3.saeyan.ending.hidden'])
        self.assertNotIn('p3.saeyan.ending.hidden.line.013', short.event_transcripts['p3.saeyan.ending.hidden'])
        photo_absent = self.primary(40, 'gte', 'happy')
        self.assertNotIn('p3.saeyan.ending.happy.line.005', photo_absent.event_transcripts['p3.saeyan.ending.happy'])
        self.assertIn('p3.saeyan.ending.happy.line.007', photo_absent.event_transcripts['p3.saeyan.ending.happy'])
        for omitted, expected in [(('b02',), '008'), (('b02', 'b05'), '009')]:
            # F83: the all-12-Saeyan witness has only b01-b05, so skipping a buddy bond would leave bond < 100
            # (bad ending). The all-seven-buddy witness keeps 20 bond of slack for the omitted ones.
            row = p.witness(0, 'gt', 'allSevenBuddyPrimaryWitnesses')
            run = p.LegalRun(self.catalog, 'hidden-memory-' + '-'.join(omitted), 0, 'gt', p.schedule_for(row),
                             'hidden', 'positive', overrides={'p3.naingi.' + b: 'practical' for b in omitted})
            run.finish()
            self.assertEqual(run.state['ending']['eventID'], 'p3.saeyan.ending.hidden')
            shown = run.event_transcripts['p3.saeyan.ending.hidden']
            self.assertIn('p3.saeyan.ending.hidden.line.' + expected, shown)
            self.assertNotIn('p3.saeyan.ending.hidden.line.007', shown)
            SPECIAL['hidden-memory-' + '-'.join(omitted)] = run

    def full_stage_common_run(self):
        """Score focus (PR #50): a rotate beat of a common event is skipped while the heroine it opens to is
        absent. The witness runs leave Lua and Natsu under the presence floors, so this run keeps all three
        above them (start 60, the option with the largest total affection gain) to reach every common-event
        choice. Real commands only; checkpoints are the states at each common-event choice node."""
        state = core.new_run(self.catalog, '검수', 'full-stage-common', profile_id='qa.initial.0', comparison='gt')
        for cid in ('cast.01', 'cast.04', 'cast.08'):
            state['relationships'][cid]['affection'] = 60
        checkpoints = {}
        for _ in range(6000):
            if 'p3.common.m10' in state['completedEvents'] or state['mode'] not in ('calendar', 'night', 'agenda', 'story'):
                break
            mode = state['mode']
            if mode == 'story':
                node = core.current_node(state, self.catalog)
                if node['kind'] == 'choice':
                    if node['eventID'].startswith('p3.common.m'):
                        checkpoints[node['id']] = copy.deepcopy(state)
                    options = [o for o in node['options'] if core.evaluate(o.get('requires'), state, self.catalog)]
                    best = max(options, key=lambda o: (sum(e['amount'] for e in o['effects'] if e['kind'] == 'affection'),
                                                       -o.get('displayOrder', 0)))
                    command = core.command_for(state, 'choose', best['id'])
                else:
                    command = core.command_for(state, 'advance')
            else:
                command = core.command_for(state, {'calendar': 'begin', 'night': 'next_day', 'agenda': 'rest'}[mode])
            state, status = core.execute(state, self.catalog, command)
            self.assertEqual(status, 'Committed')
        self.assertIn('p3.common.m10', state['completedEvents'])
        return type('FullStageRun', (), {'label': 'full-stage-common', 'choice_states': checkpoints})()

    def cover_enabled_choice_suffixes(self, run, seen):
        for _key, checkpoint in run.choice_states.items():
            node = core.current_node(checkpoint, self.catalog)
            event_id = node['eventID']
            for option in node['options']:
                if not core.evaluate(option.get('requires'), checkpoint, self.catalog):
                    continue
                with self.subTest(choice=option['id'], prefix=run.label):
                    before_hash = p.digest(checkpoint)
                    result, status = core.execute(checkpoint, self.catalog, core.command_for(checkpoint, 'choose', option['id']))
                    self.assertEqual(status, 'Committed')
                    self.assertEqual(p.digest(checkpoint), before_hash)
                    self.assertEqual(core.affection(result, p.CAST), min(100, max(0, core.affection(checkpoint, p.CAST) + p.affection_delta(option, state=checkpoint))))
                    self.assertEqual(result['buddy']['bond'], min(100, max(0, checkpoint['buddy']['bond'] + p.bond_delta(option))))
                    self.assertEqual(result['calendar']['activitySpent'], checkpoint['calendar']['activitySpent'])
                    self.assertNotIn(event_id, result['completedEvents'])
                    complete = p.finish_event(result, self.catalog)
                    self.assertIn(event_id, complete['completedEvents'])
                    occurrence = complete['occurrences'][checkpoint['cursor']['occurrenceID']]
                    self.assertTrue(occurrence['completed'])
                    self.assertEqual(occurrence['gameCastID'], self.catalog['events'][event_id]['gameCastID'])
                    for effect in self.catalog['events'][event_id].get('onComplete', []):
                        if effect['kind'] == 'clue':
                            self.assertNotIn(effect['id'], checkpoint['mystery']['clues'])
                            self.assertNotIn(effect['id'], result['mystery']['clues'])
                            self.assertIn(effect['id'], complete['mystery']['clues'])
                    seen.add(option['id'])
                    p.CHOICE_BRANCHES.append({'choiceID': option['id'], 'eventID': event_id,
                                             'checkpointRun': run.label, 'checkpointRevision': checkpoint['revision'],
                                             'legalPrefix': True, 'stateInjection': False, 'completed': True})
        return seen

    def test_070_all_97_choice_options_from_legal_checkpoints(self):
        run = SPECIAL['full-gt']
        seen = set()
        self.cover_enabled_choice_suffixes(run, seen)
        # F83: one run cannot hold all 12 Saeyan activities and current-interference or b06/b07
        # (10 slots after 9/20), so those choices come from the happy and all-seven-buddy runs.
        self.cover_enabled_choice_suffixes(self.primary(0, 'gt', 'happy'), seen)
        self.cover_enabled_choice_suffixes(SPECIAL['allbuddy-gt'], seen)
        for policy, label in (('negative', 'q2-library-prefix'), ('neutral', 'q2-later-prefix')):
            extra = p.LegalRun(self.catalog, label, 0, 'gt', p.schedule_for(p.witness(0, 'gt')),
                               'happy', policy, 'positive', retain_choices=True)
            extra.run_until(lambda s: s['mode'] == 'story' and core.current_node(s, self.catalog)['kind'] == 'choice'
                            and core.current_node(s, self.catalog).get('eventID') == 'p3.saeyan.project')
            self.cover_enabled_choice_suffixes(extra, seen)
        self.cover_enabled_choice_suffixes(self.full_stage_common_run(), seen)
        # The quick-ending choices (#52) are only reachable through the early-close exception path (every route
        # heroine gone, a remaining heroine at 80+); this checkpoint walker never leaves the route, and
        # tests/phase9/test_quick_ending.py plays those endings. Everything else must still be covered.
        quick = {cid for cid in self.catalog['choiceIDs'] if '.ending.quick.' in cid}
        self.assertEqual(len(quick), 12)
        self.assertEqual(seen, self.catalog['choiceIDs'] - quick)
        self.assertEqual(len(seen), len(self.catalog['choiceIDs']) - len(quick))

    def test_080_idempotence_stale_branch_and_atomic_rejects(self):
        run = self.primary(0, 'gt', 'happy')
        checkpoint = run.choice_states['p3.saeyan.a01']
        node = core.current_node(checkpoint, self.catalog)
        option = next(o for o in node['options'] if p.affection_delta(o) == 5)
        command = core.command_for(checkpoint, 'choose', option['id'])
        first, _ = core.execute(checkpoint, self.catalog, command)
        repeated, status = core.execute(first, self.catalog, command)
        self.assertEqual(status, 'AlreadyApplied')
        self.assertIs(repeated, first)
        self.assertEqual(p.digest(first), p.digest(repeated))
        conflict = dict(command, itemID=next(o['id'] for o in node['options'] if o['id'] != option['id']))
        reject_without_mutation(self, first, self.catalog, conflict, 'same token different choice payload')
        reject_without_mutation(self, first, self.catalog, dict(core.command_for(first), expectedRevision=checkpoint['revision']), 'stale revision')
        reject_without_mutation(self, first, self.catalog, dict(core.command_for(first), runID='other-run'), 'wrong run')
        reject_without_mutation(self, first, self.catalog, dict(core.command_for(first), gameCastID='cast.99'), 'forged target payload')
        reject_without_mutation(self, first, self.catalog, dict(core.command_for(first), unknown='field'), 'unknown payload field')
        # Restore exact legal checkpoint, choose a different equal-length branch,
        # and rejoin at the same node/revision. Old future commands stay stale.
        alternatives = []
        for option in node['options']:
            branch, _ = core.execute(checkpoint, self.catalog, core.command_for(checkpoint, 'choose', option['id']))
            for _ in range(30):
                if core.current_node(branch, self.catalog)['kind'] == 'complete':
                    break
                branch, _ = core.execute(branch, self.catalog, core.command_for(branch))
            alternatives.append(branch)
        a, b = alternatives
        self.assertEqual(a['revision'], b['revision'])
        self.assertEqual(a['cursor']['nodeID'], b['cursor']['nodeID'])
        self.assertNotEqual(a['historyDigest'], b['historyDigest'])
        self.assertNotEqual(a['token'], b['token'])
        reject_without_mutation(self, b, self.catalog, core.command_for(a), 'discarded branch command at identical node and revision')
        # Corrupt fixtures are invalid-input tests, never legal reachability evidence.
        for corruption in ('caller', 'occurrence-cost', 'occurrence-event', 'occurrence-date', 'orphan'):
            damaged = copy.deepcopy(checkpoint)
            oid = damaged['cursor']['occurrenceID']
            if corruption == 'caller':
                damaged['cursor']['returnPoint'] = {'mode': 'mandatory', 'index': 0}
            elif corruption == 'occurrence-cost':
                damaged['occurrences'][oid]['cost'] = 0
            elif corruption == 'occurrence-event':
                damaged['occurrences'][oid]['eventID'] = 'p3.saeyan.a02'
            elif corruption == 'occurrence-date':
                damaged['occurrences'][oid]['entryID'] = self.catalog['calendarOrder'][0]
            else:
                damaged['occurrences']['forged/orphan'] = dict(damaged['occurrences'][oid])
            reject_without_mutation(self, damaged, self.catalog, core.command_for(damaged, 'choose', node['options'][0]['id']), 'invalid fixture: ' + corruption)
        gate = run.gate_state
        for payload in ({'boundaryID': 'wrong'}, {'gameCastID': 'cast.99'}, {'itemID': 'route.99'}):
            cmd = core.command_for(gate, 'lock_route', p.ROUTE, boundaryID=gate['pendingBoundaryID'], gameCastID=p.CAST)
            cmd.update(payload)
            reject_without_mutation(self, gate, self.catalog, cmd, 'forged route lock ' + str(payload))
        january = run.day_states['2025-01-17']
        reject_without_mutation(self, january, self.catalog, core.command_for(january, 'activity', 'p3.saeyan.a01'), 'once-per-run activity repeated')
        # Completing a clue commits cost/completion/caller together; a retry never
        # grants it twice or advances the caller twice.
        archive = run.choice_states['p3.investigate.archive']
        end = p.finish_event(archive, self.catalog)
        self.assertEqual(end['mystery']['clues'].count('clue.ledger'), 1)
        self.assertEqual(end['calendar']['activitySpent'], archive['calendar']['activitySpent'])
        self.assertEqual(end['mode'], 'agenda')

    def test_090_malformed_catalog_rejections(self):
        def calendar(raw, date):
            return next(day for day in raw['calendarEntries'] if day['date'] == date)
        def event(raw, eid):
            return next(row for row in raw['events'] if row['id'] == eid)
        cases = {
            'duplicate milestone': lambda r: r['routes'][0]['milestoneOrder'].insert(1, 'entry'),
            'missing milestone': lambda r: r['routes'][0]['milestones'].pop('aftermath'),
            'unknown milestone event': lambda r: r['routes'][0]['milestones'].__setitem__('aftermath', 'missing'),
            'reversed milestone order': lambda r: r['routes'][0]['milestoneOrder'].__setitem__(slice(1, 3), ['repair', 'aftermath']),
            'missing selected placeholder': lambda r: calendar(r, '2024-11-15')['mandatoryEvents'].pop(),
            'literal route event': lambda r: calendar(r, '2024-11-15')['mandatoryEvents'].__setitem__(1, 'p3.saeyan.aftermath'),
            'unknown selected placeholder': lambda r: calendar(r, '2024-11-15')['mandatoryEvents'].__setitem__(1, '@selected.unknown'),
            'negative daily budget': lambda r: calendar(r, '2024-03-08').__setitem__('activityBudget', -1),
            'boolean daily budget': lambda r: calendar(r, '2024-03-08').__setitem__('activityBudget', True),
            'overlarge daily budget': lambda r: calendar(r, '2024-03-08').__setitem__('activityBudget', 3),
            'mismatched activity adapter': lambda r: event(r, 'p3.naingi.b01')['activity'].__setitem__('notBefore', '2024-03-08'),
            'unknown availability flag': lambda r: event(r, 'p3.naingi.b01')['availability'].__setitem__('requiresWorldFlag', 'missing'),
            'unknown prerequisite': lambda r: event(r, 'p3.investigate.current')['availability']['prerequisiteEventIDs'].append('missing'),
            'self prerequisite': lambda r: event(r, 'p3.investigate.current')['availability']['prerequisiteEventIDs'].append('p3.investigate.current'),
            'reversed availability window': lambda r: event(r, 'p3.naingi.b01')['availability'].__setitem__('notBefore', '2025-02-14'),
            'mandatory wrong date': lambda r: event(r, 'p3.common.prologue')['availability'].__setitem__('notBefore', '2024-03-08'),
            'production activated': lambda r: r['manifest'].__setitem__('productionActivated', True),
            'non-B policy': lambda r: r['rules'].__setitem__('endingPolicy', 'production'),
            'official ending claim': lambda r: r['endings'][0].__setitem__('official', True),
        }
        for label, mutate in cases.items():
            with self.subTest(malformed=label):
                raw = copy.deepcopy(self.raw)
                mutate(raw)
                before = p.digest(raw)
                with self.assertRaises(core.RuleError):
                    core.compile_catalog(raw)
                self.assertEqual(p.digest(raw), before)
                MALFORMED_CATALOGS.append(label)

    def test_100_profile_replay_is_pure_and_run_is_unchanged(self):
        run = self.primary(0, 'gt', 'hidden')
        state_hash = p.digest(run.state)
        profile = core.new_profile()
        unlocked = core.profile_unlock(profile, run.state, self.catalog)
        self.assertEqual(profile['records'], {})
        ending_id = run.state['ending']['endingID']
        repeated = core.profile_unlock(unlocked, run.state, self.catalog)
        self.assertEqual(unlocked, repeated)
        before_profile = p.digest(unlocked)
        replay = core.get_ending_replay(ending_id, unlocked, self.catalog)
        self.assertEqual(replay['record'], run.state)
        replay['record']['buddy']['bond'] = 0
        self.assertEqual(p.digest(run.state), state_hash)
        self.assertEqual(p.digest(unlocked), before_profile)


def save_report(result):
    final_hashes = hashes()
    successful = result.wasSuccessful()
    both = sorted(node for node, values in p.CONDITION_OUTCOMES.items() if values == {True, False})
    report = {
        'status': 'PASS' if successful else 'FAIL',
        'scope': 'bounded representative legal annual paths plus every authored choice as a local legal suffix; not all annual permutations',
        'policy': 'Explicit comparison-B-development-only. No production policy, MBTI axis, or cast approval is implied.',
        'command': 'python tests/phase3/test_year_paths.py',
        'python': platform.python_version(), 'platform': platform.platform(),
        'elapsedSeconds': round(time.monotonic() - START_TIME, 3),
        'unittestMethodsRun': result.testsRun,
        'unittestFailures': len(result.failures), 'unittestErrors': len(result.errors),
        'auditAssertionEvaluations': p.AUDIT_ASSERTIONS,
        'assertionCountingNote': 'Exact dynamic count of paths.check assertions only; unittest assertion calls are additionally executed and are not included in this count.',
        'freshStartCompletedTerminalPaths': len(p.ALL_RUNS),
        'freshStartCommittedCommands': sum(run['commands'] for run in p.ALL_RUNS),
        'primaryGridCases': len(PRIMARY),
        'sourceEventFieldsPreserved': SOURCE_FIELD_COUNT,
        'legalChoiceSuffixesCompleted': len(p.CHOICE_BRANCHES),
        'distinctChoiceOptionsCovered': len({row['choiceID'] for row in p.CHOICE_BRANCHES}),
        'invalidStateOrCommandProbesRejectedAtomically': len(INVALID_PROBES),
        'malformedCatalogsRejected': len(MALFORMED_CATALOGS),
        'conditionalLineIDsObserved': len(p.CONDITION_OUTCOMES),
        'conditionalLineIDsTestedBothWays': len(both),
        'conditionsBothWays': both,
        'conditionOutcomes': {node: sorted(values) for node, values in sorted(p.CONDITION_OUTCOMES.items())},
        'inputsUnchangedDuringRun': START_HASHES == final_hashes,
        'inputHashesAtStart': START_HASHES, 'inputHashesAtFinish': final_hashes,
        'runs': p.ALL_RUNS, 'choiceSuffixes': p.CHOICE_BRANCHES,
        'atomicRejectionCases': INVALID_PROBES, 'malformedCatalogCases': MALFORMED_CATALOGS,
        'failures': [{'test': str(test), 'traceback': error} for test, error in result.failures + result.errors],
        'notEstablished': ['Exhaustive enumeration of all annual combinations', 'Native RenPy save/rollback/restart behavior',
                           'Release/archive verification', 'Production rule approval'],
    }
    target = p.ROOT / 'evidence/PHASE3_LEGAL_PATHS.json'
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    summary = f'''# Annual legal-path QA

Status: {report['status']}. Reproduction: `{report['command']}`.

- {report['unittestMethodsRun']} unittest methods; {report['unittestFailures']} failures; {report['unittestErrors']} errors.
- {report['freshStartCompletedTerminalPaths']} completed fresh-start terminal paths, including all {report['primaryGridCases']} cells of initial 0/30/40 × gt/gte × happy/hidden/bad/early-close.
- {report['freshStartCommittedCommands']} committed commands in completed terminal paths; {report['auditAssertionEvaluations']} counted path-audit assertions. Additional unittest assertions are not included in that assertion count.
- {report['legalChoiceSuffixesCompleted']} locally completed legal choice suffixes covering {report['distinctChoiceOptionsCovered']} distinct authored choice options. These are not 97 independent whole-year runs.
- {report['sourceEventFieldsPreserved']} source event fields preserved exactly, {report['malformedCatalogsRejected']} malformed catalogs rejected, and {report['invalidStateOrCommandProbesRejectedAtomically']} atomic rejection probes.
- {report['conditionalLineIDsObserved']} conditional line IDs encountered; {report['conditionalLineIDsTestedBothWays']} exercised on both true and false paths. Remaining conditional combinations are not claimed exhaustive.
- Input hashes unchanged during execution: {report['inputsUnchangedDuringRun']}.

The ending oracle is explicitly comparison B for development. No production MBTI axis, candidate comparison, casting, or new ending policy is approved by these tests. All terminal evidence starts at `new_run` and changes only through `execute`; deliberately damaged input fixtures are counted separately. Numerical schedules are read from the immutable authored MBTI budget evidence.

Native engine save/rollback/restart, packaging, publication, and every possible annual combination are outside this report. See `PHASE3_LEGAL_PATHS.json` for exact path records, failures, coverage, versions, and input hashes.
'''
    (p.ROOT / 'evidence/PHASE3_LEGAL_PATHS.md').write_text(summary)
    print(json.dumps({key: report[key] for key in ('status', 'freshStartCompletedTerminalPaths', 'freshStartCommittedCommands',
          'auditAssertionEvaluations', 'legalChoiceSuffixesCompleted', 'malformedCatalogsRejected',
          'conditionalLineIDsObserved', 'conditionalLineIDsTestedBothWays', 'inputsUnchangedDuringRun', 'elapsedSeconds')}, indent=2))


if __name__ == '__main__':
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(AnnualLegalPaths)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    save_report(result)
    raise SystemExit(0 if result.wasSuccessful() else 1)

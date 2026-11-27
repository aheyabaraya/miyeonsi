import unittest
import copy
import json
from unittest.mock import patch

from db.tools.eventsys import budget, rules, simulate
from db.tools.eventsys.model import ModelError, cast_data, events, validate


class BudgetTests(unittest.TestCase):
    def test_r1_band_passes_both_bounds(self):
        row = budget.calculate()['R1']['bands']['40']
        self.assertEqual(row['status'], 'PASS')
        self.assertTrue(all(row['boundary'].values()))
        self.assertIsNotNone(row['playerMBTI'])

    def test_null_value_bounds_flip_verdict(self):
        fixture = copy.deepcopy(events())
        fixture[0]['beats'] = [{'beatID': 'synthetic.null', 'slots': ['@main'],
                                'options': [{'key': 'a', 'family': 'authored', 'authored': {'@main': None}},
                                            {'key': 'b', 'family': 'authored', 'authored': {'@main': 0}},
                                            {'key': 'c', 'family': 'authored', 'authored': {'@main': 0}}]}]
        main = cast_data()['slots']['@main']
        lower = simulate.run_between_events('letter', main, 40, 'pessimistic', fixture)['checkpoints']['3월'][main]['affection']
        upper = simulate.run_between_events('letter', main, 40, 'optimistic', fixture)['checkpoints']['3월'][main]['affection']
        self.assertLess(lower, upper)
        self.assertEqual(simulate.bound_verdict(lower >= lower, upper >= lower), 'PASS')
        self.assertEqual(simulate.bound_verdict(lower >= upper, upper >= upper), 'UNKNOWN')
        self.assertEqual(simulate.bound_verdict(lower >= upper + 5, upper >= upper + 5), 'FAIL')

    def test_budget_bands_and_missing_representative(self):
        report = budget.calculate()
        self.assertEqual(set(report['R1']['bands']), {'0', '10', '20', '30', '40'})
        self.assertIsNone(report['representatives']['cast.01']['10'])
        self.assertEqual(report['R1']['bands']['10']['status'], 'N/A')
        # Skipped trap beats (score focus, PR #50) are not placed: at most one per heroine before October now.
        self.assertEqual(report['R2']['bands']['0']['caps']['beforeOctoberPerHeroine']['includingPending'], 1)

    def test_na_cells_are_excluded_from_aggregation(self):
        self.assertEqual(budget._aggregate({'a': {'status': 'N/A'}, 'b': {'status': 'PASS'}}), 'PASS')
        self.assertEqual(budget._aggregate({'a': {'status': 'N/A'}}), 'N/A')

    def test_trap_caps_from_fixture_rules(self):
        with patch.object(budget.model, 'trap_caps', return_value={
                'perBeat': 0, 'perEventPerHeroine': 1, 'beforeOctoberPerHeroine': 2}):
            result = budget.calculate()
        self.assertEqual(result['R2']['bands']['0']['caps']['perBeat']['status'], 'FAIL')
        self.assertEqual(result['R2']['status'], 'FAIL')

    def test_f27_cut_counts_and_f83_window_item_is_stable(self):
        first = budget.calculate()
        second = budget.calculate()
        self.assertEqual(json.dumps(first, sort_keys=True), json.dumps(second, sort_keys=True))
        self.assertEqual(first['R5']['decision'], 'F27')
        self.assertEqual(first['R5']['bands']['10']['status'], 'PASS')
        # 나츠 under `min` is cut at the May checkpoint (F27). Scene-fill briefly showed `dropped` because the
        # calendar run also applied and settled the year.json copies of the common-event beats; they are skipped now.
        self.assertEqual(first['R5']['bands']['10']['ended']['pessimistic']['cast.08'], ['cut'])
        known = first['knownItems'][0]
        self.assertEqual((known['decision'], known['status'], known['replaces']), ('F83', 'design-check', ['F26', 'EV10']))
        # Windows: first met + 6 months, all open by 9/20 (Saeyan and Lua met 3/8, Natsu 3/29).
        self.assertEqual(known['windows'], {'cast.01': ['2024-09-08'], 'cast.04': ['2024-09-08'], 'cast.08': ['2024-09-20']})
        self.assertIn('byPolicyBand', first['simultaneous100AtBoundary'])


class PacingTests(unittest.TestCase):
    """F83 (Founder review 2026-11-27): pacing is checked on the event distribution, not clamped in the game."""

    @classmethod
    def setUpClass(cls):
        cls.report = budget.calculate()

    def test_no_ceiling_in_calendar_runs(self):
        # Without a ceiling, a 40-start heroine can pass 75 before September.
        run = self.report['boundRuns']['opt']['cast.04']['40']['pessimistic']
        self.assertEqual(run['checkpoints']['7월']['cast.04']['affection'], 100)
        self.assertNotIn('release', run)

    def test_r1_to_r12_pass(self):
        for name in [f'R{i}' for i in range(1, 13)]:
            with self.subTest(rule=name):
                self.assertEqual(self.report[name]['status'], 'PASS')

    def test_r3_uses_the_window_on_every_cast_in_the_run(self):
        run = {'status': 'COMPLETE', 'first80': {'cast.01': '2024-08-23', 'cast.04': '2024-09-20', 'cast.08': None},
               'metOn': {'cast.01': '2024-03-08', 'cast.04': '2024-03-08', 'cast.08': '2024-03-29'}}
        self.assertEqual(budget._too_early(run), ['cast.01'])
        self.assertIsNone(budget._too_early({'status': 'UNRESOLVED'}))

    def test_r3_passes_at_start_bands_0_and_10(self):
        r3 = self.report['R3']
        self.assertEqual((r3['decision'], r3['months'], r3['latest'], r3['measuredBands']), ('F83', 6, '2024-09-20', [0, 10]))
        for band in ('0', '10'):
            self.assertEqual((r3['bands'][band]['status'], r3['bands'][band]['measured']), ('PASS', True))
            self.assertEqual(r3['bands'][band]['tooEarlyRuns'], [])
        for policy in ('opt', 'letter'):
            for cid in ('cast.01', 'cast.04', 'cast.08'):
                with self.subTest(policy=policy, cast=cid):
                    found = r3['bands']['0']['first80'][policy][cid]
                    self.assertTrue(all(date is None or date >= '2024-09-08' for date in found.values()))
            self.assertEqual(r3['bands']['10']['first80'][policy]['cast.08'],
                             {'pessimistic': '2024-09-20', 'optimistic': '2024-09-20'})
        # Saeyan's activities open on the F83 release dates: her first 80 at start 0 is on 9/20.
        self.assertEqual(r3['bands']['0']['first80']['opt']['cast.01'], {'pessimistic': '2024-09-20', 'optimistic': '2024-09-20'})

    def test_r3_head_start_bands_are_info_not_failures(self):
        # Founder 2026-11-27 (option a): a higher p.14 affinity start (20-40) is the intended head start.
        r3 = self.report['R3']
        for band in ('20', '30', '40'):
            cell = r3['bands'][band]
            with self.subTest(band=band):
                self.assertEqual((cell['status'], cell['measured']), ('INFO', False))
                self.assertTrue(cell['tooEarlyRuns'])
                self.assertTrue(all('2024-05-24' <= row['first80'] <= '2024-07-19' for row in cell['tooEarlyRuns']))
        self.assertEqual(budget._aggregate({'a': {'status': 'INFO'}, 'b': {'status': 'PASS'}}), 'PASS')
        self.assertEqual(budget._aggregate({'a': {'status': 'INFO'}}), 'N/A')

    def test_r9_every_heroine_reaches_80_by_october(self):
        r9 = self.report['R9']
        self.assertEqual((r9['threshold'], r9['by']), (80, '2024-10-25'))
        for cid, row in r9['heroines'].items():
            with self.subTest(cast=cid):
                self.assertEqual(row['status'], 'PASS')
                self.assertLessEqual(row['earliest']['pessimistic'], '2024-10-25')

    def test_r10_spacing_spectrum(self):
        r10 = self.report['R10']
        self.assertEqual((r10['burstDays'], r10['maxGap'], r10['minDistinctGaps'], r10['frontShare']), (7, 63, 3, 0.6))
        natsu = r10['bands']['0']['targets']['cast.08']['runs']['letter/pessimistic']
        self.assertEqual(natsu['bursts'], ['2024-03-29', '2024-04-19', '2024-05-24', '2024-06-21', '2024-07-19',
                                           '2024-09-20', '2024-10-25'])
        self.assertEqual(natsu['gaps'], [21, 35, 28, 28, 63, 35])
        self.assertLessEqual(natsu['earlyShare'], 0.6)

    def test_r10_flags_bursts_long_stretches_and_front_loading(self):
        def run(dates, met='2024-03-29'):
            return {'status': 'COMPLETE', 'metOn': {'cast.08': met},
                    'appearances': [{'cast': 'cast.08', 'date': d, 'canScore': True} for d in dates]}
        # 10/24 + 10/25 are one burst; a 98-day stretch fails.
        found = budget.spacing(run(['2024-03-29', '2024-04-19', '2024-05-24', '2024-07-19', '2024-10-24', '2024-10-25']), 'cast.08')
        self.assertEqual(found['bursts'][-1], '2024-10-24')
        self.assertIn('stretch over 63 days without a scoring chance', found['problems'])
        # One fixed term fails the variety check.
        fixed = budget.spacing(run(['2024-03-29', '2024-04-26', '2024-05-24', '2024-06-21', '2024-07-19',
                                    '2024-08-16', '2024-09-13', '2024-10-11']), 'cast.08')
        self.assertIn('fewer than 3 different gap lengths', fixed['problems'])
        # Front-loaded chances fail.
        front = budget.spacing(run(['2024-03-29'] * 6 + ['2024-04-19'] * 6 + ['2024-05-24', '2024-07-19', '2024-09-20',
                                                                             '2024-10-25']), 'cast.08')
        self.assertTrue(any(problem.startswith('over 60% of scoring chances') for problem in front['problems']))
        # Canceled chances (canScore false) do not count.
        quiet = run(['2024-03-29'])
        quiet['appearances'].append({'cast': 'cast.08', 'date': '2024-06-21', 'canScore': False})
        self.assertEqual(budget.spacing(quiet, 'cast.08')['bursts'], ['2024-03-29'])


class LoseOnlyBeatTests(unittest.TestCase):
    """R11 (Founder play check 2026-11-27, "do not block here"): every beat offers a winning option,
    for every binding and presence outcome (PR #50 review)."""

    @staticmethod
    def _with(beat_id, **changes):
        fixture = copy.deepcopy(events(check_trap_caps=False))
        for event in fixture:
            for beat in event['beats']:
                if beat['beatID'] == beat_id:
                    beat.update(changes)
        return fixture

    def test_r11_passes_for_every_binding_and_presence(self):
        r11 = budget.calculate()['R11']
        self.assertEqual((r11['status'], r11['loseOnly'], r11['failures']), ('PASS', [], []))
        self.assertEqual(len(r11['beats']), 22)          # prototype binding, everyone present
        self.assertGreater(r11['cases'], 150)             # swapped binding and presence subsets too (shown beats)

    def test_beat_where_nobody_can_gain_fails(self):
        authored = [{'key': k, 'family': 'authored', 'authored': {'@main': v, '@a': v, '@b': v}}
                    for k, v in (('a', -5), ('b', 0), ('c', 0))]
        found = budget.lose_only(self._with('m03.b2', options=authored))
        self.assertEqual(found['status'], 'FAIL')
        self.assertIn('m03.b2', found['loseOnly'])

    def test_r12_every_event_keeps_two_shown_beats(self):
        r12 = budget.calculate()['R12']
        self.assertEqual((r12['status'], r12['minimum'], r12['minimumAlone'], r12['short']), ('PASS', 2, 1, []))
        # The minimum is 1 exactly when @main stands alone (Founder 2026-11-27, option 나), 2 otherwise.
        self.assertEqual(budget.min_shown({'@main'}), 1)
        for present in ({'@a'}, {'@b'}, {'@main', '@a'}, {'@main', '@b'}, {'@a', '@b'}, {'@main', '@a', '@b'}):
            self.assertEqual(budget.min_shown(present), 2, present)
        # May with only Saeyan shows b2 alone: one beat, allowed by the solo minimum.
        may = next(event for event in events() if event['monthKey'] == '2024-05')
        self.assertEqual([beat['beatID'] for beat in may['beats'] if rules.shown(beat, {'@main'})], ['m05.b2'])
        # A May where every beat is a rotate beat only 루아 can win: with 루아 absent nothing is shown.
        fixture = copy.deepcopy(events(check_trap_caps=False))
        may = next(event for event in fixture if event['monthKey'] == '2024-05')
        for beat in may['beats']:
            beat.update(scoreFocus='rotate', slots=['@main', '@a', '@b'], options=[
                {'key': 'a', 'family': 'authored', 'authored': {'@main': 0, '@a': 5, '@b': 0}},
                {'key': 'b', 'family': 'authored', 'authored': {'@main': 0, '@a': 0, '@b': -5}},
                {'key': 'c', 'family': 'authored', 'authored': {'@main': -5, '@a': 0, '@b': 0}}])
            beat.pop('memoryRead', None)
        short = budget.lose_only(fixture)['shownBeats']['short']
        self.assertTrue(any(row['event'] == 'ev.2024-05.festival' and 'cast.04' not in row['present'] for row in short))

    def test_focus_beat_needs_a_winner_for_each_candidate(self):
        # m03.b6 stands for whoever walked at b5. Two E options leave Lua (INFP) and Natsu (ISTP) no winner.
        row = next(item for item in budget.lose_only()['beats'] if item['beat'] == 'm03.b6')
        self.assertTrue(all(row['winners'].values()))
        fixture = self._with('m03.b6')
        b6 = next(beat for beat in fixture[0]['beats'] if beat['beatID'] == 'm03.b6')
        b6['options'][1]['appeal'] = 'E'
        self.assertIn('m03.b6', budget.lose_only(fixture)['loseOnly'])


class ScoreFocusRuleTests(unittest.TestCase):
    """One rule decides who may gain at a beat (rules.plan); data carries only the policy (PR #50 review)."""

    NAMES = {'@main': 'S', '@a': 'L', '@b': 'N', '@focus': 'F'}

    def _table(self, swap=False):
        fixture = copy.deepcopy(events())
        found = rules.annotate(fixture, swap=swap)
        return {bid: ''.join(self.NAMES[slot] for slot in entry['open']) for bid, entry in found.items()}, found

    def test_prototype_placement(self):
        table, _ = self._table()
        self.assertEqual(table, {
            'm03.b1': 'S', 'm03.b2': 'N', 'm03.b3': 'L', 'm03.b4': 'N', 'm03.b5': 'SLN', 'm03.b6': 'F',
            'm05.b1': 'L', 'm05.b2': 'SLN', 'm05.b3': 'N', 'm05.b4': 'L', 'm05.b5': 'LN',
            'm07.b1': 'N', 'm07.b2': 'SLN', 'm07.b3': 'S', 'm07.b4': 'L', 'm07.b5': 'N',
            'm10.b1': 'LN', 'm10.b2': 'LN', 'm10.b3': 'LN', 'm10.b4': 'SLN', 'm10.b5': 'LN', 'm10.b6': 'SLN'})

    def test_main_chances_follow_ev16_option_a(self):
        table, _ = self._table()
        per_event = {}
        for bid, opened in table.items():
            per_event[bid[:3]] = per_event.get(bid[:3], 0) + ('S' in opened or bid == 'm03.b6')
        self.assertEqual(per_event, {'m03': 3, 'm05': 1, 'm07': 2, 'm10': 2})

    def test_rotate_beats_open_one_heroine_before_the_windows(self):
        _, found = self._table()
        for bid, entry in found.items():
            if entry['mode'] == 'rotate' and not bid.startswith('m10'):
                with self.subTest(beat=bid):
                    self.assertEqual(len(entry['open']), 1)
        self.assertEqual(found['m05.b5']['open'], ['@a', '@b'])     # shared, closed to @main past her May count

    def test_rotate_beat_is_shown_only_with_its_heroine(self):
        _, found = self._table()
        beat = {'focus': found['m05.b1']}                           # opens to 루아 (@a)
        self.assertTrue(rules.shown(beat, {'@main', '@a'}))
        self.assertFalse(rules.shown(beat, {'@main', '@b'}))
        self.assertTrue(rules.shown({'focus': found['m05.b2'], 'slots': ['@main', '@a', '@b']}, {'@main'}))   # open to all
        # A shared beat closed to @main (May b5, past her count) plays only with Lua or Natsu (option 나).
        self.assertFalse(rules.shown({'focus': found['m05.b5'], 'slots': ['@main', '@a', '@b']}, {'@main'}))

    def test_swapped_binding_keeps_one_heroine_per_beat_by_cast(self):
        # With Lua and Natsu swapped between @a and @b the rule follows the casts, not the slot names.
        table, _ = self._table(swap=True)
        self.assertEqual(table['m03.b2'], 'L')      # @a now holds Natsu: her first meeting still goes first
        self.assertEqual(table['m03.b3'], 'N')

    def test_slot_lists_are_not_data(self):
        fixture = copy.deepcopy(events())
        fixture[0]['beats'][1]['capSlots'] = ['@main']
        with self.assertRaises(ModelError):
            validate(fixture)

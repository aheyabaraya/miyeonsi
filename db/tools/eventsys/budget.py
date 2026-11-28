"""R1-R11 checks over bounded calendar runs and the generated score table.

F83 (Founder review 2026-11-27): there is no affection ceiling in the game. Pacing is a property of
the event distribution, checked here: R3 no first 80 before the heroine's window (window.py) at start
bands 0-10 (20-40 is the intended head start, INFO), R9 every heroine can still reach 80 by the
October boundary, R10 the spacing of her scoring chances.

R11 (Founder play check 2026-11-27: "do not block here"): pacing never zeroes a whole beat. Every beat
offers at least one option that raises at least one heroine present in it.
"""
import copy
import datetime
import itertools
import json
from collections import Counter
from . import conclude, model, open as availability, rules, simulate, window
from .model import ROOT, cast_data, events, prototype_data, unresolved

BANDS = (0, 10, 20, 30, 40)
BOUNDS = ('pessimistic', 'optimistic')
POLICIES = ('opt', 'letter', 'min', 'slip1')
# R9: every heroine reaches 80 by the October boundary on at least one policy x band (F83).
REACH_BY = '2024-10-25'
REACH_AT = 80
# R10 spacing spectrum (F83). Scoring days less than a week apart are one burst (10/24 + 10/25).
# No stretch longer than nine weeks without a scoring chance between first meeting and October:
# at most one calendar step (3-5 weeks each) may pass without one. At least three different gap
# lengths, and no more than 60% of the chances before the midpoint of first meeting -> October.
SPACING_POLICIES = ('letter', 'opt')
# R3 is measured at start bands 0 and 10 only (Founder 2026-11-27, option a). A higher p.14 affinity
# start (20-40) is the intended head start: with the same distribution those heroines reach 80 on
# 6/21-7/19. Their R3 cells are reported as INFO (first 80 and the early runs) and never aggregated.
R3_BANDS = (0, 10)
INFO = 'INFO'

BURST_DAYS = 7
MAX_GAP = 63
MIN_DISTINCT_GAPS = 3
FRONT_SHARE = 0.6


def _status(lower, upper):
    return 'UNKNOWN' if lower is None or upper is None else simulate.bound_verdict(lower, upper)


def _aggregate(rows):
    statuses = [row['status'] for row in rows.values() if row['status'] not in ('N/A', INFO)]
    if not statuses:
        return 'N/A'
    return 'FAIL' if 'FAIL' in statuses else 'PASS' if all(x == 'PASS' for x in statuses) else 'UNKNOWN'


def _cell_status(pair, lower, upper):
    if all(run['status'] == 'UNRESOLVED' for run in pair.values()):
        return 'N/A'
    return _status(lower, upper)


def _gaps(*runs):
    return sorted({gap for run in runs for gap in run.get('gaps', [])} |
                  {run['gap'] for run in runs if run.get('gap')})


def _result(bands, **details):
    return {'status': _aggregate(bands), 'bands': bands,
            'gaps': sorted({gap for row in bands.values() for gap in row.get('gaps', [])}), **details}


def _cap_counts(run, pending):
    if run['status'] != 'COMPLETE':
        return None
    placements = [item for item in run['traps'] if pending or not item['pending']]
    beat_count = Counter((item['event'], item['beat'], item['cast']) for item in placements)
    event_count = Counter((item['event'], item['cast']) for item in placements)
    before_count = Counter(item['cast'] for item in placements if item['event'] < 'ev.2024-10')
    return {'perBeat': max(beat_count.values(), default=0),
            'perEventPerHeroine': max(event_count.values(), default=0),
            'beforeOctoberPerHeroine': max(before_count.values(), default=0)}


def _too_early(run):
    """Casts whose first 80 in this run comes before their pacing window (window.opens on first met)."""
    if run['status'] != 'COMPLETE':
        return None
    return sorted(cid for cid, date in run['first80'].items() if window.too_early(date, run['metOn'].get(cid)))


def _days(a, b):
    return (datetime.date.fromisoformat(b) - datetime.date.fromisoformat(a)).days


def spacing(run, cast):
    """R10 for one run: the calendar gaps between the cast's score-bearing appearances.

    Appearances are run['appearances'] rows with canScore (a common-event beat where some option
    could raise her, a ladder rung beat, her own event or a reconcile), from her first meeting to
    the October boundary. Days closer than BURST_DAYS count as one burst (10/24 + 10/25)."""
    if run['status'] != 'COMPLETE' or run['metOn'].get(cast) is None:
        return None
    met = run['metOn'][cast]
    rows = [row for row in run['appearances'] if row['cast'] == cast and row['canScore'] and met <= row['date'] <= REACH_BY]
    days = sorted({row['date'] for row in rows})
    bursts = []
    for day in days:
        if not bursts or _days(bursts[-1], day) >= BURST_DAYS:
            bursts.append(day)
    gaps = [_days(left, right) for left, right in zip(bursts, bursts[1:])]
    lead = _days(met, bursts[0]) if bursts else None
    tail = _days(bursts[-1], REACH_BY) if bursts else None
    midpoint = (datetime.date.fromisoformat(met) + datetime.timedelta(days=_days(met, REACH_BY) // 2)).isoformat()
    early = sum(1 for row in rows if row['date'] < midpoint)
    share = round(early / len(rows), 3) if rows else None
    problems = []
    if not bursts:
        problems.append('no score-bearing appearance')
    else:
        if max([lead, tail] + gaps) > MAX_GAP:
            problems.append(f'stretch over {MAX_GAP} days without a scoring chance')
        if len(set(gaps)) < MIN_DISTINCT_GAPS:
            problems.append(f'fewer than {MIN_DISTINCT_GAPS} different gap lengths')
        if share > FRONT_SHARE:
            problems.append(f'over {FRONT_SHARE:.0%} of scoring chances before {midpoint}')
    return {'status': 'FAIL' if problems else 'PASS', 'metOn': met, 'bursts': bursts, 'gaps': gaps,
            'lead': lead, 'tail': tail, 'midpoint': midpoint, 'chances': len(rows), 'earlyShare': share,
            'problems': problems}


def _winners(beat, binding, present):
    """slot -> option keys that raise that slot with `present` (a set of slots) on stage.

    The score-focus plan on the beat decides who may gain. Two options depend on an earlier choice and count only when every possible holder
    gains: a memory option (the walk or concert memory can belong to anyone present, the 5월 b2 case in
    the 2026-11-27 play check) and an option for the drift slot @d (with both @a and @b present either
    may be the drift heroine). A @focus beat stands for each present candidate in turn."""
    slots, mbti = binding['slots'], binding['mbti']
    focus_beat = beat['slots'] == ['@focus']
    here = [slot for slot in rules.SLOT_ORDER if slot in slots and slot in present and (focus_beat or slot in beat['slots'])]
    drift = [slot for slot in ('@a', '@b') if slot in here]
    found = {}
    for slot in here:
        keys = []
        for option in beat['options']:
            state = {'affection': 50, 'emotion': None, 'memories': [], 'present': present, 'driftSlot': slot}
            if option.get('family') == 'memory' and option.get('recall'):
                if focus_beat or all(rules.may_gain(beat, other, present) for other in here):
                    keys.append(option['key'])
                continue
            if option.get('favors') == '@d':
                if slot in drift and all((rules.score(option, beat, other, mbti[slots[other]],
                                                      dict(state, driftSlot=other))['given'] or 0) > 0 for other in drift):
                    keys.append(option['key'])
                continue
            given = rules.score(option, beat, '@focus' if focus_beat else slot, mbti[slots[slot]], state)['given']
            if (given or 0) > 0:
                keys.append(option['key'])
        found[slots[slot]] = keys
    return found


MIN_SHOWN = 2        # decision beats every event shows under any presence outcome (plus the wrap-up) ...
MIN_SHOWN_ALONE = 1  # ... except when @main is the only heroine present (Founder 2026-11-27, option 나)


def min_shown(present):
    """R12 minimum for one presence outcome: 1 when @main stands alone, otherwise MIN_SHOWN."""
    return MIN_SHOWN_ALONE if set(present) == {rules.MAIN} else MIN_SHOWN


def lose_only(event_data=None):
    """R11: no beat actually shown leaves every heroine present with only 0 or -5 (static, neutral state).
    R12 (same pass): every event shows at least MIN_SHOWN decision beats under every presence outcome, or
    MIN_SHOWN_ALONE when @main is the only heroine present (option 나: May with only Saeyan shows b2 alone).

    Checked for the prototype binding and with @a/@b swapped (a template bound to other casts, or
    presence ranking), and for every presence outcome: March has everyone; May, July and October every
    non-empty set of bound slots. The score focus is recomputed by rules.plan for each binding.
    Active emotions (sulk caps positives until soothed) are a runtime state, not a design gap."""
    base = event_data or events()
    rows, failing, checked, short = [], [], 0, []
    for swap in (False, True):
        fixture = copy.deepcopy(base)
        rules.annotate(fixture, swap=swap)
        for event in fixture:
            binding = rules.binding_of(event, swap)
            bound = [slot for slot in rules.SLOT_ORDER if slot in binding['slots']]
            if event['monthKey'] == '2024-03':
                outcomes = [frozenset(bound)]
            else:
                outcomes = [frozenset(c) for n in range(len(bound), 0, -1) for c in itertools.combinations(bound, n)]
            for present in outcomes:
                shown_beats = [beat['beatID'] for beat in event['beats'] if rules.shown(beat, present)
                               and beat.get('kind', 'decision') == 'decision']
                if len(shown_beats) < min_shown(present):
                    short.append({'event': event['eventID'], 'swapped': swap, 'minimum': min_shown(present),
                                  'present': sorted(binding['slots'][slot] for slot in present), 'shown': shown_beats})
                for beat in event['beats']:
                    if not rules.shown(beat, present):
                        continue   # skipped (score focus): the player never sees it
                    winners = _winners(beat, binding, present)
                    if not winners:
                        continue
                    checked += 1
                    focus_beat = beat['slots'] == ['@focus']
                    passed = all(winners.values()) if focus_beat else any(winners.values())
                    row = {'event': event['eventID'], 'beat': beat['beatID'], 'slots': beat['slots'],
                           'swapped': swap, 'present': sorted(binding['slots'][slot] for slot in present),
                           'winners': winners, 'status': 'PASS' if passed else 'FAIL'}
                    if not swap and present == frozenset(bound):
                        rows.append(row)
                    if not passed:
                        failing.append(row)
    return {'status': 'FAIL' if failing else 'PASS', 'beats': rows, 'cases': checked,
            'loseOnly': sorted({row['beat'] for row in failing}), 'failures': failing,
            'shownBeats': {'status': 'FAIL' if short else 'PASS', 'minimum': MIN_SHOWN, 'minimumAlone': MIN_SHOWN_ALONE,
                           'short': short},
            'decision': 'Founder play check 2026-11-27; PR #50 review (every binding and presence outcome)',
            'meaning': 'Every beat actually shown offers at least one option with a positive delta for at least one heroine '
                       'present in it (a @focus beat: for each focus candidate), for the prototype binding and '
                       'with @a/@b swapped, for every presence outcome. A memory option counts only when every '
                       'heroine present may gain there; a @d option only when every present drift candidate gains.'}


def calculate():
    fixture = events(check_trap_caps=False)
    runs = simulate.between_event_probes(fixture)
    slots = cast_data()['slots']
    main, a, b = slots['@main'], slots['@a'], slots['@b']
    casts = (main, a, b)
    thresholds = prototype_data()['ladder']['thresholds']
    may = availability.checkpoint('5월')
    july = availability.checkpoint('7월')
    october = availability.checkpoint('10월')
    caps = model.trap_caps()
    bands_by_rule = {f'R{i}': {} for i in range(1, 11)}

    def pair(policy, cast, band):
        return runs[policy][cast][str(band)]

    for band in BANDS:
        key = str(band)
        lower, upper = pair('letter', main, band).values()
        bands_by_rule['R1'][key] = {
            'status': _cell_status(pair('letter', main, band), lower.get('boundary', {}).get(main),
                                   upper.get('boundary', {}).get(main)),
            'playerMBTI': lower['playerMBTI'],
            'bounds': {which: run.get('affection', {}).get(main) for which, run in pair('letter', main, band).items()},
            'boundary': {which: run.get('boundary', {}).get(main) for which, run in pair('letter', main, band).items()},
            'gaps': _gaps(lower, upper)}

        cap_runs = [pair(policy, cast, band)[which] for policy in runs for cast in casts for which in BOUNDS]
        cap_rows = {}
        for name, cap in caps.items():
            known = [item[name] for run in cap_runs if (item := _cap_counts(run, False)) is not None]
            possible = [item[name] for run in cap_runs if (item := _cap_counts(run, True)) is not None]
            low, high = max(known, default=0), max(possible, default=0)
            cap_rows[name] = {'status': 'FAIL' if low > cap else 'PASS' if high <= cap else 'UNKNOWN',
                              'known': low, 'includingPending': high, 'cap': cap}
        bands_by_rule['R2'][key] = {'status': _aggregate(cap_rows) if any(run['status'] == 'COMPLETE' for run in cap_runs) else 'N/A',
                                    'caps': cap_rows,
                                    'gaps': ['m05.b4: trap mapping and values undecided']}

        first80 = {policy: {cast: {which: pair(policy, cast, band)[which].get('first80', {}).get(cast)
                                   for which in BOUNDS} for cast in casts} for policy in ('opt', 'letter')}
        band_runs = [pair(policy, cast, band)[which] for policy in POLICIES for cast in casts for which in BOUNDS]
        early = {which: sorted({item for policy in POLICIES for cast in casts
                                for item in (_too_early(pair(policy, cast, band)[which]) or [])}) for which in BOUNDS}
        complete = {which: all(pair(policy, cast, band)[which]['status'] == 'COMPLETE'
                               for policy in POLICIES for cast in casts
                               if pair(policy, cast, band)[which]['status'] != 'UNRESOLVED') for which in BOUNDS}
        early_runs = [{'policy': policy, 'target': cast, 'bound': which, 'cast': cid,
                       'first80': run['first80'][cid], 'window': run['window'][cid]}
                      for policy in POLICIES for cast in casts for which in BOUNDS
                      for run in [pair(policy, cast, band)[which]] for cid in (_too_early(run) or [])]
        bands_by_rule['R3'][key] = {'status': 'N/A' if all(run['status'] == 'UNRESOLVED' for run in band_runs) else
                                    INFO if band not in R3_BANDS else
                                    _status(not early['pessimistic'] if complete['pessimistic'] else None,
                                            not early['optimistic'] if complete['optimistic'] else None),
                                    'measured': band in R3_BANDS,
                                    'first80': first80, 'tooEarly': early, 'tooEarlyRuns': early_runs,
                                    'players': {cast: pair('opt', cast, band)['pessimistic']['playerMBTI'] for cast in casts},
                                    'gaps': _gaps(*band_runs)}

        spaced = {}
        for cast in casts:
            if pair('letter', cast, band)['pessimistic']['status'] == 'UNRESOLVED':
                spaced[cast] = {'status': 'N/A', 'runs': {}, 'gaps': []}
                continue
            found = {f'{policy}/{which}': spacing(pair(policy, cast, band)[which], cast)
                     for policy in SPACING_POLICIES for which in BOUNDS}
            verdict = {which: all(found[f'{policy}/{which}'] and found[f'{policy}/{which}']['status'] == 'PASS'
                                  for policy in SPACING_POLICIES) for which in BOUNDS}
            spaced[cast] = {'status': _status(verdict['pessimistic'], verdict['optimistic']), 'runs': found,
                            'gaps': _gaps(*(pair(policy, cast, band)[which] for policy in SPACING_POLICIES for which in BOUNDS))}
        bands_by_rule['R10'][key] = {'status': _aggregate(spaced), 'targets': spaced,
                                     'gaps': sorted({gap for row in spaced.values() for gap in row['gaps']})}

        reach = {}
        for cast in casts:
            if pair('opt', cast, band)['pessimistic']['status'] == 'UNRESOLVED':
                reach[cast] = {'status': 'N/A', 'earliest': {which: None for which in BOUNDS}, 'gaps': []}
                continue
            earliest, policy_of = {}, {}
            for which in BOUNDS:
                found = [(run['first80'][cast], policy) for policy in POLICIES
                         if (run := pair(policy, cast, band)[which])['status'] == 'COMPLETE'
                         and run['first80'].get(cast) and run['first80'][cast] <= REACH_BY]
                earliest[which], policy_of[which] = min(found) if found else (None, None)
            reach[cast] = {'status': _status(earliest['pessimistic'] is not None, earliest['optimistic'] is not None),
                           'earliest': earliest, 'policy': policy_of,
                           'gaps': _gaps(*(pair(policy, cast, band)[which] for policy in POLICIES for which in BOUNDS))}
        bands_by_rule['R9'][key] = {'status': _aggregate(reach), 'targets': reach,
                                    'gaps': sorted({gap for row in reach.values() for gap in row['gaps']})}

        safety = {}
        for cast in casts:
            per_bound = {}
            for which in BOUNDS:
                relevant = [pair(policy, cast, band)[which] for policy in ('letter', 'slip1')]
                per_bound[which] = (all(cast not in run['droppedEver'] for run in relevant)
                                    if all(run['status'] == 'COMPLETE' for run in relevant) else None)
            safety[cast] = {'status': _cell_status(pair('letter', cast, band), *per_bound.values()), 'bounds': per_bound,
                            'gaps': _gaps(*(pair(policy, cast, band)[which]
                                             for policy in ('letter', 'slip1') for which in BOUNDS))}
        bands_by_rule['R4'][key] = {'status': _aggregate(safety), 'targets': safety,
                                    'gaps': sorted({gap for row in safety.values() for gap in row['gaps']})}

        applicable_min = [cast for cast in casts if pair('min', cast, band)['pessimistic']['status'] != 'UNRESOLVED']
        ended = {}
        for which in BOUNDS:
            ended[which] = {cast: sorted(set((['dropped'] if cast in pair('min', cast, band)[which].get('droppedEver', []) else []) +
                                             (['cut'] if pair('min', cast, band)[which].get('flags', {}).get(cast, {}).get('cut') else [])))
                            for cast in applicable_min}
        possible = {which: (True if any(ended[which].values()) else
                            False if all(pair('min', cast, band)[which]['status'] == 'COMPLETE' for cast in applicable_min) else None)
                    for which in BOUNDS}
        bands_by_rule['R5'][key] = {'status': 'N/A' if not applicable_min else _status(*possible.values()),
                                    'bounds': possible, 'ended': ended, 'applicableTargets': applicable_min,
                                    'gaps': _gaps(*(pair('min', cast, band)[which] for cast in applicable_min for which in BOUNDS))}

        ladder = {}
        for cast in (a, b):
            amounts = {which: pair('letter', cast, band)[which].get('ladderDone', {}).get(cast)
                       for which in BOUNDS}
            ladder[cast] = {'status': _cell_status(pair('letter', cast, band),
                                                  *(None if amount is None else amount >= len(thresholds)
                                                    for amount in amounts.values())),
                            'bounds': amounts, 'playerMBTI': pair('letter', cast, band)['pessimistic']['playerMBTI'],
                            'gaps': _gaps(*pair('letter', cast, band).values())}
        bands_by_rule['R6'][key] = {'status': _aggregate(ladder), 'targets': ladder,
                                    'gaps': sorted({gap for row in ladder.values() for gap in row['gaps']})}

        applicable_letter = [cast for cast in casts if pair('letter', cast, band)['pessimistic']['status'] != 'UNRESOLVED']
        eligible = {which: [cast for cast in applicable_letter if pair('letter', cast, band)[which].get('boundary', {}).get(cast)]
                    for which in BOUNDS}
        reachable = {which: True if eligible[which] else
                     None if any(pair('letter', cast, band)[which]['status'] != 'COMPLETE' for cast in applicable_letter) else False
                     for which in BOUNDS}
        bands_by_rule['R7'][key] = {'status': 'N/A' if not applicable_letter else _status(*reachable.values()),
                                    'bounds': reachable, 'eligible': eligible,
                                    'applicableTargets': applicable_letter,
                                    'gaps': _gaps(*(pair('letter', cast, band)[which] for cast in applicable_letter for which in BOUNDS))}

        checkpoints = {}
        for cast in casts:
            values, passed = {}, {}
            for which, run in pair('letter', cast, band).items():
                points = run.get('checkpoints', {})
                values[which] = {month: points.get(month, {}).get(cast, {}).get('affection')
                                 for month in ('5월', '7월', '10월')}
                passed[which] = (values[which]['5월'] >= may['keepMin'] and
                                 values[which]['7월'] >= july['keepMin'] and
                                 values[which]['7월'] >= july['contenderMin'] and
                                 values[which]['10월'] >= october['presenceFloor'] and
                                 not points['5월'][cast]['cut'] and
                                 not points['7월'][cast]['cut'] and points['10월'][cast]['present']) \
                                if run['status'] == 'COMPLETE' else None
            checkpoints[cast] = {'status': _cell_status(pair('letter', cast, band), *passed.values()), 'bounds': values,
                                 'playerMBTI': pair('letter', cast, band)['pessimistic']['playerMBTI'],
                                 'gaps': _gaps(*pair('letter', cast, band).values())}
        bands_by_rule['R8'][key] = {'status': _aggregate(checkpoints), 'targets': checkpoints,
                                    'gaps': sorted({gap for row in checkpoints.values() for gap in row['gaps']})}

    result = {name: _result(bands) for name, bands in bands_by_rule.items()}
    result['R11'] = lose_only(fixture)
    result['R12'] = dict(result['R11'].pop('shownBeats'), decision='PR #50 review: beat skipping guard',
                         meaning='Every event shows at least %d decision beats (plus the wrap-up) under every '
                                 'binding and presence outcome; %d when @main is the only heroine present '
                                 '(Founder 2026-11-27, option 나)' % (MIN_SHOWN, MIN_SHOWN_ALONE))
    result['R3'].update(decision='F83', months=window.MONTHS, latest=window.LATEST, policies=list(POLICIES),
                        measuredBands=list(R3_BANDS),
                        meaning='No first 80 before the heroine\'s window (first met + %d months, every window open by %s), '
                                'in any policy, target or bound, at start bands %s. Higher starts (20-40) are the '
                                'intended p.14 head start (80 on 6/21-7/19): INFO only' % (
                                    window.MONTHS, window.LATEST, '/'.join(map(str, R3_BANDS))))
    result['R10'].update(decision='F83', policies=list(SPACING_POLICIES), burstDays=BURST_DAYS, maxGap=MAX_GAP,
                         minDistinctGaps=MIN_DISTINCT_GAPS, frontShare=FRONT_SHARE,
                         meaning='Score-bearing appearances of the target heroine from first meeting to October: '
                                 'days under %d apart are one burst; no stretch over %d days; at least %d different gaps; '
                                 'at most %d%% of chances before the midpoint' % (BURST_DAYS, MAX_GAP, MIN_DISTINCT_GAPS,
                                                                                 round(FRONT_SHARE * 100)))
    # R9 is per heroine over all bands: a heroine passes when at least one policy x band that exists
    # for her reaches 80 by the October boundary. Band cells above are stricter (every heroine there).
    per_heroine = {}
    for cast in casts:
        cells = [bands_by_rule['R9'][str(band)]['targets'][cast] for band in BANDS]
        cells = [cell for cell in cells if cell['status'] != 'N/A']
        earliest = {which: min((cell['earliest'][which] for cell in cells if cell['earliest'][which]), default=None)
                    for which in BOUNDS}
        per_heroine[cast] = {'status': 'N/A' if not cells else _status(earliest['pessimistic'] is not None,
                                                                         earliest['optimistic'] is not None),
                             'earliest': earliest,
                             'byBand': {str(band): bands_by_rule['R9'][str(band)]['targets'][cast]['earliest']
                                        for band in BANDS}}
    result['R9'].update(decision='F83', threshold=REACH_AT, by=REACH_BY, policies=list(POLICIES),
                        heroines=per_heroine, status=_aggregate(per_heroine))
    result['R1'].update(policy='letter', heroine=main, threshold=80)
    result['R2'].update(caps=caps, pending='m05.b4 trap mapping and values undecided')
    result['R4']['policies'] = ['letter', 'slip1']
    result['R5']['policy'] = 'min'
    result['R6'].update(policy='letter', beatsPerRung=prototype_data()['ladder']['beatsPerRung'])
    result['R7']['policy'] = 'letter'
    result['R8'].update(policy='letter', checkpointThresholds={'MayKeep': may['keepMin'],
                                                               'JulyKeep': july['keepMin'],
                                                               'JulyContender': july['contenderMin'],
                                                               'OctoberPresence': october['presenceFloor']})
    result['representatives'] = {cast: {str(band): pair('letter', cast, band)['pessimistic']['playerMBTI']
                                        for band in BANDS} for cast in casts}
    result['declaredGaps'] = unresolved(fixture)
    result['ladderAssumption'] = 'Two abstract -5/0/+5 decisions per A/B rung; policy chooses letter match or minimum'
    result['R5']['decision'] = 'F27'
    windows = {}
    for policy in POLICIES:
        for target in casts:
            for band in BANDS:
                for which in BOUNDS:
                    run = runs[policy][target][str(band)][which]
                    for cid, date in (run.get('window') or {}).items():
                        if run['metOn'].get(cid):
                            windows.setdefault(cid, set()).add(date)
    # F83 replaces F26 ("Saeyan opt early 80 accepted") and EV10. Not a game rule: a design-time window.
    result['knownItems'] = [{'decision': 'F83', 'status': 'design-check', 'replaces': ['F26', 'EV10'],
                             'windowMonths': window.MONTHS, 'windowLatest': window.LATEST,
                             'windows': {cid: sorted(dates) for cid, dates in sorted(windows.items())},
                             'heroine': main, 'policy': 'opt',
                             'first80ByBand': {str(band): bands_by_rule['R3'][str(band)]['first80']['opt'][main]
                                               for band in BANDS}}]
    simultaneous = {}
    for policy, targets in runs.items():
        simultaneous[policy] = {}
        for band in BANDS:
            found = []
            for target in casts:
                for which in BOUNDS:
                    run = targets[target][str(band)][which]
                    if run['status'] != 'COMPLETE':
                        continue
                    at_100 = [cast for cast in casts if run['affection'][cast] == 100]
                    if len(at_100) >= 2:
                        found.append({'target': target, 'bound': which, 'heroines': at_100})
            simultaneous[policy][str(band)] = found
    result['simultaneous100AtBoundary'] = {
        'byPolicyBand': simultaneous,
        'note': 'Informational only; endings are decided after route lock, when only one route heroine continues. Not an R-check.'}
    result['boundRuns'] = runs
    result['R13'] = quick_ending_check(runs, result['R9'])
    return result


def quick_ending_check(runs, r9):
    """Static rule, scenario parity, and reachability for the exception route."""
    endings = sorted((r for r in model.jsonl('ending') if r['kind'] == 'quick'), key=lambda r: r['sort_order'])
    route_casts = {r['cast_id'] for r in model.jsonl('route') if r['runtime_enabled']}
    rule = model.jsonl('rule_quick_ending')
    casts = [r['cast_id'] for r in endings]
    consistent = bool(rule) and bool(endings) and len(casts) == len(set(casts)) and not route_casts.intersection(casts)
    if len(casts) >= 2:
        a, b = casts[:2]
        scenarios = [(85, 60, {}, {}, a), (60, 85, {}, {}, b),
                     (85, 85, {}, {}, a), (85, 90, {}, {}, b),
                     (70, 60, {}, {}, None), (85, 60, {'cut': True}, {}, None),
                     (85, 82, {'dropped': True}, {}, b),
                     (85, 60, {'introduced': False}, {}, None)]
        outcomes = []
        for av, bv, af, bf, expected in scenarios:
            relationships = {cid: {'affection': 0, 'flags': {'dropped': True}} for cid in route_casts}
            relationships[a] = {'affection': av, 'flags': {'introduced': True, **af}}
            relationships[b] = {'affection': bv, 'flags': {'introduced': True, **bf}}
            outcomes.append(conclude.close_year(relationships, route_casts)['cast'] == expected)
    else:
        outcomes = []
    reachable = all(r9['heroines'][cid]['status'] == 'PASS' and
                    any(date and date <= REACH_BY for date in r9['heroines'][cid]['earliest'].values())
                    for cid in casts)
    departures = []
    counts = Counter()
    for policy, targets in runs.items():
        for target, bands in targets.items():
            for band, bounds in bands.items():
                for bound, run in bounds.items():
                    departure = run.get('allDeparted')
                    if departure:
                        branch = departure['branch']
                        counts[branch['ending'] + (':' + branch['cast'] if branch['cast'] else '')] += 1
                        departures.append({'policy': policy, 'target': target, 'band': band,
                                           'bound': bound, **departure})
    return {'status': 'PASS' if consistent and len(outcomes) == 8 and all(outcomes) and reachable else 'FAIL',
            'dataConsistent': consistent, 'scenarios': outcomes, 'reachable': reachable,
            'departures': departures, 'branchCounts': dict(sorted(counts.items()))}


def heroine_report():
    """Static checks of the heroine_short events (event table), outside R1-R13 (which cover the three route heroines).

    Per event: every decision beat offers an option that raises her (R11 for her slot), the number of decision
    beats she shows (R12 asks at least 2 for a shown event; her event is always shown), her start range (the
    affinity values the 16 player types give her) and the affection she can have after the event, at most
    start + sum of the best option per beat. R3 (first 80 not before her window) cannot fail: one event gives
    +5 per beat, so the range stays far below 80."""
    from .model import heroine_events
    out = []
    for event in heroine_events():
        cast = cast_data(event)
        cid, mbti = cast['slots']['@main'], cast['mbti'][cast['slots']['@main']]
        affinity = json.loads((ROOT / 'renpy/phase3-year-runtime/game/data/narrative/approved-rules.json')
                              .read_text())['affinity']
        column = affinity['types'].index(mbti)
        starts = sorted({row[column] for row in affinity['values']})
        beats, best, worst = [], 0, 0
        for beat in event['beats']:
            gives = sorted({rules.score(option, beat, '@main', mbti,
                                        {'affection': 50, 'emotion': None, 'memories': [], 'driftSlot': '@main'})['given']
                            for option in beat['options']})
            beats.append({'beat': beat['beatID'], 'deltas': gives, 'raisesHer': max(gives) > 0})
            best += max(gives)
            worst += min(gives)
        out.append({'event': event['eventID'], 'cast': cid, 'mbti': mbti, 'decisionBeats': len(beats),
                    'R11': all(row['raisesHer'] for row in beats), 'R12': len(beats) >= 2, 'beats': beats,
                    'start': starts, 'afterEventMin': max(0, starts[0] + worst), 'afterEventMax': min(100, starts[-1] + best),
                    'R3': 'PASS' if min(100, starts[-1] + best) < REACH_AT else 'FAIL'})
    return out

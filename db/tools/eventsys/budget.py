"""R1-R8 checks over bounded calendar runs."""
from collections import Counter
from . import model, open as availability, simulate
from .model import cast_data, events, prototype_data, unresolved

BANDS = (0, 10, 20, 30, 40)
BOUNDS = ('pessimistic', 'optimistic')


def _status(lower, upper):
    return 'UNKNOWN' if lower is None or upper is None else simulate.bound_verdict(lower, upper)


def _aggregate(rows):
    statuses = [row['status'] for row in rows.values() if row['status'] != 'N/A']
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
    bands_by_rule = {f'R{i}': {} for i in range(1, 9)}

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

        first80 = {cast: {which: pair('opt', cast, band)[which].get('first80', {}).get(cast)
                          for which in BOUNDS} for cast in casts}
        opt_runs = [pair('opt', cast, band)[which] for cast in casts for which in BOUNDS]
        bands_by_rule['R3'][key] = {'status': 'N/A' if all(run['status'] == 'UNRESOLVED' for run in opt_runs) else 'UNKNOWN',
                                    'first80': first80,
                                    'players': {cast: pair('opt', cast, band)['pessimistic']['playerMBTI'] for cast in casts},
                                    'gaps': sorted({'EV10 undecided'} | set(_gaps(*(pair('opt', cast, band)[which]
                                                                                  for cast in casts for which in BOUNDS))))}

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
    result['R3']['status'] = 'UNKNOWN'
    result['R3']['reason'] = 'EV10 undecided'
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
    result['knownItems'] = [{'decision': 'F26', 'status': 'accepted-known', 'fixWith': 'EV16',
                             'heroine': main, 'policy': 'opt',
                             'first80ByBand': {str(band): bands_by_rule['R3'][str(band)]['first80'][main]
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
    return result

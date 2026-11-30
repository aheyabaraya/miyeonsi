"""CLI for prototype event counts, budget checks and validation."""
import argparse
import json
from . import budget, count, ranges, scenes, scene_seed, quick_seed, score_table
from .model import events, unresolved


def render(command, result):
    if command == 'count':
        lines = [f'Base line cells: {result["base_cells"]}',
                 f'Heroine runs: {result["heroine_runs"]}',
                 f'Total runs: {result["total_runs"]}',
                 f'With beat-body drafts: {result["with_body_drafts"]}',
                 f'Beat x present heroines: {result["beat_present"]}']
        lines += [f'  {event}: {value}' for event, value in result['per_event_beat_present'].items()]
        lines += [f'  paths {event}: sequences={value["decision_sequences"]}, played={value["distinct_played_paths"]}'
                  for event, value in result['path_counts'].items()]
        lines += [f'  {key}: {value}' for key, value in result['blocks'].items()]
        axes = result['axis_cells']
        lines += ['Reaction cells by variant axis (default + given + stage + stage x given = total):']
        lines += [f'  {event}: {row["base"]} + {row["given"]} + {row["stage"]} + {row["stageGiven"]} = {row["total"]}'
                  for event, row in axes['events'].items()]
        row = axes['total']
        lines += [f'  all: {row["base"]} + {row["given"]} + {row["stage"]} + {row["stageGiven"]} = {row["total"]}']
        return '\n'.join(lines)
    if command == 'budget':
        bands = ('0', '10', '20', '30', '40')
        lines = ['Rule | 0 | 10 | 20 | 30 | 40 | Overall']
        for name in (f'R{i}' for i in range(1, 11)):
            row = result[name]
            lines.append(' | '.join([name] + [row['bands'][band]['status'] for band in bands] + [row['status']]))
        lines.append(' | '.join(['R11'] + ['static'] * len(bands) + [result['R11']['status']]))
        lines.append(' | '.join(['R12'] + ['static'] * len(bands) + [result['R12']['status']]))
        lines.append(' | '.join(['R13'] + ['static'] * len(bands) + [result['R13']['status']]))
        lines.append('R13 departures: ' + str(len(result['R13']['departures'])) + '; branches: ' +
                     ', '.join(f'{key}={value}' for key, value in result['R13']['branchCounts'].items()))
        for departure in result['R13']['departures']:
            lines.append('R13 INFO %s/%s/%s/%s: %s %s -> %s %s' % (
                departure['policy'], departure['target'], departure['band'], departure['bound'],
                departure['date'], departure['event'], departure['branch']['ending'],
                departure['branch']['cast'] or 'common'))
        lines.append('R1 cast.01 letter final affection (pessimistic/optimistic): ' + ', '.join(
            f'{band}={result["R1"]["bands"][band]["bounds"]["pessimistic"]}/'
            f'{result["R1"]["bands"][band]["bounds"]["optimistic"]}' for band in bands))
        lines.append('R2 caps known/including-pending/cap: ' + ', '.join(
            f'{name}={item["known"]}/{item["includingPending"]}/{item["cap"]}'
            for name, item in result['R2']['bands']['0']['caps'].items()))
        lines.append('R3 (F83) no first 80 before the window (first met + %s months, open by %s); first 80 by target and band '
                     '(pessimistic/optimistic):' % (result['R3']['months'], result['R3']['latest']))
        for policy in ('opt', 'letter'):
            for cast in result['representatives']:
                lines.append(f'  {policy} {cast}: ' + ', '.join(
                    f'{band}={result["R3"]["bands"][band]["first80"][policy][cast]["pessimistic"] or "none"}/'
                    f'{result["R3"]["bands"][band]["first80"][policy][cast]["optimistic"] or "none"}' for band in bands))
        early = sorted({(row['cast'], row['first80'], row['window']) for band in bands
                        if result['R3']['bands'][band].get('measured', True)
                        for row in result['R3']['bands'][band]['tooEarlyRuns']})
        lines.append('R3 too early (cast first80<window), measured bands ' + '/'.join(map(str, result['R3']['measuredBands'])) + ': ' +
                     (', '.join(f'{c} {d}<{w}' for c, d, w in early) or 'none'))
        info = sorted({(band, row['cast'], row['first80']) for band in bands if not result['R3']['bands'][band].get('measured', True)
                       for row in result['R3']['bands'][band]['tooEarlyRuns']})
        lines.append('R3 INFO (intended p.14 head start, start band 20-40, not a failure): ' +
                     (', '.join(f'{b}:{c} {d}' for b, c, d in info) or 'none'))
        lines.append('R4 letter/slip1 safe from dropout by target/band (pessimistic/optimistic):')
        for cast in result['representatives']:
            lines.append('  ' + cast + ': ' + ', '.join(
                f'{band}={result["R4"]["bands"][band]["targets"][cast]["bounds"]["pessimistic"]}/'
                f'{result["R4"]["bands"][band]["targets"][cast]["bounds"]["optimistic"]}' for band in bands))
        lines.append('R5 (F27) min relationship ended by band (pessimistic/optimistic): ' + ', '.join(
            f'{band}={result["R5"]["bands"][band]["ended"]["pessimistic"]}/'
            f'{result["R5"]["bands"][band]["ended"]["optimistic"]}' for band in bands))
        lines.append('R6 ladder rungs completed by October (pessimistic/optimistic):')
        for cast in result['R6']['bands']['0']['targets']:
            lines.append('  ' + cast + ': ' + ', '.join(
                f'{band}={result["R6"]["bands"][band]["targets"][cast]["bounds"]["pessimistic"]}/'
                f'{result["R6"]["bands"][band]["targets"][cast]["bounds"]["optimistic"]}' for band in bands))
        lines.append('R7 eligible casts by band (pessimistic/optimistic): ' + ', '.join(
            f'{band}={result["R7"]["bands"][band]["eligible"]["pessimistic"]}/'
            f'{result["R7"]["bands"][band]["eligible"]["optimistic"]}' for band in bands))
        lines.append('R8 May/July/October affection by target/band (pessimistic/optimistic):')
        for cast in result['representatives']:
            lines.append('  ' + cast + ': ' + ', '.join(
                f'{band}=' + '/'.join(str(result['R8']['bands'][band]['targets'][cast]['bounds'][which][month])
                                     for month in ('5월', '7월', '10월') for which in ('pessimistic', 'optimistic'))
                for band in bands))
        lines.append('R9 (F83) earliest first 80 by %s on any policy, by heroine/band (pessimistic/optimistic):' % result['R9']['by'])
        for cast, row in result['R9']['heroines'].items():
            lines.append('  ' + cast + ' ' + row['status'] + ' earliest ' + (row['earliest']['pessimistic'] or 'none') + '/' +
                         (row['earliest']['optimistic'] or 'none') + ': ' + ', '.join(
                f'{band}={(found["pessimistic"] or "none")}/{(found["optimistic"] or "none")}'
                for band, found in row['byBand'].items()))
        lines.append('R10 (F83) scoring-chance gaps in days, letter/pessimistic (burst <%d days, max %d, >=%d different, '
                     'early share <=%s):' % (result['R10']['burstDays'], result['R10']['maxGap'],
                                             result['R10']['minDistinctGaps'], result['R10']['frontShare']))
        for cast in result['representatives']:
            cells = []
            for band in bands:
                row = result['R10']['bands'][band]['targets'][cast]
                found = row['runs'].get('letter/pessimistic') if row['status'] != 'N/A' else None
                if found:
                    cells.append(f'{band}={row["status"]} met {found["metOn"][5:]} lead {found["lead"]} gaps '
                                 + '/'.join(map(str, found['gaps'])) + f' tail {found["tail"]} early {found["earlyShare"]}')
            lines.append('  ' + cast + ': ' + '; '.join(cells))
        lines.append('R11 every shown beat has a winning option for someone present, %d binding x presence cases: ' %
                     result['R11']['cases'] + ('lose-only ' + ', '.join(result['R11']['loseOnly']) if result['R11']['loseOnly']
                                               else 'none lose-only'))
        lines.append('R12 every event shows >= %d decision beats under every presence outcome (%d with @main alone): ' %
                     (result['R12']['minimum'], result['R12']['minimumAlone']) +
                     ('; '.join('%s %s %s' % (row['event'], '+'.join(row['present']), row['shown'])
                                for row in result['R12']['short']) or 'ok'))
        lines.append('Representative player MBTI by target/band:')
        for cast, mapping in result['representatives'].items():
            lines.append('  ' + cast + ': ' + ', '.join(f'{band}={value or "none"}' for band, value in mapping.items()))
        known = result['knownItems'][0]
        lines.append(f'F83 pacing window (design check, not a game rule; replaces F26/EV10): first met + '
                     f'{known["windowMonths"]} months, open by {known["windowLatest"]}; windows: ' + ', '.join(
                         f'{cid}={"/".join(dates)}' for cid, dates in known['windows'].items()))
        simultaneous = result['simultaneous100AtBoundary']['byPolicyBand']
        groups = [f'{policy}:{band}=' + ','.join(sorted({'+'.join(item['heroines']) for item in items}))
                  for policy, by_band in simultaneous.items() for band, items in by_band.items() if items]
        lines.append('Simultaneous 100 at boundary (informational; endings after route lock): ' +
                     (', '.join(groups) if groups else 'none'))
        lines.append('Unresolved inputs: ' + ', '.join(dict.fromkeys(x['beat'] for x in result['declaredGaps'])))
        lines.append('Ladder assumption: ' + result['ladderAssumption'])
        return '\n'.join(lines)
    return f'VALID: four design events; {len(result["unresolved"])} unresolved inputs: ' + ', '.join(
        dict.fromkeys(x['beat'] for x in result['unresolved']))


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('command', choices=('count', 'budget', 'validate', 'scenes', 'seed-scenes', 'seed-quick-endings', 'ranges', 'score-table', 'event-table'))
    parser.add_argument('--json', action='store_true')
    parser.add_argument('--storage', action='store_true', help='scenes: also hash the background files outside git')
    parser.add_argument('--block', help='scenes: print the line-agent scene context for one scene ID')
    parser.add_argument('--heroines', action='store_true', help='budget: report the heroine_short events instead of R1-R13')
    parser.add_argument('--check', action='store_true', help='ranges: exit 1 if the generated files are stale; write nothing')
    args = parser.parse_args(argv)
    if args.command == 'event-table':
        from . import event_table
        problems = event_table.check()
        if args.json:
            print(json.dumps({'status': event_table.status(), 'problems': problems}, ensure_ascii=False, sort_keys=True))
        else:
            print('\n'.join(f'{eid}\t{state}' for eid, state in event_table.status().items()))
            print('\n'.join('PROBLEM ' + p for p in problems) if problems else
                  f'EVENT TABLE OK: {len(event_table.entries())} events')
        raise SystemExit(1 if problems else 0)
    if args.command == 'score-table':
        if args.check:
            good = score_table.check()
            print('SCORE TABLE OK' if good else 'SCORE TABLE STALE')
            raise SystemExit(0 if good else 1)
        score_table.write()
        print('WROTE ' + str(score_table.PATH.relative_to(score_table.ROOT)))
        return
    if args.command == 'ranges':
        result = ranges.calculate()
        if args.json:
            print(ranges.render_jsonl(result['rows']), end='')
            return
        if args.check:
            problems = ranges.check(result)
            print('\n'.join(problems) if problems else f"RANGES OK: {result['summary']['rows']} rows current")
            raise SystemExit(1 if problems else 0)
        ranges.write(result)
        print(ranges.render_summary(result))
        return
    if args.command == 'seed-scenes':
        print('SEEDED scene-fill events: ' + json.dumps(scene_seed.build(), sort_keys=True))
        return
    if args.command == 'seed-quick-endings':
        print('SEEDED quick endings: ' + json.dumps(quick_seed.build(), sort_keys=True))
        return
    if args.command == 'scenes' and args.block:
        print(json.dumps(scenes.scene_block(args.block), ensure_ascii=False, indent=1))
        return
    if args.command == 'scenes':
        problems, summary = scenes.check(storage=args.storage)
        if args.json:
            print(json.dumps({'problems': problems, **summary}, ensure_ascii=False, sort_keys=True, separators=(',', ':')))
        else:
            print('\n'.join(problems) if problems else
                  f"SCENES OK: {summary['events']} events, {summary['scenes']} scenes, {summary['backgrounds']} backgrounds")
        raise SystemExit(1 if problems else 0)
    if args.command == 'budget' and args.heroines:
        report = budget.heroine_report()
        print(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=1) if args.json else '\n'.join(
            f"{r['event']} {r['cast']} {r['mbti']}: decision beats {r['decisionBeats']}, R11 {r['R11']}, R12 {r['R12']}, "
            f"start {r['start']}, after the event {r['afterEventMin']}..{r['afterEventMax']}, R3 {r['R3']}" for r in report))
        return
    result = count.calculate() if args.command == 'count' else budget.calculate() if args.command == 'budget' else {
        'valid': True, 'unresolved': unresolved(events())}
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, separators=(',', ':')) if args.json else render(args.command, result))


if __name__ == '__main__':
    main()

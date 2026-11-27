"""Bounded event paths and calendar policy probes."""
import itertools
import json
from .model import ROOT, cast_data, events, jsonl, prototype_data
from . import conclude, rules, window


def event_paths(event):
    decisions = [beat for beat in event['beats'] if beat.get('kind', 'decision') == 'decision']
    sequences = 1
    played = set()
    for beat in decisions:
        sequences *= len(beat['options'])
    cast_types = cast_data(event)['mbti']
    if any(value is None for value in cast_types.values()):
        year = json.loads((ROOT / 'renpy/phase3-year-runtime/game/data/year.json').read_text())
        cast_types.update({row['gameCastID']: row['roleMBTI'] for row in year['casts'] if row['gameCastID'] in cast_types})
    for selected in itertools.product(*(range(len(beat['options'])) for beat in decisions)):
        actual = []
        for position, (beat, index) in enumerate(zip(decisions, selected)):
            option = beat['options'][index]
            actual.append((beat['beatID'], option.get('key', str(index))))
            if option.get('endsEvent') or beat.get('flow') == 'end_event':
                break
            if option.get('endsEventOnNonPositive') or beat.get('flow') == 'next_if_positive':
                if position + 1 < len(decisions):
                    # Pole scores are independent of affection, so 50 is sufficient here.
                    values = [rules.score(option, beat, '@focus', mbti, {'affection': 50, 'emotion': None})['given']
                              for mbti in cast_types.values() if mbti]
                    if any(value is None or value <= 0 for value in values):
                        played.add(tuple(actual))
                    if not any(value is not None and value > 0 for value in values):
                        break
        played.add(tuple(actual))
    return {'decision_sequences': sequences, 'distinct_played_paths': len(played)}


def all_paths():
    return {event['eventID']: event_paths(event) for event in events()}


def starting_bands():
    affinity = json.loads((ROOT / 'renpy/phase3-year-runtime/game/data/narrative/approved-rules.json').read_text())['affinity']
    types = affinity['types']
    cast_mbti = cast_data()['mbti']
    return {cast: {str(band): [player for player, row in zip(types, affinity['values'])
                                if row[types.index(mbti)] == band]
                   for band in (0, 10, 20, 30, 40)} for cast, mbti in cast_mbti.items()}


def qa_profile_bands():
    main = cast_data()['slots']['@main']
    return {row['profile_id']: row['affection'] for row in jsonl('initial_profile_affection')
            if row['cast_id'] == main}


def year_probe(start, policy='opt'):
    """Year data score probe; does not claim to resolve availability conditions."""
    year = json.loads((ROOT / 'renpy/phase3-year-runtime/game/data/year.json').read_text())
    main = cast_data()['slots']['@main']
    by_id = {event['id']: event for event in year['events']}
    affection = start
    first80 = None
    used = set()
    trace = []
    for day in year['calendarEntries']:
        date = day['date']
        options = []
        for event_id in day.get('mandatoryEvents', []):
            event = by_id.get(event_id)
            if event and event.get('choice'):
                options.append((event, None))
        budget = day.get('activityBudget', 0) if day.get('allowActivities') else 0
        candidates = [e for e in year['events'] if e['type'] == 'activity' and e['gameCastID'] == main
                      and e['id'] not in used and e.get('availability', {}).get('notBefore', '9999') <= date]
        ranked = sorted(candidates, key=lambda e: (-max((rules.legacy_amount(o, main) for o in (e.get('choice') or {}).get('options', [])), default=0), e['id']))
        options.extend((event, True) for event in ranked[:budget])
        for event, activity in options:
            choices = (event.get('choice') or {}).get('options', [])
            if not choices:
                continue
            values = [rules.legacy_amount(option, main) for option in choices]
            amount = max(values) if policy == 'opt' else min(values)
            affection = max(0, min(100, affection + amount))
            trace.append({'date': date, 'event': event['id'], 'given': amount, 'affection': affection})
            if first80 is None and affection >= 80:
                first80 = date
            if activity:
                used.add(event['id'])
    return {'first80': first80, 'finalAffection': affection, 'eventsUsed': len(trace),
            'scope': 'year.json score probe; conditional availability and new common events unresolved'}


def policy_probe(event, cast, mbti, band, policy):
    """Follow one target through authored beats until an undecided input is read."""
    slot = next((key for key, rows in event['slotCandidates'].items()
                 if any(row['cast'] == cast for row in rows)), None)
    if slot is None:
        return {'status': 'UNKNOWN', 'reason': 'Cast has no event slot'}
    state = {'affection': band, 'emotion': None, 'memories': [], 'firstReaction': True}
    given_sum = 0
    played = []
    focus_slot = None
    for beat in event['beats']:
        effective_slot = slot
        if beat['slots'] == ['@focus']:
            if focus_slot != slot:
                continue
            effective_slot = '@focus'
        elif slot not in beat['slots']:
            continue
        scored = [(option, rules.score(option, beat, effective_slot, mbti, state)) for option in beat['options']]
        if policy in ('letter', 'slip1'):
            pole = next((pair for pair in scored if pair[0].get('family') == 'personality'
                         and pair[0].get('appeal') in mbti), None)
            if pole:
                selected = pole
            else:
                # The letter policy follows the authored expected value at a trap beat.
                selected = max(scored, key=lambda pair: (pair[0].get('authored', {}).get(effective_slot) or 0,
                                                          -beat['options'].index(pair[0])))
        else:
            valid = [pair for pair in scored if pair[1]['given'] is not None]
            if len(valid) != len(scored):
                return {'status': 'UNKNOWN', 'reason': f'{beat["beatID"]}: authored values undecided',
                        'affectionBeforeGap': state['affection'], 'played': played}
            selected = (max if policy == 'opt' else min)(valid, key=lambda pair: (pair[1]['given'],
                                                                                   -beat['options'].index(pair[0])))
        option, result = selected
        if result['given'] is None:
            return {'status': 'UNKNOWN', 'reason': f'{beat["beatID"]}: authored value undecided',
                    'affectionBeforeGap': state['affection'], 'played': played}
        state.update(affection=result['affection'], emotion=result['emotion'])
        state['firstReaction'] = False
        given_sum += result['given']
        state['memories'].extend(option.get('writes', []))
        if option.get('favors') in ('@main', '@a', '@b'):
            focus_slot = option['favors']
        played.append({'beat': beat['beatID'], 'choice': option['key'], 'given': result['given'],
                       'affection': state['affection']})
        if option.get('endsEvent') or beat.get('flow') == 'end_event':
            break
    return {'status': 'PARTIAL' if policy == 'slip1' else 'COMPLETE', 'affection': state['affection'],
            'deltaSum': given_sum, 'played': played, 'endEmotion': conclude.end_emotion(state['emotion'])['endemo'],
            'reason': 'slip1 reconciliation has no authored score' if policy == 'slip1' else None}


def march_policy_probes():
    data = events()
    bands = starting_bands()
    cast_mbti = cast_data()['mbti']
    return {policy: {cast: {band: policy_probe(data[0], cast, mbti, int(band), policy)
                            for band in bands[cast]}
                     for cast, mbti in cast_mbti.items()}
            for policy in ('opt', 'letter', 'min', 'slip1')}


def representative_profile(target, band):
    affinity = json.loads((ROOT / 'renpy/phase3-year-runtime/game/data/narrative/approved-rules.json').read_text())['affinity']
    types = affinity['types']
    mbti = cast_data()['mbti']
    target_index = types.index(mbti[target])
    for player, row in zip(types, affinity['values']):
        if row[target_index] == band:
            return player, {cast: row[types.index(kind)] for cast, kind in mbti.items()}
    return None, None


def bound_verdict(pessimistic_pass, optimistic_pass):
    if pessimistic_pass:
        return 'PASS'
    if not optimistic_pass:
        return 'FAIL'
    return 'UNKNOWN'


def score_bound(option, beat, slot, mbti, state, bound, gaps):
    """Resolve only missing authored inputs, then delegate all scoring to rules.score."""
    result = rules.score(option, beat, slot, mbti, state)
    if result['given'] is not None:
        return result
    choice = dict(option)
    reason = result['reason']
    gaps.add(beat.get('beatID', 'reconcile') + ': ' + reason)
    if reason == 'memory key unresolved':
        choice['recall'] = [key for key in option['recall'] if key is not None]
        if bound == 'optimistic':
            choice['recall'].append('__bound_memory__')
            state = dict(state, memories=list(state.get('memories', [])) + ['__bound_memory__'])
    elif reason == 'authored value undecided':
        choice['authored'] = dict(option.get('authored', {}), **{slot: -5 if bound == 'pessimistic' else 5})
    else:
        raise ValueError(f'Unbounded design input: {reason}')
    return rules.score(choice, beat, slot, mbti, state)


def run_between_events(policy, target, band, bound, event_data=None, observe=None):
    """One calendar run through the October boundary; no year-wide path expansion.

    observe(event, date, affection, present) is called when a common event starts, with every
    cast's affection at that moment (ranges.py reads event-entry values through it).
    """
    from . import open as availability
    from .scene_seed import owned_event, ACT_SINCE
    player, initial = representative_profile(target, band)
    if player is None:
        return {'status': 'UNRESOLVED', 'gap': f'No player MBTI gives {target} starting band {band}',
                'playerMBTI': None, 'bound': bound}
    event_data = event_data or events()
    by_month = {event['monthKey']: event for event in event_data}
    cast = cast_data(event_data[0])
    slots, mbti = cast['slots'], cast['mbti']
    inverse = {cid: slot for slot, cid in slots.items()}
    main = slots['@main']
    relationships = {cid: {'affection': amount, 'flags': {}} for cid, amount in initial.items()}
    memories = {cid: set() for cid in relationships}
    reacted = {cid: False for cid in relationships}
    ladder_done = {cid: 0 for cid in relationships}
    ladder_dates = {cid: [] for cid in relationships}
    first80 = {cid: None for cid in relationships}
    # First-met date (the day `introduced` becomes true): the design-time pacing window starts here.
    met_on = {cid: None for cid in relationships}
    checkpoints = {}
    gaps = set()
    trap_placements = []
    completed = set()
    chosen_options = set()
    event_log = []
    dropped_ever = set()
    slipped = False
    all_departed_result = None
    route_casts = [r['cast_id'] for r in jsonl('route') if r['runtime_enabled']]
    year = json.loads((ROOT / 'renpy/phase3-year-runtime/game/data/year.json').read_text())
    by_id = {event['id']: event for event in year['events']}

    # Score-bearing appearances (R10 spacing): one row per heroine per scoring moment.
    # canScore: some option there could raise her affection (after traps, emotions and the score focus).
    appearances = []

    def appear(cid, date, source, can_score, given):
        appearances.append({'date': date, 'cast': cid, 'source': source, 'canScore': bool(can_score), 'given': given})

    def set_affection(cid, amount, date):
        relationships[cid]['affection'] = max(0, min(100, relationships[cid]['affection'] + amount))
        if first80[cid] is None and relationships[cid]['affection'] >= 80:
            first80[cid] = date

    def introduce(cid, date):
        # The effect that turns `introduced` on is the first meeting.
        relationships[cid]['flags']['introduced'] = True
        if met_on[cid] is None:
            met_on[cid] = date

    def settle(event_id, tracked, checkpoint=None, date=None):
        nonlocal all_departed_result
        result = conclude.settle(relationships, event_id, tracked, checkpoint)
        dropped_ever.update(result['newlyDropped'])
        if all_departed_result is None and conclude.all_departed(relationships, route_casts):
            all_departed_result = {'date': date, 'event': event_id,
                                   'affection': {cid: row['affection'] for cid, row in relationships.items()},
                                   'branch': conclude.close_year(relationships, route_casts)}
        return result

    def legacy(event, date):
        options = [option for option in (event.get('choice') or {}).get('options', [])
                   if not option.get('requires') or
                   (option['requires'].get('kind') == 'choiceMade' and
                    option['requires']['id'] in chosen_options) or
                   option['requires'].get('kind') != 'choiceMade']
        if options:
            key = min if policy == 'min' else max
            selected = key(enumerate(options), key=lambda item: (rules.legacy_amount(item[1], target), -item[0]))[1]
            chosen_options.add(selected['id'])
            given = {cid: rules.legacy_amount(selected, cid) for cid in relationships}
            for cid in relationships:
                possible = [rules.legacy_amount(option, cid) for option in options]
                if any(possible):
                    appear(cid, date, event['id'], max(possible) > 0, given[cid])
            for cid, amount in given.items():
                set_affection(cid, amount, date)
            if event.get('effectTargets'):
                settle(event['id'], {cid: given[cid] for cid in event['effectTargets'] if cid in relationships}, date=date)
        for effect in event.get('onComplete', []):
            if effect['kind'] == 'flag' and effect.get('scope') == 'relationship' and effect['gameCastID'] in relationships:
                if effect['id'] == 'introduced' and effect['value'] is True:
                    introduce(effect['gameCastID'], date)
                else:
                    relationships[effect['gameCastID']]['flags'][effect['id']] = effect['value']
            elif effect['kind'] == 'affection' and effect['gameCastID'] in relationships:
                appear(effect['gameCastID'], date, event['id'] + '.onComplete', effect['amount'] > 0, effect['amount'])
                set_affection(effect['gameCastID'], effect['amount'], date)
        completed.add(event['id'])
        # Memory keys `act.since.<month>` (a heroine's own activities since that common event) are read by
        # the memory beats; the seed guards them on completedEvent, so the calendar run records them the same way.
        for key, by_cast in ACT_SINCE.items():
            for cid, event_ids in by_cast.items():
                if event['id'] in event_ids and cid in memories:
                    memories[cid].add(key)

    def common(event, date):
        nonlocal slipped
        month = {'2024-03': '3월', '2024-05': '5월', '2024-07': '7월', '2024-10': '10월'}[event['monthKey']]
        present = list(slots.values()) if month == '3월' else availability.presence(relationships, ladder_done, month)
        if observe:
            observe(event, date, {cid: row['affection'] for cid, row in relationships.items()}, list(present))
        for cid in present:
            introduce(cid, date)
        drift =[cid for cid in present if cid in (slots['@a'], slots['@b'])]
        drift_cast = drift[0] if len(drift) == 1 else availability.focus(relationships, ladder_done) if drift else None
        active_emotions = {cid: None for cid in present}
        delta = {cid: 0 for cid in present}
        focus_cast = None
        for beat in event['beats']:
            if not rules.shown(beat, {inverse[c] for c in present}):
                continue   # score focus: a rotate beat whose heroine is absent is skipped (no choice, no effects)
            actors = [cid for cid in present if inverse[cid] in beat['slots']]
            if beat['slots'] == ['@focus']:
                actors = [focus_cast] if focus_cast in present else []
            if beat.get('trapBeat') or beat.get('trapPending'):
                # Count only the slots the trap row is placed on (same rule as model.validate).
                for cid in [c for c in actors if beat['slots'] == ['@focus'] or inverse[c] in beat.get('trapSlots', beat['slots'])]:
                    trap_placements.append({'event': event['eventID'], 'beat': beat['beatID'],
                                            'cast': cid, 'pending': bool(beat.get('trapPending'))})
            if not actors:
                continue
            def reaction(option, cid):
                slot = '@focus' if beat['slots'] == ['@focus'] else inverse[cid]
                state = {'affection': relationships[cid]['affection'], 'emotion': active_emotions[cid],
                         'memories': memories[cid], 'firstReaction': not reacted[cid],
                         'driftSlot': inverse.get(drift_cast),
                         'present': {inverse[c] for c in present}}
                return score_bound(option, beat, slot, mbti[cid], state, bound, gaps)
            options = beat['options']
            if target in actors:
                if policy in ('letter', 'slip1'):
                    matched = next((index for index, option in enumerate(options)
                                    if option.get('family') == 'personality' and option.get('appeal') in mbti[target]), None)
                    if matched is not None:
                        chosen_index = matched
                    else:
                        def expected(item):
                            index, option = item
                            favored = option.get('favors')
                            if favored == '@d':
                                favored = inverse.get(drift_cast)
                            if favored and favored != inverse[target]:
                                return (0, -index)
                            authored = option.get('authored', {}).get(inverse[target])
                            return (authored if authored is not None else 0, -index)
                        chosen_index = max(enumerate(options), key=expected)[0]
                else:
                    amounts = [reaction(option, target)['given'] for option in options]
                    chosen_index = (max if policy == 'opt' else min)(range(len(options)),
                                                                     key=lambda index: (amounts[index], -index))
            else:
                chosen_index = 0
            option = options[chosen_index]
            selected_results = {cid: reaction(option, cid) for cid in actors}
            for cid in actors:
                appear(cid, date, beat['beatID'], any((reaction(other, cid)['given'] or 0) > 0 for other in options),
                       selected_results[cid]['given'])
            for cid in actors:
                result = selected_results[cid]
                set_affection(cid, result['given'], date)
                delta[cid] += result['given']
                active_emotions[cid] = result['emotion']
                reacted[cid] = True
            favored = option.get('favors')
            if favored == '@d':
                favored = inverse.get(drift_cast)
            if favored in slots:
                focus_cast = slots[favored]
            recipients = [focus_cast] if focus_cast in actors else actors if not favored else []
            for cid in recipients:
                memories[cid].update(option.get('writes', []))
                if option.get('writesOnPositive') and selected_results[cid]['given'] > 0:
                    memories[cid].update(option['writesOnPositive'])
            if option.get('endsEvent') or beat.get('flow') == 'end_event':
                break
            if option.get('endsEventOnNonPositive') or beat.get('flow') == 'next_if_positive':
                if focus_cast in actors and selected_results[focus_cast]['given'] <= 0:
                    break
        if policy == 'slip1' and not slipped and target in present:
            slip = rules.score({'family': 'authored', 'authored': {'@main': -5}},
                               {'choiceKind': 'relationship'}, '@main', mbti[target],
                               {'affection': relationships[target]['affection'], 'emotion': None})
            set_affection(target, slip['given'], date)
            active_emotions[target] = slip['emotion']
            delta[target] += slip['given']
            slipped = True
        for cid in present:
            if active_emotions[cid] == 'sulk':
                relationships[cid]['flags']['endemo.sulk'] = True
            else:
                relationships[cid]['flags'].pop('endemo.sulk', None)
        conclusion = settle(event['eventID'], delta, availability.checkpoint(month), date)
        checkpoints[month] = {cid: {'affection': relationships[cid]['affection'],
                                    'present': cid in present, 'cut': bool(relationships[cid]['flags'].get('cut')),
                                    'contender': bool(relationships[cid]['flags'].get('contender'))}
                              for cid in relationships}
        event_log.append({'date': date, 'event': event['eventID'], 'present': present,
                          'outcomes': conclusion['outcomes']})

    def activity(date):
        if availability.reconcile(relationships[target]['flags']):
            option = {'family': 'authored', 'authored': {'@main': None}, 'sootheFor': 'sulk'}
            result = score_bound(option, {'beatID': 'reconcile'}, '@main', mbti[target],
                                 {'affection': relationships[target]['affection'], 'emotion': 'sulk'}, bound, gaps)
            appear(target, date, 'reconcile', True, result['given'])
            set_affection(target, result['given'], date)
            relationships[target]['flags'].pop('endemo.sulk', None)
            settle('reconcile.' + target, {target: result['given']}, date=date)
            return True
        if target != main:
            next_rung = ladder_done[target] + 1
            flags = relationships[target]['flags']
            if availability.ladder(next_rung, relationships[target]['affection'], ladder_done[target],
                                   met=bool(flags.get('introduced')),
                                   walk='mem.m03_walk' in memories[target],
                                   dropped=bool(flags.get('dropped')), cut=bool(flags.get('cut')),
                                   date=date, last=ladder_dates[target][-1] if ladder_dates[target] else None):
                total = 0
                beats = prototype_data()['ladder']['beatsPerRung']
                for _ in range(beats[next_rung - 1] if isinstance(beats, list) else beats):
                    appear(target, date, f'ladder.{next_rung}', True, None)
                    appeal = mbti[target][0] if policy != 'min' else ('I' if mbti[target][0] == 'E' else 'E')
                    result = rules.score({'family': 'personality', 'appeal': appeal}, {}, '@main', mbti[target],
                                         {'affection': relationships[target]['affection'], 'emotion': None})
                    set_affection(target, result['given'], date)
                    appearances[-1]['given'] = result['given']
                    total += result['given']
                settle(f'ladder.{target}.{next_rung}', {target: total}, date=date)
                ladder_done[target] = next_rung
                ladder_dates[target].append(date)
                return True
            return False
        candidates = [event for event in year['events'] if event['type'] == 'activity'
                      and event.get('gameCastID') == target and event['id'] not in completed
                      and event.get('availability', {}).get('notBefore', '9999') <= date
                      and event.get('availability', {}).get('notAfter', '0000') >= date
                      and (not event.get('availability', {}).get('requiresIntroduction') or
                           relationships[target]['flags'].get('introduced'))
                      and all(item in completed for item in event.get('availability', {}).get('prerequisiteEventIDs', []))]
        if not candidates:
            return False
        def best(event):
            amounts = [rules.legacy_amount(option, target) for option in (event.get('choice') or {}).get('options', [])]
            return (min(amounts) if policy == 'min' else max(amounts)) if amounts else 0
        selected = sorted(candidates, key=lambda event: (best(event) if policy == 'min' else -best(event), event['id']))[0]
        legacy(selected, date)
        return True

    for day in year['calendarEntries']:
        date = day['date']
        if date > '2024-10-25':
            break
        for event_id in day['mandatoryEvents']:
            if event_id.startswith('@selected.'):
                continue
            if owned_event(event_id):
                # Scene-fill game copies of the four common events (scene_seed); common() below plays
                # the same beats from the design fixture, so applying year.json effects too would count twice.
                continue
            if date == '2024-10-25' and event_id == 'p3.common.exam':
                common(by_month['2024-10'], date)
            legacy(by_id[event_id], date)
            if event_id == 'p3.saeyan.project':
                common(by_month['2024-03'], date)
            elif event_id == 'p3.saeyan.showing':
                common(by_month['2024-05'], date)
            elif event_id == 'p3.saeyan.summer':
                common(by_month['2024-07'], date)
        if date == '2024-10-25':
            break
        if day.get('allowActivities'):
            for _ in range(day.get('activityBudget', 0)):
                if not activity(date):
                    break
    return {'status': 'COMPLETE', 'policy': policy, 'bound': bound, 'target': target,
            'startingBand': band, 'playerMBTI': player, 'initialAffection': initial,
            'affection': {cid: row['affection'] for cid, row in relationships.items()},
            'flags': {cid: row['flags'] for cid, row in relationships.items()},
            'first80': first80, 'metOn': met_on,
            'window': {cid: window.opens(met_on[cid]) for cid in relationships},
            'ladderDone': ladder_done, 'ladderDates': ladder_dates, 'checkpoints': checkpoints, 'appearances': appearances,
            'droppedEver': sorted(dropped_ever), 'traps': trap_placements,
            'allDeparted': all_departed_result,
            'gaps': sorted(gaps), 'events': event_log,
            'boundary': {cid: availability.boundary(row) for cid, row in relationships.items()}}


def between_event_probes(event_data=None):
    slots = cast_data()['slots']
    return {policy: {target: {str(band): {bound: run_between_events(policy, target, band, bound, event_data)
                                          for bound in ('pessimistic', 'optimistic')}
                             for band in (0, 10, 20, 30, 40)} for target in slots.values()}
            for policy in ('opt', 'letter', 'min', 'slip1')}

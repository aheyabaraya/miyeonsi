"""What can be true for one heroine inside one event: active emotions, given scores, conclusion, end emotion.

Generation-frame PR 2 (docs/design/generation-frame/README.md 5.1 carryIn, 7.2 `given`, 9.3 axis counts; F150, F158).
The calculator already knows these values (simulate carries the active emotion through an event, conclude.outcome
settles it); this module lists every value one heroine can reach instead of following one calendar policy:

- inside an event: the active emotions she can carry into each decision beat she reacts at;
- at the end of the event: the conclusions (good / same / bad) and the active emotion she can end with;
- per option x heroine cell: the rule score at the score table's state (`ruleDelta`, score_table.cell), whether the
  score focus closed it (`closedByFocus`), and the scores an active emotion can shift it to (`reachableGiven`).

Same superset as ranges.beat_deltas: every option at every beat, every presence of the other bound heroines, both
drift slots, the memory keys off or all on, both bounds of an undecided input, her lowest and highest entry affection,
first reaction or not. The rule is never re-implemented: every score is rules.score (through simulate.score_bound for
undecided inputs). A value listed here is reachable under the calculator's bounds; the true set can be smaller.
"""
import itertools
from . import conclude, rules, score_table, simulate

CONCLUSION_ORDER = ('good', 'same', 'bad')
MEMORY_DELTA = '+5 if memory on else 0'


def _clamp(value):
    return max(0, min(100, value))


def _presence(bound, own):
    others = [slot for slot in bound if slot != own]
    for n in range(len(others) + 1):
        for combo in itertools.combinations(others, n):
            yield frozenset((own,) + combo)


def _bound_slots(event):
    slots = event.get('slotCandidates') or {}
    return [slot for slot in rules.SLOT_ORDER if slot in slots] + sorted(set(slots) - set(rules.SLOT_ORDER))


def _recalled(event):
    return sorted({key for beat in event['beats'] for option in beat.get('options', [])
                   for key in option.get('recall', []) if key})


def _decision(beat):
    return beat.get('kind', 'decision') == 'decision' and bool(beat.get('options'))


def event_reach(event, slot, mbti, starts):
    """Reachable states of the heroine bound to `slot` through `event`.

    starts: her entry affection values (the calculator's lowest and highest at the event entry).
    Returns {'beats': {beatID: {'entryEmotions': set}}, 'conclusions': [...], 'endEmotions': [...]} where the
    emotion sets hold None for "no active emotion"."""
    bound = _bound_slots(event)
    recalled = _recalled(event)
    gaps = set()
    beats_out, conclusions, end_emotions = {}, set(), set()
    for present in _presence(bound, slot):
        for drift in ('@a', '@b'):
            for memories in ([], recalled):
                for bound_kind in ('pessimistic', 'optimistic'):
                    states = {(start, 0, None, first) for start in set(starts) for first in (True, False)}
                    ended = set()
                    for beat in event['beats']:
                        if not _decision(beat) or not rules.shown(beat, set(present)):
                            continue
                        focus = beat.get('slots') == ['@focus']
                        acts = focus or slot in beat.get('slots', [])
                        scored = '@focus' if focus else slot
                        options = beat['options']
                        beat_end = beat.get('flow') == 'end_event'
                        maybe_end = beat.get('flow') == 'next_if_positive'
                        moved = set()
                        if acts:
                            info = beats_out.setdefault(beat['beatID'], {'entryEmotions': set()})
                            for start, delta, emotion, first in states:
                                info['entryEmotions'].add(emotion)
                                state = {'affection': _clamp(start + delta), 'emotion': emotion,
                                         'memories': list(memories), 'firstReaction': first, 'driftSlot': drift,
                                         'present': set(present)}
                                for option in options:
                                    result = simulate.score_bound(option, beat, scored, mbti, state, bound_kind, gaps)
                                    after = (start, delta + result['given'], result['emotion'], False)
                                    if beat_end or option.get('endsEvent'):
                                        ended.add(after)
                                        continue
                                    moved.add(after)
                                    if maybe_end or option.get('endsEventOnNonPositive'):
                                        ended.add(after)
                            if focus:
                                moved |= states      # another heroine may hold the focus: nothing happens to her
                        else:
                            if beat_end or all(o.get('endsEvent') for o in options):
                                ended |= states
                                states = set()
                                break
                            moved = set(states)
                            if maybe_end or any(o.get('endsEvent') or o.get('endsEventOnNonPositive') for o in options):
                                ended |= states
                        states = moved
                        if beat_end:
                            break
                    ended |= states
                    for _start, delta, emotion, _first in ended:
                        conclusions.add(conclude.outcome(delta))
                        end_emotions.add(emotion)
    return {'beats': beats_out,
            'conclusions': [c for c in CONCLUSION_ORDER if c in conclusions],
            'endEmotions': sorted(end_emotions, key=lambda e: (e is not None, e or ''))}


def option_facts(beat, option, slot, mbti, entry_emotions, recalled=()):
    """Read-only rule facts of one option x heroine cell for an option card (5.2) and the `given` axis (7.2).

    ruleDelta: the score table's value (an int, or the memory text); closedByFocus: the score focus closed a score
    this option would otherwise raise; reachableGiven: every score an active emotion she can carry in shifts it to,
    with the no-emotion value(s); shiftedGiven: the values only an emotion reaches (the `given` variants)."""
    amount, _result = score_table.cell(beat, option, slot, mbti)
    bare = {key: value for key, value in beat.items() if key != 'focus'}
    raw, _ = score_table.cell(bare, option, slot, mbti)
    scored = '@focus' if beat.get('slots') == ['@focus'] else slot
    opened = rules.may_gain(beat, scored)
    closed = not opened and (raw == MEMORY_DELTA or (isinstance(raw, int) and raw > 0))
    memory_states = ([], list(recalled)) if option.get('family') == 'memory' and option.get('recall') else ([],)
    def given(emotion):
        out = set()
        for memories in memory_states:
            state = {'affection': 50, 'emotion': emotion, 'memories': memories, 'driftSlot': slot}
            value = rules.score(option, beat, scored, mbti, state)['given']
            if value is not None:
                out.add(value)
        return out
    base = given(None)
    reachable = set(base)
    for emotion in entry_emotions:
        if emotion is not None:
            reachable |= given(emotion)
    return {'ruleDelta': amount, 'closedByFocus': closed, 'reachableGiven': sorted(reachable),
            'shiftedGiven': sorted(reachable - base)}


def _game_ids(event):
    from . import event_table
    game_event = event_table.entry(event['eventID'])['gameEventID']
    return game_event, {beat['beatID']: f'{game_event}.{beat["beatID"].split(".")[1]}' for beat in event['beats']}


def cells(event_data=None, range_rows=None):
    """One row per reaction cell (decision beat x option x bound heroine) of the registered events, with the rule
    facts of option_facts and the stages the calculator reaches there. The rows option cards copy (5.2) and the
    per-axis counts of `count` (9.3) both come from here."""
    from . import ranges
    from .model import cast_data, registered_events
    event_data = event_data or registered_events()
    range_rows = range_rows if range_rows is not None else ranges.calculate()['rows']
    by_key = {(row['event_id'], row['beat_id'], row['game_cast_id']): row for row in range_rows}
    out = []
    for event in event_data:
        casts = cast_data(event)
        game_event, game_beats = _game_ids(event)
        recalled = _recalled(event)
        reached = {}
        for slot, cid in casts['slots'].items():
            entry = by_key.get((event['eventID'], event['eventID'] + '.entry', cid))
            if entry is None:
                entry = next((row for row in range_rows if row['event_id'] == event['eventID']
                              and row['game_cast_id'] == cid and row['scene_kind'] == 'entry'), None)
            if entry is None:
                continue        # never present at this event (no range row)
            reached[slot] = event_reach(event, slot, casts['mbti'][cid],
                                        (entry['min_affection'], entry['max_affection']))
        for beat in event['beats']:
            if not _decision(beat):
                continue
            slots = score_table.SLOTS if beat.get('slots') == ['@focus'] else beat.get('slots', [])
            for option in beat['options']:
                for slot in slots:
                    if slot not in casts['slots'] or slot not in reached:
                        continue
                    cid = casts['slots'][slot]
                    emotions = reached[slot]['beats'].get(beat['beatID'], {}).get('entryEmotions', {None})
                    facts = option_facts(beat, option, slot, casts['mbti'][cid], emotions, recalled)
                    row = by_key.get((event['eventID'], beat['beatID'], cid))
                    stages = list(row['stages']) if row else []
                    out.append({'eventID': event['eventID'], 'gameEventID': game_event, 'beatID': beat['beatID'],
                                'gameBeatID': game_beats[beat['beatID']],
                                'optionID': f'{game_beats[beat["beatID"]]}.choice.{option["key"]}',
                                'optionKey': option['key'], 'castID': cid, 'slot': slot,
                                'stageBeat': bool(beat.get('stageBeat')), 'stages': stages, **facts})
    return out


def axis_counts(cell_rows):
    """Reaction cells per variant axis (9.3): the default line per cell, + `given` variants (a value only an active
    emotion reaches), + `stage` variants (a stage beat: one line per reachable stage), + both."""
    def one(rows):
        base = len(rows)
        given = sum(len(r['shiftedGiven']) for r in rows)
        stage = sum(max(len(r['stages']), 1) - 1 for r in rows if r['stageBeat'])
        both = sum((max(len(r['stages']), 1) - 1) * len(r['shiftedGiven']) for r in rows if r['stageBeat'])
        return {'base': base, 'given': given, 'stage': stage, 'stageGiven': both,
                'total': base + given + stage + both}
    per_event = {}
    for row in cell_rows:
        per_event.setdefault(row['eventID'], []).append(row)
    return {'events': {eid: one(rows) for eid, rows in per_event.items()}, 'total': one(cell_rows)}


def carry_in(previous_event, slot, mbti, starts, presence):
    """The calculator part of an event card's carryIn for one heroine (F158): her previous event, whether she can have
    been there, and the conclusions and end emotions she can bring from it. previous_event None: nothing carried
    (her first event)."""
    if previous_event is None:
        return {'previous_event': None, 'previous_present': [], 'conclusions': [], 'end_emotions': []}
    found = event_reach(previous_event, slot, mbti, starts)
    return {'previous_event': previous_event['eventID'], 'previous_present': sorted(set(presence)),
            'conclusions': found['conclusions'], 'end_emotions': found['endEmotions']}

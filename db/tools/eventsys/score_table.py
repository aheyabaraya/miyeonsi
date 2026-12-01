"""Generate the scene-fill score table from the calculator fixtures."""
import json
from . import rules
from .model import registered_events, cast_data, ROOT

PATH = ROOT / 'docs/design/scene-fill/lines/score-table.json'
SLOTS = ('@main', '@a', '@b')


def cell(beat, option, slot, mbti):
    """(table amount, rules.score result) for one option x bound slot: the single rule, at the table's state.

    The amount is an int, or for a memory-recall option the text '+5 if memory on else 0' (state-dependent)."""
    slots = beat['slots']
    scored = '@focus' if slots == ['@focus'] else slot
    state = {'affection': 50, 'emotion': None, 'memories': [], 'driftSlot': slot}
    result = rules.score(option, beat, scored, mbti, state)
    amount = result['given']
    if option.get('family') == 'memory' and option.get('recall'):
        # A slot the score focus closes holds a memory reward at 0 too (rules.score).
        amount = '+5 if memory on else 0' if rules.may_gain(beat, scored) else 0
    return amount, result


def shift_rows(beat, option, slot, mbti):
    """F149: the rule's result for one option x bound slot per incoming active emotion, as lookup rows for the game.

    Every value is rules.score at the score table's state (driftSlot = the slot, no first reaction); the runtime only
    looks rows up (generation frame 7.2). A row reads: with active emotion `from` (absent = none) and the score the
    exported effects give (`base`), the heroine is given `given` and leaves with active emotion `emotion` (absent =
    none). The jealousy tag reads the affection before the choice, so a result that changes with it is split into
    rows with `minAffection` (the runtime takes the highest floor at or below her affection). A pair whose result is
    "same score, same emotion" at every affection is left out: no row means the rule changes nothing."""
    scored = '@focus' if beat['slots'] == ['@focus'] else slot
    emotions = [None] + sorted(rules.enabled_emotions())     # an emotion that is off is never active
    memory_states = ([], list(option['recall'])) if option.get('family') == 'memory' and option.get('recall') else ([],)
    rows, seen = [], {}
    for memories in memory_states:
        base = rules.score(option, beat, scored, mbti, {'affection': 50, 'emotion': None, 'memories': memories,
                                                        'driftSlot': slot})['given']
        if base is None:
            continue
        for emotion in emotions:
            pieces = []
            for affection in range(0, 101, 5):
                state = {'affection': affection, 'emotion': emotion, 'memories': memories, 'driftSlot': slot}
                found = rules.score(option, beat, scored, mbti, state)
                result = (found['given'], found['emotion'])
                if not pieces or pieces[-1][1] != result:
                    pieces.append((affection, result))
            if len(pieces) == 1 and pieces[0][1] == (base, emotion):
                continue
            for floor, (given, out) in pieces:
                key = (emotion, base, floor)
                if key in seen:
                    if seen[key] != (given, out):
                        raise ValueError(f'{beat["beatID"]} {option["key"]} {slot}: two results for {key}')
                    continue
                seen[key] = (given, out)
                row = {'base': base, 'given': given}
                if emotion is not None:
                    row['from'] = emotion
                if out is not None:
                    row['emotion'] = out
                if floor:
                    row['minAffection'] = floor
                rows.append(row)
    return sorted(rows, key=lambda r: (r.get('from') or '', r['base'], r.get('minAffection', 0)))


def reachable_emotions(beats, cast_rows):
    """{beatID: active emotions (None = none) one heroine can carry into that decision beat} from her shift rows.

    cast_rows: {beatID: [rows of every option at that beat]} (only beats she reacts at). An emotion stays until a row
    changes it, so the set only grows through the event (a superset; the calculator's reach is the exact one)."""
    carried, out = {None}, {}
    for beat in beats:
        rows = cast_rows.get(beat['beatID'])
        if rows is None:
            continue
        out[beat['beatID']] = set(carried)
        carried = carried | {row.get('emotion') for row in rows if row.get('from') in carried}
    return out


def calculate(event_data=None):
    output = {}
    for event in event_data or registered_events():
        casts = cast_data(event)
        rows = []
        for beat in event['beats']:
            slots = beat['slots']
            options = []
            for option in beat['options']:
                deltas = {}
                for slot in (SLOTS if slots == ['@focus'] else slots):
                    cid = casts['slots'][slot]
                    deltas[cid] = cell(beat, option, slot, casts['mbti'][cid])[0]
                options.append({'key': option['key'], 'family': option['family'],
                                'appeal': option.get('appeal'), 'intent': option.get('intent'),
                                'recall': option.get('recall'), 'favors': option.get('favors'),
                                'deltas': deltas})
            rows.append({'beatID': beat['beatID'], 'slots': slots,
                         'scoreFocus': {'mode': beat['focus']['mode'], 'open': beat['focus']['open'],
                                        'shownWhenPresent': rules.show_slots(beat)},
                         'situationTag': beat.get('situation'), 'options': options,
                         'flow': beat.get('flow') if isinstance(beat.get('flow'), list) else
                         [beat.get('flow')] * len(options)})
        output[event['eventID']] = rows
    return output


def render():
    return json.dumps(calculate(), ensure_ascii=False, indent=1)


def check():
    return PATH.read_text() == render()


def write():
    PATH.write_text(render())

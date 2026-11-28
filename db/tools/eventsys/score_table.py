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

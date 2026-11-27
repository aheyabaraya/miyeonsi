"""Generate the scene-fill score table from the calculator fixtures."""
import json
from . import rules
from .model import events, cast_data, ROOT

PATH = ROOT / 'docs/design/scene-fill/lines/score-table.json'
SLOTS = ('@main', '@a', '@b')


def calculate(event_data=None):
    output = {}
    for event in event_data or events():
        casts = cast_data(event)
        rows = []
        for beat in event['beats']:
            slots = beat['slots']
            options = []
            for option in beat['options']:
                deltas = {}
                for slot in (SLOTS if slots == ['@focus'] else slots):
                    cid = casts['slots'][slot]
                    state = {'affection': 50, 'emotion': None, 'memories': [],
                             'driftSlot': slot}
                    amount = rules.score(option, beat, '@focus' if slots == ['@focus'] else slot,
                                         casts['mbti'][cid], state)['given']
                    if option.get('family') == 'memory' and option.get('recall'):
                        # capSlots hold a memory reward at 0 too (rules.score), so the game gets no guarded +5.
                        capped = (slots != ['@focus'] and slot in beat.get('capSlots', ())) or \
                            (slots == ['@focus'] and '@focus' in beat.get('capSlots', ()))
                        amount = 0 if capped else '+5 if memory on else 0'
                    deltas[cid] = amount
                options.append({'key': option['key'], 'family': option['family'],
                                'appeal': option.get('appeal'), 'intent': option.get('intent'),
                                'recall': option.get('recall'), 'favors': option.get('favors'),
                                'deltas': deltas})
            rows.append({'beatID': beat['beatID'], 'slots': slots,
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

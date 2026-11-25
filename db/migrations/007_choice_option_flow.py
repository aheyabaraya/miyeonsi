"""choice_option.flow/appeal, emotion rows, drop choice_option_appeal (version 7 -> 8)."""
import copy

FROM_VERSION = 7
TO_VERSION = 8

EMOTION_ROWS = (
    ('disappointment', 'capPositive', 'event'),
    ('flutter', 'negativeToNeutral', 'event'),
    ('hurt', 'capPositive', 'next_choice'),
    ('jealousy', 'neutralToNegative', 'event'),
    ('moved', 'negativeToNeutral', 'event'),
    ('sulk', 'capPositive', 'event'),
    ('wariness', 'none', 'event'),
)


def migrate(tables, ctx):
    out = copy.deepcopy(tables)
    out['emotion'] = [
        {
            'emotion_id': eid, 'read_shift': shift, 'lifetime': life,
            'note': None, 'source': None,
        }
        for eid, shift, life in EMOTION_ROWS
    ]
    poles = {}
    for row in out.get('choice_option_appeal') or []:
        poles[row['option_id']] = row.get('pole')
    options = []
    for row in out.get('choice_option') or []:
        r = dict(row)
        rebuilt = {}
        for key, val in r.items():
            rebuilt[key] = val
            if key == 'display_order':
                rebuilt['appeal'] = poles[r['option_id']] if r['option_id'] in poles else None
                rebuilt['favors_slot'] = None
                rebuilt['soothe_for_emotion'] = None
                rebuilt['flow'] = 'end_event'
        options.append(rebuilt)
    options.sort(key=lambda r: (r.get('option_id') is None, r.get('option_id')))
    out['choice_option'] = options
    out.pop('choice_option_appeal', None)
    out['beat_option_authored'] = []
    out['beat_option_memory'] = []
    return out

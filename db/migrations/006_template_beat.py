"""M1: template_beat + choice PK (event_id, beat_id) (version 6 -> 7)."""
import copy

FROM_VERSION = 6
TO_VERSION = 7


def _b0(event_id):
    return event_id + '.b0'


def migrate(tables, ctx):
    out = copy.deepcopy(tables)
    events = list(out.get('event') or [])
    beats = []
    for ev in events:
        eid = ev['event_id']
        beats.append({
            'beat_id': _b0(eid),
            'event_id': eid,
            'order_key': 0,
            'title': None,
            'stage_split': 0,
            'location_id': None,
            'season': None,
            'weather': None,
            'time_of_day': None,
            'situation_tag_id': None,
            'note': None,
            'source': None,
        })
    beats.sort(key=lambda r: (r['beat_id'] is None, r['beat_id']))
    out['template_beat'] = beats

    choices = []
    for row in out.get('choice') or []:
        r = dict(row)
        rebuilt = {}
        for key, val in r.items():
            rebuilt[key] = val
            if key == 'event_id':
                rebuilt['beat_id'] = _b0(r['event_id'])
        choices.append(rebuilt)
    choices.sort(key=lambda r: ((r.get('event_id') is None, r.get('event_id')), (r.get('beat_id') is None, r.get('beat_id'))))
    out['choice'] = choices

    options = []
    for row in out.get('choice_option') or []:
        r = dict(row)
        rebuilt = {}
        for key, val in r.items():
            rebuilt[key] = val
            if key == 'event_id':
                rebuilt['beat_id'] = _b0(r['event_id'])
        options.append(rebuilt)
    options.sort(key=lambda r: (r.get('option_id') is None, r.get('option_id')))
    out['choice_option'] = options
    if getattr(ctx, 'inject_fail', None) == 'after_006_options':
        raise RuntimeError('injected failure after 006 option rows')
    return out

"""Rule and progression tables (version 8 -> 9). ladder_template starts empty."""
import copy

FROM_VERSION = 8
TO_VERSION = 9

EMPTY_TABLES = (
    'relationship_checkpoint',
    'event_outcome_line',
    'event_memory_flag',
    'event_open_alt',
    'ladder_template',
    'ladder_rung',
    'event_presence_rule',
    'event_slot_candidate',
    'emotion_line',
    'memory_line',
    'emotion_shift_line',
    'stage_tail_line',
    'stage_meaning',
)


def migrate(tables, ctx):
    out = copy.deepcopy(tables)
    out['rule_event_outcome'] = [
        {'id': 1, 'good_min_sum': 5, 'bad_max_sum': -5},
    ]
    out['rule_dropout'] = [
        {'id': 1, 'consecutive_bad': 2, 'floor_after_reached': 20, 'reversible': 0},
    ]
    events = []
    for row in out.get('event') or []:
        r = dict(row)
        if 'open_condition_id' not in r:
            rebuilt = {}
            for key, val in r.items():
                rebuilt[key] = val
                if key == 'requires_selected_route_id':
                    rebuilt['open_condition_id'] = None
            events.append(rebuilt)
        else:
            events.append(r)
    out['event'] = events
    for name in EMPTY_TABLES:
        out[name] = []
    return out

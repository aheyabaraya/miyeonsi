"""relationship_flag.runtime_ready and static progression flags (version 9 -> 10)."""
import copy

FROM_VERSION = 9
TO_VERSION = 10

NEW_FLAGS = (
    'met',
    'present',
    'dropped',
    'trend.down1',
    'reached20',
    'cut',
    'contender',
    'emo.sulk',
    'emo.jealousy',
    'emo.hurt',
    'emo.disappointment',
    'emo.wariness',
    'emo.flutter',
    'emo.moved',
)


def migrate(tables, ctx):
    out = copy.deepcopy(tables)
    flags = []
    for row in out.get('relationship_flag') or []:
        r = dict(row)
        if 'runtime_ready' not in r:
            rebuilt = {}
            for key, val in r.items():
                rebuilt[key] = val
                if key == 'sort_order':
                    rebuilt['runtime_ready'] = 1
            flags.append(rebuilt)
        else:
            flags.append(r)
    for i, flag_id in enumerate(NEW_FLAGS):
        flags.append({
            'flag_id': flag_id,
            'sort_order': 48 + i,
            'runtime_ready': 0,
        })
    flags.sort(key=lambda r: (r.get('flag_id') is None, r.get('flag_id')))
    out['relationship_flag'] = flags
    return out

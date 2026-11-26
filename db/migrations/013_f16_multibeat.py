"""Add beat presentation and line ownership for merged F16 events."""
import copy

FROM_VERSION = 13
TO_VERSION = 14


def migrate(tables, ctx):
    out = copy.deepcopy(tables)
    for row in out.get('template_beat', ()):
        row.setdefault('scene_id', None)
        row.setdefault('extra_json', '{}')
    for row in out.get('event_line', ()):
        row.setdefault('beat_id', None)
    for row in out.get('relationship_flag', ()):
        if row['flag_id'] in {'present', 'dropped', 'trend.down1', 'reached20', 'cut', 'contender'}:
            row['runtime_ready'] = 1
    return out

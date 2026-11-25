"""Add event_line.emotion_tag and event_line.stage (version 5 -> 6)."""
import copy

FROM_VERSION = 5
TO_VERSION = 6


def migrate(tables, ctx):
    out = copy.deepcopy(tables)
    lines = []
    for row in out.get('event_line') or []:
        r = dict(row)
        rebuilt = {}
        for key, val in r.items():
            rebuilt[key] = val
            if key == 'text':
                rebuilt['emotion_tag'] = None
                rebuilt['stage'] = None
        lines.append(rebuilt)
    out['event_line'] = lines
    return out

"""Speech-tier variants, relation, emotion allowed_deltas (version 11 -> 12)."""
import copy, json, sys, pathlib

TOOLS = pathlib.Path(__file__).resolve().parents[1] / 'tools'
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))
from yeardb.core import PUBLISHED_ALLOWED_DELTAS  # noqa: E402
from yeardb.errors import CliError  # noqa: E402

FROM_VERSION = 11
TO_VERSION = 12


def _insert_after(row, after_key, new_key, new_val):
    out = {}
    placed = False
    for key, val in row.items():
        out[key] = val
        if key == after_key:
            out[new_key] = new_val
            placed = True
    if not placed:
        out[new_key] = new_val
    return out


def _allowed_json(emotion_id, existing):
    if existing not in (None, ''):
        return existing if isinstance(existing, str) else json.dumps(existing, separators=(',', ':'))
    published = PUBLISHED_ALLOWED_DELTAS.get(emotion_id)
    if published is None:
        raise CliError('M011', f'emotion {emotion_id} has no published allowed_deltas')
    return json.dumps(published, separators=(',', ':'))


def migrate(tables, ctx):
    out = copy.deepcopy(tables)
    preexisting = out.get('line_variant') or []
    if preexisting:
        raise CliError('M011', 'unexpected preexisting rows in line_variant')
    if out.get('stage_tail_line') or out.get('emotion_shift_line'):
        raise CliError('M011', 'nonempty stage/shift seed requires line IDs')

    emotions = []
    for row in out.get('emotion') or []:
        r = dict(row)
        r['allowed_deltas'] = _allowed_json(r.get('emotion_id'), r.get('allowed_deltas'))
        emotions.append(r)
    emotions.sort(key=lambda r: (r.get('emotion_id') is None, r.get('emotion_id')))
    out['emotion'] = emotions

    casts = []
    for row in out.get('cast') or []:
        r = dict(row)
        if 'relation' not in r:
            r = _insert_after(r, 'role_mbti', 'relation', None)
        casts.append(r)
    casts.sort(key=lambda r: (r.get('cast_id') is None, r.get('cast_id')))
    out['cast'] = casts

    lines = []
    for row in out.get('event_line') or []:
        r = dict(row)
        if 'base_tier' not in r:
            r = _insert_after(r, 'text', 'base_tier', None)
        lines.append(r)
    lines.sort(key=lambda r: (r.get('line_id') is None, r.get('line_id')))
    out['event_line'] = lines

    beats = []
    for row in out.get('template_beat') or []:
        r = dict(row)
        if 'focus_from_beat_id' not in r:
            r = _insert_after(r, 'situation_tag_id', 'focus_from_beat_id', None)
        beats.append(r)
    out['template_beat'] = beats

    out['stage_tail_line'] = []
    out['emotion_shift_line'] = []
    out['line_variant'] = []
    return out

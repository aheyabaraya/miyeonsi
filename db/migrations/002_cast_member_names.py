"""C3 assignment + C2 member_name from current cast/speaker rows (version 2 -> 3)."""
import copy

FROM_VERSION = 2
TO_VERSION = 3
DECIDED = '2026-11-25'


def migrate(tables, ctx):
    out = copy.deepcopy(tables)
    casts = out.get('cast') or []
    speakers = {s['speaker_id']: s for s in (out.get('speaker') or [])}
    names, assignments, overrides = [], [], []
    new_casts = []
    for c in casts:
        cid = c['cast_id']
        mid = c.get('member_id')
        name = c.get('name')
        if not mid or not name:
            raise RuntimeError(f'cast {cid} missing member_id or name')
        speaker = speakers.get(c['speaker_id'])
        if speaker is not None and speaker.get('actor_id') == c.get('actor_id'):
            if speaker.get('name') != name:
                raise RuntimeError(f'cast speaker name mismatch for {cid}')
        assignments.append({
            'cast_id': cid, 'seq': 0, 'member_id': mid,
            'status': 'approved', 'reason': 'initial import', 'decided_on': DECIDED,
        })
        names.append({'member_id': mid, 'kind': 'full', 'locale': 'ko', 'text': name})
        row = dict(c)
        row.pop('name', None)
        row.pop('member_id', None)
        new_casts.append(row)
    out['cast'] = new_casts
    out['member_name'] = names
    out['cast_member_assignment'] = assignments
    out['cast_name_override'] = overrides
    return out

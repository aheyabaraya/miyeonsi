"""Effect `when` guard and month-group outcome condition (version 12 -> 13).

Scene-fill (Founder 2026-11-26): the prototype common events run in the game as one
game event per beat. Two things the runtime already understands need seed columns:
- effect.when_condition_id: an effect applies only when its condition holds on the
  pre-choice snapshot (p2_core.apply_effects). Used for "the heroine you walked with"
  and memory reads (choiceMade / completedEvent).
- condition kind 'groupOutcome' (cast_id, parameter = outcome group, text_value =
  good/same/bad): the F16 event conclusion summed over all beat events of one month.
- member.name_color / speaker.name_color: nameplate colour tokens (every heroine and voice
  gets a distinct colour; a heroine speaker inherits her member colour).
No row changes besides adding NULL columns to existing rows.
"""
import copy

FROM_VERSION = 12
TO_VERSION = 13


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


def migrate(tables, ctx):
    out = copy.deepcopy(tables)
    effects = []
    for row in out.get('effect') or []:
        r = dict(row)
        if 'when_condition_id' not in r:
            r = _insert_after(r, 'value', 'when_condition_id', None)
        effects.append(r)
    out['effect'] = effects
    for table, after in (('member', 'idol_member_ref'), ('speaker', 'sort_order')):
        rows = []
        for row in out.get(table) or []:
            r = dict(row)
            if 'name_color' not in r:
                r = _insert_after(r, after, 'name_color', None)
            rows.append(r)
        out[table] = rows
    return out

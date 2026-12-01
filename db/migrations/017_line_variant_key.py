"""Variant key, reaction line marker and the EV35 speaker count (seed format 17 -> 18).

Generation-frame PR 6 (docs/design/generation-frame/README.md 8, 9; F150, F157):

- event_line.variant_key (text, default ''): the variant key of a line cell, axes `name=value` in registry order
  joined with `|` (db/tools/agentq/variants.py). '' is the base line. The ordering index uses it instead of
  coalesce(stage, -1); `stage` stays as the mirror of the key's stage axis (CHECK).
- event_line.reaction_cast_id (cast, NULL by default): marks the line that is the heroine's EV35 reaction to its
  option. Export writes it as `reactionOf {option, gameCastID}` and folds that heroine's keyed lines of the same
  option into the base line's `variants`. One base reaction line per option and heroine (unique index), the same
  rule the runtime checks (`One reaction line per option and heroine`).
- rule_reaction_speaker (one row): how many heroines answer a choice out loud (EV35, Founder 2026-11-25 RC13-RC15).
  Exported as rules.reactionSpeakers only when the content has reaction lines.

Every existing line gets variant_key '' and reaction_cast_id NULL, so the export does not change here (no
OUTPUT_CHANGE): `seed-scenes` marks the reaction lines of the events it owns in the same PR.
"""
import copy

FROM_VERSION = 17
TO_VERSION = 18
SPEAKERS = {'id': 1, 'max_speakers': 2,
            'note': 'EV35: at most two heroines answer a choice out loud (Founder 2026-11-25, RC13-RC15)',
            'source': 'docs/design/runtime-save-contract/README.md#16'}


def migrate(tables, ctx):
    out = copy.deepcopy(tables)
    for row in out.get('event_line', ()):
        row.setdefault('variant_key', '')
        row.setdefault('reaction_cast_id', None)
        if row['variant_key'] != '' or row['reaction_cast_id'] is not None:
            # Only a seed that already went through this step (a down/up test) carries values here.
            if row.get('stage') is not None and f"stage={row['stage']}" not in row['variant_key'].split('|'):
                raise ValueError(f"event_line {row['line_id']}: stage {row['stage']} is not the key's stage axis")
    rows = out.setdefault('rule_reaction_speaker', [])
    if rows and rows != [SPEAKERS]:
        raise ValueError(f'rule_reaction_speaker already holds {rows!r}; EV35 says {SPEAKERS["max_speakers"]}')
    out['rule_reaction_speaker'] = [dict(SPEAKERS)]
    return out

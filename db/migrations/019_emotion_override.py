"""Emotion override table (seed format 19 -> 20). F175, Founder 2026-12-01.

Adds `emotion_override` (option_id, cast_id, emotion_id or NULL = none, run_id, reason, applied_at): the batch
review's correction of the emotion one option lights for one heroine (docs/design/generation-frame/README.md 18).
Only agentq writes it (the review's auto-apply); eventsys.rules reads it ahead of every other tag.

The table starts empty, so no rule result and no export byte changes here (no OUTPUT_CHANGE). A seed that already
holds rows (a down/up test) keeps them; a row with an emotion the emotion table does not have is refused.
"""
import copy

FROM_VERSION = 19
TO_VERSION = 20


def migrate(tables, ctx):
    out = copy.deepcopy(tables)
    known = {row['emotion_id'] for row in out.get('emotion', ())}
    for row in out.setdefault('emotion_override', []):
        if row.get('emotion_id') is not None and row['emotion_id'] not in known:
            raise ValueError(f"emotion_override {row.get('option_id')} {row.get('cast_id')}: unknown emotion "
                             f"{row['emotion_id']}")
    return out

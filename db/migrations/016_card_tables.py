"""Generation-frame card tables (seed format 16 -> 17).

Adds the two seed tables that hold approved cards (F152; docs/design/generation-frame/README.md section 11):
`event_card` (one per event) and `option_card` (one per decision beat). Both start empty: cards are written only by
the `card promote` job from approved drafts in the agent queue (agent.db card_candidate), never by hand or by a
migration.

The tables are production-only structure: yeardb export does not read them, so year.json, the actor files, the annual
bundle, story.json and text.ko.json stay byte-identical (no OUTPUT_CHANGE), and so do the save-contract fingerprints.
"""
import copy

FROM_VERSION = 16
TO_VERSION = 17
CARD_TABLES = ('event_card', 'option_card')


def migrate(tables, ctx):
    out = copy.deepcopy(tables)
    for table in CARD_TABLES:
        rows = out.setdefault(table, [])
        if rows:
            raise ValueError(f'{table} already has rows at format {FROM_VERSION}; cards come from `card promote` only')
    return out

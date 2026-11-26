"""F16 multi-beat events (version 13 -> 14).

- event_line.beat_id (DB-01): body/after lines of a beat name their beat; NULL = event level.
- template_beat.scene_id / extra_json: per-beat background and presentation (sceneInfo, audio, video,
  activeCastIDs).
- condition kind groupOutcome -> eventOutcome (cast_id, text_value): the conclusion of the live event.
Format only: the runtime-owned F16 flags become exported (runtime_ready) when `seed-scenes` writes
content that uses them, so a seed without F16 events exports exactly as before.
"""
import copy

FROM_VERSION = 13
TO_VERSION = 14
# DB-08: the groupOutcome -> eventOutcome rewrite changes the exported game files of a seed that
# holds scene-fill rows; run `seed-scenes` and `yeardb.py export` and commit the files (same PR).
OUTPUT_CHANGE = True


def migrate(tables, ctx):
    out = copy.deepcopy(tables)
    for row in out.get('template_beat', ()):
        row.setdefault('scene_id', None)
        row.setdefault('extra_json', '{}')
    for row in out.get('event_line', ()):
        row.setdefault('beat_id', None)
    for row in out.get('condition', ()):
        # seed 13 scene-fill conclusion leaves read a month group; the merged event reads its own
        # running total. Rerun `python3 -m db.tools.eventsys seed-scenes` to regenerate them.
        if row.get('kind') == 'groupOutcome':
            row['kind'] = 'eventOutcome'
            row['parameter'] = None
    return out

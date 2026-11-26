"""F16 multi-beat events (version 13 -> 14).

- event_line.beat_id (DB-01): body/after lines of a beat name their beat; NULL = event level.
- template_beat.scene_id / extra_json: per-beat background and presentation (sceneInfo, audio, video,
  activeCastIDs).
- condition kind groupOutcome -> eventOutcome (cast_id, text_value): the conclusion of the live event.
- relationship_flag.runtime_ready = 1 for the runtime-owned F16 flags (present, dropped, trend.down1,
  reached20, cut, contender).
"""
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
    for row in out.get('condition', ()):
        # seed 13 scene-fill conclusion leaves read a month group; the merged event reads its own
        # running total. Rerun `python3 -m db.tools.eventsys seed-scenes` to regenerate them.
        if row.get('kind') == 'groupOutcome':
            row['kind'] = 'eventOutcome'
            row['parameter'] = None
    for row in out.get('relationship_flag', ()):
        if row['flag_id'] in {'present', 'dropped', 'trend.down1', 'reached20', 'cut', 'contender'}:
            row['runtime_ready'] = 1
    return out

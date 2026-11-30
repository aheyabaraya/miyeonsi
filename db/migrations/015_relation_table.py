"""F134 relationship table (seed format 15 -> 16).

stage_meaning gains relation_ko, and its five rows get the relationship names the Founder confirmed on 2026-11-30
(F134; docs/design/generation-frame/README.md section 4). The names are the same for every heroine: there is no
per-relation sentence and no senior/TA row (F151 second correction; that nuance is generated per heroine x event
as relationRead in a later PR). The before-first-meeting rule (F151) lives in db/tools/voice/relations.py, not here.

stage_meaning stays a structure table that is not exported, so year.json, the actor files, the annual bundle,
story.json and text.ko.json stay byte-identical: no OUTPUT_CHANGE. The other columns (design notes for 단계.csv)
are left as they are, so the J5 CSV export does not change either.
"""
import copy

FROM_VERSION = 15
TO_VERSION = 16

RELATION_KO = {
    0: '처음 보는 사이',
    20: '얼굴과 이름을 아는 사이',
    40: '편한 친구',
    60: '호감 있는 친구',
    80: '썸',
}
NOTE_COLUMNS = ('face_note', 'dialogue_note', 'source', 'note')


def migrate(tables, ctx):
    out = copy.deepcopy(tables)
    rows = {row['stage']: row for row in out.get('stage_meaning', ())}
    for stage, name in RELATION_KO.items():
        row = rows.setdefault(stage, {'stage': stage, **{c: None for c in NOTE_COLUMNS}})
        if row.get('relation_ko') not in (None, name):
            raise ValueError(f'stage_meaning {stage}: relation_ko is {row["relation_ko"]!r}, F134 says {name!r}')
        row['relation_ko'] = name
    out['stage_meaning'] = [rows[stage] for stage in sorted(rows)]
    return out

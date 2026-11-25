"""J5 design CSV export: 감정, 함정, 단계, 점검, 사건 목록, README."""
import csv, io, os, pathlib, shutil, tempfile
from . import core, paths
from .errors import CliError

CSV_FILES = ('감정.csv', '함정.csv', '단계.csv', '점검.csv', '사건 목록.csv', 'README.md')
README_BODY = '이 파일들은 DB 시드에서 생성됩니다. 함정.csv도 시드에서 만듭니다. 수정하려면 db/seed의 원본을 고치고 다시 내보내세요.\n'
STAGE_RANGE = {
    0: '0–19',
    20: '20–39',
    40: '40–59',
    60: '60–79',
    80: '80–100',
}
EMOTION_ORDER = ('sulk', 'jealousy', 'hurt', 'disappointment', 'wariness', 'flutter', 'moved')
LABELS = {
    ('emotion', 'emotion_id'): {
        'sulk': '삐짐', 'jealousy': '질투', 'hurt': '서운함', 'disappointment': '실망',
        'wariness': '경계심', 'flutter': '설렘', 'moved': '감동',
    },
    ('emotion', 'read_shift'): {
        'capPositive': '+5가 0이 됨',
        'neutralToNegative': '0이 −5가 됨',
        'negativeToNeutral': '−5가 0이 됨',
        'none': '점수 이동 없음',
    },
    ('emotion', 'lifetime'): {
        'event': '사건 끝까지',
        'next_choice': '다음 선택 한 번',
    },
    ('event', 'type'): {
        'mandatory': '본편 사건',
        'activity': '활동 사건',
        'ending': '엔딩 사건',
    },
    ('choice_option', 'flow'): {
        'next_beat': '다음 비트',
        'end_event': '사건 끝',
        'next_if_positive': '+5면 다음 비트',
    },
    ('event_presence_rule', 'rank_by'): {
        'ladder_done': '완료한 사다리 순',
        'affection': '호감 순',
        'fixed': '정해진 순서',
    },
    ('template_beat', 'stage_split'): {
        0: '공통 반응',
        1: '단계별 반응',
    },
    ('expression_stage', 'voice_on_click'): {
        0: '없음',
        1: '있음',
    },
    ('stage', 'stage'): {
        0: '0단계',
        20: '20단계',
        40: '40단계',
        60: '60단계',
        80: '80단계',
    },
}


def _label(table, column, value):
    if value is None:
        return ''
    mapping = LABELS.get((table, column))
    if mapping is None:
        raise CliError('X002', f'unmapped csv value: {table}.{column}={value}')
    if value not in mapping:
        raise CliError('X002', f'unmapped csv value: {table}.{column}={value}')
    return mapping[value]


def _formula_leading(text):
    if not isinstance(text, str) or not text:
        return False
    ch = text[0]
    if ch in '=@+':
        return True
    if ch == '-' and len(text) > 1 and (text[1].isdigit() or text[1] == '('):
        return True
    return False


def _free(value, loc):
    if value is None:
        return ''
    text = value if isinstance(value, str) else str(value)
    if _formula_leading(text):
        raise CliError('X003', f'formula-leading csv text at {loc}')
    return text


def _empty(value):
    return '' if value is None else value


def _csv_bytes(header, rows):
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator='\n', quoting=csv.QUOTE_MINIMAL)
    writer.writerow(header)
    for row in rows:
        writer.writerow(row)
    return ('\ufeff' + buf.getvalue()).encode('utf-8')


def _rows(conn, sql, *args):
    import sqlite3
    conn.row_factory = sqlite3.Row
    return [dict(r) for r in conn.execute(sql, args)]


def render_csv_files(conn):
    emotion_rows = []
    by_id = {r['emotion_id']: r for r in _rows(conn, 'SELECT * FROM emotion')}
    for eid in EMOTION_ORDER:
        r = by_id.get(eid)
        if r is None:
            continue
        emotion_rows.append([
            _label('emotion', 'emotion_id', r['emotion_id']),
            _label('emotion', 'read_shift', r['read_shift']),
            _label('emotion', 'lifetime', r['lifetime']),
            _free(r['note'], f'emotion.note:{eid}'),
            _free(r['source'], f'emotion.source:{eid}'),
            eid,
        ])
    files = {
        '감정.csv': _csv_bytes(
            ['감정', '점수 이동', '지속', '설명', '출처', 'ID'],
            emotion_rows,
        ),
    }

    def _signed_delta(value):
        n = int(value)
        if n > 0:
            return f'+{n}'
        if n < 0:
            return '\u2212' + str(abs(n))
        return '0'

    trap_rows = []
    for r in _rows(
        conn,
        'SELECT t.*, s.label_ko AS situation_label, i.label_ko AS intent_label '
        'FROM type_trap t '
        'JOIN situation_tag s ON s.situation_tag_id=t.situation_tag_id '
        'JOIN option_intent i ON i.intent_id=t.intent_id '
        'AND i.situation_tag_id=t.situation_tag_id '
        'ORDER BY t.mbti, t.situation_tag_id, t.intent_id, t.trap_id',
    ):
        trap_rows.append([
            r['mbti'],
            _free(r['situation_label'], f'situation_tag.label_ko:{r["situation_tag_id"]}'),
            _free(r['intent_label'], f'option_intent.label_ko:{r["intent_id"]}'),
            _signed_delta(r['delta']),
            _label('emotion', 'emotion_id', r['emotion_tag']) if r['emotion_tag'] else '',
            _free(r['type_doc_ref'], f'type_trap.type_doc_ref:{r["trap_id"]}'),
            _free(r['hint_text_draft'], f'type_trap.hint_text_draft:{r["trap_id"]}'),
            _free(r['journal_text_draft'], f'type_trap.journal_text_draft:{r["trap_id"]}'),
            r['trap_id'],
        ])
    files['함정.csv'] = _csv_bytes(
        ['유형', '상황 태그', '하는 일', '값', '감정 꼬리표', '근거', '힌트 초안', '수첩 초안', 'ID'],
        trap_rows,
    )

    meaning = {r['stage']: r for r in _rows(conn, 'SELECT * FROM stage_meaning')}
    stage_rows = []
    for r in _rows(
        conn,
        'SELECT e.*, c.display_order AS cast_order FROM expression_stage e '
        'JOIN "cast" c ON c.cast_id=e.cast_id ORDER BY c.display_order, e.min_affection, e.cast_id',
    ):
        sm = meaning.get(r['min_affection']) or {}
        stage_rows.append([
            _label('stage', 'stage', r['min_affection']),
            STAGE_RANGE[r['min_affection']],
            _free(sm.get('face_note'), f'stage_meaning.face_note:{r["min_affection"]}'),
            _free(sm.get('dialogue_note'), f'stage_meaning.dialogue_note:{r["min_affection"]}'),
            '있음' if r['asset_id'] else '없음',
            _label('expression_stage', 'voice_on_click', r['voice_on_click']),
            _free(sm.get('note'), f'stage_meaning.note:{r["min_affection"]}'),
            _free(sm.get('source'), f'stage_meaning.source:{r["min_affection"]}'),
            f'{r["cast_id"]}:{r["min_affection"]}',
        ])
    files['단계.csv'] = _csv_bytes(
        ['단계', '호감 범위', '표정', '대사 거리감', '표정 자산', '클릭 음성', '설명', '출처', 'ID'],
        stage_rows,
    )

    events = {r['event_id']: r for r in _rows(conn, 'SELECT * FROM event')}
    checkpoints = {r['event_id']: r for r in _rows(conn, 'SELECT * FROM relationship_checkpoint')}
    presence = {r['event_id']: r for r in _rows(conn, 'SELECT * FROM event_presence_rule')}
    check_ids = sorted(
        set(checkpoints) | set(presence),
        key=lambda eid: (
            events[eid]['display_order'] if eid in events else 10**9,
            eid,
        ),
    )
    check_rows = []
    for eid in check_ids:
        ev = events.get(eid) or {}
        cp = checkpoints.get(eid) or {}
        pr = presence.get(eid) or {}
        note_cp, src_cp = cp.get('note'), cp.get('source')
        note_pr, src_pr = pr.get('note'), pr.get('source')
        notes = [n for n in (note_cp, note_pr) if n]
        sources = [s for s in (src_cp, src_pr) if s]
        if note_cp and note_pr and note_cp != note_pr:
            note = ' / '.join(notes)
        else:
            note = note_cp or note_pr
        if src_cp and src_pr and src_cp != src_pr:
            source = ' / '.join(sources)
        else:
            source = src_cp or src_pr
        rank = pr.get('rank_by')
        check_rows.append([
            _free(ev.get('title'), f'event.title:{eid}'),
            _empty(pr.get('min_affection')),
            _empty(cp.get('keep_min')),
            _empty(cp.get('contender_min')),
            _empty(pr.get('max_present')),
            _label('event_presence_rule', 'rank_by', rank) if rank is not None else '',
            _free(note, f'checkpoint.note:{eid}'),
            _free(source, f'checkpoint.source:{eid}'),
            eid,
        ])
    files['점검.csv'] = _csv_bytes(
        ['사건', '등장 하한', '탈락 문턱', '유력 문턱', '등장 상한', '등장 순서', '설명', '출처', 'ID'],
        check_rows,
    )

    locations = {r['location_id']: r['name'] for r in _rows(conn, 'SELECT * FROM location')}
    beat_rows = []
    for b in _rows(
        conn,
        'SELECT b.*, e.title AS event_title, e.type AS event_type, e.display_order, '
        'st.label_ko AS situation_label '
        'FROM template_beat b JOIN event e ON e.event_id=b.event_id '
        'LEFT JOIN situation_tag st ON st.situation_tag_id=b.situation_tag_id '
        'ORDER BY e.display_order, b.order_key, b.beat_id',
    ):
        flows = []
        seen = set()
        for o in _rows(
            conn,
            'SELECT flow FROM choice_option WHERE event_id=? AND beat_id=? ORDER BY display_order, option_id',
            b['event_id'], b['beat_id'],
        ):
            if o['flow'] not in seen:
                seen.add(o['flow'])
                flows.append(_label('choice_option', 'flow', o['flow']))
        loc_name = locations.get(b['location_id']) if b['location_id'] else None
        beat_rows.append([
            _free(b['event_title'], f'event.title:{b["event_id"]}'),
            _label('event', 'type', b['event_type']),
            b['order_key'],
            _free(b['title'], f'template_beat.title:{b["beat_id"]}'),
            _label('template_beat', 'stage_split', b['stage_split']),
            _free(loc_name, f'location.name:{b["location_id"]}'),
            _free(b['season'], f'template_beat.season:{b["beat_id"]}'),
            _free(b['weather'], f'template_beat.weather:{b["beat_id"]}'),
            _free(b['time_of_day'], f'template_beat.time_of_day:{b["beat_id"]}'),
            _free(b.get('situation_label'), f'situation_tag.label_ko:{b["situation_tag_id"]}'),
            ' / '.join(flows),
            _free(b['note'], f'template_beat.note:{b["beat_id"]}'),
            _free(b['source'], f'template_beat.source:{b["beat_id"]}'),
            b['beat_id'],
        ])
    files['사건 목록.csv'] = _csv_bytes(
        ['사건', '종류', '비트 순서', '비트', '단계별 반응', '장소', '계절', '날씨', '시간대', '상황 태그', '흐름', '설명', '출처', 'ID'],
        beat_rows,
    )
    files['README.md'] = README_BODY.encode('utf-8')
    return files


def export_csv(seed_dir, dest_dir, check_only=False):
    dest_dir = pathlib.Path(dest_dir or paths.CSV_EXPORT)
    conn = core.build(':memory:', seed_dir)
    try:
        files = render_csv_files(conn)
    finally:
        conn.close()
    ordered = [(name, files[name]) for name in CSV_FILES]
    if check_only:
        for name, data in ordered:
            path = dest_dir / name
            if not path.is_file() or path.read_bytes() != data:
                raise CliError('X001', f'csv differs: {name}')
        return f'OK CSV: {dest_dir} files={len(CSV_FILES)}\n'
    tmp = pathlib.Path(tempfile.mkdtemp(prefix='yeardb-csv-'))
    try:
        for name, data in ordered:
            (tmp / name).write_bytes(data)
        dest_dir.mkdir(parents=True, exist_ok=True)
        for name, data in ordered:
            target = dest_dir / name
            tmp_file = dest_dir / ('.' + name + '.tmp')
            tmp_file.write_bytes(data)
            os.replace(tmp_file, target)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return f'EXPORTED CSV: {dest_dir} files={len(CSV_FILES)}\n'

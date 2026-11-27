"""Voice review of generated quick-ending dialogue and choice labels."""
import hashlib
import json
from collections import Counter

from .check import AUTHOR_EXCEPTION, CHECKER_VERSION, check_line, check_variants, RANK
from .profile import PROFILES_DIR, load_profile
from .scene_report import ROOT, REPORT_DIR, CONTENT_TODO_CODES, cast_catalog, _jsonl

SOURCE = ROOT / 'docs/design/quick-ending/quick-endings.json'
NAME = 'quick-ending-draft'
SPEAKER_CAST = {'lua': 'cast.04', 'natsu': 'cast.08'}


def _texts():
    source = json.loads(SOURCE.read_text(encoding='utf-8'))
    event_ids = {row['eventID'] for row in source['endings']}
    cast_rows = {row['cast_id']: row for row in _jsonl('cast.jsonl')}
    profiles = {}
    for cid in SPEAKER_CAST.values():
        own = PROFILES_DIR / f'cast.{cid}.voice.json'
        mbti = cast_rows[cid]['role_mbti']
        profiles[cid] = load_profile(own if own.is_file() else PROFILES_DIR / f'type.{mbti}.voice.json')
    player = load_profile(PROFILES_DIR / 'player.voice.json')
    catalog = cast_catalog()
    from .relations import relations_map
    relation_of = relations_map()
    rows = []
    def check(row_id, event_id, speaker, text, kind):
        ctx = {'lineID': row_id, 'speakerID': speaker, 'month': '2024-07',
               'addressee': 'player', 'channel': 'choice' if kind == 'choice' else 'spoken',
               'lineKind': 'response' if kind == 'response' else 'beat_body', 'voiced': False}
        cid = SPEAKER_CAST.get(speaker)
        if cid:
            tier = source['registers'][cid]
            ctx.update(roleMBTI=cast_rows[cid]['role_mbti'], relation=relation_of.get(cid) or 'peer',
                       affectionStage=[80], beforeFirstMeeting=False)
            result = check_variants({tier: text}, profiles[cid], ctx, cast_catalog=catalog)
            issues = result['tiers'][tier]['issues'] + result['issues']
        else:
            result = check_line(text, player, ctx, cast_catalog=catalog)
            issues = result['issues']
        todo = [issue for issue in issues if issue['code'] in CONTENT_TODO_CODES]
        real = [issue for issue in issues if issue['code'] not in CONTENT_TODO_CODES and issue['severity'] != AUTHOR_EXCEPTION]
        verdict = max([issue['severity'] for issue in real] + ['pass'], key=lambda v: RANK[v])
        rows.append({'lineID': row_id, 'eventID': event_id, 'speaker': speaker,
                     'kind': 'heroine' if cid else kind, 'text': text, 'verdict': verdict,
                     'issues': real, 'contentTodo': todo})
    for row in _jsonl('event_line.jsonl'):
        if row['event_id'] in event_ids and row['speaker_id'] in (*SPEAKER_CAST, 'player'):
            check(row['line_id'], row['event_id'], row['speaker_id'], row['text'], row['section'])
    for row in _jsonl('choice_option.jsonl'):
        if row['event_id'] in event_ids:
            check(row['option_id'], row['event_id'], 'player', row['text'], 'choice')
    counts = Counter(row['verdict'] for row in rows)
    data = {'schema': 'miyeonsi.voice.quick-report.v1', 'checkerVersion': CHECKER_VERSION,
            'sourceSHA256': hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
            'profiles': {p['profileID']: {'version': p['version'], 'sha256': p['_sha256'],
                                          'checkSha256': p['_checkSha256']}
                         for p in list(profiles.values()) + [player]},
            'assumptions': {'month': '2024-07', 'affectionStage': [80], 'addressee': 'player',
                            'registers': source['registers'], 'relationSource': 'db/voice/relations.json'},
            'summary': {'lines': len(rows), 'pass': counts['pass'], 'warn': counts['warn'],
                        'fail': counts['fail'], 'contentTodo': sum(bool(row['contentTodo']) for row in rows)},
            'lines': rows}
    md = ['# 짧은 결말 말투 검사', '', '생성 보고서. 원고 문장은 수정하지 않았다.', '',
          '| 줄 | 통과 | 경고 | 실패 | 콘텐츠 할 일 |', '|---:|---:|---:|---:|---:|',
          '| {lines} | {pass} | {warn} | {fail} | {contentTodo} |'.format(**data['summary']), '',
          '## 검토가 필요한 줄', '']
    for row in rows:
        if row['verdict'] != 'pass' or row['contentTodo']:
            codes = ', '.join(issue['code'] for issue in row['issues'] + row['contentTodo'])
            md.append(f"- `{row['lineID']}` {row['verdict']}: {codes}")
    files = {NAME + '.json': json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True) + '\n',
             NAME + '.md': '\n'.join(md) + '\n'}
    return data, files


def write():
    data, files = _texts()
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    for name, content in files.items():
        (REPORT_DIR / name).write_text(content, encoding='utf-8')
    return data


def check_written():
    data, files = _texts()
    return all((REPORT_DIR / name).is_file() and (REPORT_DIR / name).read_text(encoding='utf-8') == content
               for name, content in files.items()), data['summary']['fail']

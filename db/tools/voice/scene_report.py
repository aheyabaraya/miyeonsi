"""Run the voice checker over the scene-fill draft lines in the seed (4 prototype events).

Input: seed rows `event_line` / `choice_option` of events `p3.common.m03|m05|m07|m10.*` (written by
`python3 -m db.tools.eventsys seed-scenes` from docs/design/scene-fill/lines/*.json) plus each line file's
`registers` (the one speech tier the draft used per heroine). Lines are not changed.

Context assumptions (reported in the output, README §7 "ctx decides the verdict"):
- addressee = player for every heroine line (draft lines carry no addressee tag);
- relation = peer for all three heroines (cast.relation is null; V4/P2 undecided);
- reachable affection stages per scene x heroine come from the calculator ranges, computed in-process
  with `db.tools.eventsys.ranges.rows()` (formulas.md 5.2 1/2, same rows as the git-ignored
  `build/eventsys/stage_ranges.jsonl`, so a fresh checkout needs no build step); a scene without a row
  falls back to the month table STAGE_RANGE (approximation: March from 0, then the F18 appearance floors May 20 / July 40 /
  October 75 -> stage 60). Every result that used the month table is marked stageSource "어림" (F43).

Content to-dos (F43): VARIANT_MISSING / VARIANT_EXTRA mean a speech-tier variant is not written yet.
They are listed as 「콘텐츠 할 일: 판 필요」, kept out of the voice verdict, and do not fail `--check`.
Author exceptions: a `{speaker, text}` line item in the lines file may carry `voiceOff: [codes]` (the writer
switched those rules off for that line). Matching issues are reported as 「작가 예외」, counted separately and
kept out of the verdict. The seed has no column for it, so the report reads it from the lines files and matches
seed rows by (scene, speaker, text).
`--check` fails on a stale report or on any real voice failure.
"""
import json, pathlib, re
from collections import Counter, defaultdict
from .check import AUTHOR_EXCEPTION, CHECKER_VERSION, check_batch, check_line, check_variants, choice_skew, RANK
from .profile import PROFILES_DIR, load_profile

ROOT = pathlib.Path(__file__).resolve().parents[3]
SEED = ROOT / 'db' / 'seed'
LINES_DIR = ROOT / 'docs' / 'design' / 'scene-fill' / 'lines'
REPORT_DIR = ROOT / 'docs' / 'design' / 'voice' / 'reports'
REPORT_NAME = 'scene-fill-draft'
BEAT_RE = re.compile(r'^(?P<event>.+)\.(?P<key>entry|end|b\d+)$')
STAGE_RANGE = {'2024-03': [0, 20, 40, 60, 80], '2024-05': [20, 40, 60, 80], '2024-07': [40, 60, 80], '2024-10': [60, 80]}
DEFAULT_STAGES = [0, 20, 40, 60, 80]


def _table():
    try:
        from ..eventsys import event_table
    except ImportError:   # loaded as a top-level `voice` package (yeardb, agentq): use the real package name
        import sys
        if str(ROOT) not in sys.path:
            sys.path.insert(0, str(ROOT))
        from db.tools.eventsys import event_table
    return event_table


def _event_files():
    """{beat prefix: design event ID} of the event table (m03 -> ev.2024-03.opening)."""
    return {row['prefix']: row['eventID'] for row in _table().entries()}


def _beat_ref(beat_id):
    """(event table row, report scene key such as m05.b3, month YYYY-MM) of a seed beat ID, or None."""
    m = BEAT_RE.match(beat_id or '')
    row = _table().by_game(m.group('event')) if m else None
    if row is None or row['gameEventID'] != m.group('event'):
        return None
    return row, f"{row['prefix']}.{m.group('key')}", row['monthKey']


def _heroines():
    """{speaker ID: (castID, MBTI, name)} of every cast an event table row binds, in table order."""
    table = _table()
    seed = {r['cast_id']: r for r in _jsonl('cast.jsonl')}
    names = {r['speaker_id']: r['name'] for r in _jsonl('speaker.jsonl')}
    out = {}
    for row in table.entries():
        for cid in table.slot_cast(row).values():
            speaker = seed[cid]['speaker_id']
            out.setdefault(speaker, (cid, seed[cid]['role_mbti'], names[speaker]))
    return out
RELATION = 'peer'
STAGE_RANGES_FILE = ROOT / 'build' / 'eventsys' / 'stage_ranges.jsonl'
CONTENT_TODO_CODES = ('VARIANT_MISSING', 'VARIANT_EXTRA')
SOURCE_RANGE, SOURCE_APPROX = 'range', '어림'


def stage_range_rows(path=None):
    """Calculator range rows (eventsys.ranges.v1). Default: computed in-process from the repository inputs,
    never read from build/ (a missing or stale build file must not change the report). path: read that file."""
    if path is None:
        from ..eventsys import ranges
        return ranges.rows()
    path = pathlib.Path(path)
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]


def load_stage_ranges(path=None, rows=None):
    """{(design event ID, design beat ID, castID): stages}; see stage_range_rows for path."""
    rows = stage_range_rows(path) if rows is None else rows
    return {(row['event_id'], row['beat_id'], row['game_cast_id']): list(row['stages']) for row in rows}


def _scene_ref(ev_row):
    """Design scene ID from the seed event's `sourceIDs` (`docs/design/scene-fill/scenes.json#<scene>`)."""
    for sid in (ev_row.get('extra_json') or {}).get('sourceIDs') or ():
        if sid.startswith('docs/design/scene-fill/') and '#' in sid:
            return sid.split('#', 1)[1]
    return None


def _split_todo(issues):
    todo = [i for i in issues if i['code'] in CONTENT_TODO_CODES]
    real = [i for i in issues if i['code'] not in CONTENT_TODO_CODES and i['severity'] != AUTHOR_EXCEPTION]
    verdict = max([i['severity'] for i in real] + ['pass'], key=lambda v: RANK[v])
    return real, todo, verdict


def _exceptions(issues):
    """Author exceptions of one line, one entry per code (stage duplicates folded)."""
    seen = {}
    for i in issues:
        if i['severity'] == AUTHOR_EXCEPTION and i['code'] not in seen:
            seen[i['code']] = {'code': i['code'], 'offSeverity': i.get('offSeverity'), 'evidence': i.get('evidence')}
    return [seen[c] for c in sorted(seen)]


def _report_scene(scene_id):
    """Report scene key (m03.entry, m03.b5, m03.end) of a lines-file scene ID."""
    for prefix, event_id in _event_files().items():
        if scene_id == event_id + '.entry':
            return f'{prefix}.entry'
        if scene_id == event_id + '.ending':
            return f'{prefix}.end'
    return scene_id


def voice_off_map(lines_dir=None):
    """{(report scene, speaker, text): set(codes)} from `voiceOff` on line items in the lines files."""
    out = defaultdict(set)
    def walk(value, scene):
        if isinstance(value, dict):
            if isinstance(value.get('voiceOff'), list) and isinstance(value.get('text'), str):
                out[(scene, value.get('speaker'), value['text'])].update(c for c in value['voiceOff'] if isinstance(c, str))
            for item in value.values():
                walk(item, scene)
        elif isinstance(value, list):
            for item in value:
                walk(item, scene)
    for row in _table().entries():
        path = _table().lines_path(row, lines_dir or LINES_DIR)
        for scene in json.loads(path.read_text(encoding='utf-8'))['scenes']:
            walk(scene, _report_scene(scene['sceneID']))
    return dict(out)


def _jsonl(name):
    return [json.loads(x) for x in (SEED / name).read_text(encoding='utf-8').splitlines() if x.strip()]


def cast_catalog():
    names = {(r['member_id']): r['text'] for r in _jsonl('member_name.jsonl') if r['kind'] == 'full' and r['locale'] == 'ko'}
    current = {}
    for r in sorted(_jsonl('cast_member_assignment.jsonl'), key=lambda r: (r['cast_id'], r['seq'])):
        if r.get('status') == 'approved':
            current[r['cast_id']] = names.get(r['member_id'])
    return {cid: {'name': n} for cid, n in current.items() if n}


def _design_event(ev_row, scene_event):
    """Design (scene-fill) event a seed event belongs to, read from its `sourceIDs`; else itself."""
    for sid in (ev_row.get('extra_json') or {}).get('sourceIDs') or ():
        if sid.startswith('docs/design/scene-fill/') and '#' in sid:
            return scene_event.get(sid.split('#', 1)[1], ev_row['event_id'])
    return ev_row['event_id']


def first_meetings():
    """F39: per cast, the event whose end makes the cast `introduced`, as a set of seed events.

    1. Earliest (calendar order) event whose completion effect sets relationship flag `introduced`
       for the cast. 2. If the seed has no such effect, the earliest event where the cast has an
       `active` binding (reported as a data gap). A seed event that is one scene of a scene-fill
       design event stands for the whole design event (the meeting ends when that event ends).
    Returns {castID: {"events": set, "via": str, "designEvent": str, "date": str}} and the event order.
    """
    dates = {r['entry_id']: r['date'] for r in _jsonl('calendar_entry.jsonl')}
    order = {}
    for r in sorted(_jsonl('calendar_slot.jsonl'), key=lambda r: (dates[r['entry_id']], r['seq'])):
        if r.get('event_id') and r['event_id'] not in order:
            order[r['event_id']] = (dates[r['entry_id']], r['seq'])
    scenes = _table().load_scenes()
    scene_event = {s['sceneID']: e['eventID'] for e in scenes['events'] for s in e['scenes']}
    events = {r['event_id']: r for r in _jsonl('event.jsonl')}
    design = {eid: _design_event(r, scene_event) for eid, r in events.items()}
    found = {}
    for r in _jsonl('effect.jsonl'):
        if r.get('kind') == 'flag' and r.get('relationship_flag_id') == 'introduced' and r.get('on_complete_event_id') in order:
            cid, eid = r['cast_id'], r['on_complete_event_id']
            if cid not in found or order[eid] < order[found[cid][0]]:
                found[cid] = (eid, 'introduced flag')
    for r in _jsonl('event_cast_binding.jsonl'):
        cid, eid = r['cast_id'], r['event_id']
        if r['role'] == 'active' and eid in order and (cid not in found or found[cid][1] != 'introduced flag'):
            if cid not in found or order[eid] < order[found[cid][0]]:
                found[cid] = (eid, 'first active binding (no introduced flag in seed)')
    out = {}
    for cid, (eid, via) in found.items():
        members = {e for e in events if design[e] == design[eid]} or {eid}
        out[cid] = {'events': members, 'via': via, 'designEvent': design[eid], 'date': order[eid][0],
                    'last': max(members, key=lambda e: order.get(e, ('9999', 0)))}
    return out, order


def run():
    # Cast override layer (V10): cast.<castID>.voice.json extends the type profile when present.
    profiles = {}
    HEROINES = _heroines()
    for cid, m, _ in HEROINES.values():
        own = PROFILES_DIR / f'cast.{cid}.voice.json'
        profiles[cid] = load_profile(own if own.is_file() else PROFILES_DIR / f'type.{m}.voice.json')
    player = load_profile(PROFILES_DIR / 'player.voice.json')
    catalog = cast_catalog()
    registers = {row['prefix']: json.loads(_table().lines_path(row, LINES_DIR).read_text(encoding='utf-8'))['registers']
                 for row in _table().entries()}
    meetings, order = first_meetings()
    # Relation source (db/voice/relations.json); `voice relations --check` proves the seed cast.relation mirrors it.
    from .relations import relations_map
    relation_of = relations_map()
    scenes = _table().load_scenes()
    channel_of = {s['sceneID']: s.get('dialogueChannel', 'spoken') for e in scenes['events'] for s in e['scenes']}
    scene_event = {s['sceneID']: e['eventID'] for e in scenes['events'] for s in e['scenes']}
    seed_events = {r['event_id']: r for r in _jsonl('event.jsonl')}
    seed_beats = {r['beat_id']: r for r in _jsonl('template_beat.jsonl')}
    range_rows = stage_range_rows()
    ranges = load_stage_ranges(rows=range_rows)
    voice_off = voice_off_map()
    variants_of = defaultdict(dict)
    if (SEED / 'line_variant.jsonl').exists():
        for v in _jsonl('line_variant.jsonl'):
            variants_of[v['line_id']][v['speech_tier']] = v['text']
    sources = Counter()
    rows = []
    skipped = Counter()
    for r in _jsonl('event_line.jsonl'):
        beat_id = r.get('beat_id') or (r.get('option_id') or '').split('.choice.', 1)[0]
        found = _beat_ref(beat_id)
        if not found:
            continue
        _row, scene, month = found
        mm = _row['prefix']
        sp = r['speaker_id']
        channel = channel_of.get(scene, 'spoken')   # scenes.json dialogueChannel (screen of the lines)
        base_ctx = {'lineID': r['line_id'], 'speakerID': sp, 'month': month, 'addressee': 'player', 'channel': channel,
                    'lineKind': 'response' if r['section'] == 'response' else 'beat_body', 'emotion': r.get('emotion_tag'),
                    'voiced': False}
        off = sorted(voice_off.get((scene, sp, r['text']), ()))
        if off:
            base_ctx['voiceOff'] = off
        if sp in HEROINES:
            cid, mbti, name = HEROINES[sp]
            # An approved generated line carries its own base tier and line_variant rows (generation pipeline).
            tier = r.get('base_tier') or registers[mm][cid]
            meet = meetings.get(cid)
            before = bool(meet) and order.get(r['event_id'], ('9999', 0)) <= order[meet['last']]
            ref = (seed_beats.get(beat_id, {}).get('extra_json') or {}).get('sceneInfo', {}).get('sceneID')
            if ref is None:
                ref = _scene_ref(seed_events.get(r['event_id'], {}))
            key = (scene_event.get(ref), ref, cid)
            if key in ranges:
                stages, source = ranges[key], SOURCE_RANGE
            else:
                stages, source = STAGE_RANGE.get(month, DEFAULT_STAGES), SOURCE_APPROX
            sources[source] += 1
            ctx = {**base_ctx, 'roleMBTI': mbti, 'relation': relation_of.get(cid) or RELATION, 'affectionStage': stages,
                   'beforeFirstMeeting': before}
            texts = {tier: r['text'], **variants_of.get(r['line_id'], {})}
            res = check_variants(texts, profiles[cid], ctx, cast_catalog=catalog)
            line = res['tiers'][tier]
            other = [i for t, v in res['tiers'].items() if t != tier for i in v['issues']]
            real, todo, verdict = _split_todo(line['issues'] + other + res['issues'])
            row = {'lineID': r['line_id'], 'scene': scene, 'speaker': sp, 'castID': cid, 'mbti': mbti,
                   'kind': 'heroine', 'tier': tier, 'text': r['text'], 'verdict': verdict,
                   'checkerVerdict': res['verdict'], 'verdictByStage': line['verdictByStage'], 'issues': real,
                   'contentTodo': todo, 'stages': stages, 'stageSource': source,
                   'reachableTiers': res['reachableTiers'], '_line': line}
            exceptions = _exceptions(line['issues'] + res['issues'])
            if exceptions:
                row['authorExceptions'] = exceptions
            rows.append(row)
        elif sp == 'player':
            res = check_line(r['text'], player, base_ctx, cast_catalog=catalog)
            row = {'lineID': r['line_id'], 'scene': scene, 'speaker': 'player', 'kind': 'player',
                   'text': r['text'], 'verdict': res['verdict'],
                   'issues': [i for i in res['issues'] if i['severity'] != AUTHOR_EXCEPTION], '_line': res}
            exceptions = _exceptions(res['issues'])
            if exceptions:
                row['authorExceptions'] = exceptions
            rows.append(row)
        else:
            skipped[sp] += 1
    options = defaultdict(list)
    for r in _jsonl('choice_option.jsonl'):
        found = _beat_ref(r['beat_id'])
        if not found:
            continue
        ctx = {'lineID': r['option_id'], 'speakerID': 'player', 'channel': 'choice', 'addressee': 'player',
               'month': found[2]}
        res = check_line(r['text'], player, ctx, cast_catalog=catalog)
        row = {'lineID': r['option_id'], 'scene': found[1], 'speaker': 'player', 'kind': 'choice',
               'text': r['text'], 'verdict': res['verdict'], 'issues': res['issues'], '_line': res}
        options[r['beat_id']].append(row)
        rows.append(row)
    for eid, opts in options.items():
        skew = choice_skew([o['text'] for o in opts])
        if skew:
            for o in opts:
                o['issues'].append(dict(skew, evidence=eid))
                if RANK[o['verdict']] < RANK['warn']:
                    o['verdict'] = 'warn'
    batches = {}
    for sp, (cid, mbti, _) in HEROINES.items():
        batches[cid] = check_batch([r['_line'] for r in rows if r.get('castID') == cid], profiles[cid])
    meta = {
        'schema': 'miyeonsi.voice_scene_report.v1',
        'checkerVersion': CHECKER_VERSION,
        'profiles': {p['profileID']: {'version': p['version'], 'sha256': p['_sha256'], 'checkSha256': p['_checkSha256']}
                     for p in list(profiles.values()) + [player]},
        'assumptions': {'addressee': 'player', 'relation': {c: relation_of.get(c) or f'{RELATION} (default, seed null)'
                                                            for c, _, _ in sorted(HEROINES.values())},
                        'stageRange': STAGE_RANGE,
                        'stageRangesSource': 'db.tools.eventsys.ranges.rows() (same rows as '
                                             + str(STAGE_RANGES_FILE.relative_to(ROOT)) + ')',
                        'stageRangesInputHash': sorted({r['input_hash'] for r in range_rows}),
                        'stageSources': dict(sorted(sources.items())),
                        'messageScenes': sorted(k for k, v in channel_of.items() if v == 'message'),
                        'tiers': 'lines/*.json registers (one variant per line)'},
        'notChecked': dict(sorted(skipped.items())),
        'firstMeeting': {cid: {'designEvent': m['designEvent'], 'date': m['date'], 'endsWith': m['last'], 'via': m['via']}
                         for cid, m in sorted(meetings.items()) if cid in {c for c, _, _ in HEROINES.values()}},
    }
    return meta, rows, batches


def _public(row):
    return {k: v for k, v in row.items() if not k.startswith('_')}


def summarise(rows):
    groups = defaultdict(lambda: {'lines': 0, 'pass': 0, 'warn': 0, 'fail': 0, 'contentTodo': 0, 'authorException': 0,
                                  'codes': Counter()})
    for r in rows:
        key = r.get('castID') or r['kind']
        g = groups[key]
        g['lines'] += 1
        g[r['verdict']] += 1
        g['contentTodo'] += 1 if r.get('contentTodo') else 0
        g['authorException'] += 1 if r.get('authorExceptions') else 0
        for code in {i['code'] + ':' + i['severity'] for i in r['issues']}:
            g['codes'][code] += 1
    return {k: {**v, 'codes': dict(sorted(v['codes'].items()))} for k, v in sorted(groups.items())}


def build_json(meta, rows, batches):
    return {**meta, 'summary': summarise(rows), 'batch': batches, 'lines': [_public(r) for r in rows]}


LABEL = {**{cid: f'{name} {cid} ({mbti})' for cid, mbti, name in _heroines().values()},
         'player': '플레이어 대사', 'choice': '선택지 글'}


def _cell(text):
    return str(text).replace('|', '\\|').replace('\n', ' ')


def render_md(data):
    """Korean report for the Founder (same data as the JSON; regenerated by scene-report)."""
    out = ['# 말투 검사 결과: 장면 채우기 대사 초안', '',
           '자동 생성 파일이다. 고치지 말고 `python3 -m db.tools.voice scene-report`로 다시 만든다. '
           '대사는 고치지 않았다(판정만).', '',
           f"검사기 {data['checkerVersion']} · 프로필 " +
           ', '.join(f"`{k}` {v['version']} `{v['sha256'][:12]}`" for k, v in sorted(data['profiles'].items())), '',
           '## 가정 (ctx)', '',
           '| 칸 | 값 | 이유 |', '|---|---|---|',
           '| 상대 | 플레이어 | 초안 줄에 상대 표시가 없다 |',
           '| 관계 | ' + ' · '.join(f"{LABEL[c].split(' (')[0]}: `{v}`" for c, v in data['assumptions']['relation'].items()) +
           ' | 시드 `cast.relation`. 비어 있으면 동기로 본다 |',
           '| 닿는 호감 단계 | 계산기 단계 범위(`ranges.rows()`를 이 실행 안에서 계산, `build/` 파일은 읽지 않음, 입력 해시 `' +
           ', '.join(h.split(':')[-1][:12] for h in data['assumptions']['stageRangesInputHash']) +
           '`). 범위 줄이 없는 장면만 달별 표 「어림」: ' +
           ' · '.join(f"{m}: {','.join(map(str, s))}" for m, s in data['assumptions']['stageRange'].items()) +
           ' | 이번 실행: ' + ', '.join(f'{k} {v}줄' for k, v in data['assumptions']['stageSources'].items()) +
           '. 범위 입력(사건·문턱·달력·관계)이 바뀌면 해시가 바뀌어 `--check`가 오래됨으로 잡는다(F43) |',
           '| 말투 수준 | 원고 파일 `registers`의 한 변형 | 원고는 줄마다 한 변형만 썼다 |',
           '| 화면 | `scenes.json` 장면의 `dialogueChannel`(없으면 말 `spoken`). 지금 `message`: ' +
           (', '.join(sorted(data['assumptions'].get('messageScenes', []))) or '없음') + ' | 문자·단체방 화면 규칙(F40) |',
           '| 첫 만남 (F39) | ' + ' · '.join(f"{LABEL[c].split(' (')[0]}: {m['designEvent']} ({m['date']}) 끝까지 해요체"
                                         + ('' if m['via'] == 'introduced flag' else ' ⚠ 시드에 `introduced` 효과 없음, 첫 등장 사건으로 봄')
                                         for c, m in data['firstMeeting'].items()) +
           ' | 그 히로인의 `introduced`를 켜는 사건이 끝날 때까지는 해요체만 닿는다(프로필 `speechTiers.firstMeeting`) |',
           '| 검사하지 않음 | ' + ', '.join(f'{k} {v}줄' for k, v in data['notChecked'].items()) + ' | 서술·나인기 말투 프로필이 없다 |', '',
           '## 판정 수', '',
           '「실패」는 진짜 말투 실패(높임 어긋남, 금지 표현 등)만 센다. 말투 수준 변형이 아직 없는 것(`VARIANT_MISSING`·`VARIANT_EXTRA`)은 '
           '「콘텐츠 할 일」로 따로 센다(F43). 할 일이 있는 줄도 말투 판정은 통과·경고일 수 있다. '
           '작가가 원고 줄의 `voiceOff`로 끈 규칙은 「작가 예외」로 따로 센다(판정에 넣지 않는다).', '',
           '| 누구 | 줄 | 통과 | 경고 | 실패 | 콘텐츠 할 일 | 작가 예외 |', '|---|---:|---:|---:|---:|---:|---:|']
    for key, s in data['summary'].items():
        out.append(f"| {LABEL.get(key, key)} | {s['lines']} | {s['pass']} | {s['warn']} | {s['fail']} | {s['contentTodo']} "
                   f"| {s.get('authorException', 0)} |")
    out += ['', '## 사유 코드별 줄 수', '', '| 누구 | 코드 | 심각도 | 줄 |', '|---|---|---|---:|']
    for key, s in data['summary'].items():
        for code, n in s['codes'].items():
            c, sev = code.split(':')
            out.append(f'| {LABEL.get(key, key)} | `{c}` | {sev} | {n} |')
    out += ['', '## 배치 검사 (히로인별, 경고만)', '', '| 누구 | 코드 | 값 | 기준 |', '|---|---|---|---|']
    for cid, b in data['batch'].items():
        if not b['issues']:
            out.append(f'| {LABEL[cid]} | 없음 | | |')
        for i in b['issues']:
            out.append(f"| {LABEL[cid]} | `{i['code']}` {i['evidence']} | {i['found']} | {i['expected']} |")
    out += ['', '어미 비율(중립 문장 제외):', '']
    for cid, b in data['batch'].items():
        top = sorted(b['endingShare'].items(), key=lambda kv: -kv[1])[:6]
        out.append(f"- {LABEL[cid]}: " + ', '.join(f'`{k}` {v}' for k, v in top))
    todo = [r for r in data['lines'] if r.get('contentTodo')]
    out += ['', '## 콘텐츠 할 일: 판 필요', '',
            f'{len(todo)}줄. 그 줄이 보일 수 있는 호감 단계에서 원고에 없는 말투 수준 변형이 필요하다(또는 닿지 않는 변형이 있다). '
            '도구 실패가 아니라 쓸 일이다. 단계 근거가 「어림」이면 그 장면의 계산 범위가 생긴 뒤 다시 본다.', '',
            '| 줄 ID | 있는 판 | 필요한 판 (단계) | 단계 근거 | 문장 |', '|---|---|---|---|---|']
    for r in sorted(todo, key=lambda r: r['lineID']):
        need = '; '.join(f"{'없음 ' if i['code'] == 'VARIANT_MISSING' else '닿지 않음 '}{','.join(map(str, i['expected']))}"
                         + (f" ({','.join(map(str, i.get('stages') or []))})" if i.get('stages') else '')
                         for i in r['contentTodo'])
        out.append(f"| `{r['lineID']}` | {r.get('tier')} | {need} | {r.get('stageSource')} | {_cell(r['text'])} |")
    excepted = [r for r in data['lines'] if r.get('authorExceptions')]
    out += ['', '## 작가 예외 (줄별로 끈 규칙)', '',
            f'{len(excepted)}줄. 원고 줄의 `voiceOff`로 작가가 끈 규칙이다. 검사기는 찾은 내용을 그대로 보이고 판정에는 넣지 않는다.', '']
    if excepted:
        out += ['| 줄 ID | 끈 규칙 (원래 심각도) | 문장 |', '|---|---|---|']
        for r in sorted(excepted, key=lambda r: r['lineID']):
            codes = ', '.join(f"`{i['code']}`({i.get('offSeverity')})" for i in r['authorExceptions'])
            out.append(f"| `{r['lineID']}` | {codes} | {_cell(r['text'])} |")
    bad = [r for r in data['lines'] if r['verdict'] != 'pass']
    bad.sort(key=lambda r: (-RANK[r['verdict']], -sum(1 for i in r['issues'] if i['severity'] == 'fail'), r['lineID']))
    out += ['', '## 고쳐 써야 할 줄 (사람 또는 에이전트, Founder 결정)', '',
            '실패와 경고 줄 전부. 위에서부터 나쁜 순. 기계적으로 고칠 수 있는 토큰·조사 오류(`TOKEN_*`): '
            f"{sum(1 for r in bad for i in r['issues'] if i['code'].startswith('TOKEN_'))}건.", '',
            '| 판정 | 줄 ID | 말투 | 단계 근거 | 문장 | 사유 |', '|---|---|---|---|---|---|']
    for r in bad:
        why = '; '.join(sorted({f"{i['code']}({i['severity']})" for i in r['issues']}))
        out.append(f"| {r['verdict']} | `{r['lineID']}` | {r.get('tier') or r['kind']} | {r.get('stageSource') or '-'} | {_cell(r['text'])} | {why} |")
    return '\n'.join(out) + '\n'


def _texts():
    """{file name: text}: summary JSON, one-line-per-row JSONL of line results, Korean table."""
    meta, rows, batches = run()
    data = build_json(meta, rows, batches)
    head = {k: v for k, v in data.items() if k != 'lines'}
    head['linesFile'] = f'{REPORT_NAME}.lines.jsonl'
    lines = ''.join(json.dumps(r, ensure_ascii=False, sort_keys=True) + '\n' for r in data['lines'])
    return data, {f'{REPORT_NAME}.json': json.dumps(head, ensure_ascii=False, indent=1, sort_keys=True) + '\n',
                  f'{REPORT_NAME}.lines.jsonl': lines,
                  f'{REPORT_NAME}.md': render_md(data)}


def write(out_dir=REPORT_DIR):
    data, files = _texts()
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, text in files.items():
        (out_dir / name).write_text(text, encoding='utf-8')
    return out_dir / f'{REPORT_NAME}.md', data


def check_written(out_dir=REPORT_DIR):
    """(report files current?, number of real voice failures). Content to-dos do not count (F43)."""
    data, files = _texts()
    fresh = all((out_dir / n).is_file() and (out_dir / n).read_text(encoding='utf-8') == t for n, t in files.items())
    return fresh, sum(s['fail'] for s in data['summary'].values())

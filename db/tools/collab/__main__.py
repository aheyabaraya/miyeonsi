"""JSON-only CLI for scene-fill editing and the Ren'Py preview."""
import argparse
import copy
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import time

if sys.version_info < (3, 10):
    print(json.dumps({'ok': False, 'codes': ['PYTHON_VERSION'],
                      'messages': ['Python 3.10 이상이 필요합니다. Unity 설정에서 Python 경로를 확인해 주세요.']} , ensure_ascii=False))
    sys.exit(2)

from db.tools.eventsys import scenes, ranges, scene_seed
from db.tools.eventsys.model import ROOT
from db.tools.voice import scene_report

DIR = ROOT / 'docs/design/scene-fill'
GAME = ROOT / 'renpy/phase3-year-runtime'
GENERATED_DIRS = ('db/seed/', 'renpy/phase3-year-runtime/game/data/')
GENERATED_FILES = ('docs/design/voice/reports/scene-fill-draft.md',
             'docs/design/voice/reports/scene-fill-draft.json',
             'docs/design/event-system/data/stage_ranges_prototype.csv')
SPEAKERS = {'narrator', 'player', 'naingi', 'saeyan', 'lua', 'natsu', 'intruder'}
HEROINE = {'saeyan', 'lua', 'natsu'}
TOKEN = re.compile(r'\{(cast|slot):([^{}|]+)(?:\|[^{}]+)?\}')
ANY_TOKEN = re.compile(r'\{(?:cast|slot):[^{}]*\}')
CAST_NAMES = {'cast.01': '새얀', 'cast.04': '루아', 'cast.08': '나츠'}


def pointer(parts):
    return '/' + '/'.join(str(part).replace('~', '~0').replace('/', '~1') for part in parts)


def pointer_parts(value):
    if not isinstance(value, str) or not value.startswith('/') or value == '/':
        raise CheckFailure('PATCH_PATH', 'JSON pointer가 올바르지 않습니다: ' + str(value))
    parts = value[1:].split('/')
    if any(re.search(r'~(?![01])', part) for part in parts):
        raise CheckFailure('PATCH_PATH', 'JSON pointer 이스케이프가 올바르지 않습니다: ' + value)
    return [part.replace('~1', '/').replace('~0', '~') for part in parts]


def row_group(parts):
    label = {'lines': '본문', 'linesByFocus': '초점 줄', 'conclusions': '결론',
             'prompt': '질문'}.get(parts[0], parts[0])
    if parts[0] == 'options' and len(parts) >= 2:
        label = '선택지 ' + str(parts[1])
        if 'reactions' in parts: label += ' 반응'
        if 'memoryLines' in parts: label += ' 기억 줄'
        if 'reactionsByFocus' in parts: label += ' 초점 반응'
        if 'textByFocus' in parts: label += ' 초점 글'
    for part in parts:
        if part in CAST_NAMES: label += '(' + CAST_NAMES[part] + ')'
    if parts[0] == 'conclusions' and parts[-1] in ('good', 'same', 'bad'):
        label += '·' + {'good': '좋음', 'same': '보통', 'bad': '나쁨'}[parts[-1]]
    return label


def text_rows(scene):
    """Every editable string of a lines-file scene object (not sceneID, key, speaker or voiceOff).

    lineArray: pointer of the line array when the row is the text of a {speaker, text} line item, else None.
    voiceOff: that line item's per-line voice rule exceptions.
    """
    rows = []
    option_keys = [o.get('key', str(i)) for i, o in enumerate(scene.get('options', []))]
    def walk(value, parts=(), speaker=None, speaker_path=None, line_item=None):
        if isinstance(value, dict):
            if isinstance(value.get('speaker'), str):
                speaker = value['speaker']
                speaker_path = pointer(parts + ('speaker',))
            for key, item in value.items():
                if key in ('sceneID', 'key', 'speaker', 'voiceOff'): continue
                walk(item, parts + (key,), speaker, speaker_path, value if key == 'text' and line_item is value else None)
        elif isinstance(value, list):
            items = line_array(value, parts)
            for index, item in enumerate(value):
                walk(item, parts + (index,), speaker, speaker_path, item if items else None)
        elif isinstance(value, str):
            display = list(parts)
            if len(display) > 1 and display[0] == 'options' and isinstance(display[1], int):
                display[1] = option_keys[display[1]]
            rows.append({'path': pointer(parts), 'group': row_group(display), 'speaker': speaker,
                         'speakerPath': speaker_path, 'text': value,
                         'lineArray': pointer(parts[:-2]) if line_item is not None else None,
                         'voiceOff': list(line_item.get('voiceOff', [])) if line_item is not None else []})
    walk(scene)
    return rows


class CheckFailure(Exception):
    def __init__(self, code, message):
        self.code, self.message = code, message
        super().__init__(message)


class JsonParser(argparse.ArgumentParser):
    def error(self, message):
        raise CheckFailure('USAGE', '명령 사용법 오류: ' + message)


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path, value, indent=2):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=indent) + '\n', encoding='utf-8')


def write_like(path, value):
    original = path.read_bytes()
    match = re.search(rb'(?m)^([ \t]+)"', original)
    indent = len(match.group(1)) if match else 2
    encoded = (json.dumps(value, ensure_ascii=False, indent=indent) + '\n').encode('utf-8')
    if json.loads(original) == value and encoded != original:
        raise CheckFailure('FORMAT', '원고 형식을 바이트 단위로 보존할 수 없습니다.')
    path.write_bytes(encoded)


def scene_context(scene_id):
    data, _ = scenes.load()
    for event in data['events']:
        for item in event['scenes']:
            if item['sceneID'] == scene_id:
                return event, item
    raise CheckFailure('SCENE_UNKNOWN', '장면 ID를 찾을 수 없습니다: ' + scene_id)


def line_file(event_id):
    return DIR / 'lines' / (event_id + '.json')


def audio_assets():
    assets = {r['asset_id']: r['current_revision'] for r in map(json.loads, (ROOT / 'db/seed/asset.jsonl').read_text().splitlines()) if r['kind'] == 'audio'}
    revisions = [json.loads(s) for s in (ROOT / 'db/seed/asset_revision.jsonl').read_text().splitlines()]
    return [{'audioID': r['asset_id'], 'path': 'renpy/phase3-year-runtime/game/' + r['path']}
            for r in revisions if r['asset_id'] in assets and r['revision'] == assets[r['asset_id']]]


def list_data():
    data, registry = scenes.load()
    art = read(DIR / 'art.json')['scenes']
    audio = read(DIR / 'audio.json')['scenes']
    bg = {r['backgroundID']: r for r in registry['backgrounds']}
    floor = {(r['game_event_id'], r['game_cast_id']): r['min_affection'] for r in ranges.rows()}
    items = []
    for event in data['events']:
        lines = {r['sceneID']: r for r in read(line_file(event['eventID']))['scenes']}
        for s in event['scenes']:
            sid = s['sceneID']
            b = bg[art[sid]['background']]
            prefix = scene_seed.MONTH[event['eventID']][0]
            suffix = 'entry' if s['kind'] == 'entry' else 'end' if s['kind'] == 'ending' else sid.split('.')[1]
            game_id = 'p3.common.' + prefix + '.' + suffix
            sound = audio.get(sid, {})
            present_casts = [scene_seed.SLOT_CAST[slot] for slot in s['present'] if slot in scene_seed.SLOT_CAST]
            items.append({'sceneID': sid, 'eventID': event['eventID'], 'kind': s['kind'],
                          'date': s.get('date', event['date']), 'clock': s['clock'], 'weather': s['weather'],
                          'timeOfDay': s['timeOfDay'], 'location': {k: s['location'][k] for k in ('nameKo', 'spot')},
                          'present': {slot: {'castID': scene_seed.SLOT_CAST.get(slot),
                                             'speakerName': {'@main': '새얀', '@a': '루아', '@b': '나츠'}.get(slot, '')}
                                      for slot in s['present']},
                          'presentCastIDs': present_casts,
                          'defaultAffection': [floor.get((game_id, cid), 0) for cid in present_casts],
                          'background': {'backgroundID': b['backgroundID'], 'path': b['gameCopy']['path']},
                          'audio': sound,
                          'bgmSelection': sound.get('bgm', 'keep').get('audioID') if isinstance(sound.get('bgm'), dict) else ('stop' if 'bgm' in sound and sound['bgm'] is None else 'keep'),
                          'ambienceSelection': sound.get('ambience', {}).get('audioID') if isinstance(sound.get('ambience'), dict) else 'none',
                          'volume': next((sound[k]['volume'] for k in ('bgm','ambience') if isinstance(sound.get(k), dict) and 'volume' in sound[k]), .6),
                          'lines': lines[sid], 'rows': text_rows(lines[sid])})
    return {'scenes': items, 'backgrounds': [{'backgroundID': b['backgroundID'],
                                             'labelKo': b.get('labelKo', b['backgroundID']),
                                             'path': b['gameCopy']['path']} for b in registry['backgrounds']],
            'audioAssets': audio_assets(), 'allowedSpeakers': sorted(SPEAKERS)}


LINE_KEYS = ({'speaker', 'text'}, {'speaker', 'text', 'voiceOff'})


def rule_labels():
    return read(ROOT / 'db/voice/rule_labels.json')


def switchable_codes():
    return {r['code'] for r in rule_labels()['rules'] if r.get('switchable')}


def line_item(item):
    return isinstance(item, dict) and set(item) in LINE_KEYS


def validate_voice_off(codes, where):
    if not isinstance(codes, list) or not codes or len(set(codes)) != len(codes):
        raise CheckFailure('VOICE_OFF', '말투 예외는 겹치지 않는 코드 목록이어야 합니다: ' + where)
    unknown = [c for c in codes if c not in switchable_codes()]
    if unknown:
        raise CheckFailure('VOICE_OFF', '끌 수 없는 말투 규칙입니다: ' + ', '.join(map(str, unknown)))


def validate_lines(candidate, old, present):
    if not isinstance(candidate, dict) or candidate.get('sceneID') != old['sceneID']:
        raise CheckFailure('LINE_SHAPE', '장면 ID나 원고 형식이 다릅니다.')
    options = candidate.get('options', [])
    if not isinstance(options, list) or not all(isinstance(option, dict) for option in options):
        raise CheckFailure('LINE_SHAPE', '선택지 배열 형식이 바뀌었습니다.')
    if [o.get('key') for o in options] != [o.get('key') for o in old.get('options', [])]:
        raise CheckFailure('OPTION_KEYS', '선택지 열쇠와 순서를 바꿀 수 없습니다.')
    def shape(new, prior, parts=()):
        if isinstance(prior, dict):
            if not isinstance(new, dict) or set(new) != set(prior):
                raise CheckFailure('LINE_SHAPE', '원고의 칸 구성이 바뀌었습니다: ' + pointer(parts))
            for key in prior: shape(new[key], prior[key], parts + (key,))
        elif isinstance(prior, list):
            if not isinstance(new, list):
                raise CheckFailure('LINE_SHAPE', '원고 배열 형식이 바뀌었습니다: ' + pointer(parts))
            if line_array(prior, parts):
                # Line arrays may grow or shrink; each item is {speaker, text} plus optional voiceOff.
                for index, item in enumerate(new):
                    where = pointer(parts + (index,))
                    if not line_item(item) or not isinstance(item['speaker'], str) or not isinstance(item['text'], str):
                        raise CheckFailure('LINE_SHAPE', '대사 줄 형식이 바뀌었습니다: ' + where)
                    if 'voiceOff' in item:
                        validate_voice_off(item['voiceOff'], where)
                return
            if len(new) != len(prior):
                raise CheckFailure('LINE_SHAPE', '원고 배열 길이가 바뀌었습니다: ' + pointer(parts))
            for index, (a, b) in enumerate(zip(new, prior)):
                shape(a, b, parts + (index,))
        elif type(new) is not type(prior):
            raise CheckFailure('LINE_SHAPE', '원고 값 형식이 바뀌었습니다: ' + pointer(parts))
    shape(candidate, old)
    texts = []
    speakers = []
    def visit(value):
        if isinstance(value, dict):
            if 'speaker' in value:
                if value['speaker'] not in SPEAKERS:
                    raise CheckFailure('SPEAKER', '허용되지 않은 화자입니다: ' + str(value['speaker']))
                speakers.append(value['speaker'])
            for key, part in value.items():
                if isinstance(part, str) and key not in ('sceneID', 'speaker', 'key'):
                    texts.append(part)
                visit(part)
        elif isinstance(value, list):
            for part in value: visit(part)
    visit(candidate)
    for value in texts:
        if not value.strip():
            raise CheckFailure('EMPTY_TEXT', '빈 문장이 있습니다.')
        for match in ANY_TOKEN.finditer(value):
            parsed = TOKEN.fullmatch(match.group())
            if parsed is None or (parsed.group(1) == 'cast' and parsed.group(2) not in scene_seed.SPEAKER_CAST.values()) or (parsed.group(1) == 'slot' and parsed.group(2) not in scene_seed.SLOT_CAST):
                raise CheckFailure('BAD_TOKEN', '잘못된 인물/자리 토큰: ' + match.group())
        if value.count('{cast:') + value.count('{slot:') != len(ANY_TOKEN.findall(value)):
            raise CheckFailure('BAD_TOKEN', '닫히지 않은 인물/자리 토큰이 있습니다.')
    allowed_heroine = HEROINE if '@focus' in present else {name for name, cid in scene_seed.SPEAKER_CAST.items() if cid in [scene_seed.SLOT_CAST.get(slot) for slot in present]}
    if allowed_heroine and not (set(speakers) & HEROINE & allowed_heroine):
        raise CheckFailure('HEROINE_ABSENT', '등장 히로인의 대사가 필요합니다.')
    if (set(speakers) & HEROINE) - allowed_heroine:
        raise CheckFailure('SPEAKER_ABSENT', '장면에 등장하지 않는 히로인이 말합니다.')


def line_array(value, parts):
    if not isinstance(value, list): return False
    if value:
        return all(line_item(item) for item in value)
    return bool(parts) and (parts[-1] in ('lines', 'reactions') or
                            any(part in ('linesByFocus', 'reactionsByFocus') for part in parts))


def pointer_parent(root, path):
    parts = pointer_parts(path)
    current = root
    for part in parts[:-1]:
        if isinstance(current, dict) and part in current:
            current = current[part]
        elif isinstance(current, list) and part.isdecimal() and int(part) < len(current):
            current = current[int(part)]
        else:
            raise CheckFailure('PATCH_PATH', '존재하지 않는 경로입니다: ' + path)
    return current, parts[-1], parts


def apply_patch_ops(original, ops):
    if not isinstance(ops, list):
        raise CheckFailure('PATCH_PATH', '패치 연산 배열이 필요합니다.')
    result = copy.deepcopy(original)
    for operation in ops:
        if not isinstance(operation, dict) or operation.get('op') not in ('set', 'insert', 'delete', 'voiceOff'):
            raise CheckFailure('PATCH_PATH', '지원하지 않는 패치 연산입니다.')
        path = operation.get('path')
        parent, key, parts = pointer_parent(result, path)
        if operation['op'] == 'voiceOff':
            # Path names the line item; an empty code list removes the key.
            item = parent[int(key)] if isinstance(parent, list) and key.isdecimal() and int(key) < len(parent) else None
            if not line_item(item) or not line_array(parent, parts[:-1]):
                raise CheckFailure('PATCH_PATH', '말투 예외는 대사 줄에만 둘 수 있습니다: ' + str(path))
            codes = operation.get('codes')
            if codes == []:
                item.pop('voiceOff', None)
            else:
                validate_voice_off(codes, path)
                item['voiceOff'] = list(codes)
            continue
        if operation['op'] == 'set':
            if key in ('sceneID', 'key', 'voiceOff') or not isinstance(operation.get('value'), str):
                raise CheckFailure('PATCH_PATH', '문장 또는 화자만 바꿀 수 있습니다: ' + path)
            if isinstance(parent, dict) and key in parent and isinstance(parent[key], str):
                parent[key] = operation['value']
            else:
                raise CheckFailure('PATCH_PATH', '문자열 경로가 아닙니다: ' + path)
            continue
        if not isinstance(parent, list) or not key.isdecimal() or not line_array(parent, parts[:-1]):
            raise CheckFailure('PATCH_PATH', '대사 줄 배열에서만 추가·삭제할 수 있습니다: ' + str(path))
        index = int(key)
        if operation['op'] == 'insert':
            if index > len(parent) or not isinstance(operation.get('speaker'), str) or not isinstance(operation.get('text'), str):
                raise CheckFailure('PATCH_PATH', '추가할 줄의 위치·화자·문장을 확인해 주세요.')
            parent.insert(index, {'speaker': operation['speaker'], 'text': operation['text']})
        else:
            if index >= len(parent):
                raise CheckFailure('PATCH_PATH', '삭제할 줄이 없습니다: ' + path)
            parent.pop(index)
    return result


def writing_apply(scene_id, path):
    event, scene = scene_context(scene_id)
    target = line_file(event['eventID'])
    data = read(target)
    index = next(i for i, s in enumerate(data['scenes']) if s['sceneID'] == scene_id)
    try:
        candidate = read(Path(path))
    except (OSError, json.JSONDecodeError) as exc:
        raise CheckFailure('LINE_JSON', '원고 JSON을 읽을 수 없습니다: ' + str(exc)) from exc
    validate_lines(candidate, data['scenes'][index], scene['present'])
    data['scenes'][index] = candidate
    write_like(target, data)
    return target


def writing_patch(scene_id, path):
    event, scene = scene_context(scene_id)
    target = line_file(event['eventID'])
    data = read(target)
    index = next(i for i, s in enumerate(data['scenes']) if s['sceneID'] == scene_id)
    try:
        patch = read(Path(path))
    except (OSError, json.JSONDecodeError) as exc:
        raise CheckFailure('PATCH_JSON', '패치 JSON을 읽을 수 없습니다: ' + str(exc)) from exc
    if not isinstance(patch, dict) or patch.get('sceneID') != scene_id or set(patch) != {'sceneID', 'ops'}:
        raise CheckFailure('PATCH_SHAPE', '패치 장면 ID나 형식이 다릅니다.')
    candidate = apply_patch_ops(data['scenes'][index], patch['ops'])
    validate_lines(candidate, data['scenes'][index], scene['present'])
    data['scenes'][index] = candidate
    write_like(target, data)
    return target


def art_set(scene_id, bg_id):
    scene_context(scene_id)
    _, reg = scenes.load()
    if bg_id not in {b['backgroundID'] for b in reg['backgrounds']}:
        raise CheckFailure('BACKGROUND_UNKNOWN', '등록되지 않은 배경입니다: ' + bg_id)
    target = DIR / 'art.json'
    data = read(target)
    data['scenes'][scene_id]['background'] = bg_id
    write(target, data)
    return target


def sound_set(scene_id, bgm=None, ambience=None, volume=None):
    scene_context(scene_id)
    known = {a['audioID'] for a in audio_assets()}
    for value in (bgm, ambience):
        if value and value not in ('keep', 'stop', 'none') and value not in known:
            raise CheckFailure('AUDIO_UNKNOWN', '등록되지 않은 소리입니다: ' + value)
    if volume is not None and not 0 <= volume <= 1:
        raise CheckFailure('VOLUME', '음량은 0부터 1까지입니다.')
    target = DIR / 'audio.json'
    data = read(target)
    item = data['scenes'].setdefault(scene_id, {})
    if bgm is not None: item['bgm'] = 'keep' if bgm == 'keep' else None if bgm == 'stop' else {'audioID': bgm}
    if ambience is not None: item['ambience'] = None if ambience == 'none' else {'audioID': ambience}
    if volume is not None:
        for field in ('bgm', 'ambience'):
            if isinstance(item.get(field), dict): item[field]['volume'] = volume
    write(target, data)
    return target


def guard(part):
    result = subprocess.run(['git', 'status', '--porcelain', '--untracked-files=all'], cwd=ROOT, capture_output=True, text=True)
    if result.returncode: raise CheckFailure('GIT_STATUS', 'Git 상태를 읽을 수 없습니다.')
    allowed = {'writing': (('docs/design/scene-fill/lines/',), ('docs/design/scene-fill/scenes.json',)),
               'art': (('docs/design/scene-fill/backgrounds/', 'renpy/phase3-year-runtime/game/images/backgrounds/', 'renpy/phase3-year-runtime/game/images/portraits/'), ('docs/design/scene-fill/art.json',)),
               'sound': (('docs/design/scene-fill/audio-registry/', 'renpy/phase3-year-runtime/game/audio/'), ('docs/design/scene-fill/audio.json',))}[part]
    bad = []
    for row in result.stdout.splitlines():
        path = row[3:].split(' -> ')[-1]
        dirs, files = allowed
        if path not in files + GENERATED_FILES and not path.startswith(dirs + GENERATED_DIRS): bad.append(path)
    if bad: raise CheckFailure('PART_PATH', '파트 밖에서 바뀐 파일: ' + ', '.join(bad))


def check(part, scene_id=None, use_guard=False):
    if use_guard: guard(part)
    if scene_id: scene_context(scene_id)
    if part == 'writing':
        data, _ = scenes.load()
        for event in data['events']:
            source = read(line_file(event['eventID']))
            by_id = {r['sceneID']: r for r in source['scenes']}
            for scene in event['scenes']:
                if scene_id and scene['sceneID'] != scene_id: continue
                validate_lines(by_id[scene['sceneID']], by_id[scene['sceneID']], scene['present'])
    if part == 'sound':
        known = {a['audioID'] for a in audio_assets()}
        data = read(DIR / 'audio.json')
        if data.get('schema') != 'scenefill.audio.v1': raise CheckFailure('AUDIO_SCHEMA', '소리 파일 형식이 다릅니다.')
        for sid, row in data['scenes'].items():
            scene_context(sid)
            if not isinstance(row, dict) or set(row) - {'bgm', 'ambience'}:
                raise CheckFailure('AUDIO_SHAPE', '장면 소리에는 bgm·ambience만 넣을 수 있습니다.')
            for field in ('bgm', 'ambience'):
                value = row.get(field)
                if value is None: continue
                if field == 'bgm' and value == 'keep': continue
                if not isinstance(value, dict) or set(value) - {'audioID', 'volume', 'fadeInMs'}:
                    raise CheckFailure('AUDIO_SHAPE', '장면 소리 형식이 다릅니다: ' + sid)
                if value.get('audioID') not in known:
                    raise CheckFailure('AUDIO_UNKNOWN', '등록되지 않은 소리입니다: ' + str(value.get('audioID')))
                if 'volume' in value and (not isinstance(value['volume'], (int, float)) or not 0 <= value['volume'] <= 1):
                    raise CheckFailure('VOLUME', '음량은 0부터 1까지입니다.')
    problems, _ = scenes.check(compiled=False)
    if problems: raise CheckFailure('SCENES', '; '.join(problems))
    messages = []
    if part == 'writing':
        seed_files = {p: p.read_bytes() for p in (ROOT / 'db/seed').glob('*.jsonl')}
        try:
            scene_seed.build()
            _, rows, _ = scene_report.run()
        finally:
            for path, content in seed_files.items(): path.write_bytes(content)
        report_scene = ('.'.join(game_event(scene_id).split('.')[2:]) if scene_id else None)
        selected = [r for r in rows if not report_scene or r.get('scene') == report_scene]
        fails = [r for r in selected if r['verdict'] == 'fail' and not r.get('contentTodo')]
        if fails: raise CheckFailure('VOICE_FAIL', '말투 검사 실패: ' + ', '.join(str(r['lineID']) for r in fails))
        if any(r.get('contentTodo') for r in selected): messages.append('말투 변형 원고가 필요한 줄은 남아 있습니다.')
    return messages


def export_game_data(runner):
    """The single format-5 export entry point; the exporter owns its output list."""
    runner('export', [sys.executable, 'db/tools/yeardb.py', 'export'])


def snapshot_tree(root):
    if not root.exists(): return None
    return ({p.relative_to(root): p.read_bytes() for p in root.rglob('*') if p.is_file()},
            [p.relative_to(root) for p in root.rglob('*') if p.is_dir()])


def restore_tree(root, snapshot):
    if root.exists(): shutil.rmtree(root)
    if snapshot is None: return
    files, directories = snapshot
    root.mkdir(parents=True)
    for relative in directories: (root / relative).mkdir(parents=True, exist_ok=True)
    for relative, content in files.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)


def sync(step_runner=None):
    tree_roots = [ROOT / 'renpy/phase3-year-runtime/game/data', ROOT / 'db/seed']
    before_trees = {path: snapshot_tree(path) for path in tree_roots}
    report_dir = ROOT / 'docs/design/voice/reports'
    report_files = tuple(report_dir.glob('scene-fill-draft.*'))
    range_file = ROOT / 'docs/design/event-system/data/stage_ranges_prototype.csv'
    before_files = {p: p.read_bytes() if p.exists() else None for p in (*report_files, range_file)}
    def command(name, args):
        result = subprocess.run(args, cwd=ROOT, capture_output=True, text=True)
        if result.returncode: raise CheckFailure('SYNC_' + name.upper(), name + ' 실패: ' + (result.stdout + result.stderr)[-1500:])
    runner = step_runner or command
    try:
        runner('seed-scenes', [sys.executable, '-m', 'db.tools.eventsys', 'seed-scenes'])
        runner('scene-report', [sys.executable, '-m', 'db.tools.voice', 'scene-report'])
        stale = subprocess.run([sys.executable, '-m', 'db.tools.eventsys', 'ranges', '--check'], cwd=ROOT, capture_output=True)
        if stale.returncode: runner('ranges', [sys.executable, '-m', 'db.tools.eventsys', 'ranges'])
        export_game_data(runner)
        runner('yeardb-check', [sys.executable, 'db/tools/yeardb.py', 'check'])
        runner('save-check', [sys.executable, 'renpy/phase3-year-runtime/scripts/save_compat.py', 'check'])
    except Exception:
        for path, snapshot in before_trees.items(): restore_tree(path, snapshot)
        for path in report_dir.glob('scene-fill-draft.*'):
            if path not in before_files: path.unlink()
        for path, content in before_files.items():
            if content is None:
                if path.exists(): path.unlink()
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(content)
        raise


def game_event(scene_id):
    event, scene = scene_context(scene_id)
    prefix = scene_seed.MONTH[event['eventID']][0]
    suffix = 'entry' if scene['kind'] == 'entry' else 'end' if scene['kind'] == 'ending' else scene_id.split('.')[1]
    return 'p3.common.' + prefix + '.' + suffix


def play(scene_id, affection=None, memory=None):
    event_id = game_event(scene_id)
    sdk = Path(os.environ.get('RENPY_SDK', '/Users/yuminseog/tooling/renpy-8.5.3-sdkarm'))
    executable = sdk / 'renpy.sh'
    if not executable.exists(): raise CheckFailure('SDK_MISSING', 'Ren\'Py SDK를 찾을 수 없습니다: ' + str(executable))
    build = ROOT / 'build/collab'
    build.mkdir(parents=True, exist_ok=True)
    pidfile = build / 'preview.pid'
    if pidfile.exists():
        try:
            pid = int(pidfile.read_text())
            group = os.getpgid(pid)
            if group != pid: raise ProcessLookupError
            os.killpg(group, signal.SIGTERM)
            deadline = time.monotonic() + 2
            while time.monotonic() < deadline:
                try: os.killpg(group, 0)
                except ProcessLookupError: break
                time.sleep(.05)
            else: os.killpg(group, signal.SIGKILL)
        except (ValueError, ProcessLookupError): pass
    defaults = {}
    _, scene = scene_context(scene_id)
    for slot in scene['present']:
        cid = scene_seed.SLOT_CAST.get(slot)
        if cid: defaults[cid] = 0
    for row in ranges.rows():
        if row.get('game_event_id') == event_id and row.get('game_cast_id') in defaults:
            defaults[row['game_cast_id']] = row['min_affection']
    for pair in (affection or '').split(','):
        if pair:
            key, value = pair.split('=', 1)
            defaults[key] = int(value)
    env = os.environ.copy()
    env.update(MIYEONSI_PREVIEW_SCENE=scene_id, MIYEONSI_PREVIEW_AFFECTION=json.dumps(defaults), MIYEONSI_PREVIEW_MEMORY=memory or '')
    with (build / 'preview.log').open('ab') as log:
        process = subprocess.Popen([str(executable), str(GAME)], cwd=ROOT, env=env, stdout=log, stderr=log, start_new_session=True)
    pidfile.write_text(str(process.pid) + '\n')
    return {'pid': process.pid, 'gameEventID': event_id}


def parser():
    p = JsonParser(prog='python3 -m db.tools.collab')
    sub = p.add_subparsers(dest='command', required=True)
    sub.add_parser('list'); sub.add_parser('sync')
    for name in ('writing', 'art', 'sound'):
        group = sub.add_parser(name).add_subparsers(dest='action', required=True)
        q = group.add_parser('apply' if name == 'writing' else 'set-background' if name == 'art' else 'set-scene')
        q.add_argument('--scene', required=True)
        if name == 'writing': q.add_argument('--file', required=True)
        if name == 'art': q.add_argument('--bg', required=True)
        if name == 'sound':
            q.add_argument('--bgm'); q.add_argument('--ambience'); q.add_argument('--volume', type=float)
        if name == 'writing':
            patch = group.add_parser('patch')
            patch.add_argument('--scene', required=True)
            patch.add_argument('--file', required=True)
    q = sub.add_parser('check'); q.add_argument('--part', choices=('writing','art','sound'), required=True); q.add_argument('--scene'); q.add_argument('--guard', action='store_true')
    q = sub.add_parser('apply'); q.add_argument('--part', choices=('writing','art','sound'), required=True); q.add_argument('--scene', required=True); q.add_argument('--file'); q.add_argument('--patch'); q.add_argument('--bg'); q.add_argument('--bgm'); q.add_argument('--ambience'); q.add_argument('--volume', type=float); q.add_argument('--no-play', action='store_true')
    q = sub.add_parser('play'); q.add_argument('--scene', required=True); q.add_argument('--affection'); q.add_argument('--memory')
    return p


def main(argv=None):
    started = time.monotonic()
    timings = {}
    try:
        args = parser().parse_args(argv)
        result = {}
        if args.command == 'list': result = list_data()
        elif args.command == 'sync': sync()
        elif args.command == 'play': result = play(args.scene, args.affection, args.memory)
        elif args.command == 'check': result = {'messages': check(args.part, args.scene, args.guard)}
        else:
            part = args.part if args.command == 'apply' else args.command
            t = time.monotonic()
            if part == 'writing':
                if args.command == 'writing' and args.action == 'patch': writing_patch(args.scene, args.file)
                elif args.command == 'apply' and args.patch:
                    if args.file: raise CheckFailure('USAGE', '--patch와 --file은 함께 쓸 수 없습니다.')
                    writing_patch(args.scene, args.patch)
                elif args.file: writing_apply(args.scene, args.file)
                else: raise CheckFailure('USAGE', '기획 저장에는 --patch 또는 --file이 필요합니다.')
            elif part == 'art': art_set(args.scene, args.bg)
            else: sound_set(args.scene, args.bgm, args.ambience, args.volume)
            timings['write'] = round((time.monotonic()-t)*1000)
            if args.command == 'apply':
                t = time.monotonic(); messages = check(part, args.scene); timings['check'] = round((time.monotonic()-t)*1000)
                t = time.monotonic(); sync(); timings['sync'] = round((time.monotonic()-t)*1000)
                if not args.no_play:
                    t = time.monotonic(); result = play(args.scene); timings['play'] = round((time.monotonic()-t)*1000)
                result['messages'] = messages
        result.update(ok=True, codes=[], messages=result.get('messages', ['완료했습니다.']), timingsMs=timings)
        result['timingsMs']['total'] = round((time.monotonic()-started)*1000)
        print(json.dumps(result, ensure_ascii=False))
        return 0
    except CheckFailure as exc:
        print(json.dumps({'ok': False, 'codes': [exc.code], 'messages': [exc.message], 'timingsMs': timings}, ensure_ascii=False))
        return 2 if exc.code == 'USAGE' else 1
    except Exception as exc:
        print(json.dumps({'ok': False, 'codes': ['INTERNAL'], 'messages': ['내부 오류: ' + str(exc)], 'timingsMs': timings}, ensure_ascii=False))
        return 2


if __name__ == '__main__':
    sys.exit(main())

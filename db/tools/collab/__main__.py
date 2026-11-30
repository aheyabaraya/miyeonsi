"""JSON-only CLI for scene-fill editing and the Ren'Py preview."""
import argparse
import copy
import datetime
import hashlib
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
                      'messages': ['Python 3.10 이상이 필요합니다. 사용하는 Python 경로를 확인해 주세요.']}, ensure_ascii=False))
    sys.exit(2)

from db.tools.eventsys import event_table, scenes, ranges, scene_seed
from db.tools.eventsys.model import ROOT
from db.tools.voice import scene_report
from db.tools.collab.common import (CAST_NAMES, CheckFailure, LINE_KEYS, line_array, line_item, pointer, pointer_parts,
                                     row_group, text_rows)

DIR = ROOT / 'docs/design/scene-fill'
GAME = ROOT / 'renpy/phase3-year-runtime'
GENERATED_DIRS = ('db/seed/', 'renpy/phase3-year-runtime/game/data/')
GENERATED_FILES = ('docs/design/voice/reports/scene-fill-draft.md',
             'docs/design/voice/reports/scene-fill-draft.json',
             'docs/design/event-system/data/stage_ranges_prototype.csv')
HEROINE = set(scene_seed.SPEAKER_CAST)            # a speaker that stands for a heroine: every seed cast
SPEAKERS = {'narrator', 'player', 'naingi', 'intruder'} | HEROINE
TOKEN = re.compile(r'\{(cast|slot):([^{}|]+)(?:\|[^{}]+)?\}')
ANY_TOKEN = re.compile(r'\{(?:cast|slot):[^{}]*\}')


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
    return DIR / 'lines' / event_table.lines_name(event_table.entry(event_id))


def event_slots(event_id):
    """{slot: castID} of an event of the event table."""
    return event_table.slot_cast(event_table.entry(event_id))


def cast_name(cast_id):
    """Display name of a cast (the seed speaker name)."""
    names = {r['speaker_id']: r['name'] for r in map(json.loads, (ROOT / 'db/seed/speaker.jsonl').read_text(encoding='utf-8').splitlines())}
    return next((names.get(sp, '') for sp, cid in scene_seed.SPEAKER_CAST.items() if cid == cast_id), '')


def scene_file(scene_id):
    """Path of the scene file that holds `scene_id` (scenes.json, or a heroine event's own file)."""
    event, _scene = scene_context(scene_id)
    rel = Path(event_table.entry(event['eventID'])['sceneFile']).relative_to('docs/design/scene-fill')
    return DIR / rel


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
            row = event_table.entry(event['eventID'])
            slots = event_table.slot_cast(row)
            game_id = event_table.game_beat_id(row, sid, s['kind'])
            sound = audio.get(sid, {})
            present_casts = [slots[slot] for slot in s['present'] if slot in slots]
            items.append({'sceneID': sid, 'eventID': event['eventID'], 'kind': s['kind'],
                          'date': s.get('date', event['date']), 'clock': s['clock'], 'weather': s['weather'],
                          'timeOfDay': s['timeOfDay'], 'location': {k: s['location'][k] for k in ('nameKo', 'spot')},
                          'present': {slot: {'castID': slots.get(slot), 'speakerName': cast_name(slots.get(slot))}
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


def rule_labels():
    return read(ROOT / 'db/voice/rule_labels.json')


def switchable_codes():
    return {r['code'] for r in rule_labels()['rules'] if r.get('switchable')}


def validate_voice_off(codes, where):
    if not isinstance(codes, list) or not codes or len(set(codes)) != len(codes):
        raise CheckFailure('VOICE_OFF', '말투 예외는 겹치지 않는 코드 목록이어야 합니다: ' + where)
    unknown = [c for c in codes if c not in switchable_codes()]
    if unknown:
        raise CheckFailure('VOICE_OFF', '끌 수 없는 말투 규칙입니다: ' + ', '.join(map(str, unknown)))


def validate_lines(candidate, old, present, slots=None):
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
    if _promoted(candidate) != _promoted(old):
        raise CheckFailure('PROMOTED_LINE', '검토를 통과해 원고에 들어간 생성 대사는 여기서 고칠 수 없습니다. '
                                            '검토 화면(새 후보)이나 agentq gate revert로 바꿔 주세요.')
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
    slots = slots or scene_seed.SLOT_CAST
    allowed_heroine = HEROINE if '@focus' in present else {name for name, cid in scene_seed.SPEAKER_CAST.items() if cid in [slots.get(slot) for slot in present]}
    if allowed_heroine and not (set(speakers) & HEROINE & allowed_heroine):
        raise CheckFailure('HEROINE_ABSENT', '등장 히로인의 대사가 필요합니다.')
    if (set(speakers) & HEROINE) - allowed_heroine:
        raise CheckFailure('SPEAKER_ABSENT', '장면에 등장하지 않는 히로인이 말합니다.')


def _promoted(value):
    """Canonical bytes of every promoted line item (`generated`) in a lines-file scene, in order."""
    found = []
    def walk(v):
        if isinstance(v, dict):
            if 'generated' in v:
                found.append(json.dumps(v, ensure_ascii=False, sort_keys=True))
            for part in v.values(): walk(part)
        elif isinstance(v, list):
            for part in v: walk(part)
    walk(value)
    return found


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
    validate_lines(candidate, data['scenes'][index], scene['present'], event_slots(event['eventID']))
    data['scenes'][index] = candidate
    write_like(target, data)
    return target


def writing_patch(scene_id, path):
    scene_context(scene_id)
    try:
        patch = read(Path(path))
    except (OSError, json.JSONDecodeError) as exc:
        raise CheckFailure('PATCH_JSON', '패치 JSON을 읽을 수 없습니다: ' + str(exc)) from exc
    if not isinstance(patch, dict) or patch.get('sceneID') != scene_id or set(patch) != {'sceneID', 'ops'}:
        raise CheckFailure('PATCH_SHAPE', '패치 장면 ID나 형식이 다릅니다.')
    return writing_ops(scene_id, patch['ops'])


def writing_ops(scene_id, ops):
    """Apply JSON-pointer patch ops to one scene of its lines file, validate, write (byte-preserving format)."""
    event, scene = scene_context(scene_id)
    target = line_file(event['eventID'])
    data = read(target)
    index = next(i for i, s in enumerate(data['scenes']) if s['sceneID'] == scene_id)
    candidate = apply_patch_ops(data['scenes'][index], ops)
    validate_lines(candidate, data['scenes'][index], scene['present'], event_slots(event['eventID']))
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
    allowed = {'writing': (('docs/design/scene-fill/lines/',), tuple(event_table.scene_files())),
               'art': (('docs/design/scene-fill/backgrounds/', 'renpy/phase3-year-runtime/game/images/backgrounds/', 'renpy/phase3-year-runtime/game/images/portraits/', 'renpy/phase3-year-runtime/game/video/'), ('docs/design/scene-fill/art.json', 'docs/design/scene-fill/backgrounds.json')),
               'sound': (('docs/design/scene-fill/audio-registry/', 'renpy/phase3-year-runtime/game/audio/'), ('docs/design/scene-fill/audio.json',))}[part]
    bad = []
    for row in result.stdout.splitlines():
        path = row[3:].split(' -> ')[-1]
        dirs, files = allowed
        if path not in files + GENERATED_FILES and not path.startswith(dirs + GENERATED_DIRS): bad.append(path)
    if bad: raise CheckFailure('PART_PATH', '파트 밖에서 바뀐 파일: ' + ', '.join(bad))


def check(part, scene_id=None, use_guard=False, scene_ids=None):
    """Check one part; scene_id / scene_ids narrow the writing checks to those scenes."""
    if use_guard: guard(part)
    selected_ids = set(scene_ids or ()) | ({scene_id} if scene_id else set())
    for sid in selected_ids: scene_context(sid)
    if part == 'writing':
        data, _ = scenes.load()
        for event in data['events']:
            source = read(line_file(event['eventID']))
            by_id = {r['sceneID']: r for r in source['scenes']}
            for scene in event['scenes']:
                if selected_ids and scene['sceneID'] not in selected_ids: continue
                validate_lines(by_id[scene['sceneID']], by_id[scene['sceneID']], scene['present'],
                               event_slots(event['eventID']))
    if part == 'art':
        check_art_media()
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
        report_scenes = {'.'.join(game_event(sid).split('.')[2:]) for sid in selected_ids}
        selected = [r for r in rows if not report_scenes or r.get('scene') in report_scenes]
        fails = [r for r in selected if r['verdict'] == 'fail' and not r.get('contentTodo')]
        if fails: raise CheckFailure('VOICE_FAIL', '말투 검사 실패: ' + ', '.join(str(r['lineID']) for r in fails))
        if any(r.get('contentTodo') for r in selected): messages.append('말투 변형 원고가 필요한 줄은 남아 있습니다.')
    return messages


def export_game_data(runner):
    """The single game-data export entry point; the exporters own their output lists.

    year.json and actor JSON come from the seed (yeardb export); annual-bundle.json carries the
    sha256 of year.json, so it is rebuilt right after (without it the game refuses a changed year.json).
    """
    runner('export', [sys.executable, 'db/tools/yeardb.py', 'export'])
    runner('annual-module', [sys.executable, 'renpy/phase3-year-runtime/scripts/build_annual_module.py'])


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
    return event_table.game_beat_id(event_table.entry(event['eventID']), scene_id, scene['kind'])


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
    event, scene = scene_context(scene_id)
    for slot in scene['present']:
        cid = event_slots(event['eventID']).get(slot)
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


# ------------------------------------------------------------------ change sets (collab.changeset.v1)

CHANGESET_SCHEMA = 'collab.changeset.v1'
CHANGESET_ID = re.compile(r'^\d{8}T\d{6}-[0-9a-f]{6}$')
CHANGESET_PARTS = ('writing', 'art', 'planning', 'sound', 'cards', 'mixed')
UPLOAD_PATH = re.compile(r'^uploads/[A-Za-z0-9][A-Za-z0-9._-]{0,120}$')
RIGHTS_KEYS = ('creator', 'sourceKind', 'licenseTerms', 'licenseProof', 'attribution', 'rightsStatus')
RIGHTS_STATUS = ('unknown', 'private_only')
SOURCE_KINDS = ('generated', 'commissioned', 'procedural', 'member_reference', 'third_party')
BACKGROUND_ID = re.compile(r'^bg\.[a-z0-9_]+(\.[a-z0-9_]+)*$')
AUDIO_ID = re.compile(r'^asset\.audio\.[a-z0-9_]+$')
CLOCK = re.compile(r'^([01]\d|2[0-3]):[0-5]\d$')
SCENE_FIELDS = ('situationKo', 'moodKo', 'clock', 'weather', 'timeOfDay', 'spot')
VIDEO_MODES = ('background', 'cutin')
AUDIO_KINDS = ('bgm', 'ambience', 'sfx')
MB = 1024 * 1024
# (required keys, optional keys, part) per op; no other keys are accepted.
CHANGESET_OPS = {
    'line.set': ({'scene', 'path', 'value'}, set(), 'writing'),
    'line.insert': ({'scene', 'path', 'speaker', 'text'}, set(), 'writing'),
    'line.delete': ({'scene', 'path'}, set(), 'writing'),
    'line.voiceOff': ({'scene', 'path', 'codes'}, set(), 'writing'),
    'scene.set': ({'scene', 'field', 'value'}, set(), 'planning'),
    'art.background': ({'scene', 'id'}, set(), 'art'),
    'art.uploadBackground': ({'scene', 'id', 'labelKo', 'file', 'rights'}, set(), 'art'),
    'art.video': ({'scene', 'file'}, {'mode', 'rights'}, 'art'),
    'art.portrait': ({'castID', 'file', 'rights'}, set(), 'art'),
    'sound.scene': ({'scene'}, {'bgm', 'ambience', 'volume'}, 'sound'),
    'sound.upload': ({'id', 'kind', 'labelKo', 'file', 'rights'}, set(), 'sound'),
    # Generation frame PR 7 (design 13.1): card edits and decisions write the card queue (agent.db), not repository
    # files, so they travel alone in a `cards` batch (card_ops; collab pull --accept-cards).
    'card.set': ({'scene', 'cardID', 'cardHash', 'path', 'value'}, set(), 'cards'),
    'card.decision': ({'scene', 'cardID', 'cardHash', 'decision'}, {'note'}, 'cards'),
}
# Media accepted per upload kind: extensions, magic test, byte limit.
MEDIA = {
    'background': (('.jpg', '.jpeg'), lambda b: b[:3] == b'\xff\xd8\xff', 8 * MB),
    'portrait': (('.png',), lambda b: b[:8] == b'\x89PNG\r\n\x1a\n', 10 * MB),
    'video': (('.webm', '.mp4'), lambda b: b[:4] == b'\x1a\x45\xdf\xa3' or b[4:8] == b'ftyp', 40 * MB),
    'audio': (('.ogg',), lambda b: b[:4] == b'OggS', 15 * MB),
}
BACKGROUND_SIZE = (1600, 900)
# Every tree an apply-changeset run may touch; all are restored together on failure.
CHANGESET_TREES = ('docs/design/scene-fill', 'db/seed', 'renpy/phase3-year-runtime/game/data',
                   'renpy/phase3-year-runtime/game/images/backgrounds', 'renpy/phase3-year-runtime/game/images/portraits',
                   'renpy/phase3-year-runtime/game/audio', 'renpy/phase3-year-runtime/game/video',
                   'docs/design/voice/reports')
CHANGESET_FILES = ('docs/design/event-system/data/stage_ranges_prototype.csv',)


def bad(message):
    return CheckFailure('BAD_CHANGESET', message)


def validate_rights(rights, where):
    if not isinstance(rights, dict) or set(rights) != set(RIGHTS_KEYS):
        raise bad('권리 칸은 ' + ', '.join(RIGHTS_KEYS) + '만 있어야 합니다: ' + where)
    if any(not isinstance(rights[k], str) for k in RIGHTS_KEYS):
        raise bad('권리 칸 값은 글자여야 합니다: ' + where)
    if rights['rightsStatus'] not in RIGHTS_STATUS:
        raise CheckFailure('RIGHTS', '권리 상태는 unknown 또는 private_only만 됩니다(공개 허가는 이 도구에서 정하지 않습니다): ' + where)
    if rights['sourceKind'] not in SOURCE_KINDS:
        raise bad('출처 종류가 올바르지 않습니다: ' + where)
    if not rights['creator'].strip():
        raise bad('만든 사람을 적어 주세요: ' + where)


def validate_media(path, kind, where):
    extensions, magic, limit = MEDIA[kind]
    if path.suffix.lower() not in extensions:
        raise bad('파일 형식이 맞지 않습니다(' + '/'.join(extensions) + '): ' + where)
    size = path.stat().st_size
    if size > limit:
        raise CheckFailure('TOO_LARGE', '파일이 너무 큽니다(' + str(limit // MB) + 'MB 이하): ' + where)
    with path.open('rb') as fh:
        head = fh.read(16)
    if not magic(head):
        raise bad('파일 내용이 형식과 다릅니다: ' + where)
    if kind == 'background':
        from db.tools.yeardb.images import jpeg_size
        if jpeg_size(path) != BACKGROUND_SIZE:
            raise CheckFailure('MEDIA_SIZE', '배경은 1600x900 JPEG이어야 합니다: ' + where)
    if kind == 'portrait':
        from db.tools.yeardb.images import png_size
        width, height = png_size(path)
        if width > 816 or height > 1088:
            raise CheckFailure('MEDIA_SIZE', '초상은 816x1088 이하 PNG이어야 합니다: ' + where)


def validate_changeset(changeset, directory):
    """Static checks before any write: shape, op fields, enums, rights, upload files. Returns the ops."""
    if not isinstance(changeset, dict) or changeset.get('schema') != CHANGESET_SCHEMA:
        raise bad('변경 묶음 형식(schema)이 ' + CHANGESET_SCHEMA + '가 아닙니다.')
    extra = set(changeset) - {'schema', 'id', 'part', 'author', 'note', 'ops'}
    if extra:
        raise bad('알 수 없는 칸: ' + ', '.join(sorted(extra)))
    if not isinstance(changeset.get('id'), str) or not CHANGESET_ID.match(changeset['id']):
        raise bad('변경 묶음 ID 형식이 다릅니다(yyyymmddThhmmss-6자리).')
    if changeset.get('part') not in CHANGESET_PARTS:
        raise bad('파트가 올바르지 않습니다: ' + str(changeset.get('part')))
    for key, limit in (('author', 80), ('note', 2000)):
        if not isinstance(changeset.get(key), str) or len(changeset[key]) > limit:
            raise bad(key + '는 ' + str(limit) + '자 이하 글자여야 합니다.')
    if not changeset['author'].strip():
        raise bad('이름(author)을 적어 주세요.')
    ops = changeset.get('ops')
    if not isinstance(ops, list) or not ops or len(ops) > 500:
        raise bad('ops는 1~500개 연산 배열이어야 합니다.')
    used_files = set()
    card_ops_in = [isinstance(op, dict) and CHANGESET_OPS.get(op.get('op'), (0, 0, ''))[2] == 'cards' for op in ops]
    if any(card_ops_in) and not all(card_ops_in):
        raise bad('카드 변경(card.*)은 다른 변경과 한 묶음에 넣을 수 없습니다.')
    for index, op in enumerate(ops):
        where = 'ops[' + str(index) + ']'
        if not isinstance(op, dict) or op.get('op') not in CHANGESET_OPS:
            raise bad('지원하지 않는 연산입니다: ' + where + ' ' + str(op.get('op') if isinstance(op, dict) else op))
        required, optional, part = CHANGESET_OPS[op['op']]
        keys = set(op) - {'op'}
        if not required <= keys or keys - required - optional:
            raise bad(where + ' ' + op['op'] + '의 칸이 맞지 않습니다: 필요 ' + ', '.join(sorted(required)))
        if changeset['part'] != 'mixed' and part != changeset['part']:
            raise bad(where + ' ' + op['op'] + '은 ' + changeset['part'] + ' 묶음에 넣을 수 없습니다(mixed 사용).')
        name = op['op']
        if 'scene' in op and not isinstance(op['scene'], str):
            raise bad(where + ' scene은 장면 ID 글자여야 합니다.')
        if part == 'cards':
            from db.tools.collab import card_ops
            try:
                card_ops.validate_op(op, where)
            except card_ops.CardOpError as exc:
                raise bad(exc.message) from None
            continue
        if name.startswith('line.'):
            pointer_parts(op['path'])
            if name == 'line.set' and not isinstance(op['value'], str):
                raise bad(where + ' value는 글자여야 합니다.')
            if name == 'line.insert' and not (isinstance(op['speaker'], str) and isinstance(op['text'], str)):
                raise bad(where + ' speaker·text는 글자여야 합니다.')
            if name == 'line.voiceOff' and (not isinstance(op['codes'], list) or not all(isinstance(c, str) for c in op['codes'])):
                raise bad(where + ' codes는 코드 글자 목록이어야 합니다.')
        if name == 'scene.set':
            field = op['field']
            if not isinstance(field, str) or not (field in SCENE_FIELDS or re.fullmatch(r'slotRoles\.@[a-z]+', field)):
                raise bad(where + ' 바꿀 수 없는 장면 칸입니다: ' + str(field))
            if not isinstance(op['value'], str):
                raise bad(where + ' value는 글자여야 합니다.')
        if name in ('art.background', 'art.uploadBackground') and (not isinstance(op['id'], str) or not BACKGROUND_ID.match(op['id'])):
            raise bad(where + ' 배경 ID 형식이 다릅니다(bg.이름.이름).')
        if name == 'sound.upload':
            if not isinstance(op['id'], str) or not AUDIO_ID.match(op['id']):
                raise bad(where + ' 소리 ID 형식이 다릅니다(asset.audio.이름).')
            if op['kind'] not in AUDIO_KINDS:
                raise bad(where + ' 소리 종류는 bgm·ambience·sfx 중 하나입니다.')
        if name in ('art.uploadBackground', 'sound.upload') and (not isinstance(op['labelKo'], str) or not op['labelKo'].strip()):
            raise bad(where + ' 이름(labelKo)을 적어 주세요.')
        if name == 'art.portrait' and op['castID'] not in CAST_NAMES:
            raise bad(where + ' 알 수 없는 배역입니다: ' + str(op['castID']))
        if name == 'art.video':
            if op['file'] is not None and (op.get('mode') not in VIDEO_MODES or 'rights' not in op):
                raise bad(where + ' 영상에는 mode(background|cutin)와 권리 칸이 필요합니다.')
            if op['file'] is None and op.get('rights') is not None:
                raise bad(where + ' 영상 지우기에는 권리 칸을 넣지 않습니다(null).')
        if name == 'sound.scene':
            for key in ('bgm', 'ambience'):
                if key in op and not isinstance(op[key], str):
                    raise bad(where + ' ' + key + '는 글자여야 합니다.')
            if 'bgm' in op and op['bgm'] == 'none':
                raise bad(where + ' 배경음악 끄기는 stop입니다.')
            if 'ambience' in op and op['ambience'] in ('keep', 'stop'):
                raise bad(where + ' 환경음 끄기는 none입니다.')
            if 'volume' in op and (isinstance(op['volume'], bool) or not isinstance(op['volume'], (int, float)) or not 0 <= op['volume'] <= 1):
                raise CheckFailure('VOLUME', where + ' 음량은 0부터 1까지입니다.')
        if 'rights' in op and not (name == 'art.video' and op['file'] is None):
            validate_rights(op['rights'], where)
        if 'file' in op and op['file'] is not None:
            if not isinstance(op['file'], str) or not UPLOAD_PATH.match(op['file']):
                raise bad(where + ' 파일 경로는 uploads/<이름>이어야 합니다.')
            if op['file'] in used_files:
                raise bad(where + ' 같은 파일을 두 번 쓸 수 없습니다: ' + op['file'])
            used_files.add(op['file'])
            path = Path(directory) / op['file']
            if not path.is_file() or path.is_symlink():
                raise bad(where + ' 올린 파일이 없습니다: ' + op['file'])
            kind = {'art.uploadBackground': 'background', 'art.portrait': 'portrait', 'art.video': 'video',
                    'sound.upload': 'audio'}[name]
            validate_media(path, kind, where + ' ' + op['file'])
        elif name in ('art.uploadBackground', 'art.portrait', 'sound.upload'):
            raise bad(where + ' 올린 파일(file)이 필요합니다.')
    return ops


def seed_path(name):
    return ROOT / 'db/seed' / (name + '.jsonl')


def seed_rows(name):
    return [json.loads(line) for line in seed_path(name).read_text(encoding='utf-8').splitlines() if line.strip()]


def seed_save(name, rows, key):
    text = ''.join(json.dumps(r, ensure_ascii=False, separators=(',', ':')) + '\n' for r in sorted(rows, key=key))
    seed_path(name).write_text(text, encoding='utf-8')


def file_digest(path):
    data = Path(path).read_bytes()
    return hashlib.sha256(data).hexdigest(), len(data)


def revision_row(asset_id, revision, path, source, rights, changeset, width=None, height=None, extra=None, reason=None):
    sha, size = file_digest(source)
    generator = {'collab': {'changesetID': changeset['id'], 'author': changeset['author'],
                            'licenseProof': rights['licenseProof'], 'attribution': rights['attribution']}}
    generator.update(extra or {})
    return {'asset_id': asset_id, 'revision': revision, 'path': path, 'path_root': 'game', 'sha256': sha, 'bytes': size,
            'width': width, 'height': height, 'source_kind': rights['sourceKind'],
            'source_ref': 'collab upload ' + changeset['id'], 'creator': rights['creator'], 'generator_json': generator,
            'license_terms': rights['licenseTerms'] or None, 'rights_status': rights['rightsStatus'], 'derived_from': None,
            'replaced_reason': reason, 'created_at': datetime.datetime.now(datetime.timezone.utc).date().isoformat()}


def scene_set(scene_id, field, value):
    """Planning field of one scene in scenes.json (situation, mood, clock, weather, time of day, spot, slot role)."""
    scene_context(scene_id)
    target = scene_file(scene_id)
    data = read(target)
    scene = next(s for e in data['events'] for s in e['scenes'] if s['sceneID'] == scene_id)
    value = value.strip()
    if field in ('situationKo', 'moodKo', 'spot'):
        if not value or len(value) > 400:
            raise CheckFailure('SCENE_FIELD', '빈칸이거나 너무 깁니다(400자 이하): ' + field)
    if field == 'clock' and not CLOCK.match(value):
        raise CheckFailure('SCENE_FIELD', '시각은 HH:MM(00:00~23:59)입니다: ' + value)
    if field in ('weather', 'timeOfDay') and value not in data['enums'][field]:
        raise CheckFailure('SCENE_FIELD', field + ' 값은 ' + ', '.join(data['enums'][field]) + ' 중 하나입니다.')
    if field.startswith('slotRoles.'):
        slot = field.split('.', 1)[1]
        if slot not in scene['present']:
            raise CheckFailure('SCENE_FIELD', '이 장면에 없는 자리입니다: ' + slot)
        if not value or len(value) > 400:
            raise CheckFailure('SCENE_FIELD', '자리 역할이 빈칸이거나 너무 깁니다.')
        scene.setdefault('slotRoles', {})[slot] = value
    elif field == 'spot':
        scene['location']['spot'] = value
    else:
        scene[field] = value
    write_like(target, data)
    return target


def background_upload(scene_id, bg_id, label, source, rights, changeset):
    """New background: game copy, registry entry, seed scene/asset rows, then use it in the scene."""
    scene_context(scene_id)
    registry_path = DIR / 'backgrounds.json'
    registry = read(registry_path)
    if bg_id in {b['backgroundID'] for b in registry['backgrounds']}:
        raise CheckFailure('BACKGROUND_EXISTS', '이미 있는 배경 ID입니다: ' + bg_id)
    dest = ROOT / 'renpy/phase3-year-runtime/game/images/backgrounds' / (bg_id + '.jpg')
    if dest.exists():
        raise CheckFailure('BACKGROUND_EXISTS', '같은 이름의 배경 파일이 있습니다: ' + dest.name)
    shutil.copyfile(source, dest)
    sha, size = file_digest(dest)
    width, height = BACKGROUND_SIZE
    asset_id = 'asset.scene.' + bg_id
    rel = 'images/backgrounds/' + dest.name
    registry['backgrounds'].append({
        'backgroundID': bg_id, 'labelKo': label.strip(), 'file': None, 'source': 'collab upload',
        'changesetID': changeset['id'], 'author': changeset['author'],
        'sha256': sha, 'bytes': size, 'width': width, 'height': height, 'rights': dict(rights),
        'gameCopy': {'path': 'renpy/phase3-year-runtime/game/' + rel, 'sha256': sha, 'bytes': size,
                     'width': width, 'height': height, 'sourceSha256': sha, 'assetID': asset_id}})
    write_like(registry_path, registry)
    assets = seed_rows('asset')
    assets.append({'asset_id': asset_id, 'kind': 'background', 'member_id': None, 'current_revision': 1, 'contains_text': 0})
    seed_save('asset', assets, lambda r: r['asset_id'])
    revisions = seed_rows('asset_revision')
    revisions.append(revision_row(asset_id, 1, rel, dest, rights, changeset, width, height,
                                  {'registry': 'docs/design/scene-fill/backgrounds.json', 'labelKo': label.strip()}))
    seed_save('asset_revision', revisions, lambda r: (r['asset_id'], r['revision']))
    rows = seed_rows('scene')
    rows.append({'scene_id': bg_id, 'asset_id': asset_id, 'sort_order': max([r['sort_order'] for r in rows] + [-1]) + 1})
    seed_save('scene', rows, lambda r: r['scene_id'])
    art_set(scene_id, bg_id)
    return dest


def video_set(scene_id, source, mode, rights):
    """Scene video (background loop or one-time cut-in) at game/video/<scene>.<ext>; None removes it."""
    scene_context(scene_id)
    target = DIR / 'art.json'
    data = read(target)
    entry = data['scenes'].setdefault(scene_id, {})
    game = ROOT / 'renpy/phase3-year-runtime/game'
    old = entry.pop('video', None)
    if old:
        old_file = game / old['path']
        if old_file.is_file():
            old_file.unlink()
    if source is not None:
        dest = game / 'video' / (scene_id + Path(source).suffix.lower())
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
        sha, size = file_digest(dest)
        entry['video'] = {'path': 'video/' + dest.name, 'mode': mode, 'sha256': sha, 'bytes': size, 'rights': dict(rights)}
    write(target, data)
    return target


def portrait_upload(cast_id, source, rights, changeset):
    """New revision of the cast's current member portrait game copy (actor canvas size)."""
    member = None
    for row in sorted(seed_rows('cast_member_assignment'), key=lambda r: r['seq']):
        if row['cast_id'] == cast_id and row.get('status') == 'approved':
            member = row['member_id']
    if member is None:
        raise CheckFailure('CAST_UNKNOWN', '배역의 승인된 멤버가 없습니다: ' + cast_id)
    from db.tools.yeardb.images import png_size
    width, height = png_size(source)
    asset_id = 'asset.member.' + member + '.portrait'
    layouts = seed_rows('actor_layout')
    for layout in layouts:
        if layout['base_asset_id'] == asset_id and list(layout['canvas_json']) != [width, height]:
            raise CheckFailure('MEDIA_SIZE', '초상 크기가 배우 캔버스 ' + 'x'.join(map(str, layout['canvas_json'])) + '와 다릅니다.')
    assets = seed_rows('asset')
    asset = next((a for a in assets if a['asset_id'] == asset_id), None)
    if asset is None:
        raise CheckFailure('ASSET_UNKNOWN', '초상 자산이 없습니다: ' + asset_id)
    rel = 'images/portraits/' + member + '-portrait.png'
    dest = ROOT / 'renpy/phase3-year-runtime/game' / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, dest)
    revision = asset['current_revision'] + 1
    revisions = seed_rows('asset_revision')
    revisions.append(revision_row(asset_id, revision, rel, dest, rights, changeset, width, height,
                                  reason='collab upload ' + changeset['id']))
    seed_save('asset_revision', revisions, lambda r: (r['asset_id'], r['revision']))
    asset['current_revision'] = revision
    seed_save('asset', assets, lambda r: r['asset_id'])
    for layout in layouts:
        if layout['base_asset_id'] == asset_id:
            layout['base_revision'] = revision
    seed_save('actor_layout', layouts, lambda r: r['actor_id'])
    return dest


def sound_upload(audio_id, kind, label, source, rights, changeset):
    """New audio asset: game/audio/<id suffix>.ogg plus seed asset/asset_revision rows (kind audio)."""
    assets = seed_rows('asset')
    if audio_id in {a['asset_id'] for a in assets}:
        raise CheckFailure('AUDIO_EXISTS', '이미 있는 소리 ID입니다: ' + audio_id)
    rel = 'audio/' + audio_id[len('asset.audio.'):] + '.ogg'
    dest = ROOT / 'renpy/phase3-year-runtime/game' / rel
    if dest.exists():
        raise CheckFailure('AUDIO_EXISTS', '같은 이름의 소리 파일이 있습니다: ' + rel)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, dest)
    assets.append({'asset_id': audio_id, 'kind': 'audio', 'member_id': None, 'current_revision': 1, 'contains_text': 0})
    seed_save('asset', assets, lambda r: r['asset_id'])
    revisions = seed_rows('asset_revision')
    revisions.append(revision_row(audio_id, 1, rel, dest, rights, changeset,
                                  extra={'labelKo': label.strip(), 'audioKind': kind}))
    seed_save('asset_revision', revisions, lambda r: (r['asset_id'], r['revision']))
    return dest


def check_art_media():
    """art.json: only background/video per scene; every video file exists with its recorded sha256 and rights."""
    data = read(DIR / 'art.json')
    game = ROOT / 'renpy/phase3-year-runtime/game'
    for sid, row in data['scenes'].items():
        scene_context(sid)
        if not isinstance(row, dict) or set(row) - {'background', 'video'}:
            raise CheckFailure('ART_SHAPE', '장면 그림에는 background·video만 넣을 수 있습니다: ' + sid)
        video = row.get('video')
        if video is None:
            continue
        if not isinstance(video, dict) or set(video) != {'path', 'mode', 'sha256', 'bytes', 'rights'}:
            raise CheckFailure('ART_SHAPE', '장면 영상 형식이 다릅니다: ' + sid)
        if video['mode'] not in VIDEO_MODES or not re.fullmatch(r'video/[A-Za-z0-9._-]+\.(webm|mp4)', video['path']):
            raise CheckFailure('ART_SHAPE', '장면 영상 경로나 방식이 다릅니다: ' + sid)
        validate_rights(video['rights'], sid)
        path = game / video['path']
        if not path.is_file() or file_digest(path)[0] != video['sha256']:
            raise CheckFailure('VIDEO_FILE', '장면 영상 파일이 없거나 바뀌었습니다: ' + video['path'])


def changeset_snapshot():
    return ({path: snapshot_tree(ROOT / path) for path in CHANGESET_TREES},
            {path: (ROOT / path).read_bytes() if (ROOT / path).exists() else None for path in CHANGESET_FILES})


def changeset_restore(snapshot):
    trees, files = snapshot
    for path, tree in trees.items():
        restore_tree(ROOT / path, tree)
    for path, content in files.items():
        target = ROOT / path
        if content is None:
            if target.exists(): target.unlink()
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)


def line_patch(op):
    return {'line.set': {'op': 'set', 'path': op['path'], 'value': op.get('value')},
            'line.insert': {'op': 'insert', 'path': op['path'], 'speaker': op.get('speaker'), 'text': op.get('text')},
            'line.delete': {'op': 'delete', 'path': op['path']},
            'line.voiceOff': {'op': 'voiceOff', 'path': op['path'], 'codes': op.get('codes')}}[op['op']]


def apply_changeset_ops(changeset, ops, directory):
    """Apply validated ops strictly in array order; each JSON pointer refers to the state after the earlier ops.

    A run of consecutive line ops on the same scene is applied as one patch (still in order) and validated
    once, so an intermediate state (for example a speaker change before the text change) is not checked alone.
    """
    directory = Path(directory)
    line_scenes = set()
    index = 0
    while index < len(ops):
        op = ops[index]
        name = op['op']
        try:
            if name.startswith('line.'):
                end = index
                while end < len(ops) and ops[end]['op'].startswith('line.') and ops[end]['scene'] == op['scene']:
                    end += 1
                writing_ops(op['scene'], [line_patch(item) for item in ops[index:end]])
                line_scenes.add(op['scene'])
                index = end
                continue
            elif name == 'scene.set':
                scene_set(op['scene'], op['field'], op['value'])
            elif name == 'art.background':
                art_set(op['scene'], op['id'])
            elif name == 'art.uploadBackground':
                background_upload(op['scene'], op['id'], op['labelKo'], directory / op['file'], op['rights'], changeset)
            elif name == 'art.video':
                video_set(op['scene'], None if op['file'] is None else directory / op['file'], op.get('mode'), op.get('rights'))
            elif name == 'art.portrait':
                portrait_upload(op['castID'], directory / op['file'], op['rights'], changeset)
            elif name == 'sound.scene':
                sound_set(op['scene'], op.get('bgm'), op.get('ambience'), op.get('volume'))
            elif name == 'sound.upload':
                sound_upload(op['id'], op['kind'], op['labelKo'], directory / op['file'], op['rights'], changeset)
        except CheckFailure as exc:
            raise CheckFailure(exc.code, 'ops[' + str(index) + '] ' + name + ': ' + exc.message) from exc
        index += 1
    return sorted(line_scenes)


def apply_changeset(directory, step_runner=None):
    """collab apply-changeset: validate everything, apply, check, sync. Any failure restores every touched file."""
    directory = Path(directory)
    timings = {}
    try:
        changeset = read(directory / 'changeset.json')
    except (OSError, json.JSONDecodeError) as exc:
        raise bad('changeset.json을 읽을 수 없습니다: ' + str(exc)) from exc
    if isinstance(changeset, dict) and isinstance(changeset.get('ops'), list) and any(
            isinstance(op, dict) and op.get('op') == 'line.voiceException' for op in changeset['ops']):
        from db.tools.collab.pull import convert
        batch = str(__import__('uuid').uuid4())
        first_scene = next((op.get('scene') for op in changeset['ops'] if op.get('scene')), None)
        if first_scene is None:
            raise bad('작가 예외의 장면이 없습니다.')
        rows = [{'id': i, 'batch_id': batch, 'chapter': first_scene.rsplit('.',1)[0],
                 'scene_id': op.get('scene',first_scene), 'op': op.get('op'), 'new_value': op,
                 'author': changeset.get('author'), 'note': changeset.get('note')}
                for i, op in enumerate(changeset['ops'])]
        converted, _ = convert(rows)
        changeset['ops'] = converted['ops']
    t = time.monotonic()
    ops = validate_changeset(changeset, directory)
    timings['validate'] = round((time.monotonic() - t) * 1000)
    if {CHANGESET_OPS[op['op']][2] for op in ops} == {'cards'}:
        return apply_card_changeset(changeset, ops, timings)
    snapshot = changeset_snapshot()
    try:
        t = time.monotonic()
        line_scenes = apply_changeset_ops(changeset, ops, directory)
        timings['write'] = round((time.monotonic() - t) * 1000)
        t = time.monotonic()
        parts = {CHANGESET_OPS[op['op']][2] for op in ops}
        messages = []
        if 'writing' in parts: messages += check('writing', scene_ids=line_scenes)
        if 'art' in parts: messages += check('art')
        if 'sound' in parts: messages += check('sound')
        if 'planning' in parts: messages += check('planning')
        timings['check'] = round((time.monotonic() - t) * 1000)
        t = time.monotonic()
        sync(step_runner)
        timings['sync'] = round((time.monotonic() - t) * 1000)
    except BaseException as exc:
        changeset_restore(snapshot)
        if isinstance(exc, CheckFailure):
            exc.timings = timings
        raise
    return {'changeset': changeset['id'], 'part': changeset['part'], 'author': changeset['author'],
            'applied': len(ops), 'messages': messages or ['변경 묶음을 반영했습니다.'], 'timingsMs': timings}


def apply_card_changeset(changeset, ops, timings, ctx=None, **hooks):
    """A `cards` changeset (offline route): the developer running apply-changeset accepts it, so the ops go into the
    card queue and the promote job as `collab pull --accept-cards` would. No repository file other than the card seed
    tables (through the promote job) is written."""
    from db.tools.collab import card_ops
    t = time.monotonic()
    rows = [{'id': index, 'batch_id': changeset['id'], 'scene_id': op['scene'], 'op': op['op'], 'new_value': op,
             'author': changeset['author'], 'note': changeset['note']} for index, op in enumerate(ops)]
    outcome, promoted = card_ops.apply_rows(ctx, rows, accept=True, **hooks)
    timings['write'] = round((time.monotonic() - t) * 1000)
    failed = [o['message'] for o in outcome if not o['ok']]
    if failed:
        exc = CheckFailure('CARD_OPS', '; '.join(failed))
        exc.timings = timings
        raise exc
    return {'changeset': changeset['id'], 'part': 'cards', 'author': changeset['author'], 'applied': len(ops),
            'cards': outcome, 'promote': promoted,
            'messages': [o['message'] for o in outcome] + ([] if not promoted or promoted.get('ok') else
                                                            [promoted.get('message', ''), promoted.get('confirm', '')]),
            'timingsMs': timings}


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
    q = sub.add_parser('apply-changeset'); q.add_argument('--dir', required=True)
    q = sub.add_parser('site'); q.add_argument('--out', required=True)
    q.add_argument('--review-queue', help='review queue JSON from `agentq gate export` (manuscript review gate page)')
    q.add_argument('--card-queue', help='card queue JSON from `collab card-export` (event and option card blocks)')
    q.add_argument('--allow-empty-config', action='store_true',
                   help='local preview/tests only: write an empty Supabase config instead of failing with SITE_CONFIG_EMPTY '
                        '(a deploy build must never use it)')
    q = sub.add_parser('config-check', help='read a config.js on stdin (the live one in deploy.sh); exit 1 if it is empty')
    q = sub.add_parser('guard'); q.add_argument('--dir', required=True)
    q = sub.add_parser('chapters', help='the change-store chapter rule generated from the event table (chapters.py)')
    chapter_actions = q.add_subparsers(dest='action', required=True)
    c = chapter_actions.add_parser('check', help='offline rule check; --remote also reads the deployed lookup and reports drift')
    c.add_argument('--remote', action='store_true', help='read public.collab_chapters through the service key (read only)')
    chapter_actions.add_parser('sql', help='print the idempotent upsert of the current event table')
    c = chapter_actions.add_parser('sync', help='upsert missing/changed chapters; a dry run unless --apply (a remote write)')
    c.add_argument('--apply', action='store_true')
    q = sub.add_parser('pull')
    q.add_argument('--since'); q.add_argument('--chapter'); q.add_argument('--batch')
    q.add_argument('--dry-run', action='store_true'); q.add_argument('--no-apply', action='store_true')
    q.add_argument('--branch', action='store_true'); q.add_argument('--pr', action='store_true')
    q.add_argument('--reject-failed', action='store_true')
    q.add_argument('--accept-reviews', action='store_true',
                   help='apply pulled manuscript review decisions (pass/reject/edit-pass) and promote passes; '
                        'without it they are listed and stay new')
    q.add_argument('--accept-cards', action='store_true',
                   help='apply pulled card edits and decisions (card.set, card.decision) to the card queue and run the '
                        'card promote job for approved cards; without it they are listed and stay new')
    q = sub.add_parser('card-export', help='write the card queue (agent.db card_candidate, read-only) for `site --card-queue`')
    q.add_argument('--out', required=True)
    q.add_argument('--agent-db', help='agent queue database (default: MIYEONSI_AGENT_DB or the agentq default)')
    return p


def main(argv=None):
    started = time.monotonic()
    timings = {}
    try:
        args = parser().parse_args(argv)
        result = {}
        if args.command == 'list': result = list_data()
        elif args.command == 'sync': sync()
        elif args.command == 'apply-changeset':
            result = apply_changeset(args.dir)
            timings.update(result.pop('timingsMs'))
        elif args.command == 'site':
            from db.tools.collab import site
            result = site.build(Path(args.out), Path(args.review_queue) if args.review_queue else None,
                                allow_empty_config=args.allow_empty_config,
                                card_queue=Path(args.card_queue) if args.card_queue else None)
        elif args.command == 'card-export':
            from db.tools.collab import site_cards
            result = site_cards.write_export(Path(args.agent_db) if args.agent_db else site_cards.default_agent_db(),
                                             Path(args.out))
        elif args.command == 'config-check':
            from db.tools.collab import site
            problems = site.config_js_problems(sys.stdin.read())
            print(json.dumps({'ok': not problems, 'codes': ['SITE_CONFIG_EMPTY'] if problems else [], 'messages': problems},
                             ensure_ascii=False))
            return 1 if problems else 0
        elif args.command == 'guard':
            from db.tools.collab.site_guard import guard
            result = guard(args.dir)
            print(json.dumps(result, ensure_ascii=False))
            for item in result['files']:
                print(f"{item['bytes']:>10}  {item['path']}", file=sys.stderr)
            return 0 if result['ok'] else 1
        elif args.command == 'chapters':
            from db.tools.collab import chapters
            if args.action == 'sql':
                print(chapters.render_upsert_sql(chapters.expected_rows()), end='')
                return 0
            result = chapters.check(args.remote) if args.action == 'check' else chapters.sync(apply=args.apply)
            if args.action == 'check' and not result['ok']:
                print(json.dumps(result, ensure_ascii=False))
                return 1
        elif args.command == 'pull':
            from db.tools.collab import pull
            result = pull.run(args)
            if not result['ok']:
                print(json.dumps(result, ensure_ascii=False))
                return 1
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
        timings.update(getattr(exc, 'timings', {}))
        print(json.dumps({'ok': False, 'codes': [exc.code], 'messages': [exc.message], 'timingsMs': timings}, ensure_ascii=False))
        return 2 if exc.code == 'USAGE' else 1
    except Exception as exc:
        print(json.dumps({'ok': False, 'codes': ['INTERNAL'], 'messages': ['내부 오류: ' + str(exc)], 'timingsMs': timings}, ensure_ascii=False))
        return 2


if __name__ == '__main__':
    sys.exit(main())

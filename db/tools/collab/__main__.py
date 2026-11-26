"""JSON-only CLI for scene-fill editing and the Ren'Py preview."""
import argparse
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time

from db.tools.eventsys import scenes, ranges, scene_seed
from db.tools.eventsys.model import ROOT
from db.tools.voice import scene_report

DIR = ROOT / 'docs/design/scene-fill'
GAME = ROOT / 'renpy/phase3-year-runtime'
GENERATED_DIRS = ('db/seed/',)
GENERATED_FILES = ('docs/design/voice/reports/scene-fill-draft.md',
             'docs/design/voice/reports/scene-fill-draft.json',
             'docs/design/event-system/data/stage_ranges_prototype.csv',
             'renpy/phase3-year-runtime/game/data/year.json',
             'renpy/phase3-year-runtime/game/data/saeyan_actor.json',
             'renpy/phase3-year-runtime/game/data/lua_actor.json',
             'renpy/phase3-year-runtime/game/data/natsu_actor.json',
             'renpy/phase3-year-runtime/game/data/actors.json')
SPEAKERS = {'narrator', 'player', 'naingi', 'saeyan', 'lua', 'natsu', 'intruder'}
HEROINE = {'saeyan', 'lua', 'natsu'}
TOKEN = re.compile(r'\{(cast|slot):([^{}|]+)(?:\|[^{}]+)?\}')
ANY_TOKEN = re.compile(r'\{(?:cast|slot):[^{}]*\}')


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
                          'lines': lines[sid],
                          'focusGroups': [{'castID': cid, 'lines': rows} for cid, rows in lines[sid].get('linesByFocus', {}).items()],
                          'conclusionGroups': [{'castID': cid, **row} for cid, row in lines[sid].get('conclusions', {}).items()]})
    return {'scenes': items, 'backgrounds': [{'backgroundID': b['backgroundID'],
                                             'labelKo': b.get('labelKo', b['backgroundID']),
                                             'path': b['gameCopy']['path']} for b in registry['backgrounds']],
            'audioAssets': audio_assets(), 'allowedSpeakers': sorted(SPEAKERS)}


def validate_lines(candidate, old, present):
    if not isinstance(candidate, dict) or candidate.get('sceneID') != old['sceneID']:
        raise CheckFailure('LINE_SHAPE', '장면 ID나 원고 형식이 다릅니다.')
    if set(candidate) != set(old):
        raise CheckFailure('LINE_SHAPE', '원고의 칸 구성이 바뀌었습니다.')
    if [o.get('key') for o in candidate.get('options', [])] != [o.get('key') for o in old.get('options', [])]:
        raise CheckFailure('OPTION_KEYS', '선택지 열쇠와 순서를 바꿀 수 없습니다.')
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


def sync(step_runner=None):
    paths = [ROOT / 'renpy/phase3-year-runtime/game/data/year.json', *sorted((ROOT / 'db/seed').glob('*.jsonl'))]
    before = {p: p.read_bytes() if p.exists() else None for p in paths}
    def command(name, args):
        result = subprocess.run(args, cwd=ROOT, capture_output=True, text=True)
        if result.returncode: raise CheckFailure('SYNC_' + name.upper(), name + ' 실패: ' + (result.stdout + result.stderr)[-1500:])
    runner = step_runner or command
    try:
        runner('seed-scenes', [sys.executable, '-m', 'db.tools.eventsys', 'seed-scenes'])
        runner('scene-report', [sys.executable, '-m', 'db.tools.voice', 'scene-report'])
        stale = subprocess.run([sys.executable, '-m', 'db.tools.eventsys', 'ranges', '--check'], cwd=ROOT, capture_output=True)
        if stale.returncode: runner('ranges', [sys.executable, '-m', 'db.tools.eventsys', 'ranges'])
        runner('export', [sys.executable, 'db/tools/yeardb.py', 'export'])
        runner('yeardb-check', [sys.executable, 'db/tools/yeardb.py', 'check'])
        runner('save-check', [sys.executable, 'renpy/phase3-year-runtime/scripts/save_compat.py', 'check'])
    except Exception:
        for path, content in before.items():
            if content is None:
                if path.exists(): path.unlink()
            else: path.write_bytes(content)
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
            os.kill(pid, signal.SIGTERM)
            deadline = time.monotonic() + 2
            while time.monotonic() < deadline:
                try: os.kill(pid, 0)
                except ProcessLookupError: break
                time.sleep(.05)
            else: os.kill(pid, signal.SIGKILL)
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
    q = sub.add_parser('check'); q.add_argument('--part', choices=('writing','art','sound'), required=True); q.add_argument('--scene'); q.add_argument('--guard', action='store_true')
    q = sub.add_parser('apply'); q.add_argument('--part', choices=('writing','art','sound'), required=True); q.add_argument('--scene', required=True); q.add_argument('--file'); q.add_argument('--bg'); q.add_argument('--bgm'); q.add_argument('--ambience'); q.add_argument('--volume', type=float); q.add_argument('--no-play', action='store_true')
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
            if part == 'writing': writing_apply(args.scene, args.file)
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

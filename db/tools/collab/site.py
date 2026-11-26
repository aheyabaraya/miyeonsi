"""collab site: assemble the deployable web collaboration folder (contract collab.site.v1).

Reads only seed-side sources: db/seed, docs/design/scene-fill, db/voice, and the stage-range CSV that
`collab sync` keeps current (docs/design/event-system/data/stage_ranges_prototype.csv). It never opens
renpy/phase3-year-runtime/game/data (the exported game data); media are copied from their game copies.

    python3 -m db.tools.collab site --out build/collab-site [--game]

Output: data/site.json, assets/<path under game/>, py/ (voice checker for Pyodide), the UI files of
tools/collab-web (including api/ and vercel.json; the output folder is the Vercel project root), and with --game the Ren'Py web build in game/.
"""
import csv
import datetime
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

from db.tools.collab.common import CAST_NAMES, CheckFailure, text_rows
from db.tools.eventsys.model import ROOT

SCHEMA = 'collab.site.v1'
GAME_DIR = 'renpy/phase3-year-runtime'
SCENE_DIR = 'docs/design/scene-fill'
RANGE_CSV = 'docs/design/event-system/data/stage_ranges_prototype.csv'
WEB_DIR = 'tools/collab-web'
UI_FILES = ('index.html', 'app.js', 'graph.js', 'editors.js', 'voice.js', 'styles.css')
SLOT_CAST = {'@main': 'cast.01', '@a': 'cast.04', '@b': 'cast.08'}
HEROINES = ('cast.01', 'cast.04', 'cast.08')
MONTH_PREFIX = {'ev.2024-03.opening': ('m03', 'p3.cal.2024-03-29'), 'ev.2024-05.festival': ('m05', 'p3.cal.2024-05-24'),
                'ev.2024-07.summer': ('m07', 'p3.cal.2024-07-19'), 'ev.2024-10.exam': ('m10', 'p3.cal.2024-10-24')}
# Month table used by the voice report when a scene has no calculator range (scene_report.STAGE_RANGE).
STAGE_APPROX = {'2024-03': [0, 20, 40, 60, 80], '2024-05': [20, 40, 60, 80], '2024-07': [40, 60, 80], '2024-10': [60, 80]}
WEEKDAY = '월화수목금토일'
DEFAULT_SDK = '/Users/yuminseog/tooling/renpy-8.5.3-sdkarm'
MARKER = '.collab-site'


def _json(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))


def _seed(name):
    return [json.loads(line) for line in (ROOT / 'db/seed' / (name + '.jsonl')).read_text(encoding='utf-8').splitlines()
            if line.strip()]


def game_event_id(event_id, scene):
    prefix = MONTH_PREFIX[event_id][0]
    suffix = 'entry' if scene['kind'] == 'entry' else 'end' if scene['kind'] == 'ending' else scene['sceneID'].split('.')[1]
    return 'p3.common.' + prefix + '.' + suffix


def stage_ranges():
    """{game event: [{castID, min, max, stages, speechTiers}]} from the committed range CSV."""
    out = {}
    with (ROOT / RANGE_CSV).open(encoding='utf-8-sig', newline='') as stream:
        for row in csv.DictReader(stream):
            out.setdefault(row['game_event_id'], []).append({
                'castID': row['game_cast_id'], 'min': int(row['min_affection']), 'max': int(row['max_affection']),
                'stages': [int(x) for x in row['stages'].split(';') if x != ''],
                'speechTiers': [x for x in row['speech_tiers'].split(';') if x]})
    return out


def current_revisions():
    assets = {r['asset_id']: r for r in _seed('asset')}
    return assets, {r['asset_id']: r for r in _seed('asset_revision')
                    if r['asset_id'] in assets and r['revision'] == assets[r['asset_id']]['current_revision']}


def game_asset(rel):
    """Site path of a file under game/ (same relative path under assets/)."""
    return 'assets/' + rel


def cast_rows():
    members = {r['member_id']: r for r in _seed('member')}
    member_of = {}
    for row in sorted(_seed('cast_member_assignment'), key=lambda r: r['seq']):
        if row.get('status') == 'approved':
            member_of[row['cast_id']] = row['member_id']
    _, revisions = current_revisions()
    profiles = ROOT / 'db/voice/profiles'
    casts = []
    for cast in sorted(_seed('cast'), key=lambda r: r['display_order']):
        cid = cast['cast_id']
        member = member_of.get(cid)
        portrait = revisions.get('asset.member.' + str(member) + '.portrait')
        own = 'cast.' + cid + '.voice.json'
        casts.append({'castID': cid, 'nameKo': CAST_NAMES.get(cid, cid), 'mbti': cast['role_mbti'], 'memberID': member,
                      'speakerID': cast['speaker_id'], 'relation': cast.get('relation'),
                      'portrait': game_asset(portrait['path']) if portrait and portrait['path_root'] == 'game' else None,
                      'voiceProfile': own if (profiles / own).is_file() else 'type.' + cast['role_mbti'] + '.voice.json',
                      'nameColor': (members.get(member) or {}).get('name_color')})
    return casts


def speaker_rows(casts):
    by_speaker = {c['speakerID']: c for c in casts}
    out = []
    for row in sorted(_seed('speaker'), key=lambda r: r['sort_order']):
        cast = by_speaker.get(row['speaker_id'])
        out.append({'id': row['speaker_id'], 'nameKo': row['name'] or '서술',
                    'castID': cast['castID'] if cast else None,
                    'color': row.get('name_color') or (cast or {}).get('nameColor') or '#7896d7'})
    return out


def audio_rows():
    assets, revisions = current_revisions()
    out = []
    for asset_id, asset in sorted(assets.items()):
        if asset['kind'] != 'audio' or asset_id not in revisions:
            continue
        rev = revisions[asset_id]
        generator = rev.get('generator_json') or {}
        out.append({'id': asset_id, 'labelKo': generator.get('labelKo') or asset_id.split('.', 2)[-1],
                    'path': game_asset(rev['path']), 'kind': generator.get('audioKind') or 'bgm',
                    'rightsStatus': rev['rights_status']})
    return out


def scene_audio(sound):
    bgm = sound.get('bgm', 'keep')
    ambience = sound.get('ambience')
    volume = next((sound[k]['volume'] for k in ('bgm', 'ambience') if isinstance(sound.get(k), dict) and 'volume' in sound[k]), None)
    return {'bgm': 'keep' if bgm == 'keep' else 'stop' if bgm is None else bgm['audioID'],
            'ambience': ambience['audioID'] if isinstance(ambience, dict) else None,
            'volume': volume}


def first_meeting_order():
    from db.tools.voice import scene_report
    meetings, order = scene_report.first_meetings()
    return meetings, order


def site_data(game_preview=False):
    scenes_doc = _json(SCENE_DIR + '/scenes.json')
    registry = _json(SCENE_DIR + '/backgrounds.json')
    art = _json(SCENE_DIR + '/art.json')['scenes']
    audio = _json(SCENE_DIR + '/audio.json')['scenes']
    ranges = stage_ranges()
    casts = cast_rows()
    cast_by_id = {c['castID']: c for c in casts}
    meetings, order = first_meeting_order()
    bg_by_id = {b['backgroundID']: b for b in registry['backgrounds']}

    # ---------------------------------------------------------------- scenes
    scenes = {}
    scene_bg_use = {}
    for event in scenes_doc['events']:
        lines_doc = _json(SCENE_DIR + '/lines/' + event['eventID'] + '.json')
        lines = {s['sceneID']: s for s in lines_doc['scenes']}
        for scene in event['scenes']:
            sid = scene['sceneID']
            gid = game_event_id(event['eventID'], scene)
            date = scene.get('date', event['date'])
            month = date[:7]
            channel = scene.get('dialogueChannel', 'spoken')
            bg_id = (art.get(sid) or {}).get('background')
            scene_bg_use.setdefault(bg_id, scene)
            video = (art.get(sid) or {}).get('video')
            present_casts = [SLOT_CAST[s] for s in scene['present'] if s in SLOT_CAST]
            voice_casts = list(HEROINES) if '@focus' in scene['present'] else present_casts
            event_ranges = {r['castID']: r for r in ranges.get(gid, [])}
            voice_ctx = {}
            for cid in voice_casts:
                cast = cast_by_id[cid]
                meet = meetings.get(cid)
                before = bool(meet) and order.get(gid, ('9999', 0)) <= order.get(meet['last'], ('0000', 0))
                rng = event_ranges.get(cid)
                voice_ctx[cid] = {'profile': cast['voiceProfile'], 'relation': cast['relation'] or 'peer', 'month': month,
                                  'channel': channel, 'beforeFirstMeeting': before, 'roleMBTI': cast['mbti'],
                                  'mbti': cast['mbti'],
                                  # Speech tier the scene's lines were written in (lines file `registers`),
                                  # as the voice report checks them: check_variants({register: text}).
                                  'register': lines_doc['registers'].get(cid),
                                  'stages': rng['stages'] if rng else STAGE_APPROX.get(month, [0, 20, 40, 60, 80]),
                                  'stageSource': 'range' if rng else '어림'}
            voice_ctx['player'] = {'profile': 'player.voice.json', 'month': month, 'channel': channel}
            scenes[sid] = {
                'sceneID': sid, 'eventID': event['eventID'], 'gameEventID': gid, 'kind': scene['kind'],
                'date': date, 'clock': scene['clock'], 'season': scene['season'], 'weather': scene['weather'],
                'timeOfDay': scene['timeOfDay'],
                'location': {k: scene['location'].get(k) for k in ('id', 'nameKo', 'spot')},
                'present': [{'slot': slot, 'castID': SLOT_CAST.get(slot)} for slot in scene['present']],
                'choiceAxis': scene.get('choiceAxis'),
                'planning': {'situationKo': scene['situationKo'], 'moodKo': scene['moodKo'],
                             'slotRoles': dict(scene.get('slotRoles') or {}), 'clock': scene['clock'],
                             'weather': scene['weather'], 'timeOfDay': scene['timeOfDay'],
                             'spot': scene['location'].get('spot')},
                'art': {'background': {'id': bg_id, 'path': game_asset(bg_by_id[bg_id]['gameCopy']['path'].split('game/', 1)[1])}
                        if bg_id in bg_by_id else None,
                        'video': {'path': game_asset(video['path']), 'mode': video['mode']} if video else None},
                'audio': scene_audio(audio.get(sid, {})),
                'rows': text_rows(lines[sid]),
                'stageRanges': list(event_ranges.values()),
                'voiceCtx': voice_ctx}

    # ---------------------------------------------------------------- graph
    nodes, edges = [], []
    def node(nid, kind, title, sub='', parent=None, data=None):
        nodes.append({'id': nid, 'kind': kind, 'title': title, 'sub': sub, 'parent': parent, 'data': data or {}})
        if parent:
            edges.append({'from': parent, 'to': nid, 'kind': 'contains', 'label': ''})
    def edge(a, b, kind, label=''):
        edges.append({'from': a, 'to': b, 'kind': kind, 'label': label})

    entries = sorted(_seed('calendar_entry'), key=lambda r: r['date'])
    slots = sorted(_seed('calendar_slot'), key=lambda r: (r['entry_id'], r['seq']))
    events = {r['event_id']: r for r in _seed('event')}
    choices = {r['event_id']: r for r in _seed('choice')}
    options = {}
    for row in sorted(_seed('choice_option'), key=lambda r: (r['event_id'], r['display_order'])):
        options.setdefault(row['event_id'], []).append(row)
    effects = {}
    for row in _seed('effect'):
        if row.get('option_id'):
            effects.setdefault(row['option_id'], []).append(row)
    design_of = {}     # scene-fill game event -> design event ID
    scene_of = {}      # scene-fill game event -> scene ID
    for event in scenes_doc['events']:
        for scene in event['scenes']:
            gid = game_event_id(event['eventID'], scene)
            design_of[gid] = event['eventID']
            scene_of[gid] = scene['sceneID']

    months = []
    for entry in entries:
        month = entry['date'][:7]
        if month not in months:
            months.append(month)
    month_days = {m: [e for e in entries if e['date'][:7] == m] for m in months}
    activity_day = {}
    entry_by_date = {e['date']: e['entry_id'] for e in entries}
    for eid, row in events.items():
        if row['type'] == 'activity':
            activity_day.setdefault(entry_by_date.get(row['not_before']), []).append(eid)
    for month in months:
        year, mm = month.split('-')
        on_calendar = sum(1 for e in month_days[month] for s in slots if s['entry_id'] == e['entry_id'] and s['event_id'])
        node('month.' + month, 'month', year + '년 ' + str(int(mm)) + '월', str(len(month_days[month])) + '일 · ' +
             str(on_calendar) + '사건', None, {'month': month})
    previous_day = None
    for entry in entries:
        day = datetime.date.fromisoformat(entry['date'])
        node(entry['entry_id'], 'day', f'{day.month}월 {day.day}일 ({WEEKDAY[day.weekday()]})',
             '활동 ' + str(entry['activity_budget']) + '번' if entry['allow_activities'] else '활동 없음',
             'month.' + entry['date'][:7],
             {'date': entry['date'], 'scene': entry['scene_id'], 'allowActivities': bool(entry['allow_activities']),
              'activityBudget': entry['activity_budget']})
        if previous_day:
            edge(previous_day, entry['entry_id'], 'next')
        previous_day = entry['entry_id']
        sequence = []
        for slot in slots:
            if slot['entry_id'] != entry['entry_id'] or not slot['event_id']:
                continue
            nid = design_of.get(slot['event_id'], slot['event_id'])
            if not sequence or sequence[-1] != nid:
                sequence.append(nid)
        for nid in sequence:
            if nid in MONTH_PREFIX:
                design = next(e for e in scenes_doc['events'] if e['eventID'] == nid)
                node(nid, 'event', design['title'], '장면 ' + str(len(design['scenes'])) + '개 · 장면 채우기',
                     entry['entry_id'], {'sceneFill': True, 'date': design['date'], 'flowBasis': design.get('flowBasis', [])})
                add_scene_fill(design, node, edge, scenes, choices, options, effects)
            else:
                add_event(events[nid], entry['entry_id'], node, choices, options)
        for a, b in zip(sequence, sequence[1:]):
            edge(a, b, 'next')
        for eid in sorted(activity_day.get(entry['entry_id'], [])):
            add_event(events[eid], entry['entry_id'], node, choices, options)
            edge(entry['entry_id'], eid, 'opens', '활동')
    placed = {n['id'] for n in nodes}
    for eid, row in sorted(events.items()):
        if eid in placed or eid in design_of:
            continue
        if row['type'] == 'ending':
            node(eid, 'ending', row['title'], '엔딩', None, {'type': 'ending', 'castID': row['cast_id'], 'purpose': row['purpose']})
            if previous_day:
                edge(previous_day, eid, 'opens', '엔딩')
        else:   # an event on no calendar day: place it in the month of its first date
            month = (row.get('not_before') or entries[-1]['date'])[:7]
            parent = 'month.' + month if 'month.' + month in placed else None
            add_event(row, parent, node, choices, options)

    # ---------------------------------------------------------------- lists
    backgrounds = []
    for bg in registry['backgrounds']:
        used = scene_bg_use.get(bg['backgroundID'])
        backgrounds.append({'id': bg['backgroundID'], 'labelKo': bg.get('labelKo', bg['backgroundID']),
                            'path': game_asset(bg['gameCopy']['path'].split('game/', 1)[1]),
                            'season': used['season'] if used else None, 'timeOfDay': used['timeOfDay'] if used else None,
                            'rightsStatus': (bg.get('rights') or {}).get('rightsStatus')})
    labels = _json('db/voice/rule_labels.json')
    repo = os.environ.get('GITHUB_REPO', 'aheyabaraya/miyeonsi').split('/', 1)
    return {
        'schema': SCHEMA,
        'builtFrom': {'commit': git_commit(), 'builtAt': datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')},
        'repo': {'owner': repo[0], 'name': repo[1] if len(repo) > 1 else 'miyeonsi', 'base': os.environ.get('GITHUB_BASE', 'main')},
        'speakers': speaker_rows(casts),
        'casts': [{k: c[k] for k in ('castID', 'nameKo', 'mbti', 'portrait', 'voiceProfile', 'memberID', 'relation')} for c in casts],
        'graph': {'nodes': nodes, 'edges': edges},
        'scenes': scenes,
        'backgrounds': backgrounds,
        'audioAssets': audio_rows(),
        'voiceRules': labels['rules'],
        'voiceRuleFamilies': labels['families'],
        'allowed': {'rightsStatus': ['unknown', 'private_only'],
                    'sourceKind': ['generated', 'commissioned', 'procedural', 'member_reference', 'third_party'],
                    'weather': list(scenes_doc['enums']['weather']), 'timeOfDay': list(scenes_doc['enums']['timeOfDay'])},
        'gamePreview': 'game/index.html' if game_preview else None,
    }


def option_effects(option_id, effects):
    return [{'castID': e['cast_id'], 'amount': e['amount'], 'conditional': e.get('when_condition_id') is not None}
            for e in sorted(effects.get(option_id, []), key=lambda e: e['seq']) if e['kind'] == 'affection']


def add_event(row, parent, node, choices, options):
    eid = row['event_id']
    kind = 'ending' if row['type'] == 'ending' else 'event'
    node(eid, kind, row['title'], {'mandatory': '필수', 'activity': '활동', 'ending': '엔딩'}.get(row['type'], row['type']), parent,
         {'type': row['type'], 'castID': row['cast_id'], 'purpose': row['purpose'], 'scene': row['scene_id'],
          'notBefore': row['not_before'], 'notAfter': row['not_after'], 'repeatPolicy': row['repeat_policy'],
          'choicePrompt': (choices.get(eid) or {}).get('prompt'),
          'options': [{'id': o['option_id'], 'text': o['text']} for o in options.get(eid, [])]})


def add_scene_fill(design, node, edge, scenes, choices, options, effects):
    order = design['scenes']
    for index, scene in enumerate(order):
        sid = scene['sceneID']
        info = scenes[sid]
        node(sid, 'scene', info['location']['spot'] or info['location']['nameKo'],
             info['clock'] + ' · ' + info['location']['nameKo'], design['eventID'],
             {'sceneID': sid, 'gameEventID': info['gameEventID'], 'kind': scene['kind']})
        nxt = order[index + 1]['sceneID'] if index + 1 < len(order) else None
        gid = info['gameEventID']
        choice = choices.get(gid)
        if choice:
            node(choice['choice_id'], 'choice', choice['prompt'], '선택', sid, {'prompt': choice['prompt'], 'family': choice['choice_family']})
            for option in options.get(gid, []):
                key = option['option_id'].rsplit('.', 1)[-1]
                node(option['option_id'], 'option', option['text'], key, choice['choice_id'],
                     {'key': key, 'text': option['text'], 'appeal': option.get('appeal'), 'favorsSlot': option.get('favors_slot'),
                      'effects': option_effects(option['option_id'], effects)})
                if nxt:
                    edge(option['option_id'], nxt, 'flow', key)
        elif nxt:
            edge(sid, nxt, 'flow')


def git_commit():
    try:
        result = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True, text=True, timeout=10)
        return result.stdout.strip() or None if result.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def asset_files(data):
    """Every site asset path (assets/...) the site references, mapped to its game copy."""
    paths = set()
    for scene in data['scenes'].values():
        for item in (scene['art']['background'], scene['art']['video']):
            if item:
                paths.add(item['path'])
    for item in data['backgrounds'] + data['audioAssets']:
        paths.add(item['path'])
    for cast in data['casts']:
        if cast['portrait']:
            paths.add(cast['portrait'])
    game = ROOT / GAME_DIR / 'game'
    return {p: game / p[len('assets/'):] for p in sorted(paths)}


def safe_out(out):
    out = Path(out).resolve()
    root = ROOT.resolve()
    if out == root or out in root.parents or any(out == root / d or root / d in out.parents
                                                for d in ('db', 'docs', 'renpy', 'tools', '.git', 'contracts', 'handbook')):
        raise CheckFailure('SITE_OUT', '사이트 출력 폴더로 쓸 수 없는 곳입니다: ' + str(out))
    # Hidden entries (e.g. .vercel, the Vercel project link) do not make the folder 'not empty'.
    if out.exists() and any(not p.name.startswith('.') for p in out.iterdir()) and not (out / MARKER).is_file():
        raise CheckFailure('SITE_OUT', '비어 있지 않은 폴더입니다(이전 사이트 출력만 덮어씁니다): ' + str(out))
    return out


def build(out, game=False):
    started = time.monotonic()
    out = safe_out(out)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    (out / MARKER).write_text('Generated by python3 -m db.tools.collab site; the whole folder is replaced on rebuild.\n')
    messages = []
    timings = {}
    data = site_data(game_preview=game)
    for site_path, source in asset_files(data).items():
        if not source.is_file():
            raise CheckFailure('SITE_ASSET', '게임 사본이 없습니다: ' + str(source.relative_to(ROOT)))
        dest = out / site_path
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
    py = out / 'py'
    py.mkdir()
    files = []
    for source in sorted((ROOT / 'db/tools/voice').glob('*.py')) + sorted((ROOT / 'db/voice/profiles').glob('*.json')):
        shutil.copyfile(source, py / source.name)
        files.append(source.name)
    (py / 'manifest.json').write_text(json.dumps({'package': 'voice', 'files': files,
                                                  'note': 'db/tools/voice/*.py and db/voice/profiles/*.json, flat. '
                                                          'Mount the .py files as package "voice"; profiles load with '
                                                          'load_profile(path, profiles_dir=<same folder>).'},
                                                 ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    web = ROOT / WEB_DIR
    missing = [name for name in UI_FILES if not (web / name).is_file()]
    if missing:
        messages.append('화면 파일이 아직 없습니다(data·assets만 만듦): ' + ', '.join(missing))
    if web.is_dir():
        for item in sorted(web.iterdir()):
            # api/ ships with the site: the deployed folder is the Vercel project root.
            if item.name.startswith('.'):
                continue
            dest = out / item.name
            if item.is_dir():
                shutil.copytree(item, dest, dirs_exist_ok=True)
            else:
                shutil.copyfile(item, dest)
    if game:
        t = time.monotonic()
        web_build(out / 'game')
        timings['game'] = round((time.monotonic() - t) * 1000)
    data_dir = out / 'data'
    data_dir.mkdir(exist_ok=True)
    (data_dir / 'site.json').write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    size = sum(p.stat().st_size for p in out.rglob('*') if p.is_file())
    timings['total'] = round((time.monotonic() - started) * 1000)
    return {'out': str(out), 'scenes': len(data['scenes']), 'nodes': len(data['graph']['nodes']),
            'edges': len(data['graph']['edges']), 'assets': len(asset_files(data)), 'bytes': size,
            'messages': messages or ['사이트 폴더를 만들었습니다.'], 'siteTimingsMs': timings}


def web_build(destination):
    """Ren'Py web build of the year runtime with the scene preview kept (MIYEONSI_COLLAB_BUILD=1)."""
    sdk = Path(os.environ.get('RENPY_SDK', DEFAULT_SDK))
    launcher = sdk / ('renpy.sh' if os.name != 'nt' else 'renpy.exe')
    if not launcher.exists() or not (sdk / 'web').is_dir():
        raise CheckFailure('SDK_MISSING', 'Ren\'Py SDK 또는 웹 추가 기능이 없습니다: ' + str(sdk))
    env = os.environ.copy()
    env['MIYEONSI_COLLAB_BUILD'] = '1'
    log_dir = ROOT / 'build/collab'
    log_dir.mkdir(parents=True, exist_ok=True)
    with (log_dir / 'web-build.log').open('wb') as log:
        result = subprocess.run([str(launcher), str(sdk / 'launcher'), 'web_build', str(ROOT / GAME_DIR),
                                 '--destination', str(destination)], cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
    zipped = Path(str(destination) + '.zip')    # the launcher also zips the folder; the site serves the folder
    if zipped.exists():
        zipped.unlink()
    if result.returncode or not (destination / 'index.html').is_file():
        raise CheckFailure('WEB_BUILD', 'Ren\'Py 웹 빌드 실패(build/collab/web-build.log 참고), 종료 코드 ' + str(result.returncode))


if __name__ == '__main__':
    sys.exit('Use: python3 -m db.tools.collab site --out <dir> [--game]')

"""Build the display-only collaboration site (collab.site.v2)."""
import csv
import base64
import datetime
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
from urllib.parse import urlparse

from db.tools.collab import site_cards
from db.tools.collab.common import CAST_NAMES, CheckFailure, text_rows
from db.tools.eventsys import event_table
from db.tools.eventsys.model import ROOT

SCHEMA = 'collab.site.v2'
GAME_DIR = 'renpy/phase3-year-runtime'
SCENE_DIR = 'docs/design/scene-fill'
RANGE_CSV = 'docs/design/event-system/data/stage_ranges_prototype.csv'
WEB_DIR = 'tools/collab-site'
UI_FILES = ('index.html', 'app.js', 'graph.js', 'styles.css', 'graph.css')
HEROINES = ('cast.01', 'cast.04', 'cast.08')       # the route heroines an `@focus` beat can stand for
MONTH_PREFIX = event_table.month_table()            # design event ID -> (prefix, calendar entry ID, where)
# Month table used by the voice report when a scene has no calculator range (scene_report.STAGE_RANGE).
STAGE_APPROX = {'2024-03': [0, 20, 40, 60, 80], '2024-05': [20, 40, 60, 80], '2024-07': [40, 60, 80], '2024-10': [60, 80]}
WEEKDAY = '월화수목금토일'
MARKER = '.collab-site'


def _json(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))


def _seed(name):
    return [json.loads(line) for line in (ROOT / 'db/seed' / (name + '.jsonl')).read_text(encoding='utf-8').splitlines()
            if line.strip()]


def game_event_id(event_id, scene):
    return event_table.entry(event_id)['gameEventID']


def game_beat_id(event_id, scene):
    return event_table.game_beat_id(event_table.entry(event_id), scene['sceneID'], scene['kind'])


def stage_ranges():
    """{game event: [{castID, min, max, stages, speechTiers}]} from the committed range CSV."""
    out = {}
    with (ROOT / RANGE_CSV).open(encoding='utf-8-sig', newline='') as stream:
        for row in csv.DictReader(stream):
            out.setdefault(row['game_event_id'], []).append({
                # The CSV keys rows by scene ID (`beat_id`): entry scenes end in `.entry`.
                'beatID': row['game_event_id'] + '.' + ('entry' if row['beat_id'].endswith('.entry') else row['beat_id'].split('.')[1]),
                'castID': row['game_cast_id'],
                'min': int(row['min_affection']), 'max': int(row['max_affection']),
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
    scenes_doc = event_table.load_scenes()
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
        table_row = event_table.entry(event['eventID'])
        slot_cast = event_table.slot_cast(table_row)
        lines_doc = _json(table_row['linesFile'])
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
            present_casts = [slot_cast[s] for s in scene['present'] if s in slot_cast]
            voice_casts = list(HEROINES) if '@focus' in scene['present'] else present_casts
            event_ranges = {r['castID']: r for r in ranges.get(gid, []) if r.get('beatID') == game_beat_id(event['eventID'], scene)}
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
                'present': [{'slot': slot, 'castID': slot_cast.get(slot)} for slot in scene['present']],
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
    choices = {(r['event_id'], r['beat_id']): r for r in _seed('choice')}
    options = {}
    for row in sorted(_seed('choice_option'), key=lambda r: (r['event_id'], r['display_order'])):
        options.setdefault((row['event_id'], row['beat_id']), []).append(row)
    effects = {}
    for row in _seed('effect'):
        if row.get('option_id'):
            effects.setdefault(row['option_id'], []).append(row)
    design_of = {}     # scene-fill game event -> design event ID
    scene_of = {}      # scene-fill game beat -> scene ID
    for event in scenes_doc['events']:
        for scene in event['scenes']:
            gid = game_event_id(event['eventID'], scene)
            design_of[gid] = event['eventID']
            scene_of[game_beat_id(event['eventID'], scene)] = scene['sceneID']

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
          'choicePrompt': (choices.get((eid, eid + '.b0')) or {}).get('prompt'),
          'options': [{'id': o['option_id'], 'text': o['text']} for o in options.get((eid, eid + '.b0'), [])]})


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
        choice = choices.get((gid, game_beat_id(design['eventID'], scene)))
        if choice:
            node(choice['choice_id'], 'choice', choice['prompt'], '선택', sid, {'prompt': choice['prompt'], 'family': choice['choice_family']})
            for option in options.get((gid, game_beat_id(design['eventID'], scene)), []):
                key = option['option_id'].rsplit('.', 1)[-1]
                node(option['option_id'], 'option', option['text'], key, choice['choice_id'],
                     {'key': key, 'text': option['text'], 'appeal': option.get('appeal'), 'favorsSlot': option.get('favors_slot'),
                      'effects': option_effects(option['option_id'], effects)})
                if nxt:
                    edge(option['option_id'], nxt, 'flow', key)
        elif nxt:
            edge(sid, nxt, 'flow')


MAP_NODE_KEYS = ('id', 'kind', 'title', 'sub', 'parent')
MAP_EDGE_KINDS = ('flow', 'next', 'opens')   # `contains` is the node's parent link


def node_map(graph):
    """Display-only projection of the internal `graph` for the site's node view (Founder 2026-12-01, restoring the
    v1 node graph): node id, kind, title, short subtitle, parent, and the chapter/scene the editor opens. Node `data`
    (option effects, appeal, favoured slot, choice family, event purpose, activity budget) is never published."""
    by_id = {n['id']: n for n in graph['nodes']}
    children = {}
    for n in graph['nodes']:
        children[n['parent']] = children.get(n['parent'], 0) + 1
    nodes = []
    for n in graph['nodes']:
        row = {k: n[k] for k in MAP_NODE_KEYS}
        if n['kind'] == 'day':      # the internal subtitle carries the activity budget
            row['sub'] = '사건 ' + str(children.get(n['id'], 0)) + '개'
        cur, scene = n, None
        while cur:                  # editor target: the scene-fill chapter (design event) and scene above this node
            if cur['kind'] == 'scene':
                scene = cur['id']
            if cur['kind'] == 'event' and cur['data'].get('sceneFill'):
                row['chapter'] = cur['id']
                if scene:
                    row['scene'] = scene
                break
            cur = by_id.get(cur['parent'])
        nodes.append(row)
    edges = [{k: e[k] for k in ('from', 'to', 'kind', 'label')} for e in graph['edges'] if e['kind'] in MAP_EDGE_KINDS]
    return {'nodes': nodes, 'edges': edges}


def git_commit():
    try:
        result = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True, text=True, timeout=10)
        return result.stdout.strip() or None if result.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def asset_files(data):
    """Every site asset path (assets/...) the site references, mapped to its game copy."""
    paths = set()
    for chapter in data['chapters']:
      for scene in chapter['scenes']:
        for item in (scene['background'], scene['video']):
            if item:
                paths.add(item['path'] if isinstance(item, dict) else item)
    for item in data['backgrounds'] + data['audio']:
        paths.add(item['path'])
    for cast in data['casts']:
        if cast['portrait']:
            paths.add(cast['portrait'])
    game = ROOT / GAME_DIR / 'game'
    return {p: game / p[len('assets/'):] for p in sorted(paths)}


# Generation frame PR 7 (design 9.1, 13.1): the cell (unit kind, slot), its variant key read as the F134 relationship
# name and the given score, the run's relationRead (shown beside her lines, never edited on the site) and the
# 「대본 바뀜」 mark (scriptHash moved since the line was written).
CELL_KEYS = ('unitKind', 'slot', 'variantKey', 'stage', 'given', 'relationNameKo', 'variantKo', 'relationRead',
             'scriptChanged')
REVIEW_ITEM_KEYS = ('candidateID', 'gateKey', 'chapter', 'scene', 'optionKey', 'optionText', 'castID', 'nameKo',
                    'manuscriptText', 'manuscriptTier', 'lines', 'ruleDelta', 'ruleTagKo', 'relationKo', 'speechKo',
                    'auto', 'decision') + CELL_KEYS


def cell_view(item):
    """The CELL_KEYS of one review queue item. Fields that only generation frame PR 4-5 write (relationRead,
    scriptHash / currentScriptHash, unit kinds other than reaction) are optional: without them the item is a plain
    reaction with no relationRead and no 「대본 바뀜」 mark."""
    read = item.get('relationRead')
    before, now = item.get('scriptHash'), item.get('currentScriptHash')
    return {'unitKind': item.get('unitKind') or 'reaction', 'slot': item.get('slot'),
            **site_cards.variant_view(item.get('variantKey'), item.get('stages'), bool(item.get('beforeFirstMeeting'))),
            'relationRead': read.strip() if isinstance(read, str) and read.strip() else None,
            'scriptChanged': bool(before and now and before != now)}


def review_items(path):
    """Manuscript review gate queue (`agentq gate export`), projected to the display allow-list. This is the one
    place the public site shows a rule score: the reviewer must judge a candidate against its rule delta and tag
    (Founder 2026-11-27). No rule tables, axes, profiles or code."""
    if path is None:
        return []
    doc = json.loads(Path(path).read_text(encoding='utf-8'))
    if doc.get('schema') != 'miyeonsi.review_queue.v1':
        raise CheckFailure('SITE_REVIEW', '검토 대기열 형식이 다릅니다: ' + str(path))
    out = []
    for item in doc['items']:
        row = {k: item.get(k) for k in REVIEW_ITEM_KEYS}
        row.update(cell_view(item))
        row['lines'] = [{k: l[k] for k in ('tier', 'tierKo', 'text')} for l in item['lines']]
        row['auto'] = {k: item['auto'].get(k) for k in ('verdict', 'score', 'note', 'reviewer')}
        row['auto']['flags'] = [{k: f[k] for k in ('axis', 'fit', 'reason')} for f in item['auto'].get('flags', [])]
        # Editor reading (gate read, Founder 2026-11-28): the reading text and any proposed revision, shown beside the candidate.
        rd = item.get('reading')
        row['reading'] = ({k: rd[k] for k in ('verdict', 'reading', 'revision', 'revisionCheck', 'reviewer')}
                          if rd else None)
        row['decision'] = {k: item['decision'][k] for k in ('decision', 'source')} if item.get('decision') else None
        out.append(row)
    return out


def public_row(row):
    """One editable line row for the public site. Generation frame PR 6 shapes (PR 7 display): a body line's turn ID
    (`turn`, a label, never an editable row) and a keyed reaction line's variant key read as the F134 relationship
    name; a promoted line or variant is `locked`."""
    return dict({k: row[k] for k in ('path', 'group', 'speaker', 'speakerPath', 'text', 'lineArray')},
                **({'locked': True} if row.get('locked') else {}),
                **({'turn': row['turn']} if row.get('turn') else {}),
                **({'variantKey': row['variantKey'], 'variantKo': variant_name(row['variantKey'])}
                   if row.get('variantKey') else {}))


def variant_name(key):
    """「관계: 편한 친구 · 실제 0」 for a manuscript variant key, or None when the key is not a registry key (the seed
    build refuses such a key; the display does not stop the site for it)."""
    try:
        return site_cards.variant_view(key)['variantKo']
    except CheckFailure:
        return None


def public_data(review_queue=None, card_queue=None):
    """Project source data to a small display allow-list; omit all rule and scoring context (except the review
    queue's rule delta and tag per candidate, see review_items).

    card_queue: the card queue export (`collab card-export`); its cards show as `eventCard` on a chapter and
    `optionCard` on a beat scene (site_cards.blocks). Without it the site data has no card keys at all."""
    source = site_data()
    design = event_table.load_scenes()
    event_cards, option_cards = {}, {}
    if card_queue is not None:
        option_text = {r['option_id']: r['text'] for r in _seed('choice_option')}
        event_cards, option_cards, _skipped = site_cards.blocks(site_cards.load(card_queue), option_text)
    chapters = []
    for event in design['events']:
        scenes = []
        for item in event['scenes']:
            old = source['scenes'][item['sceneID']]
            scenes.append({
                'id': old['sceneID'], 'kind': old['kind'], 'title': old['location']['spot'] or old['location']['nameKo'],
                'date': old['date'], 'clock': old['clock'], 'weather': old['weather'],
                'timeOfDay': old['timeOfDay'], 'place': old['location']['nameKo'],
                'present': [p['castID'] for p in old['present'] if p['castID']],
                'background': old['art']['background'], 'video': old['art']['video'], 'audio': old['audio'],
                'rows': [public_row(row) for row in old['rows']],
                'planning': old['planning'],
                **({'optionCard': option_cards[old['sceneID']]} if old['sceneID'] in option_cards else {})})
        chapters.append({'id': event['eventID'], 'title': event['title'], 'scenes': scenes,
                         **({'eventCard': event_cards[event['eventID']]} if event['eventID'] in event_cards else {})})
    return {'schema': SCHEMA, 'commit': git_commit(), 'chapters': chapters,
            'speakers': [{k: s[k] for k in ('id','nameKo','color')} for s in source['speakers']],
            'casts': [{k: c[k] for k in ('castID','nameKo','portrait')} for c in source['casts']],
            'backgrounds': [{k: b[k] for k in ('id','labelKo','path')} for b in source['backgrounds']],
            'audio': [{k: a[k] for k in ('id','labelKo','path','kind')} for a in source['audioAssets']],
            'allowed': {'weather': source['allowed']['weather'], 'timeOfDay': source['allowed']['timeOfDay'],
                        'rightsStatus': ['unknown','private_only'], 'sourceKind': source['allowed']['sourceKind']},
            'nodeMap': node_map(source['graph']),
            'review': review_items(review_queue)}


def _service_jwt(value):
    try:
        payload = value.split('.')[1]
        decoded = base64.urlsafe_b64decode(payload + '=' * (-len(payload) % 4))
        return json.loads(decoded).get('role') == 'service_role'
    except (IndexError, ValueError, TypeError):
        return False


CONFIG_RE = re.compile(r'window\.COLLAB_CONFIG\s*=\s*(\{.*?\})\s*;', re.S)
CONFIG_EMPTY_HELP = ('환경 변수 COLLAB_SUPABASE_URL·COLLAB_SUPABASE_ANON_KEY, 또는 저장소 루트의 .env.local'
                     '(SUPABASE_URL=…, SUPABASE_ANON_KEY=…)에 공개 값을 넣어 주세요(.env.local은 Git에 없어 새 체크아웃·작업 폴더에는 없습니다). '
                     '배포하려면 이 값이 꼭 있어야 하고, 보내기 없이 화면만 보는 미리보기는 --allow-empty-config로 만듭니다.')


def config_js_problems(text):
    """What is wrong with a public config.js (built or live), as short names: never a value, never a key."""
    match = CONFIG_RE.search(text or '')
    try:
        values = json.loads(match.group(1)) if match else None
    except ValueError:
        values = None
    if not isinstance(values, dict):
        return ['config.js 형식을 읽지 못했습니다']
    problems = []
    url, key = values.get('SUPABASE_URL'), values.get('SUPABASE_ANON_KEY')
    if not isinstance(url, str) or not url.strip():
        problems.append('SUPABASE_URL이 비어 있습니다')
    elif urlparse(url).scheme != 'https' or not urlparse(url).hostname:
        problems.append('SUPABASE_URL이 https 주소가 아닙니다')
    if not isinstance(key, str) or not key.strip():
        problems.append('SUPABASE_ANON_KEY가 비어 있습니다')
    return problems


def public_config(allow_empty=False):
    """Read only public configuration; never inspect or interpolate the service key.

    An empty URL or anon key ships a site whose change submissions cannot work (this happened on a redeploy from a
    checkout without .env.local), so it fails with SITE_CONFIG_EMPTY unless `allow_empty` (a local preview)."""
    values = {'SUPABASE_URL': os.environ.get('COLLAB_SUPABASE_URL', '').strip(),
              'SUPABASE_ANON_KEY': os.environ.get('COLLAB_SUPABASE_ANON_KEY', '').strip()}
    if not all(values.values()):
        path = ROOT / '.env.local'
        if path.is_file():
            try:
                for line in path.read_text(encoding='utf-8').splitlines():
                    key, sep, value = line.partition('=')
                    if sep and key.strip() in values and not values[key.strip()]:
                        values[key.strip()] = value.strip().strip('"\'')
            except (OSError, UnicodeError):
                raise CheckFailure('SITE_CONFIG', '공개 설정을 읽지 못했습니다: ***') from None
    if _service_jwt(values['SUPABASE_ANON_KEY']) or _service_jwt(values['SUPABASE_URL']):
        raise CheckFailure('SITE_KEY', '공개 설정에 서비스 역할 키가 들어갔습니다: ***')
    if values['SUPABASE_URL'] and not values['SUPABASE_URL'].startswith('https://'):
        raise CheckFailure('SITE_CONFIG', 'Supabase URL은 https 주소여야 합니다: ***')
    if not allow_empty:
        empty = [name for name, value in values.items() if not value]
        if empty:
            raise CheckFailure('SITE_CONFIG_EMPTY', '공개 설정이 비어 있어 배포용 사이트를 만들 수 없습니다(' + ', '.join(empty) +
                               '). ' + CONFIG_EMPTY_HELP)
    return 'window.COLLAB_CONFIG = ' + json.dumps(values, ensure_ascii=False) + ';\n'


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


def build(out, review_queue=None, allow_empty_config=False, card_queue=None):
    """Write the site folder. The public config is read first: with no Supabase URL or anon key the build stops
    (SITE_CONFIG_EMPTY) before it touches the output folder, unless `allow_empty_config` (local preview only)."""
    started = time.monotonic()
    config_js = public_config(allow_empty_config)
    out = safe_out(out)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    (out / MARKER).write_text('Generated by python3 -m db.tools.collab site; the whole folder is replaced on rebuild.\n')
    messages = []
    timings = {}
    data = public_data(review_queue, card_queue)
    for site_path, source in asset_files(data).items():
        if not source.is_file() or source.is_symlink():
            raise CheckFailure('SITE_ASSET', '게임 사본이 없습니다: ' + str(source.relative_to(ROOT)))
        dest = out / site_path
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
    web = ROOT / WEB_DIR
    missing = [name for name in UI_FILES if not (web / name).is_file()]
    if missing:
        messages.append('화면 파일이 아직 없습니다(data·assets만 만듦): ' + ', '.join(missing))
    for name in UI_FILES:
        shutil.copyfile(web / name, out / name)
    (out / 'config.js').write_text(config_js, encoding='utf-8')
    if config_js_problems(config_js):
        messages.append('공개 설정이 비어 있습니다(미리보기): 이 사이트에서는 변경을 보낼 수 없습니다. 배포에는 쓰지 마세요.')
    data_dir = out / 'data'
    data_dir.mkdir(exist_ok=True)
    (data_dir / 'site.json').write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    size = sum(p.stat().st_size for p in out.rglob('*') if p.is_file())
    timings['total'] = round((time.monotonic() - started) * 1000)
    from db.tools.collab.site_guard import guard
    report = guard(out)
    if not report['ok']:
        raise CheckFailure('SITE_GUARD', '공개 산출물 검사 실패: ' + ', '.join(report['errors']))
    return {'out': str(out), 'scenes': sum(len(c['scenes']) for c in data['chapters']), 'reviewItems': len(data['review']),
            'cards': sum(('eventCard' in c) + sum('optionCard' in s for s in c['scenes']) for c in data['chapters']),
            'assets': len(asset_files(data)), 'bytes': size, 'guard': report,
            'messages': messages or ['사이트 폴더를 만들었습니다.'], 'siteTimingsMs': timings}


if __name__ == '__main__':
    sys.exit('Use: python3 -m db.tools.collab site --out <dir>')

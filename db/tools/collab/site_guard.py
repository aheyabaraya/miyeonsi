"""Reject private implementation material from a generated public site."""
import base64
import json
from pathlib import Path
import re

FORBIDDEN_SUFFIX = {'.py','.pyc','.rpy','.rpyc','.rpa','.rpyb','.map','.jsonl','.sql','.zip','.wasm','.sh','.env'}
FORBIDDEN_PARTS = {'py','game','api','dev'}
FORBIDDEN_NAMES = ('seed','rule','profile','voice','.env')
JWT = re.compile(r'eyJ[A-Za-z0-9_-]+[.]eyJ[A-Za-z0-9_-]+[.][A-Za-z0-9_-]+')
KEYS = {
    'root': {'schema','commit','chapters','speakers','casts','backgrounds','audio','allowed','review','nodeMap'},
    'chapter': {'id','title','scenes','eventCard'},
    'scene': {'id','kind','title','date','clock','weather','timeOfDay','place','present','background','video','audio','rows','planning',
              'optionCard'},
    'speaker': {'id','nameKo','color'}, 'cast': {'castID','nameKo','portrait'},
    'asset': {'id','labelKo','path','kind'}, 'media': {'id','path','mode'},
    'row': {'path','group','speaker','speakerPath','text','lineArray','locked','turn','variantKey','variantKo'},
    'planning': {'situationKo','moodKo','slotRoles','clock','weather','timeOfDay','spot'},
    'audioSelection': {'bgm','ambience','volume'},
    'allowed': {'weather','timeOfDay','rightsStatus','sourceKind'},
    # Manuscript review gate (review gate PR): candidate, manuscript line, rule delta/tag, relation, reviewer verdict.
    'reviewItem': {'candidateID','gateKey','chapter','scene','optionKey','optionText','castID','nameKo','manuscriptText',
                   'manuscriptTier','lines','ruleDelta','ruleTagKo','relationKo','speechKo','auto','decision','reading',
                   # Generation frame PR 7: cell, variant key as the F134 relationship name, relationRead, 「대본 바뀜」.
                   'unitKind','slot','variantKey','stage','given','relationNameKo','variantKo','relationRead','scriptChanged'},
    'reviewLine': {'tier','tierKo','text'},
    'reviewAuto': {'verdict','score','note','reviewer','flags'},
    'reviewFlag': {'axis','fit','reason'},
    'reviewDecision': {'decision','source'},
    # Editor reading (gate read, Founder 2026-11-28): the verdict, the reading prose, a proposed line and its voice check.
    'reviewReading': {'verdict','reading','revision','revisionCheck','reviewer'},
    # Generation-frame cards (PR 7, site_cards.blocks): the model-written card sentences, the person's decision state
    # and check labels. No rule values (ruleDelta, closedByFocus, reachableGiven, the raw emotion / reachableEmotions),
    # input hashes, provenance, turn IDs or recall keys: those keys are not listed, so they fail as forbidden keys. The
    # rules' emotion leaves only as its Korean name (option_card.v2, F173); a v1 draft's feel only as feelKo.
    'eventCard': {'cardID','cardHash','scene','status','check','revision','findings','carryIn','progression','purpose',
                  'senses','heroines','speechPlan'},
    'optionCard': {'cardID','cardHash','scene','status','check','revision','findings','eventCardMatches','oldVersion',
                   'leadIn','options'},
    'cardFinding': {'code','severity','where','labelKo','message'},
    'carryIn': {'summary','previous','heroines'},
    'carryPrevious': {'title','date','situationKo','moodKo'},
    'carryHeroine': {'castID','relationKo','conclusionsKo','emotionsKo'},
    'progressionStep': {'scene','happens','handsOff'},
    'cardHeroine': {'castID','state','wants'},
    'speechTurn': {'scene','speaker','gist'},
    'cardOption': {'key','text','playerAct','fit','fitReason','heroines'},
    'cardOptionHeroine': {'castID','asks','why','emotionKo','reachableEmotionsKo','feelKo'},
    # Node graph view (Founder 2026-12-01): structure and titles only, no node data (effects, appeal, purpose, budget).
    'nodeMap': {'nodes','edges'},
    'mapNode': {'id','kind','title','sub','parent','chapter','scene'},
    'mapEdge': {'from','to','kind','label'},
}
MAP_KINDS = {'mapNode': {'month','day','event','scene','choice','option','ending'}, 'mapEdge': {'flow','next','opens'}}
SUB = {'root': {'chapters': 'chapter','speakers': 'speaker','casts': 'cast','backgrounds': 'asset','audio': 'asset','allowed': 'allowed',
                'review': 'reviewItem','nodeMap': 'nodeMap'},
       'nodeMap': {'nodes': 'mapNode', 'edges': 'mapEdge'},
       'chapter': {'scenes': 'scene','eventCard': 'eventCard'},
       'scene': {'background': 'media','video': 'media','audio': 'audioSelection','rows': 'row','planning': 'planning',
                 'optionCard': 'optionCard'},
       'reviewItem': {'lines': 'reviewLine', 'auto': 'reviewAuto', 'decision': 'reviewDecision', 'reading': 'reviewReading'},
       'reviewAuto': {'flags': 'reviewFlag'},
       'eventCard': {'findings': 'cardFinding','carryIn': 'carryIn','progression': 'progressionStep','heroines': 'cardHeroine',
                     'speechPlan': 'speechTurn'},
       'optionCard': {'findings': 'cardFinding','leadIn': 'speechTurn','options': 'cardOption'},
       'carryIn': {'previous': 'carryPrevious','heroines': 'carryHeroine'},
       'cardOption': {'heroines': 'cardOptionHeroine'}}
# Card objects carry display values only: text, numbers, flags, or lists of text. Anything else (a nested object
# that is not a listed card kind) fails, so a draft cannot smuggle structure through a text field.
CARD_KINDS = {'eventCard','optionCard','cardFinding','carryIn','carryPrevious','carryHeroine','progressionStep','cardHeroine',
              'speechTurn','cardOption','cardOptionHeroine'}


def _leaf_ok(value):
    return value is None or isinstance(value, (str, bool, int)) or (
        isinstance(value, list) and all(isinstance(v, str) or v is None for v in value))


def _walk(value, kind, where, errors):
    if not isinstance(value, dict):
        errors.append(where + ': object expected')
        return
    if kind in MAP_KINDS and value.get('kind') not in MAP_KINDS[kind]:
        errors.append(where + '/kind: forbidden value')
    extra = set(value) - KEYS[kind]
    for key in sorted(extra):
        errors.append(where + '/' + key + ': forbidden key')
    for key, child in value.items():
        sub = SUB.get(kind, {}).get(key)
        if sub and child is not None:
            for index, item in enumerate(child) if isinstance(child, list) else [(None, child)]:
                _walk(item, sub, where + '/' + key + (('/' + str(index)) if index is not None else ''), errors)
        elif kind in CARD_KINDS and key in KEYS[kind] and not _leaf_ok(child):
            errors.append(where + '/' + key + ': forbidden value')
        elif kind == 'planning' and key == 'slotRoles' and isinstance(child, dict):
            if any(not re.fullmatch(r'@[a-z]+', slot) or not isinstance(label, str) for slot, label in child.items()):
                errors.append(where + '/slotRoles: forbidden key or value')


def _service_jwt(text):
    for token in JWT.findall(text):
        try:
            part = token.split('.')[1]
            payload = json.loads(base64.urlsafe_b64decode(part + '=' * (-len(part) % 4)))
            if payload.get('role') == 'service_role':
                return True
        except (ValueError, TypeError):
            continue
    return False


def guard(directory):
    root = Path(directory)
    files, errors = [], []
    if not root.is_dir():
        return {'ok': False, 'files': [], 'errors': ['site directory missing']}
    for path in sorted(p for p in root.rglob('*') if p.is_file() or p.is_symlink()):
        rel = path.relative_to(root)
        files.append({'path': rel.as_posix(), 'bytes': path.lstat().st_size if path.is_symlink() else path.stat().st_size})
        if path.is_symlink():
            errors.append(rel.as_posix() + ': symlink forbidden')
            continue
        lower = rel.name.lower()
        if path.suffix.lower() in FORBIDDEN_SUFFIX or any(word in lower for word in FORBIDDEN_NAMES) or any(part.lower() in FORBIDDEN_PARTS for part in rel.parts[:-1]):
            errors.append(rel.as_posix() + ': forbidden file')
        if path.suffix.lower() in {'.html','.js','.json','.css','.txt','.svg'}:
            try:
                content = path.read_text(encoding='utf-8')
            except UnicodeError:
                errors.append(rel.as_posix() + ': invalid text')
                continue
            if _service_jwt(content):
                errors.append(rel.as_posix() + ': service role JWT')
        if rel.as_posix() == 'data/site.json':
            try:
                data = json.loads(path.read_text(encoding='utf-8'))
                if data.get('schema') != 'collab.site.v2':
                    errors.append('data/site.json: wrong schema')
                _walk(data, 'root', 'site', errors)
            except (ValueError, UnicodeError):
                errors.append('data/site.json: invalid JSON')
    if not any(f['path'] == 'data/site.json' for f in files):
        errors.append('data/site.json: missing')
    return {'ok': not errors, 'files': files, 'errors': errors}

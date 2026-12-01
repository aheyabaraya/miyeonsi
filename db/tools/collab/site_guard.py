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
    'chapter': {'id','title','scenes'},
    'scene': {'id','kind','title','date','clock','weather','timeOfDay','place','present','background','video','audio','rows','planning'},
    'speaker': {'id','nameKo','color'}, 'cast': {'castID','nameKo','portrait'},
    'asset': {'id','labelKo','path','kind'}, 'media': {'id','path','mode'},
    'row': {'path','group','speaker','speakerPath','text','lineArray','locked'},
    'planning': {'situationKo','moodKo','slotRoles','clock','weather','timeOfDay','spot'},
    'audioSelection': {'bgm','ambience','volume'},
    'allowed': {'weather','timeOfDay','rightsStatus','sourceKind'},
    # Manuscript review gate (review gate PR): candidate, manuscript line, rule delta/tag, relation, reviewer verdict.
    'reviewItem': {'candidateID','gateKey','chapter','scene','optionKey','optionText','castID','nameKo','manuscriptText',
                   'manuscriptTier','lines','ruleDelta','ruleTagKo','relationKo','speechKo','auto','decision','reading'},
    'reviewLine': {'tier','tierKo','text'},
    'reviewAuto': {'verdict','score','note','reviewer','flags'},
    'reviewFlag': {'axis','fit','reason'},
    'reviewDecision': {'decision','source'},
    # Editor reading (gate read, Founder 2026-11-28): the verdict, the reading prose, a proposed line and its voice check.
    'reviewReading': {'verdict','reading','revision','revisionCheck','reviewer'},
    # Node graph view (Founder 2026-12-01): structure and titles only, no node data (effects, appeal, purpose, budget).
    'nodeMap': {'nodes','edges'},
    'mapNode': {'id','kind','title','sub','parent','chapter','scene'},
    'mapEdge': {'from','to','kind','label'},
}
MAP_KINDS = {'mapNode': {'month','day','event','scene','choice','option','ending'}, 'mapEdge': {'flow','next','opens'}}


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
        sub = {'root': {'chapters': 'chapter','speakers': 'speaker','casts': 'cast','backgrounds': 'asset','audio': 'asset','allowed': 'allowed',
                        'review': 'reviewItem','nodeMap': 'nodeMap'},
               'nodeMap': {'nodes': 'mapNode', 'edges': 'mapEdge'},
               'chapter': {'scenes': 'scene'},
               'scene': {'background': 'media','video': 'media','audio': 'audioSelection','rows': 'row','planning': 'planning'},
               'reviewItem': {'lines': 'reviewLine', 'auto': 'reviewAuto', 'decision': 'reviewDecision', 'reading': 'reviewReading'},
               'reviewAuto': {'flags': 'reviewFlag'}}.get(kind, {}).get(key)
        if sub and child is not None:
            for index, item in enumerate(child) if isinstance(child, list) else [(None, child)]:
                _walk(item, sub, where + '/' + key + (('/' + str(index)) if index is not None else ''), errors)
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

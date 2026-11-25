"""C1 assets from actor JSON, scenes, provenance, identity portraits (version 4 -> 5)."""
import copy, hashlib, json, os, pathlib, sys

TOOLS = pathlib.Path(__file__).resolve().parents[1] / 'tools'
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))
from yeardb.errors import CliError  # noqa: E402
from yeardb.images import image_size, sha256_and_size  # noqa: E402
from yeardb.paths import highlight_root  # noqa: E402

FROM_VERSION = 4
TO_VERSION = 5
CREATED = '2026-11-25'
PORTRAIT_IMPORT = 'db/imports/identity-portraits-2026-11-25.json'
TOMBSTONE_REASON = 'loom PR #29 renumbered N01-N03 to M14-M16'
FORMER = {'M14': 'N01', 'M15': 'N02', 'M16': 'N03'}


def _loads(data):
    return json.loads(data.decode('utf-8') if isinstance(data, (bytes, bytearray)) else data)


def _canonical_obj(obj):
    return json.loads(json.dumps(obj, sort_keys=True, ensure_ascii=False))


def _rights(flag):
    if flag is True:
        return 'cleared_for_release'
    if flag is False:
        return 'private_only'
    return 'unknown'


def _kind_for_frame(frame_key):
    return 'standing' if frame_key == 'neutral' else 'expression'


def _use_for_frame(frame_key):
    return 'base' if frame_key == 'neutral' else frame_key


def migrate(tables, ctx):
    out = copy.deepcopy(tables)
    assets, revisions = [], []
    by_path = {}  # (path_root, path) -> asset_id
    by_id = {}

    def add_asset(asset_id, kind, member_id, contains_text, rev):
        if asset_id in by_id:
            prev = by_id[asset_id]
            if prev['sha256'] != rev['sha256']:
                raise CliError('M004', f'phase-1 export differs: {asset_id}')
            return asset_id
        key = (rev['path_root'], rev['path'])
        if key in by_path and by_path[key] != asset_id:
            other = by_path[key]
            if by_id[other]['sha256'] != rev['sha256']:
                raise CliError('M004', f'phase-1 export differs: {rev["path"]}')
            return other
        if key in by_path:
            return by_path[key]
        assets.append({
            'asset_id': asset_id, 'kind': kind, 'member_id': member_id,
            'current_revision': 1, 'contains_text': contains_text,
        })
        row = dict(rev)
        row['asset_id'] = asset_id
        row['revision'] = 1
        revisions.append(row)
        by_id[asset_id] = row
        by_path[key] = asset_id
        return asset_id

    def hash_game(rel_under_game):
        data = ctx.read_runtime('game/' + rel_under_game)
        h = hashlib.sha256(data).hexdigest()
        n = len(data)
        w = hgt = None
        lower = rel_under_game.lower()
        tmp = None
        import tempfile
        suffix = pathlib.Path(rel_under_game).suffix
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as fh:
            fh.write(data)
            tmp = fh.name
        try:
            if lower.endswith(('.png', '.jpg', '.jpeg')):
                w, hgt = image_size(tmp)
            else:
                w = hgt = None
        finally:
            os.unlink(tmp)
        return h, n, w, hgt

    # Provenance maps
    saeyan_prov = _loads(ctx.read_runtime('docs/SAEYAN_ASSET_PROVENANCE.json'))
    bg_prov = _loads(ctx.read_runtime('docs/MVP_BACKGROUND_PROVENANCE.json'))
    audio_prov = _loads(ctx.read_runtime('docs/AUDIO_PROVENANCE.json'))
    saeyan_rights = _rights(saeyan_prov.get('rights', {}).get('publicReleaseCleared'))
    saeyan_hashes = saeyan_prov.get('outputHashes') or {}
    saeyan_gen = saeyan_prov.get('generator') or {}

    def saeyan_rev(path, source_kind='generated'):
        game_key = 'game/' + path
        pinned = saeyan_hashes.get(game_key)
        h, n, w, hgt = hash_game(path)
        if pinned and pinned != h:
            raise CliError('M004', f'phase-1 export differs: {path}')
        return {
            'path': path, 'path_root': 'game', 'sha256': h, 'bytes': n,
            'width': w, 'height': hgt, 'source_kind': source_kind,
            'source_ref': game_key, 'creator': (saeyan_gen.get('modelDescription') or 'built-in image_gen'),
            'generator_json': saeyan_gen, 'license_terms': (saeyan_prov.get('rights') or {}).get('note'),
            'rights_status': saeyan_rights, 'derived_from': None, 'replaced_reason': None,
            'created_at': CREATED,
        }

    actors_manifest = _loads(ctx.read_runtime('game/data/actors.json'))
    actor_files = []
    for idx, (actor_key, rel) in enumerate(actors_manifest.items()):
        data = ctx.read_runtime('game/' + rel)
        actor_files.append((idx, actor_key, rel, _loads(data)))

    layouts = []
    cast_assets = []
    members_by_id = {m['member_id']: dict(m) for m in (out.get('member') or [])}

    for idx, actor_key, rel, actor in actor_files:
        actor_id = actor['actorID']
        member_id = actor.get('canonicalMemberID')
        speaker_id = actor.get('speakerID')
        game_cast = actor.get('gameCastID')
        frames = actor.get('frames') or {}
        patches = actor.get('patches') or {}
        bound = any(c.get('cast_id') == game_cast for c in (out.get('cast') or []))
        ui_masks = actor_id == 'actor.lua'
        frame_asset_ids = {}
        patch_asset_ids = {}
        for fk, fpath in frames.items():
            aid = f'asset.member.{member_id}.actor.{fk}'
            kind = _kind_for_frame(fk)
            if member_id == 'M01':
                rev = saeyan_rev(fpath)
            else:
                h, n, w, hgt = hash_game(fpath)
                rev = {
                    'path': fpath, 'path_root': 'game', 'sha256': h, 'bytes': n,
                    'width': w, 'height': hgt, 'source_kind': 'third_party',
                    'source_ref': 'game/' + fpath, 'creator': None,
                    'generator_json': {}, 'license_terms': None, 'rights_status': 'unknown',
                    'derived_from': None, 'replaced_reason': None, 'created_at': CREATED,
                }
            add_asset(aid, kind, member_id, 0, rev)
            frame_asset_ids[fk] = aid
            if bound:
                cast_assets.append({
                    'cast_id': game_cast, 'use': _use_for_frame(fk),
                    'affection_stage': -1, 'emotion_id': '', 'asset_id': aid,
                })
        for pname, spec in patches.items():
            patch_asset_ids[pname] = {}
            for field in ('mask', 'sourceVector'):
                pth = spec.get(field) if isinstance(spec, dict) else None
                if not pth:
                    continue
                if ui_masks:
                    stem = pathlib.PurePosixPath(pth).stem.replace('-', '.')
                    aid = 'asset.ui.' + stem
                    owner = None
                    kind = 'ui'
                else:
                    stem = pathlib.PurePosixPath(pth).name
                    # mask-eyes.png -> mask.eyes ; mask-eyes.svg -> mask.eyes.svg
                    if stem.endswith('.svg'):
                        body = stem[:-4].replace('-', '.') + '.svg'
                    else:
                        body = pathlib.PurePosixPath(stem).stem.replace('-', '.')
                    aid = f'asset.member.{member_id}.actor.{body}'
                    owner = member_id
                    kind = 'ui'
                if member_id == 'M01':
                    rev = saeyan_rev(pth)
                else:
                    h, n, w, hgt = hash_game(pth)
                    rev = {
                        'path': pth, 'path_root': 'game', 'sha256': h, 'bytes': n,
                        'width': w, 'height': hgt, 'source_kind': 'third_party',
                        'source_ref': 'game/' + pth, 'creator': None,
                        'generator_json': {}, 'license_terms': None, 'rights_status': 'unknown',
                        'derived_from': None, 'replaced_reason': None, 'created_at': CREATED,
                    }
                add_asset(aid, kind, owner, 0, rev)
                patch_asset_ids[pname][field] = aid
        key_order = list(actor.keys())
        optional = {k: actor[k] for k in actor if k not in {
            'actorID', 'canonicalMemberID', 'speakerID', 'gameCastID', 'displayNameKo',
            'canvas', 'displaySize', 'anchor', 'frames', 'patches', 'animation', 'geometryNotes',
        }}
        optional['_manifestIndex'] = idx
        optional['_manifestKey'] = actor_key
        optional['_manifestPath'] = rel
        base_id = frame_asset_ids.get('neutral') or next(iter(frame_asset_ids.values()))
        layouts.append({
            'actor_id': actor_id,
            'cast_id': game_cast if bound else None,
            'legacy_cast_id': game_cast,
            'member_id': member_id,
            'speaker_id': speaker_id,
            'base_asset_id': base_id,
            'base_revision': 1,
            'canvas_json': actor.get('canvas'),
            'display_size_json': actor.get('displaySize'),
            'anchor_json': actor.get('anchor'),
            'patches_json': patches,
            'animation_json': actor.get('animation'),
            'geometry_notes': actor.get('geometryNotes'),
            'frame_order_json': list(frames.keys()),
            'frame_assets_json': {'frames': frame_asset_ids, 'patches': patch_asset_ids},
            'key_order_json': key_order,
            'optional_json': optional,
        })
        if member_id and member_id not in members_by_id:
            code = int(member_id[1:])
            members_by_id[member_id] = {
                'member_id': member_id, 'source_version': None, 'canonical_mbti': None,
                'sort_order': code - 1, 'identity_ref': None, 'idol_member_ref': None,
            }

    # Scenes
    bg_by_id = {a.get('id'): a for a in (bg_prov.get('assets') or [])}
    library = bg_prov.get('unchangedExistingBackground') or {}
    new_scenes = []
    for s in out.get('scene') or []:
        path = s['image_path']
        sid = s['scene_id']
        aid = f'asset.scene.{sid}'
        h, n, w, hgt = hash_game(path)
        meta = bg_by_id.get(sid)
        if sid == 'library_day':
            pinned = library.get('sha256')
            if pinned and pinned != h:
                raise CliError('M004', f'phase-1 export differs: {path}')
            source_kind = 'third_party'
            source_ref = library.get('runtimePath') or ('game/' + path)
            gen = {}
        else:
            if meta and meta.get('sha256') and meta['sha256'] != h:
                raise CliError('M004', f'phase-1 export differs: {path}')
            source_kind = 'generated'
            source_ref = (meta or {}).get('promptId') or sid
            gen = bg_prov.get('generator') or {}
        add_asset(aid, 'background', None, 0, {
            'path': path, 'path_root': 'game', 'sha256': h, 'bytes': n,
            'width': w, 'height': hgt, 'source_kind': source_kind,
            'source_ref': source_ref, 'creator': (gen or {}).get('tool'),
            'generator_json': gen or {}, 'license_terms': None, 'rights_status': 'unknown',
            'derived_from': None, 'replaced_reason': None, 'created_at': CREATED,
        })
        row = dict(s)
        row.pop('image_path', None)
        row['asset_id'] = aid
        new_scenes.append(row)
    out['scene'] = new_scenes

    # Audio
    audio_rel = audio_prov.get('asset') or 'game/audio/quiet-pages.ogg'
    audio_path = audio_rel[5:] if audio_rel.startswith('game/') else audio_rel
    h, n, w, hgt = hash_game(audio_path)
    add_asset('asset.audio.quiet_pages', 'audio', None, 0, {
        'path': audio_path, 'path_root': 'game', 'sha256': h, 'bytes': n,
        'width': None, 'height': None, 'source_kind': 'procedural',
        'source_ref': audio_prov.get('source') or audio_rel,
        'creator': audio_prov.get('creator'),
        'generator_json': audio_prov.get('technical') or {},
        'license_terms': audio_prov.get('licenseNote'),
        'rights_status': 'unknown', 'derived_from': None, 'replaced_reason': None,
        'created_at': CREATED,
    })

    # Identity portraits H5–H8
    import_path = ctx.repo_root / PORTRAIT_IMPORT
    portraits_doc = _loads(import_path.read_bytes())
    highlight = highlight_root()
    highlight_ok = highlight.is_dir()
    retired = list(out.get('retired_id') or [])
    member_names = list(out.get('member_name') or [])
    existing_name = {(r['member_id'], r['kind'], r['locale']): r for r in member_names}

    for p in portraits_doc['portraits']:
        mid = p['memberID']
        code = int(mid[1:])
        if mid in members_by_id:
            row = members_by_id[mid]
            row['identity_ref'] = p.get('identityRef')
            row['idol_member_ref'] = p.get('idolMemberRef')
            # keep M01 existing canonical_mbti / sort_order / source_version
            if mid != 'M01':
                row['canonical_mbti'] = p.get('mbti')
                row['sort_order'] = code - 1
        else:
            members_by_id[mid] = {
                'member_id': mid, 'source_version': None, 'canonical_mbti': p.get('mbti'),
                'sort_order': code - 1, 'identity_ref': p.get('identityRef'),
                'idol_member_ref': p.get('idolMemberRef'),
            }
        name = p['nameKo']
        key = (mid, 'full', 'ko')
        if key in existing_name:
            if existing_name[key]['text'] != name:
                raise CliError('M004', f'phase-1 export differs: member_name {mid}')
        else:
            member_names.append({'member_id': mid, 'kind': 'full', 'locale': 'ko', 'text': name})
            existing_name[key] = member_names[-1]
        if mid in FORMER:
            retired.append({
                'id': FORMER[mid], 'id_kind': 'member', 'retired_on': CREATED,
                'reason': TOMBSTONE_REASON, 'replaced_by': mid,
            })
        rev = p['revision']
        gen = dict(rev.get('generator') or {})
        gen['lookMemo'] = p.get('lookMemo')
        gen = _canonical_obj(gen)
        sha, nbytes, width, height = rev['sha256'], rev['bytes'], rev['width'], rev['height']
        portrait_path = highlight / rev['path']
        if highlight_ok and portrait_path.is_file():
            got, n = sha256_and_size(portrait_path)
            if got != sha:
                raise CliError('M004', f'phase-1 export differs: {rev["path"]}')
        add_asset(p['assetID'], p.get('kind') or 'standing', mid, 0 if not p.get('contains_text') else 1, {
            'path': rev['path'], 'path_root': 'highlight_storage', 'sha256': sha, 'bytes': nbytes,
            'width': width, 'height': height, 'source_kind': rev.get('sourceKind') or 'generated',
            'source_ref': rev.get('sourceRef'), 'creator': rev.get('creator'),
            'generator_json': gen, 'license_terms': rev.get('licenseTerms'),
            'rights_status': rev.get('rightsStatus') or 'unknown',
            'derived_from': None, 'replaced_reason': rev.get('replacedReason'),
            'created_at': CREATED,
        })

    # expression_stage image_key -> asset_id if present
    new_expr = []
    for row in out.get('expression_stage') or []:
        r = dict(row)
        if 'image_key' in r:
            r.pop('image_key')
            r.setdefault('asset_id', None)
        new_expr.append(r)
    out['expression_stage'] = new_expr

    out['member'] = [members_by_id[k] for k in sorted(members_by_id, key=lambda m: members_by_id[m]['sort_order'])]
    out['member_name'] = member_names
    out['asset'] = assets
    out['asset_revision'] = revisions
    out['cast_asset'] = cast_assets
    out['actor_layout'] = layouts
    out['retired_id'] = retired
    return out

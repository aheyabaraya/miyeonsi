"""C1 asset checks, actor JSON export, tombstones."""
import json, os, pathlib, re
from .errors import CliError, ExportError
from .images import image_size, sha256_and_size
from .names import current_member_id
from .paths import highlight_root

ASSET_ID_RE = re.compile(r'^asset\.(member\.M[0-9]{2}|scene|audio|ui)\.[a-z0-9_.-]+$')
STAGES = (0, 20, 40, 60, 80)
SHA_RE = re.compile(r'^[0-9a-f]{64}$')
KIND_TABLE = {
    'event': ('event', 'event_id'),
    'beat': ('template_beat', 'beat_id'),
    'option': ('choice_option', 'option_id'),
    'line': ('event_line', 'line_id'),
    'cast': ('cast', 'cast_id'),
    'member': ('member', 'member_id'),
    'asset': ('asset', 'asset_id'),
}
EMOTION_IDS = ('sulk', 'jealousy', 'hurt', 'disappointment', 'wariness', 'flutter', 'moved')


def _rows(conn, sql, *args):
    import sqlite3
    conn.row_factory = sqlite3.Row
    return [dict(r) for r in conn.execute(sql, args)]


def parse_json(value):
    if value is None:
        return None
    if isinstance(value, (dict, list)):
        return value
    return json.loads(value)


def current_revision_row(revisions, asset_id, current):
    hits = [r for r in revisions if r['asset_id'] == asset_id and r['revision'] == current]
    if len(hits) != 1:
        raise CliError('A001', f'missing current revision for {asset_id}')
    return hits[0]


def resolve_disk_path(rev, runtime_root):
    rel = rev['path']
    if rel.startswith('/') or '..' in pathlib.PurePosixPath(rel).parts:
        raise CliError('A001', f'illegal asset path {rev["asset_id"]}: {rel}')
    if rev['path_root'] == 'game':
        return pathlib.Path(runtime_root) / 'game' / rel
    return highlight_root() / rel


def used_asset_ids(conn):
    used = set()
    for r in _rows(conn, 'SELECT asset_id FROM scene'):
        if r['asset_id']:
            used.add(r['asset_id'])
    for r in _rows(conn, 'SELECT asset_id FROM expression_stage'):
        if r['asset_id']:
            used.add(r['asset_id'])
    for r in _rows(conn, 'SELECT asset_id FROM cast_asset'):
        used.add(r['asset_id'])
    for r in _rows(conn, 'SELECT base_asset_id, frame_assets_json FROM actor_layout'):
        used.add(r['base_asset_id'])
        mapping = parse_json(r['frame_assets_json']) or {}
        frames = mapping.get('frames') if isinstance(mapping, dict) else None
        if isinstance(frames, dict):
            used.update(v for v in frames.values() if v)
        elif isinstance(mapping, dict):
            for v in mapping.values():
                if isinstance(v, str):
                    used.add(v)
        patches = mapping.get('patches') if isinstance(mapping, dict) else None
        if isinstance(patches, dict):
            for fields in patches.values():
                if isinstance(fields, dict):
                    used.update(v for v in fields.values() if v)
    for r in _rows(conn, 'SELECT derived_from FROM asset_revision'):
        if r['derived_from']:
            used.add(r['derived_from'])
    return used


def exported_cast_ids(conn):
    return [r['cast_id'] for r in _rows(conn, 'SELECT cast_id FROM "cast" ORDER BY display_order')]


def check_asset_ids(assets):
    for a in assets:
        if not ASSET_ID_RE.match(a['asset_id']):
            raise CliError('A001', f'invalid asset id {a["asset_id"]}')


def check_cast_asset_owners(conn, current_by_cast):
    assets = {a['asset_id']: a for a in _rows(conn, 'SELECT * FROM asset')}
    for ca in _rows(conn, 'SELECT * FROM cast_asset'):
        a = assets.get(ca['asset_id'])
        if a is None:
            raise CliError('A001', f'missing asset file {ca["asset_id"]}:')
        if a['kind'] == 'ui' or a['member_id'] is None:
            continue
        mid = current_by_cast.get(ca['cast_id'])
        if mid is None:
            raise CliError('N001', f'missing approved assignment for exported cast {ca["cast_id"]}')
        if a['member_id'] != mid:
            raise CliError('N001', f'cast asset {ca["asset_id"]} does not belong to current member of {ca["cast_id"]}')


def check_tombstones(conn):
    retired = _rows(conn, 'SELECT * FROM retired_id')
    live = {}
    for kind, (table, col) in KIND_TABLE.items():
        live[kind] = {r['id'] for r in _rows(conn, f'SELECT "{col}" AS id FROM "{table}"')}
    ending_events = {r['event_id'] for r in _rows(conn, 'SELECT event_id FROM ending')}
    close_ids = {r['common_close_ending_id'] for r in _rows(conn, 'SELECT common_close_ending_id FROM ruleset')}
    close_events = set()
    for eid in close_ids:
        row = _rows(conn, 'SELECT event_id FROM ending WHERE ending_id=?', eid)
        if row:
            close_events.add(row[0]['event_id'])
    by_kind = {}
    for r in retired:
        by_kind.setdefault(r['id_kind'], set()).add(r['id'])
        if r['id_kind'] == 'event' and (r['id'] in ending_events or r['id'] in close_events):
            raise CliError('C402', f'ending event ID cannot be retired: {r["id"]}')
        if r['id'] in live.get(r['id_kind'], ()):
            raise CliError('C401', f'retired {r["id_kind"]} ID reused: {r["id"]}')
    for r in retired:
        repl = r['replaced_by']
        if not repl:
            continue
        kind = r['id_kind']
        if repl == r['id'] or repl in by_kind.get(kind, ()):
            raise CliError('C401', f'retired {kind} ID reused: {r["id"]}')
        if repl not in live.get(kind, ()):
            raise CliError('C401', f'retired {kind} ID reused: {r["id"]}')


def collect_asset_warnings(conn, channel, runtime_root, exported_casts):
    """Return warning tuples (code, sort_id, message). Raises CliError on hard failures."""
    assets = _rows(conn, 'SELECT * FROM asset')
    revisions = _rows(conn, 'SELECT * FROM asset_revision')
    layouts = _rows(conn, 'SELECT * FROM actor_layout')
    check_asset_ids(assets)
    used = used_asset_ids(conn)
    warnings = []
    highlight = highlight_root()
    highlight_ok = highlight.is_dir()
    unverified = 0
    rev_by_asset = {}
    for r in revisions:
        if not SHA_RE.match(r['sha256'] or ''):
            raise CliError('A002', f'{r["asset_id"]}: expected 64 lowercase hex, got {r["sha256"]}')
        rev_by_asset.setdefault(r['asset_id'], []).append(r)

    asset_by_id = {a['asset_id']: a for a in assets}
    for a in assets:
        cur = current_revision_row(revisions, a['asset_id'], a['current_revision'])
        is_used = a['asset_id'] in used
        if is_used and cur['path_root'] != 'game':
            raise CliError('A004', f'used asset outside game root {a["asset_id"]}')
        disk = resolve_disk_path(cur, runtime_root)
        if cur['path_root'] == 'highlight_storage':
            if not highlight_ok:
                unverified += 1
            elif not disk.is_file():
                if is_used:
                    raise CliError('A001', f'missing asset file {a["asset_id"]}: {cur["path"]}')
                unverified += 1
            else:
                got, n = sha256_and_size(disk)
                if got != cur['sha256']:
                    raise CliError('A002', f'SHA-256 mismatch {a["asset_id"]}: expected {cur["sha256"]}, got {got}')
                if n != cur['bytes']:
                    raise CliError('A002', f'SHA-256 mismatch {a["asset_id"]}: expected {cur["sha256"]}, got {got}')
        else:
            if not disk.is_file():
                raise CliError('A001', f'missing asset file {a["asset_id"]}: {cur["path"]}')
            got, n = sha256_and_size(disk)
            if got != cur['sha256']:
                raise CliError('A002', f'SHA-256 mismatch {a["asset_id"]}: expected {cur["sha256"]}, got {got}')
        if is_used and channel == 'release' and cur['rights_status'] != 'cleared_for_release':
            raise CliError('A003', f'used asset rights not cleared for release {a["asset_id"]}: {cur["rights_status"]}')
        if not is_used:
            warnings.append(('A101', a['asset_id'], f'unused asset {a["asset_id"]}'))

    if unverified:
        warnings.append(('A104', '', f'highlight storage unavailable; {unverified} revisions not verified'))

    grid_casts = {
        r['cast_id']
        for r in _rows(conn, "SELECT DISTINCT cast_id FROM cast_asset WHERE use='emotion'")
    }
    emotion_cells = {}
    for ca in _rows(conn, "SELECT * FROM cast_asset WHERE use='emotion'"):
        emotion_cells.setdefault(ca['cast_id'], set()).add((ca['affection_stage'], ca['emotion_id']))
    for cid in sorted(grid_casts):
        filled = sum(
            1
            for st in STAGES
            for eid in EMOTION_IDS
            if (st, eid) in emotion_cells.get(cid, ())
        )
        if filled < 35:
            warnings.append(('A105', cid, f'expression grid {cid}: {filled}/35 filled'))
    expr_assets = {}
    for ca in _rows(conn, "SELECT * FROM cast_asset WHERE use='expression_stage'"):
        expr_assets.setdefault(ca['cast_id'], set()).add(ca['affection_stage'])
    for cid in exported_casts:
        if cid in grid_casts:
            continue
        for st in STAGES:
            has_row = st in expr_assets.get(cid, ())
            if not has_row:
                warnings.append(('A102', f'{cid}:{st:03d}', f'expression stage {st} falls back to base for {cid}'))

    for lay in layouts:
        base = asset_by_id.get(lay['base_asset_id'])
        if base is None:
            raise CliError('A001', f'missing asset file {lay["base_asset_id"]}:')
        if lay['base_revision'] != base['current_revision']:
            cid = lay['cast_id'] or lay['legacy_cast_id']
            warnings.append((
                'A103', cid,
                f'layout base revision stale {cid}: layout {lay["base_revision"]}, current {base["current_revision"]}',
            ))
    warnings.sort(key=lambda w: (w[0], w[1]))
    return warnings


def _current_path(conn, asset_id):
    a = _rows(conn, 'SELECT * FROM asset WHERE asset_id=?', asset_id)
    if not a:
        raise CliError('A001', f'missing asset file {asset_id}:')
    rev = _rows(
        conn, 'SELECT * FROM asset_revision WHERE asset_id=? AND revision=?',
        asset_id, a[0]['current_revision'],
    )
    if not rev:
        raise CliError('A001', f'missing asset file {asset_id}:')
    return rev[0]['path']


def build_actor_object(conn, layout, names, current_members):
    key_order = parse_json(layout['key_order_json'])
    optional = parse_json(layout['optional_json']) or {}
    frame_assets = parse_json(layout['frame_assets_json']) or {}
    frame_order = parse_json(layout['frame_order_json']) or []
    patches = parse_json(layout['patches_json'])
    bound = layout['cast_id'] is not None
    cid = layout['cast_id']
    derived = {}
    if bound:
        mid = current_members.get(cid)
        full = (names.get(cid) or {}).get(('full', 'ko'))
        cast_row = _rows(conn, 'SELECT * FROM "cast" WHERE cast_id=?', cid)[0]
        derived = {
            'canonicalMemberID': mid,
            'speakerID': cast_row['speaker_id'],
            'gameCastID': cid,
            'displayNameKo': full,
        }
    else:
        derived = {
            'canonicalMemberID': layout['member_id'],
            'speakerID': layout['speaker_id'],
            'gameCastID': layout['legacy_cast_id'],
        }
    frames_map = frame_assets.get('frames') if isinstance(frame_assets, dict) else frame_assets
    patch_map = frame_assets.get('patches') if isinstance(frame_assets, dict) else {}
    if bound:
        uses = {
            (r['use'], r['affection_stage'], r['emotion_id']): r['asset_id']
            for r in _rows(conn, 'SELECT * FROM cast_asset WHERE cast_id=?', cid)
        }
        use_for_frame = {'neutral': 'base', 'blink': 'blink', 'talk': 'talk', 'smile': 'smile'}
        for fk, use in use_for_frame.items():
            aid = uses.get((use, -1, ''))
            if aid:
                frames_map = dict(frames_map or {})
                frames_map[fk] = aid
    frames_out = {}
    for fk in frame_order:
        aid = (frames_map or {}).get(fk)
        if not aid:
            raise CliError('A001', f'missing asset file {layout["actor_id"]}.{fk}:')
        frames_out[fk] = _current_path(conn, aid)
    patches_out = json.loads(json.dumps(patches)) if patches is not None else None
    if isinstance(patches_out, dict) and isinstance(patch_map, dict):
        for pname, fields in patch_map.items():
            target = patches_out.setdefault(pname, {})
            if isinstance(fields, dict):
                for field, aid in fields.items():
                    target[field] = _current_path(conn, aid)
    stored_scalars = {
        'actorID': layout['actor_id'],
        'canvas': parse_json(layout['canvas_json']),
        'displaySize': parse_json(layout['display_size_json']),
        'anchor': parse_json(layout['anchor_json']),
        'geometryNotes': layout['geometry_notes'],
        'animation': parse_json(layout['animation_json']),
    }
    obj = {}
    for k in key_order:
        if k == 'frames':
            obj[k] = frames_out
        elif k == 'patches':
            obj[k] = patches_out
        elif k in derived:
            obj[k] = derived[k]
        elif k in stored_scalars and stored_scalars[k] is not None:
            obj[k] = stored_scalars[k]
        elif k in optional and not str(k).startswith('_'):
            obj[k] = optional[k]
    return obj, optional


def export_actor_texts(conn, names, current_members):
    """Return (actors_manifest_text, {runtime_relpath: text}) in stored manifest order."""
    layouts = _rows(conn, 'SELECT * FROM actor_layout')
    items = []
    for lay in layouts:
        optional = parse_json(lay['optional_json']) or {}
        items.append((
            optional.get('_manifestIndex', 0),
            optional.get('_manifestKey') or lay['actor_id'],
            optional.get('_manifestPath') or ('data/' + lay['actor_id'].replace('actor.', '') + '_actor.json'),
            lay,
        ))
    items.sort(key=lambda x: (x[0], x[1]))
    manifest = {}
    texts = {}
    for _idx, key, rel, lay in items:
        obj, _opt = build_actor_object(conn, lay, names, current_members)
        texts['game/data/' + pathlib.Path(rel).name] = json.dumps(obj, ensure_ascii=False, indent=2) + '\n'
        manifest[key] = rel
    manifest_text = json.dumps(manifest, ensure_ascii=False, indent=2) + '\n'
    texts['game/data/actors.json'] = manifest_text
    return texts


def scene_path_map(conn):
    out = {}
    for s in _rows(conn, 'SELECT * FROM scene ORDER BY sort_order'):
        out[s['scene_id']] = _current_path(conn, s['asset_id'])
    return out

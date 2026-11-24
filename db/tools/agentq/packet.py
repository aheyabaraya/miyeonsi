"""Build a scene packet and prompt file from content.db."""
import json, os, pathlib, sqlite3, tempfile
from .hashing import AgentqError, canonical, input_hash, resolve_repo_path, sha256_bytes
from . import store

PROMPT_TEMPLATE_ID = 'heroine_reaction.v1'
PLACEHOLDER = ('{{packet}}', '{{persona}}', '{{voice}}', '{{inputHash}}')


def open_content(path):
    path = pathlib.Path(path)
    if not path.is_file():
        raise AgentqError('P001', f'content db not found: {path}')
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys=ON')
    return conn


def load_registry(path):
    path = pathlib.Path(path)
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except OSError as e:
        raise AgentqError('P007', f'cannot read registry: {e}') from e
    except json.JSONDecodeError as e:
        raise AgentqError('P007', f'invalid registry JSON: {e}') from e
    if not isinstance(data, dict) or 'persona' not in data or 'voice' not in data or 'execution' not in data:
        raise AgentqError('P007', 'registry is missing persona, voice, or execution')
    if not isinstance(data['persona'], list) or not isinstance(data['voice'], list):
        raise AgentqError('P007', 'registry persona/voice must be arrays')
    exe = data['execution']
    if not isinstance(exe, dict) or any(k not in exe for k in ('host', 'provider', 'model', 'effort')):
        raise AgentqError('P007', 'registry execution is incomplete')
    for kind in ('persona', 'voice'):
        seen = {}
        for rec in data[kind]:
            if not isinstance(rec, dict) or any(k not in rec for k in ('castID', 'id', 'version', 'path')):
                raise AgentqError('P007', f'registry {kind} record is incomplete')
            cid = rec['castID']
            if cid in seen:
                raise AgentqError('P007', f'ambiguous {kind} for cast {cid}')
            seen[cid] = rec
        data[kind + '_by_cast'] = seen
    return data


def load_cast_assets(ctx, cast_id):
    reg = load_registry(ctx.registry_path)
    persona = reg['persona_by_cast'].get(cast_id)
    voice = reg['voice_by_cast'].get(cast_id)
    if persona is None or voice is None:
        raise AgentqError('P007', f'no persona/voice registered for cast {cast_id}')
    ppath, pbytes = resolve_repo_path(ctx.repo_root, persona['path'], 'persona')
    vpath, vbytes = resolve_repo_path(ctx.repo_root, voice['path'], 'voice')
    try:
        ptext = pbytes.decode('utf-8')
        vtext = vbytes.decode('utf-8')
    except UnicodeDecodeError as e:
        raise AgentqError('P007', f'unreadable persona/voice encoding: {e}') from e
    return {
        'persona': {'id': persona['id'], 'version': persona['version'], 'sha256': sha256_bytes(pbytes),
                    'path': ppath, 'text': ptext},
        'voice': {'id': voice['id'], 'version': voice['version'], 'sha256': sha256_bytes(vbytes),
                  'path': vpath, 'text': vtext},
        'execution': {k: reg['execution'][k] for k in ('host', 'provider', 'model', 'effort')},
    }


def load_prompt(ctx):
    path = pathlib.Path(ctx.prompt_path)
    try:
        data = path.read_bytes()
        text = data.decode('utf-8')
    except OSError as e:
        raise AgentqError('P007', f'cannot read prompt template: {e}') from e
    except UnicodeDecodeError as e:
        raise AgentqError('P007', f'unreadable prompt template: {e}') from e
    return {'templateID': PROMPT_TEMPLATE_ID, 'sha256': sha256_bytes(data), 'text': text, 'path': path}


def build_bundle(packet, assets, prompt, execution=None):
    exe = execution or assets['execution']
    bundle = {
        'packet': packet,
        'persona': {'id': assets['persona']['id'], 'version': assets['persona']['version'],
                    'sha256': assets['persona']['sha256']},
        'voice': {'id': assets['voice']['id'], 'version': assets['voice']['version'],
                  'sha256': assets['voice']['sha256']},
        'prompt': {'templateID': prompt['templateID'], 'sha256': prompt['sha256']},
        'outputSchemaVersion': 1,
        'execution': {'host': exe['host'], 'provider': exe['provider'], 'model': exe['model'], 'effort': exe['effort']},
    }
    return bundle, input_hash(bundle)


def _nonblank(v):
    return isinstance(v, str) and v.strip() != ''


def build_packet_object(conn, event_id, beat_id, cast_id):
    event = conn.execute('SELECT * FROM event WHERE event_id=?', (event_id,)).fetchone()
    if event is None:
        raise AgentqError('P001', f'event not found: {event_id}')
    expected_beat = event_id + '.choice'
    if beat_id != expected_beat:
        raise AgentqError('P008', f'unknown beat: {beat_id} (expected {expected_beat})')
    choice = conn.execute('SELECT * FROM choice WHERE event_id=?', (event_id,)).fetchone()
    if choice is None:
        raise AgentqError('P002', f'choice not found: {event_id}')
    options = conn.execute(
        'SELECT * FROM choice_option WHERE event_id=? ORDER BY display_order, option_id',
        (event_id,),
    ).fetchall()
    if len(options) != 3:
        raise AgentqError('P003', f'choice requires exactly 3 options: {event_id} (found {len(options)})')
    orders = [o['display_order'] for o in options]
    if len(set(orders)) != 3:
        raise AgentqError('P005', f'duplicate display order: {event_id}')
    for o in options:
        if not _nonblank(o['text']):
            raise AgentqError('P006', f'blank option text: {o["option_id"]}')
    cast = conn.execute('SELECT * FROM "cast" WHERE cast_id=?', (cast_id,)).fetchone()
    if cast is None or not _nonblank(cast['speaker_id']):
        raise AgentqError('P004', f'cast not found: {cast_id}')
    present = [r['cast_id'] for r in conn.execute(
        "SELECT cast_id FROM event_cast_binding WHERE event_id=? AND role='active' ORDER BY seq, cast_id",
        (event_id,),
    )]
    if cast_id not in present:
        raise AgentqError('P004', f'cast not in active bindings: {cast_id}')
    poles = {r['option_id']: r['pole'] for r in conn.execute(
        'SELECT a.option_id, a.pole FROM choice_option_appeal a '
        'JOIN choice_option o ON o.option_id=a.option_id WHERE o.event_id=?',
        (event_id,),
    )}
    purpose = event['purpose'] if isinstance(event['purpose'], str) else ''
    situation = purpose.strip() if purpose and purpose.strip() else (event['title'] or '')
    if not _nonblank(situation):
        raise AgentqError('P001', f'event has no situation text: {event_id}')
    packet = {
        'packetSchemaVersion': 1,
        'eventID': event_id,
        'beatID': expected_beat,
        'beatPhase': 'development',
        'situation': situation,
        'situationTag': None,
        'location': {'id': None, 'origin': None, 'sourcePage': None},
        'castID': cast_id,
        'presentCastIDs': list(present),
        'stateKinds': [],
        'state': {},
        'options': [
            {'optionID': o['option_id'], 'text': o['text'], 'pole': poles.get(o['option_id'])}
            for o in options
        ],
    }
    return packet, cast['speaker_id']


def render_prompt(template, packet, assets, h):
    rendered = (
        template
        .replace('{{packet}}', json.dumps(packet, ensure_ascii=False, sort_keys=True, separators=(',', ':')))
        .replace('{{persona}}', json.dumps(assets['persona']['text'], ensure_ascii=False))
        .replace('{{voice}}', json.dumps(assets['voice']['text'], ensure_ascii=False))
        .replace('{{inputHash}}', h)
    )
    leftover = [p for p in PLACEHOLDER if p in rendered]
    if leftover:
        raise AgentqError('P007', 'unresolved prompt placeholders: ' + ', '.join(leftover))
    if '{{' in rendered:
        raise AgentqError('P007', 'unresolved prompt placeholders')
    return rendered


def verify_on_disk_hashes(ctx, bundle, assets=None, prompt=None):
    """Re-read persona/voice/prompt files and require hashes to match the bundle."""
    assets = assets or load_cast_assets(ctx, bundle['packet']['castID'])
    prompt = prompt or load_prompt(ctx)
    if assets['persona']['sha256'] != bundle['persona']['sha256']:
        raise AgentqError('I006', 'persona bytes do not match the packet bundle')
    if assets['persona']['id'] != bundle['persona']['id'] or assets['persona']['version'] != bundle['persona']['version']:
        raise AgentqError('I006', 'persona identity does not match the packet bundle')
    if assets['voice']['sha256'] != bundle['voice']['sha256']:
        raise AgentqError('I006', 'voice bytes do not match the packet bundle')
    if assets['voice']['id'] != bundle['voice']['id'] or assets['voice']['version'] != bundle['voice']['version']:
        raise AgentqError('I006', 'voice identity does not match the packet bundle')
    if prompt['sha256'] != bundle['prompt']['sha256'] or prompt['templateID'] != bundle['prompt']['templateID']:
        raise AgentqError('I006', 'prompt bytes do not match the packet bundle')
    return assets, prompt


def load_packet_doc(path):
    path = pathlib.Path(path)
    try:
        doc = json.loads(path.read_text(encoding='utf-8'))
    except OSError as e:
        raise AgentqError('I006', f'cannot read packet: {e}') from e
    except json.JSONDecodeError as e:
        raise AgentqError('I006', f'invalid packet JSON: {e}') from e
    if not isinstance(doc, dict) or set(doc) != {'inputHash', 'sampleIndex', 'bundle'}:
        raise AgentqError('I006', 'packet file must contain inputHash, sampleIndex, bundle')
    if not isinstance(doc['inputHash'], str) or len(doc['inputHash']) != 64:
        raise AgentqError('I006', 'packet inputHash is not a 64-character hex digest')
    if type(doc['sampleIndex']) is not int or doc['sampleIndex'] < 0:
        raise AgentqError('I006', 'packet sampleIndex must be a nonnegative integer')
    bundle = doc['bundle']
    if not isinstance(bundle, dict):
        raise AgentqError('I006', 'packet bundle is not an object')
    recomputed = input_hash(bundle)
    if recomputed != doc['inputHash']:
        raise AgentqError('I006', 'packet inputHash does not match the bundle')
    return doc, recomputed


def cmd_packet(ctx, event_id, beat_id, cast_id, sample, out_dir):
    if type(sample) is not int or sample < 0:
        raise AgentqError('P009', 'sample_index must be >= 0')
    conn = open_content(ctx.content_db)
    try:
        packet, _speaker = build_packet_object(conn, event_id, beat_id, cast_id)
    finally:
        conn.close()
    assets = load_cast_assets(ctx, cast_id)
    prompt = load_prompt(ctx)
    bundle, h = build_bundle(packet, assets, prompt)
    agent = store.open_agent_db(ctx.agent_db)
    try:
        hit = store.cached_ok_run(agent, h, sample)
    finally:
        agent.close()
    if hit is not None:
        print(f'CACHED {hit["run_id"]}')
        return 0
    rendered = render_prompt(prompt['text'], packet, assets, h)
    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    doc = {'inputHash': h, 'sampleIndex': sample, 'bundle': bundle}
    pkt_text = canonical(doc) + '\n'
    prompt_text = rendered if rendered.endswith('\n') else rendered + '\n'
    pkt_path, prompt_path = out / 'packet.json', out / 'prompt.md'
    prev_pkt = pkt_path.read_bytes() if pkt_path.exists() else None
    prev_prompt = prompt_path.read_bytes() if prompt_path.exists() else None
    fd1, tmp1 = tempfile.mkstemp(prefix='.packet.json.', dir=str(out), text=True)
    fd2, tmp2 = tempfile.mkstemp(prefix='.prompt.md.', dir=str(out), text=True)
    t1, t2 = pathlib.Path(tmp1), pathlib.Path(tmp2)
    replaced_pkt = False
    try:
        with os.fdopen(fd1, 'w', encoding='utf-8') as fh:
            fh.write(pkt_text)
            fh.flush()
            os.fsync(fh.fileno())
        with os.fdopen(fd2, 'w', encoding='utf-8') as fh:
            fh.write(prompt_text)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(t1, pkt_path)
        replaced_pkt = True
        os.replace(t2, prompt_path)
    except Exception:
        t1.unlink(missing_ok=True)
        t2.unlink(missing_ok=True)
        if replaced_pkt:
            if prev_pkt is None:
                pkt_path.unlink(missing_ok=True)
            else:
                pkt_path.write_bytes(prev_pkt)
        raise
    print(f'NEW {h}')
    return 0

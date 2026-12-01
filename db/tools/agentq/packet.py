"""Build a scene packet and prompt file from content.db."""
import json, os, pathlib, re, sqlite3, tempfile
from .hashing import AgentqError, canonical, input_hash, resolve_repo_path, sha256_bytes
from . import contracts, store

PROMPT_TEMPLATE_ID = 'heroine_reaction.v3'
# Packet v3 (scene beats, generation pipeline 2026-11-27): v2 + castBinding + sceneContext, rule cell per option.
# v5 (review gate PR): relation source block. v6 (local-edit PR): + editing rules from the model-context pack in the packet.
# v8 (line graph PR revert, 2026-11-29): the v5 text plus one sentence for -5; it made lines name the feeling and was
# dropped (Founder, 2026-11-29): the default is v5 again, exactly. The v8 file stays as history and cannot be loaded.
SCENE_PROMPT_TEMPLATE_ID = 'heroine_reaction.v5'
SCENE_PROMPT_V6 = 'heroine_reaction.v6'
# v9 (scene-script experiment, 2026-11-30): the same scene packet v3, shown to the model as a script in play order
# (`scriptgen`), behind a flag; the default stays v5.
SCRIPT_PROMPT_TEMPLATE_ID = 'heroine_reaction.v9'
SCENE_PACKET_SCHEMA_VERSION = 3
# Batch packet (line graph PR, 2026-11-29): the scene packets (v3) of every beat one heroine reacts to in one event,
# one model call per heroine and event. `beat_packet` hands every consumer of a run's packet its exact v3 beat packet.
BATCH_PACKET_SCHEMA_VERSION = 4
BATCH_PROMPT_TEMPLATE_ID = 'heroine_reaction.v7'
BATCH_OUTPUT_SCHEMA_VERSION = 4
SCENE_OPTION_KEYS = ('optionID', 'text', 'pole', 'intentID', 'flow', 'ruleDelta', 'ruleTag')
SLOT_TOKEN = '{slot:'
PLACEHOLDER = ('{{packet}}', '{{persona}}', '{{voice}}', '{{inputHash}}', '{{script}}')
VALID_STAGES = {0, 20, 40, 60, 80}
VALID_FLOWS = ('next_beat', 'end_event', 'next_if_positive')
DEFAULT_STAGE_RANGES = pathlib.Path('build') / 'eventsys' / 'stage_ranges.jsonl'
MONTH_RE = re.compile(r'^[0-9]{4}-(0[1-9]|1[0-2])$')
SHA256_RE = re.compile(r'^[0-9a-f]{64}$')
OUTPUT_SCHEMA_VERSION = 3
PACKET_SCHEMA_VERSION = 2
PROVENANCE_REGISTRIES = ('situation_tags', 'type_traps')
PACKET_OPTION_KEYS = ('optionID', 'text', 'pole', 'intentID', 'flow')
PACKET_LOCATION_KEYS = ('id', 'origin', 'sourcePage')
PACKET_PROVENANCE_KEYS = ('registry', 'commit', 'sha256')
PACKET_KEYS_COMMON_TAIL = (
    'castID', 'month', 'relation', 'speechTiers', 'affectionStage',
    'presentCastIDs', 'stateKinds', 'state', 'options',
)
I006_PACKET = 'packet object is not packetSchemaVersion 2'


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


def load_prompt(ctx, template_id=PROMPT_TEMPLATE_ID):
    """The prompt template for a packet: v3 for packet v2, v4 (same directory) for scene packet v3."""
    if template_id not in (PROMPT_TEMPLATE_ID, SCENE_PROMPT_TEMPLATE_ID, SCENE_PROMPT_V6, BATCH_PROMPT_TEMPLATE_ID,
                           SCRIPT_PROMPT_TEMPLATE_ID):
        raise AgentqError('I006', f'unknown prompt template: {template_id}')
    path = pathlib.Path(ctx.prompt_path)
    if template_id != PROMPT_TEMPLATE_ID:
        path = path.with_name(template_id + '.md')
    try:
        data = path.read_bytes()
        text = data.decode('utf-8')
    except OSError as e:
        raise AgentqError('P007', f'cannot read prompt template: {e}') from e
    except UnicodeDecodeError as e:
        raise AgentqError('P007', f'unreadable prompt template: {e}') from e
    return {'templateID': template_id, 'sha256': sha256_bytes(data), 'text': text, 'path': path}


def prompt_id_for(packet):
    if packet.get('packetSchemaVersion') == BATCH_PACKET_SCHEMA_VERSION:
        return BATCH_PROMPT_TEMPLATE_ID
    if packet.get('packetSchemaVersion') == SCENE_PACKET_SCHEMA_VERSION:
        return SCENE_PROMPT_V6 if has_model_context(packet) else SCENE_PROMPT_TEMPLATE_ID
    return PROMPT_TEMPLATE_ID


def has_model_context(packet):
    """A scene packet carries the pinned editing rules (`sceneContext.modelContext`) only for prompt v6 and the batch
    prompt v7; the default prompt (v5, see SCENE_PROMPT_TEMPLATE_ID) does not read them."""
    return isinstance(packet, dict) and 'modelContext' in (packet.get('sceneContext') or {})


def is_scored_only(packet):
    """A scene packet built with `scored_only` holds only options that have a rule score. (A packet whose options all have
    one reads the same either way, so the packet decides which build to compare against at ingest.)"""
    return (isinstance(packet, dict) and packet.get('packetSchemaVersion') == SCENE_PACKET_SCHEMA_VERSION
            and bool(packet.get('options')) and all(o.get('ruleDelta') is not None for o in packet['options']))


def is_skip_authored(packet):
    """A scene packet built with `skip_authored` (script experiment) names the options it left out because the heroine
    already has an authored line for them (`sceneContext.authoredSkipped`, possibly empty)."""
    return (isinstance(packet, dict) and packet.get('packetSchemaVersion') == SCENE_PACKET_SCHEMA_VERSION
            and 'authoredSkipped' in (packet.get('sceneContext') or {}))


def is_batch_packet(pkt):
    return isinstance(pkt, dict) and pkt.get('packetSchemaVersion') == BATCH_PACKET_SCHEMA_VERSION


def beat_packet(pkt, beat_id):
    """The scene packet (v3) of one beat of a run's stored packet.

    A batch run (packet schema 4) holds one v3 packet per beat; every other run's packet is the beat packet itself.
    Everything that reads a stored run packet for a candidate (voice context, rule state, relation, option text)
    asks through this function, so a batch run and a single-beat run are read the same way. A beat the batch does
    not hold gives {} (the caller treats it like a missing packet)."""
    if is_batch_packet(pkt):
        return next((b for b in pkt.get('beats') or [] if b.get('beatID') == beat_id), {})
    return pkt if isinstance(pkt, dict) else {}


def build_bundle(packet, assets, prompt, execution=None, output_schema_version=None):
    exe = execution or assets['execution']
    bundle = {
        'packet': packet,
        'persona': {'id': assets['persona']['id'], 'version': assets['persona']['version'],
                    'sha256': assets['persona']['sha256']},
        'voice': {'id': assets['voice']['id'], 'version': assets['voice']['version'],
                  'sha256': assets['voice']['sha256']},
        'prompt': {'templateID': prompt['templateID'], 'sha256': prompt['sha256']},
        'outputSchemaVersion': output_schema_version or OUTPUT_SCHEMA_VERSION,
        'execution': {'host': exe['host'], 'provider': exe['provider'], 'model': exe['model'], 'effort': exe['effort']},
    }
    return bundle, input_hash(bundle)


def _nonblank(v):
    return isinstance(v, str) and v.strip() != ''


def _is_int(v):
    return type(v) is int


def stage_ranges_path(ctx):
    path = getattr(ctx, 'stage_ranges_path', None)
    if path is not None:
        return pathlib.Path(path)
    return pathlib.Path(ctx.repo_root) / DEFAULT_STAGE_RANGES


def load_stage_ranges(path):
    path = pathlib.Path(path)
    if not path.is_file():
        return {}
    try:
        raw = path.read_text(encoding='utf-8')
    except OSError as e:
        raise AgentqError('P013', f'invalid stages for beat {path}') from e
    out = {}
    for n, line in enumerate(raw.splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as e:
            raise AgentqError('P013', f'invalid stages for beat line {n}') from e
        if not isinstance(row, dict):
            raise AgentqError('P013', f'invalid stages for beat line {n}')
        # eventsys.ranges.v1 (formulas 5.2½, F44): event_id/beat_id are the design event and scene-fill
        # scene IDs; the seed IDs agentq works with are game_event_id/game_beat_id.
        key = (row.get('game_event_id'), row.get('game_beat_id'), row.get('game_cast_id'))
        out[key] = row
    return out


def stage_range_row(ctx, event_id, beat_id, cast_id):
    """Range row for seed event/beat IDs and a cast (keys game_event_id, game_beat_id, game_cast_id)."""
    return load_stage_ranges(stage_ranges_path(ctx)).get((event_id, beat_id, cast_id))


def validate_stages_list(stages, beat_id):
    if not isinstance(stages, list) or not stages:
        raise AgentqError('P013', f'invalid stages for beat {beat_id}')
    prev = None
    seen = set()
    for s in stages:
        if not _is_int(s) or s not in VALID_STAGES:
            raise AgentqError('P013', f'invalid stages for beat {beat_id}')
        if s in seen or (prev is not None and s <= prev):
            raise AgentqError('P013', f'invalid stages for beat {beat_id}')
        seen.add(s)
        prev = s
    return list(stages)


def _p015(beat_id, cast_id):
    raise AgentqError('P015', f'no speech tiers/month for {beat_id} {cast_id}')


def validate_speech_tiers(tiers, beat_id, cast_id):
    if not isinstance(tiers, list) or not tiers:
        _p015(beat_id, cast_id)
    order = {name: i for i, name in enumerate(contracts.SPEECH_TIERS)}
    prev = None
    seen = set()
    for t in tiers:
        if t not in order or t in seen or (prev is not None and order[t] <= order[prev]):
            _p015(beat_id, cast_id)
        seen.add(t)
        prev = t
    return list(tiers)


def validate_event_month(month, beat_id, cast_id):
    if not isinstance(month, str) or not MONTH_RE.match(month):
        _p015(beat_id, cast_id)
    return month


def _range_identity(stage_range, beat_id, cast_id, split):
    h = stage_range.get('input_hash') if isinstance(stage_range, dict) else None
    v = stage_range.get('calc_version') if isinstance(stage_range, dict) else None
    if not isinstance(h, str) or not h.strip() or not isinstance(v, str) or not v.strip():
        if split:
            raise AgentqError('P013', f'invalid stages for beat {beat_id}')
        _p015(beat_id, cast_id)
    return h, v


def _affection_stages(stage_range, beat_id, cast_id, split, split_stages=None):
    if split:
        return list(split_stages)
    try:
        return validate_stages_list(stage_range.get('stages') if isinstance(stage_range, dict) else None, beat_id)
    except AgentqError as e:
        if e.code == 'P013':
            _p015(beat_id, cast_id)
        raise


def packet_keys(split, version=PACKET_SCHEMA_VERSION):
    if version == SCENE_PACKET_SCHEMA_VERSION:
        return packet_keys(split) + ('castBinding', 'sceneContext')
    if split:
        return (
            'packetSchemaVersion', 'eventID', 'beatID', 'stages',
            'rangeInputHash', 'calcVersion', 'beatPhase', 'situation',
            'situationTag', 'location', 'registryProvenance',
        ) + PACKET_KEYS_COMMON_TAIL
    return (
        'packetSchemaVersion', 'eventID', 'beatID', 'beatPhase', 'situation',
        'situationTag', 'location', 'registryProvenance', 'castID',
        'month', 'relation', 'speechTiers', 'affectionStage',
        'rangeInputHash', 'calcVersion',
        'presentCastIDs', 'stateKinds', 'state', 'options',
    )


def refuse_packet_v1(packet):
    if isinstance(packet, dict) and packet.get('packetSchemaVersion') == 1:
        raise AgentqError('I301', 'packetSchemaVersion 1 is obsolete; rebuild packet v2')


def load_registry_provenance(conn):
    rows = conn.execute(
        "SELECT registry, source_commit, file_sha256 FROM registry_import "
        "WHERE registry IN ('situation_tags','type_traps') ORDER BY registry",
    ).fetchall()
    by_name = {}
    for row in rows:
        name = row['registry']
        if name in by_name:
            raise AgentqError('P007', f'registry provenance unavailable: {name}')
        commit, sha = row['source_commit'], row['file_sha256']
        if not _nonblank(commit) or not isinstance(sha, str) or SHA256_RE.match(sha) is None:
            raise AgentqError('P007', f'registry provenance unavailable: {name}')
        by_name[name] = {'registry': name, 'commit': commit, 'sha256': sha}
    for name in PROVENANCE_REGISTRIES:
        if name not in by_name:
            raise AgentqError('P007', f'registry provenance unavailable: {name}')
    return [by_name[name] for name in PROVENANCE_REGISTRIES]


def _location_object(conn, location_id):
    loc = {'id': None, 'origin': None, 'sourcePage': None}
    if location_id is None:
        return loc
    row = conn.execute(
        'SELECT location_id FROM location WHERE location_id=?', (location_id,),
    ).fetchone()
    if row is None:
        raise AgentqError('P001', f'beat location not found: {location_id}')
    loc['id'] = row['location_id']
    return loc


def _i006():
    raise AgentqError('I006', I006_PACKET)


def _require_keys(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        _i006()


def _require_str_or_none(v):
    if v is not None and not isinstance(v, str):
        _i006()


def _require_packet_v2_shape(packet, split):
    version = packet.get('packetSchemaVersion')
    if version not in (PACKET_SCHEMA_VERSION, SCENE_PACKET_SCHEMA_VERSION) or type(version) is not int:
        _i006()
    _require_keys(packet, packet_keys(split, version))
    if not _nonblank(packet.get('eventID')) or not _nonblank(packet.get('beatID')):
        _i006()
    if packet.get('beatPhase') != 'development' or not _nonblank(packet.get('situation')):
        _i006()
    _require_str_or_none(packet.get('situationTag'))
    loc = packet.get('location')
    _require_keys(loc, PACKET_LOCATION_KEYS)
    _require_str_or_none(loc.get('id'))
    _require_str_or_none(loc.get('origin'))
    if loc.get('sourcePage') is not None and type(loc.get('sourcePage')) is not int:
        _i006()
    prov = packet.get('registryProvenance')
    if not isinstance(prov, list) or len(prov) != 2:
        _i006()
    for entry in prov:
        _require_keys(entry, PACKET_PROVENANCE_KEYS)
        if not _nonblank(entry.get('registry')) or not _nonblank(entry.get('commit')):
            _i006()
        sha = entry.get('sha256')
        if not isinstance(sha, str) or SHA256_RE.match(sha) is None:
            _i006()
    if not _nonblank(packet.get('castID')):
        _i006()
    options = packet.get('options')
    if not isinstance(options, list):
        _i006()
    for opt in options:
        _require_keys(opt, SCENE_OPTION_KEYS if version == SCENE_PACKET_SCHEMA_VERSION else PACKET_OPTION_KEYS)
        if not _nonblank(opt.get('optionID')) or not _nonblank(opt.get('text')):
            _i006()
        _require_str_or_none(opt.get('pole'))
        _require_str_or_none(opt.get('intentID'))
        if opt.get('flow') not in VALID_FLOWS:
            _i006()
    if split:
        stages = packet.get('stages')
        if not isinstance(stages, list):
            _i006()


def apply_speech_fields(packet, cast, stage_range, beat_id, cast_id, split, split_stages=None):
    if stage_range is None:
        _p015(beat_id, cast_id)
    tiers = validate_speech_tiers(stage_range.get('speech_tiers'), beat_id, cast_id)
    month = validate_event_month(stage_range.get('event_month'), beat_id, cast_id)
    aff = _affection_stages(stage_range, beat_id, cast_id, split, split_stages)
    # relation comes from the event-system range artifact (bound by its input_hash, ee75af2); cast.relation,
    # when set (EV38), must agree with it.
    relation = stage_range.get('relation')
    if relation is not None and relation not in ('peer', 'senior', 'ta'):
        raise AgentqError('P016', f'invalid relation in stage range for {beat_id} {cast_id}: {relation}')
    cast_rel = None
    if cast is not None:
        try:
            cast_rel = cast['relation']
        except (KeyError, IndexError, TypeError):
            cast_rel = None
    if cast_rel is not None and cast_rel != relation:
        raise AgentqError('P016', f'relation differs between cast and stage range for {beat_id} {cast_id}')
    packet['month'] = month
    packet['relation'] = relation
    packet['speechTiers'] = tiers
    packet['affectionStage'] = aff
    if not split:
        h, v = _range_identity(stage_range, beat_id, cast_id, split=False)
        packet['rangeInputHash'] = h
        packet['calcVersion'] = v
    return packet


def build_packet_object(conn, event_id, beat_id, cast_id, stage_range=None, model_context=False,
                        scored_only=False, skip_authored=False):
    event = conn.execute('SELECT * FROM event WHERE event_id=?', (event_id,)).fetchone()
    if event is None:
        raise AgentqError('P001', f'event not found: {event_id}')
    beat = conn.execute(
        'SELECT * FROM template_beat WHERE event_id=? AND beat_id=?',
        (event_id, beat_id),
    ).fetchone()
    if beat is None:
        raise AgentqError('P008', f'unknown beat: {beat_id}')
    choice = conn.execute(
        'SELECT * FROM choice WHERE event_id=? AND beat_id=?',
        (event_id, beat_id),
    ).fetchone()
    if choice is None:
        raise AgentqError('P002', f'choice not found: {event_id}')
    options = conn.execute(
        'SELECT * FROM choice_option WHERE event_id=? AND beat_id=? ORDER BY display_order, option_id',
        (event_id, beat_id),
    ).fetchall()
    if len(options) != 3:
        raise AgentqError('P003', f'choice requires exactly 3 options: {event_id} (found {len(options)})')
    orders = [o['display_order'] for o in options]
    if len(set(orders)) != 3:
        raise AgentqError('P005', f'duplicate display order: {event_id}')
    for o in options:
        if not _nonblank(o['text']):
            raise AgentqError('P006', f'blank option text: {o["option_id"]}')
        flow = o['flow']
        if not _nonblank(flow):
            raise AgentqError('P006', f'blank option flow: {o["option_id"]}')
        if flow not in VALID_FLOWS:
            raise AgentqError('P006', f'blank option flow: {o["option_id"]}')
    cast = conn.execute('SELECT * FROM "cast" WHERE cast_id=?', (cast_id,)).fetchone()
    if cast is None or not _nonblank(cast['speaker_id']):
        raise AgentqError('P004', f'cast not found: {cast_id}')
    present = [r['cast_id'] for r in conn.execute(
        "SELECT cast_id FROM event_cast_binding WHERE event_id=? AND role='active' ORDER BY seq, cast_id",
        (event_id,),
    )]
    if cast_id not in present:
        raise AgentqError('P004', f'cast not in active bindings: {cast_id}')
    purpose = event['purpose'] if isinstance(event['purpose'], str) else ''
    situation = purpose.strip() if purpose and purpose.strip() else (event['title'] or '')
    if not _nonblank(situation):
        raise AgentqError('P001', f'event has no situation text: {event_id}')
    split = int(beat['stage_split'] or 0) == 1
    provenance = load_registry_provenance(conn)
    location = _location_object(conn, beat['location_id'])
    packet = {
        'packetSchemaVersion': PACKET_SCHEMA_VERSION,
        'eventID': event_id,
        'beatID': beat_id,
    }
    split_stages = None
    if split:
        if stage_range is None:
            raise AgentqError('P013', f'no stage range for {beat_id} {cast_id}')
        split_stages = validate_stages_list(stage_range.get('stages'), beat_id)
        packet['stages'] = split_stages
        h, v = _range_identity(stage_range, beat_id, cast_id, split=True)
        packet['rangeInputHash'] = h
        packet['calcVersion'] = v
    packet.update({
        'beatPhase': 'development',
        'situation': situation,
        'situationTag': beat['situation_tag_id'],
        'location': location,
        'registryProvenance': provenance,
        'castID': cast_id,
    })
    apply_speech_fields(packet, cast, stage_range, beat_id, cast_id, split, split_stages)
    packet.update({
        'presentCastIDs': list(present),
        'stateKinds': [],
        'state': {},
        'options': [
            {
                'optionID': o['option_id'],
                'text': o['text'],
                'pole': o['appeal'] if o['appeal'] else None,
                'intentID': o['intent_id'] if o['intent_id'] else None,
                'flow': o['flow'],
            }
            for o in options
        ],
    })
    scene_id = _scene_id(beat)
    if scene_id is not None:
        to_scene_packet(conn, packet, beat, cast, scene_id, model_context=model_context, scored_only=scored_only,
                        skip_authored=skip_authored)
    return packet, cast['speaker_id']


def _scene_id(beat):
    """Scene-fill scene ID of a seed beat (template_beat.extra_json.sceneInfo.sceneID), or None."""
    try:
        extra = json.loads(beat['extra_json']) if isinstance(beat['extra_json'], str) else (beat['extra_json'] or {})
    except (KeyError, IndexError, json.JSONDecodeError):
        return None
    info = extra.get('sceneInfo') if isinstance(extra, dict) else None
    sid = info.get('sceneID') if isinstance(info, dict) else None
    return sid if _nonblank(sid) else None


def _slot_binding(conn, event_id):
    """{slot: castID}: the first slot candidate per fixed slot (the prototype binding written by seed-scenes)."""
    out = {}
    for row in conn.execute(
        'SELECT slot, cast_id FROM event_slot_candidate WHERE event_id=? ORDER BY slot, priority', (event_id,),
    ):
        out.setdefault(row['slot'], row['cast_id'])
    if not out:
        # A heroine_short event has no slot candidate rows: the event table binds her to @main.
        table = contracts.eventsys_module('event_table')
        row = table.by_game(event_id)
        if row is not None and row['kind'] == 'heroine_short':
            out = table.slot_cast(row)
    return out


def cast_tokens(value, binding):
    """Rewrite {slot:@x...} tokens of fixed slots to {cast:cast.NN...} in every string of `value`."""
    if isinstance(value, str):
        for slot, cid in binding.items():
            value = value.replace('{slot:' + slot, '{cast:' + cid)
        return value
    if isinstance(value, list):
        return [cast_tokens(v, binding) for v in value]
    if isinstance(value, dict):
        return {k: cast_tokens(v, binding) for k, v in value.items()}
    return value


def relation_source():
    return contracts.tools_module('voice.relations')


def relation_spec(cast_id, month, event_id):
    rel = relation_source()
    try:
        # heroine_reaction v3-v7 packets keep the relation block they had before the F134 table (input hashes stay).
        return rel.without_relation_table(rel.spec(cast_id, month, rel.before_meeting_for(cast_id, event_id)))
    except rel.RelationGap as e:
        raise AgentqError('P022', f'relation source gap: {e}') from None


def to_scene_packet(conn, packet, beat, cast, scene_id, model_context=False, scored_only=False, skip_authored=False):
    """Packet v2 -> v3: scene context (scene-fill contract v1), slot->cast binding, rule cell per option.

    `scored_only` (line graph PR, 2026-11-29): leave out the options the rule table gives no score (a memory option, say).
    The model is not asked for a reaction it cannot be scored against, so it cannot answer a score that does not exist
    (F005); the graph lists those options as not generated."""
    event_id, beat_id, cast_id = packet['eventID'], packet['beatID'], packet['castID']
    try:
        block = contracts.eventsys_module('scenes').scene_block(scene_id)
    except KeyError:
        raise AgentqError('P021', f'scene not in scenes.json: {scene_id}') from None
    agent_rule = contracts.eventsys_module('agent_rule')
    binding = _slot_binding(conn, event_id)
    speakers = {r['speaker_id']: r['name'] for r in conn.execute('SELECT speaker_id, name FROM speaker')}
    casts = {r['cast_id']: r for r in conn.execute('SELECT cast_id, speaker_id, role_mbti FROM "cast"')}
    present = []
    for item in block['present']:
        cid = binding.get(item['slot'])
        row = casts.get(cid)
        present.append({'slot': item['slot'], 'role': item['role'], 'castID': cid,
                        'name': speakers.get(row['speaker_id']) if row else None,
                        'roleMBTI': row['role_mbti'] if row else None})
    block['present'] = present
    block.pop('background', None)   # art registry ID: not writing input
    choice = conn.execute('SELECT prompt FROM choice WHERE event_id=? AND beat_id=?', (event_id, beat_id)).fetchone()
    block['beatBody'] = [{'speaker': r['speaker_id'], 'text': r['text']} for r in conn.execute(
        "SELECT speaker_id, text FROM event_line WHERE event_id=? AND beat_id=? AND section='body' ORDER BY seq",
        (event_id, beat_id))]
    block['choicePrompt'] = choice['prompt'] if choice else None
    co = {}
    for o in packet['options']:
        co[o['optionID']] = [{'speaker': r['speaker_id'], 'text': r['text']} for r in conn.execute(
            "SELECT speaker_id, text FROM event_line WHERE event_id=? AND section='response' AND option_id=? "
            "AND speaker_id<>? ORDER BY seq", (event_id, o['optionID'], cast['speaker_id']))]
        o['ruleDelta'], _trap = agent_rule.rule_delta(o['optionID'], cast_id, beat_id, {})
        o['ruleTag'] = agent_rule.rule_tag(o['optionID'], cast_id, beat_id)
    if scored_only:
        for o in [o for o in packet['options'] if o['ruleDelta'] is None]:
            co.pop(o['optionID'], None)
        packet['options'] = [o for o in packet['options'] if o['ruleDelta'] is not None]
    if skip_authored:
        # Script experiment (2026-11-30): a heroine who already has an authored response line for an option is not asked
        # for another one (it would only repeat the manuscript). The packet names what it left out.
        own = sorted(o['optionID'] for o in packet['options'] if conn.execute(
            "SELECT 1 FROM event_line WHERE event_id=? AND section='response' AND option_id=? AND speaker_id=? LIMIT 1",
            (event_id, o['optionID'], cast['speaker_id'])).fetchone())
        packet['options'] = [o for o in packet['options'] if o['optionID'] not in own]
        for oid in own:
            co.pop(oid, None)
        block['authoredSkipped'] = own
    block['otherSpeakersByOption'] = co
    # The pinned editing rules of the model-context pack (docs/design/model-context/editing-rules.md): the one source of
    # the rules the writer keeps (-5 hurt, speech level per tier, word choice). The prompt points at them.
    if model_context:
        block['modelContext'] = contracts.tools_module('modelctx').block(('rules.editing', 'rules.wording'))
    # Relation source (db/voice/relations.json): the relation, first-meeting state and base tier for this cast
    # and month. The base tier goes first in speechTiers, so the approved/promoted row's base_tier follows the
    # relation timeline (5월 루아: casual base, polite variant, F42) instead of the fixed polite-first order.
    block['relation'] = relation_spec(cast_id, packet['month'], event_id)
    packet['speechTiers'] = relation_source().order_tiers(packet['speechTiers'], block['relation']['baseTier'])
    block = cast_tokens(block, binding)
    packet['packetSchemaVersion'] = SCENE_PACKET_SCHEMA_VERSION
    packet['situation'] = block['situationKo']
    packet['castBinding'] = dict(sorted(binding.items()))
    packet['sceneContext'] = block
    return packet


def check_packet_against_content(ctx, packet):
    """Ingest preflight: packet v2 context, flow and stages must match content + range artifact."""
    refuse_packet_v1(packet)
    if not isinstance(packet, dict):
        raise AgentqError('I006', I006_PACKET)
    event_id, beat_id, cast_id = packet.get('eventID'), packet.get('beatID'), packet.get('castID')
    conn = open_content(ctx.content_db)
    try:
        beat = conn.execute(
            'SELECT * FROM template_beat WHERE event_id=? AND beat_id=?',
            (event_id, beat_id),
        ).fetchone()
        if beat is None:
            raise AgentqError('I006', f'unknown beat: {beat_id}')
        split = int(beat['stage_split'] or 0) == 1
        _require_packet_v2_shape(packet, split)
        rng = stage_range_row(ctx, event_id, beat_id, cast_id)
        got_stages = packet.get('stages')
        if split:
            if rng is None:
                raise AgentqError('I008', f'packet stages differ from content for beat {beat_id}')
            expected = rng.get('stages')
            if got_stages != expected:
                raise AgentqError('I008', f'packet stages differ from content for beat {beat_id}')
            if packet.get('rangeInputHash') != rng.get('input_hash'):
                raise AgentqError('I008', f'packet stages differ from content for beat {beat_id}')
            if packet.get('calcVersion') != rng.get('calc_version'):
                raise AgentqError('I008', f'packet stages differ from content for beat {beat_id}')
        else:
            if rng is None:
                raise AgentqError('I008', f'packet speech tiers differ from content for beat {beat_id}')
            if packet.get('rangeInputHash') != rng.get('input_hash'):
                raise AgentqError('I008', f'packet speech tiers differ from content for beat {beat_id}')
            if packet.get('calcVersion') != rng.get('calc_version'):
                raise AgentqError('I008', f'packet speech tiers differ from content for beat {beat_id}')
        if rng is None:
            raise AgentqError('I008', f'packet speech tiers differ from content for beat {beat_id}')
        got_tiers = packet.get('speechTiers')
        if packet.get('packetSchemaVersion') == SCENE_PACKET_SCHEMA_VERSION and isinstance(got_tiers, list):
            got_tiers = [t for t in contracts.SPEECH_TIERS if t in got_tiers]   # base-first order (relation source)
        if got_tiers != rng.get('speech_tiers'):
            raise AgentqError('I008', f'packet speech tiers differ from content for beat {beat_id}')
        if packet.get('month') != rng.get('event_month'):
            raise AgentqError('I008', f'packet speech tiers differ from content for beat {beat_id}')
        if packet.get('affectionStage') != rng.get('stages'):
            raise AgentqError('I008', f'packet speech tiers differ from content for beat {beat_id}')
        if packet.get('relation') != rng.get('relation'):
            raise AgentqError('I008', f'packet speech tiers differ from content for beat {beat_id}')
        expected, _speaker = build_packet_object(conn, event_id, beat_id, cast_id, stage_range=rng,
                                                 model_context=has_model_context(packet),
                                                 scored_only=is_scored_only(packet),
                                                 skip_authored=is_skip_authored(packet))
        if packet.get('packetSchemaVersion') != expected['packetSchemaVersion']:
            raise AgentqError('I303', f'packet context differs from content for beat {beat_id}')
        if expected['packetSchemaVersion'] == SCENE_PACKET_SCHEMA_VERSION and packet != expected:
            # Scene packets carry authored scene context and rule cells: all of it must still be current.
            raise AgentqError('I303', f'packet context differs from content for beat {beat_id}')
        if (
            packet.get('situationTag') != expected['situationTag']
            or packet.get('location') != expected['location']
            or packet.get('registryProvenance') != expected['registryProvenance']
        ):
            raise AgentqError('I303', f'packet context differs from content for beat {beat_id}')
        got_opts = packet.get('options')
        exp_opts = expected['options']
        if len(got_opts) != len(exp_opts):
            raise AgentqError('I303', f'packet context differs from content for beat {beat_id}')
        for got, exp in zip(got_opts, exp_opts):
            if any(got.get(k) != exp[k] for k in ('intentID', 'text', 'pole', 'flow')):
                raise AgentqError('I303', f'packet context differs from content for beat {beat_id}')
    finally:
        conn.close()


def render_prompt(template, packet, assets, h, script=None):
    """`script`: the scene script of the v9 template (`scriptgen.render_script`); a template without {{script}} ignores it."""
    rendered = (
        template
        .replace('{{script}}', script if script is not None else '{{script}}')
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
    prompt = prompt or load_prompt(ctx, bundle['prompt']['templateID'])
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
    result = prepare_packet(ctx, event_id, beat_id, cast_id, sample, out_dir)
    print(f'CACHED {result["runID"]}' if result['cached'] else f'NEW {result["inputHash"]}')
    return 0


def correction_text(correction):
    """The paragraph a retry or a regeneration appends after the prompt template (the template itself is unchanged).

    {'kind': 'format', 'errors': [{code, message}]}: the previous reply failed the format check.
    {'kind': 'regen', 'items': [{optionID, draft: {tier: line}, why}]}: previous drafts were rejected."""
    if correction['kind'] == 'format':
        said = '; '.join(f'{e["code"]}: {e["message"]}' for e in correction['errors'])
        return ('Correction: your previous reply to this packet was rejected by the format check (' + said + '). '
                'Return the complete corrected JSON object, with every reaction, following the format above exactly.')
    lines = ['Rewrite: your previous drafts for the options below were rejected. Return the complete JSON object as '
             'described above (every reaction). For each option listed here write a different line that does not '
             'have the stated problem and does not repeat the draft\'s wording.']
    for item in correction['items']:
        lines.append(f'- {item["optionID"]}: draft {json.dumps(item["draft"], ensure_ascii=False)}; problem: {item["why"]}')
    return '\n'.join(lines)


def prepare_packet(ctx, event_id, beat_id, cast_id, sample, out_dir, correction=None, scored_only=False, draft=None,
                   script=False, skip_authored=False):
    """Build the packet; {'cached': True, 'runID'} on a cache hit, else write packet.json + prompt.md.

    `correction` (a retry or a regeneration, see correction_text) goes into the bundle, so the input hash pins it, and
    after the prompt text. `draft` (best of several, line graph PR) goes into the bundle only: the prompt text is the
    template as it is, so the drafts are independent draws of the same prompt with different input hashes. Returns {'cached': False, 'inputHash', 'packetPath', 'promptText', 'execution', 'packet'}
    for a new input.

    `script` (experiment, 2026-11-30): the beat is shown to the model as a script in play order (template v9,
    `scriptgen.render_script`); the packet, the reply format and everything after are the same. `skip_authored` leaves out
    the options the heroine already has an authored line for; when none is left, {'cached': False, 'empty': True,
    'packet'} comes back and nothing is asked. Both default off: the bundle, so the input hash, of a v5 run is unchanged."""
    if type(sample) is not int or sample < 0:
        raise AgentqError('P009', 'sample_index must be >= 0')
    conn = open_content(ctx.content_db)
    try:
        rng = stage_range_row(ctx, event_id, beat_id, cast_id)
        packet, _speaker = build_packet_object(conn, event_id, beat_id, cast_id, stage_range=rng, scored_only=scored_only,
                                               skip_authored=skip_authored)
        script_text = None
        if script and packet['options']:
            from . import scriptgen
            script_text = scriptgen.render_script(conn, packet)
    finally:
        conn.close()
    if script and not packet['options']:
        return {'cached': False, 'empty': True, 'inputHash': None, 'packet': packet}
    assets = load_cast_assets(ctx, cast_id)
    prompt = load_prompt(ctx, SCRIPT_PROMPT_TEMPLATE_ID if script else prompt_id_for(packet))
    bundle, h = build_bundle(packet, assets, prompt, getattr(ctx, 'execution', None))
    if script:
        from . import scriptgen
        bundle['context'] = scriptgen.CONTEXT_ID      # the script renderer is code, not template text: its version pins the hash
    if correction:
        bundle['correction'] = correction
    if draft is not None:
        bundle['draft'] = draft       # independent drafts of one input: a draft index in the hash keeps the runs apart
    if correction or draft is not None or script:
        h = input_hash(bundle)
    agent = store.open_agent_db(ctx.agent_db)
    try:
        hit = store.cached_ok_run(agent, h, sample)
    finally:
        agent.close()
    if hit is not None:
        return {'cached': True, 'runID': hit['run_id'], 'inputHash': h, 'packet': packet}
    rendered = render_prompt(prompt['text'], packet, assets, h, script=script_text)
    if correction:
        rendered = rendered.rstrip('\n') + '\n\n' + correction_text(correction) + '\n'
    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    doc = {'inputHash': h, 'sampleIndex': sample, 'bundle': bundle}
    pkt_text = canonical(doc) + '\n'
    prompt_text = rendered if rendered.endswith('\n') else rendered + '\n'
    pkt_path, prompt_path = out / 'packet.json', out / 'prompt.md'
    prev_pkt = pkt_path.read_bytes() if pkt_path.exists() else None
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
    return {'cached': False, 'inputHash': h, 'packetPath': pkt_path, 'promptText': prompt_text,
            'execution': bundle['execution'], 'packet': packet}

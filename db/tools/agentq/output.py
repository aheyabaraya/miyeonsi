"""Extract and format-check agent output (outputSchemaVersion 3)."""
import json, math, pathlib, re
from collections import Counter
from .hashing import AgentqError, FormatError, canonical
from . import contracts

ROOT_KEYS = ('outputSchemaVersion', 'packetHash', 'castID', 'beatID', 'reactions')
REACTION_KEYS = ('optionID', 'reactionClass', 'affectionDelta', 'lines', 'otherHeroines', 'emotionTag', 'rationale')
REACTION_KEYS_SPLIT = (
    'optionID', 'stage', 'reactionClass', 'affectionDelta', 'lines', 'otherHeroines', 'emotionTag', 'rationale',
)
OUTPUT_SCHEMA_VERSION = 3
REACTION_CLASSES = {'match', 'opposite', 'neutral', 'sulk', 'unexpected'}
DELTAS = {-5, 0, 5}
VALID_STAGES = {0, 20, 40, 60, 80}
RATIONALE_RE = re.compile(r'^persona:(.+)#([a-z0-9][a-z0-9._-]*)$')
SECTION_ANCHOR = re.compile(r'\{#([a-z0-9][a-z0-9._-]*)\}\s*$')
HEADING = re.compile(r'^#{1,6}\s')


class DuplicateKey(ValueError):
    def __init__(self, key):
        super().__init__(key)
        self.key = key


def _pairs(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise DuplicateKey(k)
        out[k] = v
    return out


def _parse_float(s):
    v = float(s)
    if math.isnan(v) or math.isinf(v):
        raise ValueError('non-finite')
    return v


def _parse_constant(s):
    raise ValueError('non-finite')


def _decode(text):
    decoder = json.JSONDecoder(object_pairs_hook=_pairs, parse_float=_parse_float, parse_constant=_parse_constant)
    try:
        obj, end = decoder.raw_decode(text)
    except DuplicateKey as e:
        raise FormatError('F004', f'duplicate JSON key: {e.key}') from e
    except ValueError as e:
        raise FormatError('F003', 'invalid JSON') from e
    except json.JSONDecodeError as e:
        raise FormatError('F003', 'invalid JSON') from e
    if text[end:].strip():
        raise FormatError('F002', 'expected exactly one JSON object')
    return obj


def extract_json_object(text):
    s = text.strip()
    if not s:
        raise FormatError('F001', 'no agent text')
    if s.startswith('{'):
        obj = _decode(s)
        if not isinstance(obj, dict):
            raise FormatError('F002', 'expected exactly one JSON object')
        return obj
    head = '```json\n'
    if s.startswith(head) and s.endswith('```'):
        inner = s[len(head):-3]
        if '```' in inner:
            raise FormatError('F002', 'expected exactly one JSON object')
        inner = inner.strip()
        obj = _decode(inner)
        if not isinstance(obj, dict):
            raise FormatError('F002', 'expected exactly one JSON object')
        return obj
    raise FormatError('F002', 'expected exactly one JSON object')


def extract_agent_text(provider, events_path):
    events_path = pathlib.Path(events_path)
    try:
        raw = events_path.read_text(encoding='utf-8')
    except OSError as e:
        raise AgentqError('I003', f'cannot read events.jsonl: {e}') from e
    grok_parts, last_codex, claude = [], None, None
    for n, line in enumerate(raw.splitlines(), 1):
        if not line.strip():
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError as e:
            raise AgentqError('I003', f'invalid events.jsonl line {n}') from e
        if not isinstance(ev, dict):
            continue
        if provider == 'grok' and ev.get('type') == 'text' and isinstance(ev.get('data'), str):
            grok_parts.append(ev['data'])
        elif provider == 'claude' and ev.get('type') == 'result' and isinstance(ev.get('result'), str):
            claude = ev['result']
        elif provider == 'codex' and ev.get('type') == 'item.completed':
            item = ev.get('item')
            if isinstance(item, dict) and item.get('type') == 'agent_message' and isinstance(item.get('text'), str):
                last_codex = item['text']
    if provider == 'grok':
        return ''.join(grok_parts)
    if provider == 'codex':
        return last_codex or ''
    if provider == 'claude':
        return claude or ''
    raise AgentqError('I004', f'unsupported provider: {provider}')


def persona_inventory(text, label):
    ids = []
    for line in text.splitlines():
        if not HEADING.match(line):
            continue
        m = SECTION_ANCHOR.search(line)
        if m:
            ids.append(m.group(1))
    if not ids:
        raise AgentqError('I005', f'persona has no section anchors: {label}')
    if len(ids) != len(set(ids)):
        raise AgentqError('I005', f'duplicate persona section anchors: {label}')
    return set(ids)


def _is_int(v):
    return type(v) is int


def _is_str(v):
    return isinstance(v, str)


def _packet_stages(packet):
    stages = packet.get('stages') if isinstance(packet, dict) else None
    if isinstance(stages, list) and stages:
        return stages
    return None


def _check_root_shape(obj, packet=None):
    """Root keys and split/non-split stage presence. Reaction line vs lines is delayed until F006."""
    if not isinstance(obj, dict):
        raise FormatError('F005', 'output shape mismatch: $')
    extra = set(obj) - set(ROOT_KEYS)
    missing = set(ROOT_KEYS) - set(obj)
    if missing:
        raise FormatError('F005', f'output shape mismatch: $.{sorted(missing)[0]}')
    if extra:
        raise FormatError('F005', f'output shape mismatch: $.{sorted(extra)[0]}')
    if not _is_int(obj['outputSchemaVersion']):
        raise FormatError('F005', 'output shape mismatch: $.outputSchemaVersion')
    if not _is_str(obj['packetHash']):
        raise FormatError('F005', 'output shape mismatch: $.packetHash')
    if not _is_str(obj['castID']):
        raise FormatError('F005', 'output shape mismatch: $.castID')
    if not _is_str(obj['beatID']):
        raise FormatError('F005', 'output shape mismatch: $.beatID')
    stages = _packet_stages(packet)
    split = stages is not None
    options = len(packet['options']) if isinstance(packet, dict) and packet.get('options') else 3   # a batch retry may ask for fewer
    expected_n = options * len(stages) if split else options
    if not isinstance(obj['reactions'], list):
        raise FormatError('F005', 'output shape mismatch: $.reactions')
    if not split and len(obj['reactions']) != options:
        raise FormatError('F005', 'output shape mismatch: $.reactions')
    if split and len(obj['reactions']) != expected_n:
        raise FormatError('F019', 'stage set mismatch')
    for i, r in enumerate(obj['reactions']):
        path = f'$.reactions[{i}]'
        if not isinstance(r, dict):
            raise FormatError('F005', f'output shape mismatch: {path}')
        if split and 'stage' not in r:
            raise FormatError('F019', 'stage set mismatch')
        if (not split) and 'stage' in r:
            raise FormatError('F019', 'stage set mismatch')
        if not _is_str(r.get('optionID')):
            raise FormatError('F005', f'output shape mismatch: {path}.optionID')
        if split and not _is_int(r.get('stage')):
            raise FormatError('F019', 'stage set mismatch')


def _check_reaction_keys(obj, packet=None):
    stages = _packet_stages(packet)
    split = stages is not None
    keys = REACTION_KEYS_SPLIT if split else REACTION_KEYS
    for i, r in enumerate(obj['reactions']):
        path = f'$.reactions[{i}]'
        extra = set(r) - set(keys)
        missing = set(keys) - set(r)
        if missing:
            raise FormatError('F005', f'output shape mismatch: {path}.{sorted(missing)[0]}')
        if extra:
            raise FormatError('F005', f'output shape mismatch: {path}.{sorted(extra)[0]}')
        if not _is_str(r['reactionClass']):
            raise FormatError('F005', f'output shape mismatch: {path}.reactionClass')
        if not _is_int(r['affectionDelta']):
            raise FormatError('F005', f'output shape mismatch: {path}.affectionDelta')


def _check_lines(reaction, packet_tiers, path):
    lines = reaction.get('lines')
    if not isinstance(lines, dict):
        raise FormatError('F019', 'lines tiers differ from packet')
    if set(lines) != set(packet_tiers):
        raise FormatError('F019', 'lines tiers differ from packet')
    for tier in packet_tiers:
        text = lines[tier]
        if not _is_str(text):
            raise FormatError('F019', 'lines tiers differ from packet')
        if text.strip() == '':
            raise FormatError('F020', f'empty line for tier {tier}')
        if '{slot:' in text:
            # Generated text names people with {cast:cast.NN|조사} tokens only (packet castBinding).
            raise FormatError('F021', f'slot token in line for tier {tier}')


def _receipt_ok(receipt, run_id):
    return (
        receipt.get('run_id') == run_id
        and type(receipt.get('exit_code')) is int and receipt.get('exit_code') == 0
        and receipt.get('status') == 'provider_completed'
        and receipt.get('provider_completion') is True
    )


def validate_parsed(text, packet, input_hash, persona_id, inventory, receipt, run_id, execution, emotion_ids=None):
    if text.strip() == '':
        raise FormatError('F001', 'no agent text')
    obj = extract_json_object(text)
    return validate_object(obj, packet, input_hash, persona_id, inventory, receipt, run_id, execution, emotion_ids)


def validate_object(obj, packet, input_hash, persona_id, inventory, receipt, run_id, execution, emotion_ids=None):
    """The one format check of a reaction object (outputSchemaVersion 3) for one beat packet. `validate_parsed`
    (one beat per run) and `validate_batch` (every beat of a batch run, below) both end here."""
    _check_root_shape(obj, packet)
    if obj['outputSchemaVersion'] != OUTPUT_SCHEMA_VERSION:
        raise FormatError('F006', 'unsupported outputSchemaVersion')
    _check_reaction_keys(obj, packet)
    if obj['packetHash'] != input_hash:
        raise FormatError('F007', 'packetHash mismatch')
    if obj['castID'] != packet['castID']:
        raise FormatError('F008', 'castID mismatch')
    if obj['beatID'] != packet['beatID']:
        raise FormatError('F009', 'beatID mismatch')
    packet_ids = [o['optionID'] for o in packet['options']]
    agent_ids = [r['optionID'] for r in obj['reactions']]
    stages = _packet_stages(packet)
    if stages is None:
        if Counter(packet_ids) != Counter(agent_ids):
            raise FormatError('F010', 'optionID set mismatch')
    else:
        expected_ids = [oid for oid in packet_ids for _st in stages]
        if Counter(expected_ids) != Counter(agent_ids):
            raise FormatError('F010', 'optionID set mismatch')
        expected_pairs = [(oid, st) for oid in packet_ids for st in stages]
        got_pairs = []
        for r in obj['reactions']:
            st = r.get('stage')
            if not _is_int(st) or st not in VALID_STAGES or st not in stages:
                raise FormatError('F019', 'stage set mismatch')
            got_pairs.append((r['optionID'], st))
        if got_pairs != expected_pairs:
            raise FormatError('F019', 'stage set mismatch')
    packet_tiers = packet.get('speechTiers') if isinstance(packet, dict) else None
    if not isinstance(packet_tiers, list) or not packet_tiers:
        raise FormatError('F019', 'lines tiers differ from packet')
    allowed_tags = emotion_ids if emotion_ids is not None else set()
    for i, r in enumerate(obj['reactions']):
        path = f'$.reactions[{i}]'
        if r['affectionDelta'] not in DELTAS:
            raise FormatError('F011', 'invalid affectionDelta')
        if r['reactionClass'] not in REACTION_CLASSES:
            raise FormatError('F012', 'invalid reactionClass')
        _check_lines(r, packet_tiers, path)
        rationale = r['rationale']
        if not isinstance(rationale, list) or not rationale:
            raise FormatError('F014', 'unknown persona section: ')
        for ref in rationale:
            if not isinstance(ref, str):
                raise FormatError('F014', f'unknown persona section: {ref}')
            m = RATIONALE_RE.match(ref)
            if not m or m.group(1) != persona_id or m.group(2) not in inventory:
                raise FormatError('F014', f'unknown persona section: {ref}')
        if not isinstance(r['otherHeroines'], list):
            raise FormatError('F015', 'otherHeroines must be a list')
        tag = r['emotionTag']
        if tag is not None and (not isinstance(tag, str) or tag not in allowed_tags):
            raise FormatError('F016', 'invalid emotionTag')
    if not _receipt_ok(receipt, run_id):
        raise FormatError('F017', 'receipt run or completion mismatch')
    if (
        receipt.get('model') != execution['model']
        or receipt.get('effort') != execution['effort']
        or receipt.get('provider') != execution['provider']
    ):
        raise FormatError('F018', 'execution binding mismatch')
    if stages is None:
        by_id = {r['optionID']: r for r in obj['reactions']}
        return [by_id[oid] for oid in packet_ids]
    return list(obj['reactions'])


def exact_model_match_value(receipt):
    v = receipt.get('exact_model_match')
    if v is True:
        return 1
    if v is False:
        return 0
    return None


def format_errors_json(err):
    return canonical([{'code': err.code, 'message': err.message}])


# ---------------------------------------------------------------- batch output (line graph PR, 2026-11-29)
BATCH_ROOT_KEYS = ('outputSchemaVersion', 'packetHash', 'castID', 'eventID', 'beats')
BATCH_OUTPUT_SCHEMA_VERSION = 4


def batch_beat_packet(beat_pkt, write_ids):
    """The beat packet a batch reply is checked against: when the batch asks for only some options of a beat
    (`write`: a retry or a regeneration), the options the reply must hold are those."""
    if not write_ids:
        return beat_pkt
    if _packet_stages(beat_pkt) is not None:
        raise FormatError('F005', 'a partial write is not supported for a stage-split beat')
    want = set(write_ids)
    return dict(beat_pkt, options=[o for o in beat_pkt['options'] if o['optionID'] in want])


def validate_batch(text, packet, input_hash, persona_id, inventory, receipt, run_id, execution, emotion_ids=None):
    """Batch reply (outputSchemaVersion 4): {outputSchemaVersion, packetHash, castID, eventID, beats: [{beatID,
    reactions}]}, one entry per beat of the batch packet in packet order.

    Root problems (no text, not one JSON object, wrong root keys, version, hash, cast, event, beat list, receipt,
    execution binding) raise FormatError: the whole call is unusable. Each beat's reactions then go through
    `validate_object`, the same check a one-beat run gets, so a beat with a problem does not cost the others.
    Returns (accepted, errors): accepted {beatID: reactions in packet option order (or stage order)},
    errors {beatID: FormatError}."""
    if text.strip() == '':
        raise FormatError('F001', 'no agent text')
    obj = extract_json_object(text)
    if not isinstance(obj, dict) or set(obj) != set(BATCH_ROOT_KEYS):
        extra = sorted(set(obj) ^ set(BATCH_ROOT_KEYS))[0] if isinstance(obj, dict) else '$'
        raise FormatError('F005', f'output shape mismatch: $.{extra}')
    if obj['outputSchemaVersion'] != BATCH_OUTPUT_SCHEMA_VERSION or not _is_int(obj['outputSchemaVersion']):
        raise FormatError('F006', 'unsupported outputSchemaVersion')
    if obj['packetHash'] != input_hash:
        raise FormatError('F007', 'packetHash mismatch')
    if obj['castID'] != packet['castID']:
        raise FormatError('F008', 'castID mismatch')
    if obj['eventID'] != packet['eventID']:
        raise FormatError('F009', 'eventID mismatch')
    beats = obj['beats']
    expected = [b['beatID'] for b in packet['beats']]
    if not isinstance(beats, list) or not all(isinstance(b, dict) and set(b) == {'beatID', 'reactions'} for b in beats):
        raise FormatError('F005', 'output shape mismatch: $.beats')
    if [b['beatID'] for b in beats] != expected:
        raise FormatError('F009', 'beatID set or order differs from the batch packet')
    if not _receipt_ok(receipt, run_id):
        raise FormatError('F017', 'receipt run or completion mismatch')
    if (receipt.get('model') != execution['model'] or receipt.get('effort') != execution['effort']
            or receipt.get('provider') != execution['provider']):
        raise FormatError('F018', 'execution binding mismatch')
    write = packet.get('write') or {}
    accepted, errors = {}, {}
    for beat_pkt, got in zip(packet['beats'], beats):
        beat_id = beat_pkt['beatID']
        try:
            beat_obj = {'outputSchemaVersion': OUTPUT_SCHEMA_VERSION, 'packetHash': input_hash,
                        'castID': packet['castID'], 'beatID': beat_id, 'reactions': got['reactions']}
            accepted[beat_id] = validate_object(
                beat_obj, batch_beat_packet(beat_pkt, write.get(beat_id)), input_hash, persona_id, inventory,
                receipt, run_id, execution, emotion_ids=emotion_ids)
        except FormatError as err:
            errors[beat_id] = err
    return accepted, errors

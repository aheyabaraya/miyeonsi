"""Voice validator and rule-table adapters, plus test stubs."""
import importlib, os
from typing import Literal, TypedDict
from .hashing import AgentqError, canonical

VOICE_STUB = {
    'ruleID': 'VOICE_STUB',
    'severity': 'warning',
    'span': [0, 0],
    'message': 'voice validator unavailable',
}


class Finding(TypedDict):
    ruleID: str
    severity: Literal['error', 'warning']
    span: list[int]
    message: str


def voice_stub(text, profile_id, profile_version):
    return [dict(VOICE_STUB)]


def always_pass_voice(text, profile_id, profile_version):
    return []


def rule_stub_from_table(table):
    """table maps (option_id, cast_id, beat_id) or (option_id, cast_id, beat_id, state_key) to (delta, trap_id)."""
    def rule_delta(option_id, cast_id, beat_id, state):
        for key in (
            (option_id, cast_id, beat_id, _freeze(state)),
            (option_id, cast_id, beat_id, state),
            (option_id, cast_id, beat_id),
            option_id,
        ):
            if key in table:
                return table[key]
        return (None, None)
    return rule_delta


def _freeze(state):
    return canonical(state) if isinstance(state, dict) else state


def _load_spec(spec, label):
    if not spec or ':' not in spec:
        raise AgentqError('C001', f'invalid {label} spec: {spec}')
    mod_name, fn_name = spec.split(':', 1)
    try:
        mod = importlib.import_module(mod_name)
        fn = getattr(mod, fn_name)
    except Exception as e:
        raise AgentqError('C001', f'{label} not loadable: {e}') from e
    if not callable(fn):
        raise AgentqError('C001', f'{label} is not callable')
    return fn


def resolve_voice(voice_fn=None, voice_stub_flag=False):
    if voice_fn is not None:
        return voice_fn
    if voice_stub_flag:
        return voice_stub
    spec = os.environ.get('MIYEONSI_VOICE_VALIDATOR')
    if spec:
        return _load_spec(spec, 'voice validator')
    raise AgentqError('C001', 'voice validator missing (set MIYEONSI_VOICE_VALIDATOR or --voice-stub)')


def resolve_rule(rule_fn=None):
    if rule_fn is not None:
        return rule_fn
    spec = os.environ.get('MIYEONSI_RULE_TABLE')
    if spec:
        return _load_spec(spec, 'rule table')
    return None


def normalize_findings(findings, text):
    if not isinstance(findings, list):
        raise AgentqError('C002', 'voice validator must return a list')
    out = []
    n = len(text)
    for i, f in enumerate(findings):
        if not isinstance(f, dict):
            raise AgentqError('C002', f'voice finding {i} is not an object')
        if set(f) != {'ruleID', 'severity', 'span', 'message'}:
            raise AgentqError('C002', f'voice finding {i} fields mismatch')
        if not isinstance(f['ruleID'], str) or not isinstance(f['message'], str):
            raise AgentqError('C002', f'voice finding {i} has a non-string field')
        if f['severity'] not in ('error', 'warning'):
            raise AgentqError('C002', f'voice finding {i} has invalid severity')
        span = f['span']
        if not (isinstance(span, list) and len(span) == 2 and type(span[0]) is int and type(span[1]) is int):
            raise AgentqError('C002', f'voice finding {i} has an invalid span')
        start, end = span
        if not (0 <= start <= end <= n):
            raise AgentqError('C002', f'voice finding {i} span out of range')
        out.append({
            'ruleID': f['ruleID'], 'severity': f['severity'],
            'span': [start, end], 'message': f['message'],
        })
    return out


def voice_status(findings):
    if any(f['severity'] == 'error' for f in findings):
        return 'fail'
    if any(f['severity'] == 'warning' for f in findings):
        return 'warn'
    return 'pass'


def call_voice(fn, text, profile_id, profile_version):
    try:
        raw = fn(text, profile_id, profile_version)
    except AgentqError:
        raise
    except Exception as e:
        raise AgentqError('C002', f'voice validator error: {e}') from e
    findings = normalize_findings(raw, text)
    return voice_status(findings), findings


def call_rule(fn, option_id, cast_id, beat_id, state):
    if fn is None:
        return None, None
    try:
        result = fn(option_id, cast_id, beat_id, state)
    except AgentqError:
        raise
    except Exception as e:
        raise AgentqError('C002', f'rule table error: {e}') from e
    if not (isinstance(result, tuple) and len(result) == 2):
        raise AgentqError('C002', 'rule table must return (delta, trap_id)')
    delta, trap = result
    if delta is None:
        if trap is not None:
            raise AgentqError('C002', 'trap ID must be NULL when delta is NULL')
        return None, None
    if type(delta) is not int or delta not in (-5, 0, 5):
        raise AgentqError('C002', f'rule delta not in {{-5,0,5}}: {delta}')
    if trap is not None and not isinstance(trap, str):
        raise AgentqError('C002', 'trap ID must be a string or NULL')
    return delta, trap


def score_status(agent_delta, rule_delta):
    if rule_delta is None:
        return 'no_rule'
    return 'match' if agent_delta == rule_delta else 'mismatch'


EMOTION_TAGS = ('sulk', 'jealousy', 'hurt', 'disappointment', 'wariness', 'flutter', 'moved')
TAG_SCORES = {
    None: {-5, 0, 5},
    'wariness': {-5, 0, 5},
    'sulk': {-5},
    'hurt': {-5},
    'jealousy': {0},
    'disappointment': {0},
    'flutter': {5},
    'moved': {5},
}
VALID_DELTAS = {-5, 0, 5}


def rule_delta_ok(rule_delta):
    return rule_delta is None or (type(rule_delta) is int and rule_delta in VALID_DELTAS)


def tag_status(emotion_tag, rule_delta):
    """Compare emotionTag with rule_delta only. NULL tag is compatible with any score."""
    if rule_delta is None:
        return 'no_rule'
    if type(rule_delta) is not int or rule_delta not in VALID_DELTAS:
        return 'no_rule'
    allowed = TAG_SCORES.get(emotion_tag, None)
    if allowed is None:
        return 'conflict'
    return 'ok' if rule_delta in allowed else 'conflict'


def packet_state(packet):
    kinds = packet.get('stateKinds')
    state = packet.get('state')
    if kinds is None or state is None:
        raise AgentqError('P010', 'packet is missing stateKinds or state')
    if not isinstance(kinds, list) or not isinstance(state, dict):
        raise AgentqError('P010', 'stateKinds must be a list and state an object')
    if kinds:
        # NOTES: nonempty stateKinds has no snapshot producer until event-system names one.
        raise AgentqError('P010', 'nonempty stateKinds has no snapshot producer')
    if list(state.keys()) != list(kinds):
        # empty kinds ⇒ empty state; keys must match exactly
        if set(state.keys()) != set(kinds) or len(state) != len(kinds):
            raise AgentqError('P010', 'state keys must equal stateKinds')
    return state

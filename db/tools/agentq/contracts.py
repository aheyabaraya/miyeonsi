"""Voice validator and rule-table adapters, plus test stubs."""
import importlib, json, os
from typing import Literal, TypedDict
from .hashing import AgentqError, canonical

SPEECH_TIERS = ('polite', 'casual')
VALID_DELTAS = {-5, 0, 5}
VOICE_RESULT_SCHEMA = 'miyeonsi.voice_check_result.v1'
STUB_CHECKER_VERSION = '0.1.0'
VERDICT_RANK = {'pass': 0, 'warn': 1, 'fail': 2}

VOICE_STUB_ISSUE = {
    'code': 'VOICE_STUB',
    'severity': 'warn',
    'sentenceIndex': 0,
    'stage': None,
    'evidence': '',
    'expected': [],
    'found': 'voice validator unavailable',
}


class Finding(TypedDict):
    ruleID: str
    severity: Literal['error', 'warning']
    span: list[int]
    message: str


def voice_result_v1(verdict, issues=None, checker_version=STUB_CHECKER_VERSION, **extra):
    out = {
        'schema': VOICE_RESULT_SCHEMA,
        'verdict': verdict,
        'issues': list(issues or []),
        'checkerVersion': checker_version,
    }
    out.update(extra)
    return out


def voice_stub(variants, profile, ctx):
    """One warning finding; never claims pass."""
    if not isinstance(variants, dict):
        raise AgentqError('C002', 'voice validator variants must be an object')
    return {tier: voice_result_v1('warn', [dict(VOICE_STUB_ISSUE)]) for tier in variants}


def always_pass_voice(variants, profile, ctx):
    if not isinstance(variants, dict):
        raise AgentqError('C002', 'voice validator variants must be an object')
    return {tier: voice_result_v1('pass', []) for tier in variants}


def rule_stub_from_table(table):
    """table maps (option_id, cast_id, beat_id) or (option_id, cast_id, beat_id, state_key) to (delta, trap_id)."""
    def rule_delta(option_id, cast_id, beat_id, state):
        for key in (
            (option_id, cast_id, beat_id, _freeze(state)),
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
    return default_voice()


def default_voice():
    """The repository voice checker (db/tools/voice), loaded by path like agentq itself."""
    import importlib.util, pathlib, sys
    init = pathlib.Path(__file__).resolve().parents[1] / 'voice' / '__init__.py'
    name = 'miyeonsi_voice'
    mod = sys.modules.get(name)
    if mod is None:
        if not init.is_file():
            raise AgentqError('C001', 'voice validator missing (set MIYEONSI_VOICE_VALIDATOR or --voice-stub)')
        spec = importlib.util.spec_from_file_location(name, init, submodule_search_locations=[str(init.parent)])
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        try:
            spec.loader.exec_module(mod)
        except Exception as e:
            sys.modules.pop(name, None)
            raise AgentqError('C001', f'voice validator not loadable: {e}') from e
    return mod.check_variants_ingest


def tools_module(dotted):
    """A module of the repository tool packages as `db.tools.<dotted>` (eventsys, voice).

    eventsys and voice import each other with relative imports (`..voice`, `..eventsys`), so they must load
    under their real package names; the repository root goes on sys.path (as `python3 -m db.tools.x` does)."""
    import importlib, pathlib, sys
    repo = str(pathlib.Path(__file__).resolve().parents[3])
    if repo not in sys.path:
        sys.path.insert(0, repo)
    try:
        return importlib.import_module(f'db.tools.{dotted}')
    except Exception as e:
        raise AgentqError('C001', f'db.tools.{dotted} not loadable: {e}') from e


def eventsys_module(name):
    """A module of the repository event-system package (db/tools/eventsys)."""
    return tools_module(f'eventsys.{name}')


def default_rule():
    """Production rule table: the single score rule (eventsys rules.py via score_table.cell)."""
    return eventsys_module('agent_rule').rule_delta


def resolve_rule(rule_fn=None):
    if rule_fn is not None:
        return rule_fn
    spec = os.environ.get('MIYEONSI_RULE_TABLE')
    if spec:
        return _load_spec(spec, 'rule table')
    return default_rule()


def parse_allowed_deltas(raw):
    if raw in (None, ''):
        return None
    if isinstance(raw, (list, tuple)):
        arr = list(raw)
    else:
        try:
            arr = json.loads(raw)
        except (TypeError, json.JSONDecodeError):
            return None
    if not isinstance(arr, list) or any(type(x) is not int or x not in VALID_DELTAS for x in arr):
        return None
    return set(arr)


def load_emotion_allowed(conn):
    cols = [r[1] for r in conn.execute('PRAGMA table_info(emotion)')]
    if 'allowed_deltas' not in cols:
        return {}
    out = {}
    for emotion_id, raw in conn.execute('SELECT emotion_id, allowed_deltas FROM emotion'):
        parsed = parse_allowed_deltas(raw)
        out[emotion_id] = parsed if parsed is not None else set()
    return out


def load_emotion_ids(conn):
    return {r[0] for r in conn.execute('SELECT emotion_id FROM emotion')}


def _issue_rank(issue):
    if not isinstance(issue, dict):
        return 0
    sev = issue.get('severity')
    if sev in ('fail', 'error'):
        return 2
    if sev in ('warn', 'warning'):
        return 1
    return 0


def _result_verdict(result):
    if not isinstance(result, dict):
        return None
    verdict = result.get('verdict')
    if verdict in VERDICT_RANK:
        rank = VERDICT_RANK[verdict]
    else:
        rank = 0
    issues = result.get('issues') if isinstance(result.get('issues'), list) else []
    for issue in issues:
        rank = max(rank, _issue_rank(issue))
    for name, value in VERDICT_RANK.items():
        if value == rank:
            return name
    return 'pass'


def _normalize_tier_result(raw, tier):
    if not isinstance(raw, dict):
        raise AgentqError('C002', f'voice result for tier {tier} is not an object')
    schema = raw.get('schema')
    if schema not in (None, VOICE_RESULT_SCHEMA):
        raise AgentqError('C002', f'voice result for tier {tier} has schema {schema}')
    verdict = raw.get('verdict')
    if verdict not in VERDICT_RANK:
        raise AgentqError('C002', f'voice result for tier {tier} has invalid verdict')
    issues = raw.get('issues')
    if issues is None:
        issues = []
    if not isinstance(issues, list):
        raise AgentqError('C002', f'voice result for tier {tier} issues are not a list')
    version = raw.get('checkerVersion')
    if version is not None and not isinstance(version, str):
        raise AgentqError('C002', f'voice result for tier {tier} has invalid checkerVersion')
    return {
        'schema': VOICE_RESULT_SCHEMA,
        'verdict': verdict,
        'issues': issues,
        'checkerVersion': version or STUB_CHECKER_VERSION,
    }


def map_variant_results(raw, variants):
    if raw is None:
        raise AgentqError('C002', 'voice validator returned no result')
    if not isinstance(variants, dict) or not variants:
        raise AgentqError('C002', 'voice variants must be a nonempty object')
    if not isinstance(raw, dict):
        raise AgentqError('C002', 'voice validator must return an object')
    per_tier = raw
    if raw.get('schema') == VOICE_RESULT_SCHEMA and 'verdict' in raw:
        raise AgentqError('C002', 'voice validator must return per-tier results')
    missing = [t for t in variants if t not in per_tier]
    extra = [t for t in per_tier if t not in variants]
    if missing or extra:
        raise AgentqError('C002', 'voice validator tiers differ from lines')
    mapped = {}
    versions = set()
    worst = 'pass'
    findings = {}
    for tier in variants:
        result = _normalize_tier_result(per_tier[tier], tier)
        mapped[tier] = result
        versions.add(result['checkerVersion'])
        verdict = _result_verdict(result)
        if VERDICT_RANK[verdict] > VERDICT_RANK[worst]:
            worst = verdict
        findings[tier] = result['issues']
    if len(versions) != 1:
        raise AgentqError('C002', 'voice checkerVersion differs across tiers')
    return worst, findings, versions.pop()


def call_check_variants(fn, variants, profile, ctx):
    try:
        raw = fn(variants, profile, ctx)
    except AgentqError:
        raise
    except TypeError:
        # Legacy stubs (text, profile_id, profile_version) used by older tests.
        if not callable(fn) or not variants:
            raise AgentqError('C002', 'voice validator error: incompatible signature')
        try:
            first_text = next(iter(variants.values()))
            pid = profile.get('id') if isinstance(profile, dict) else profile
            pver = profile.get('version') if isinstance(profile, dict) else ''
            legacy = fn(first_text, pid, pver)
        except AgentqError:
            raise
        except Exception as e:
            raise AgentqError('C002', f'voice validator error: {e}') from e
        if isinstance(legacy, list):
            status = 'fail' if any(isinstance(f, dict) and f.get('severity') == 'error' for f in legacy) else (
                'warn' if any(isinstance(f, dict) and f.get('severity') == 'warning' for f in legacy) else 'pass'
            )
            issues = []
            for f in legacy:
                if not isinstance(f, dict):
                    continue
                issues.append({
                    'code': f.get('ruleID') or f.get('code') or 'VOICE_LEGACY',
                    'severity': 'fail' if f.get('severity') == 'error' else 'warn' if f.get('severity') == 'warning' else 'pass',
                    'sentenceIndex': 0,
                    'stage': None,
                    'evidence': '',
                    'expected': [],
                    'found': f.get('message') or '',
                })
            raw = {tier: voice_result_v1(status, issues if i == 0 else []) for i, tier in enumerate(variants)}
        else:
            raise AgentqError('C002', 'voice validator error: incompatible signature')
    except Exception as e:
        raise AgentqError('C002', f'voice validator error: {e}') from e
    return map_variant_results(raw, variants)


def call_voice(fn, text, profile_id, profile_version):
    """Back-compat wrapper around a single line."""
    status, findings, _ver = call_check_variants(
        fn, {'casual': text}, {'id': profile_id, 'version': profile_version}, {},
    )
    return status, findings.get('casual', [])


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


def rule_delta_ok(rule_delta):
    return rule_delta is None or (type(rule_delta) is int and rule_delta in VALID_DELTAS)


def tag_status(emotion_tag, rule_delta, allowed_by_id=None):
    """Compare emotionTag with rule_delta. Unknown or unpublished tags are no_rule."""
    if rule_delta is None:
        return 'no_rule'
    if type(rule_delta) is not int or rule_delta not in VALID_DELTAS:
        return 'no_rule'
    if emotion_tag is None:
        return 'ok'
    if allowed_by_id is None:
        return 'no_rule'
    if emotion_tag not in allowed_by_id:
        return 'no_rule'
    allowed = allowed_by_id[emotion_tag]
    if not allowed:
        return 'no_rule'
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


def response_line_id(option_id, cast_id, stage=None):
    if stage is None:
        return f'{option_id}.agent.{cast_id}.001'
    return f'{option_id}.agent.{cast_id}.s{stage}.001'


def packet_speech_tiers(packet):
    tiers = packet.get('speechTiers') if isinstance(packet, dict) else None
    if not isinstance(tiers, list):
        return []
    return [t for t in SPEECH_TIERS if t in tiers]


def parse_lines_json(raw):
    if isinstance(raw, dict):
        return dict(raw)
    if not isinstance(raw, str) or not raw:
        return {}
    try:
        obj = json.loads(raw)
    except json.JSONDecodeError:
        return {}
    return obj if isinstance(obj, dict) else {}


def speech_ctx(packet, cast_row, reaction, line_id, stage_split=False):
    ctx = _speech_ctx(packet, cast_row, reaction, line_id, stage_split)
    # Scene packets carry the relation source block (sceneContext.relation): the voice checker then knows the
    # first-meeting state too (F39), so a polite-only line before the meeting is not checked against casual.
    rel = ((packet.get('sceneContext') or {}).get('relation') if isinstance(packet, dict) else None) or {}
    if isinstance(rel, dict) and 'beforeFirstMeeting' in rel:
        ctx['beforeFirstMeeting'] = bool(rel['beforeFirstMeeting'])
    return ctx


def _speech_ctx(packet, cast_row, reaction, line_id, stage_split=False):
    return {
        'speakerID': cast_row['speaker_id'] if cast_row is not None else None,
        'roleMBTI': cast_row['role_mbti'] if cast_row is not None else None,
        'addressee': 'player',
        'channel': 'spoken',
        'register': 'normal',
        'lineKind': 'response',
        'month': packet.get('month'),
        'relation': packet.get('relation'),
        'affectionStage': packet.get('affectionStage'),
        'emotion': reaction.get('emotionTag'),
        'stageBeat': bool(stage_split),
        'voiced': False,
        'lineID': line_id,
    }


# Kept for tests that still import the name; not used as an ingest allow-list.
EMOTION_TAGS = ('sulk', 'jealousy', 'hurt', 'disappointment', 'wariness', 'flutter', 'moved')

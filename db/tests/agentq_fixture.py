"""Shared synthetic fixture for agentq tests. Not a test module."""
import contextlib, importlib.util, io, json, pathlib, shutil, sqlite3, sys, tempfile

TESTS = pathlib.Path(__file__).resolve().parent
DB_DIR = TESTS.parent
REPO = DB_DIR.parent
TOOLS = DB_DIR / 'tools'
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))
import yeardb  # noqa: E402

EVENT = 'ev.synthetic'
BEAT = 'ev.synthetic.choice'
CAST = 'cast.synthetic'
SPEAKER = 'speaker.synthetic'
OPTIONS = [f'{BEAT}.a', f'{BEAT}.b', f'{BEAT}.c']
LINES = ['Synthetic line A', 'Synthetic line B', 'Synthetic line C']
CLASSES = ['match', 'opposite', 'neutral']
DELTAS = [5, -5, 0]
PERSONA_ID = 'persona.synthetic'
SECTION = 'love.approach'
RATIONALE = [f'persona:{PERSONA_ID}#{SECTION}']
PERSONA_TEXT = f'# Approach {{#{SECTION}}}\n\nSynthetic persona file.\n'
VOICE_TEXT = '# Synthetic voice\n\nSynthetic voice profile bytes.\n'
PROMPT_SRC = DB_DIR / 'prompts' / 'heroine_reaction.v1.md'


def load_cli():
    spec = importlib.util.spec_from_file_location('agentq_cli', TOOLS / 'agentq.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


CLI = load_cli()


def pass_voice(text, profile_id, profile_version):
    return []


def default_rule(option_id, cast_id, beat_id, state):
    table = {OPTIONS[0]: (5, None), OPTIONS[1]: (-5, None), OPTIONS[2]: (0, None)}
    return table.get(option_id, (None, None))


def base_output(packet_hash, beat=BEAT, cast=CAST):
    return {
        'outputSchemaVersion': 1,
        'packetHash': packet_hash,
        'castID': cast,
        'beatID': beat,
        'reactions': [
            {
                'optionID': OPTIONS[i],
                'reactionClass': CLASSES[i],
                'affectionDelta': DELTAS[i],
                'line': LINES[i],
                'otherHeroines': [],
                'emotion': [],
                'rationale': list(RATIONALE),
            }
            for i in range(3)
        ],
    }


def base_receipt(run_id, **over):
    rec = {
        'run_id': run_id,
        'exit_code': 0,
        'status': 'provider_completed',
        'provider_completion': True,
        'model': 'grok-4.6',
        'provider': 'grok',
        'effort': 'high',
        'exact_model_match': False,
        'requested_model': 'grok-4.6',
        'reported_model_ids': ['grok-4.6-build'],
    }
    rec.update(over)
    return rec


SYNTHETIC_PNG_SHA = 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'


def _seed_rows():
    rows = {t: [] for t in yeardb.CONTENT_TABLES}
    rows['seed_meta'] = [{'id': 1, 'seed_format_version': 5}]
    rows['personality_pole'] = [
        {'pole': 'E', 'axis': 'EI', 'opposite_pole': 'I'},
        {'pole': 'I', 'axis': 'EI', 'opposite_pole': 'E'},
    ]
    rows['asset'] = [{
        'asset_id': 'asset.scene.synthetic', 'kind': 'background', 'member_id': None,
        'current_revision': 1, 'contains_text': 0,
    }]
    rows['asset_revision'] = [{
        'asset_id': 'asset.scene.synthetic', 'revision': 1, 'path': 'images/synthetic.png',
        'path_root': 'game', 'sha256': SYNTHETIC_PNG_SHA, 'bytes': 0, 'width': None, 'height': None,
        'source_kind': 'generated', 'source_ref': None, 'creator': None, 'generator_json': {},
        'license_terms': None, 'rights_status': 'unknown', 'derived_from': None,
        'replaced_reason': None, 'created_at': None,
    }]
    rows['scene'] = [{'scene_id': 'scene.synthetic', 'asset_id': 'asset.scene.synthetic', 'sort_order': 0}]
    rows['speaker'] = [
        {'speaker_id': SPEAKER, 'name': 'Synthetic', 'actor_id': 'actor.synthetic', 'sort_order': 0},
    ]
    rows['calendar_entry'] = [{
        'entry_id': 'cal.synthetic', 'date': '2024-01-01', 'title': 'Synthetic day',
        'scene_id': 'scene.synthetic', 'allow_activities': 0, 'activity_budget': 0,
        'time_meaning': None, 'gap_text_draft': None, 'gap_must_not_imply': None,
    }]
    rows['cast'] = [{
        'cast_id': CAST, 'role_mbti': None,
        'speaker_id': SPEAKER, 'actor_id': 'actor.synthetic', 'assignment_kind': None,
        'assignment_status': 'unassigned', 'display_order': 0,
    }]
    rows['event'] = [{
        'event_id': EVENT, 'title': 'Synthetic title', 'type': 'mandatory', 'cast_id': CAST,
        'repeat_policy': 'mandatory-once', 'scene_id': 'scene.synthetic',
        'purpose': 'Synthetic situation.', 'display_order': 0, 'not_before': '2024-01-01',
        'not_after': '2024-01-01', 'requires_introduction': 0, 'requires_world_flag_id': None,
        'requires_selected_route_id': None, 'resolved_ending_id': None, 'activity_cost': None,
        'extra_json': {},
    }]
    rows['event_cast_binding'] = [
        {'event_id': EVENT, 'cast_id': CAST, 'role': 'active', 'seq': 0},
        {'event_id': EVENT, 'cast_id': CAST, 'role': 'effect_target', 'seq': 0},
    ]
    rows['choice'] = [{'event_id': EVENT, 'choice_id': BEAT, 'prompt': 'Synthetic prompt', 'choice_family': 'authored'}]
    poles = ['E', 'I', None]
    for i, oid in enumerate(OPTIONS):
        rows['choice_option'].append({
            'option_id': oid, 'event_id': EVENT, 'display_order': i,
            'text': f'Synthetic option {chr(65 + i)}', 'text_key': None,
            'requires_condition_id': None, 'visible_when_condition_id': None,
            'enabled_when_condition_id': None, 'response_contract': None, 'extra_json': {},
        })
        if poles[i] is not None:
            rows['choice_option_appeal'].append({'option_id': oid, 'pole': poles[i]})
    rows['effect'] = [{
        'effect_id': 41, 'option_id': OPTIONS[1], 'on_complete_event_id': None, 'seq': 0,
        'kind': 'bond', 'scope': None, 'cast_id': None, 'amount': 5,
        'world_flag_id': None, 'relationship_flag_id': None, 'clue_id': None, 'value': None,
    }]
    rows['event_line'] = [{
        'line_id': f'{OPTIONS[2]}.body.002', 'event_id': EVENT, 'section': 'response',
        'option_id': OPTIONS[2], 'reason_variant': None, 'seq': 2, 'speaker_id': SPEAKER,
        'text': 'Synthetic existing line C', 'text_key': f'{OPTIONS[2]}.body.002', 'condition_id': None,
    }]
    return rows


class Harness:
    def __init__(self, tmp):
        self.root = pathlib.Path(tmp)
        self.repo = self.root / 'repo'
        self.seed = self.root / 'seed'
        self.runs = self.root / 'runs'
        self.out = self.root / 'out'
        self.agent_db = self.root / 'agent.db'
        self.content_db = self.root / 'content.db'
        self.persona = self.repo / 'db' / 'personas' / 'synthetic.md'
        self.voice = self.repo / 'db' / 'voices' / 'synthetic.md'
        self.prompt = self.repo / 'db' / 'prompts' / 'heroine_reaction.v1.md'
        self.registry = self.repo / 'db' / 'agent_registry.json'
        self.pending_orig = yeardb.PENDING
        yeardb.PENDING = self.root / 'pending_rule_exceptions.json'
        yeardb.PENDING.write_text('{}', encoding='utf-8')
        self._write_layout()

    def restore(self):
        yeardb.PENDING = self.pending_orig

    def _write_layout(self):
        for p in (self.persona.parent, self.voice.parent, self.prompt.parent, self.seed, self.runs, self.out):
            p.mkdir(parents=True, exist_ok=True)
        self.persona.write_text(PERSONA_TEXT, encoding='utf-8')
        self.voice.write_text(VOICE_TEXT, encoding='utf-8')
        self.prompt.write_text(PROMPT_SRC.read_text(encoding='utf-8'), encoding='utf-8')
        self.write_registry()
        yeardb.write_seed(_seed_rows(), self.seed)
        yeardb.build(str(self.content_db), self.seed).close()

    def write_registry(self, provider='grok', model='grok-4.6', effort='high'):
        self.registry.write_text(json.dumps({
            'persona': [{'castID': CAST, 'id': PERSONA_ID, 'version': 'v1', 'path': 'db/personas/synthetic.md'}],
            'voice': [{'castID': CAST, 'id': 'voice.synthetic', 'version': 'v1', 'path': 'db/voices/synthetic.md'}],
            'execution': {'host': 'native-grok', 'provider': provider, 'model': model, 'effort': effort},
        }, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    def argv(self, *args):
        return [
            '--agent-db', str(self.agent_db),
            '--content-db', str(self.content_db),
            '--seed-dir', str(self.seed),
            '--registry', str(self.registry),
            '--repo-root', str(self.repo),
            '--runs-dir', str(self.runs),
            '--prompt', str(self.prompt),
            '--actor', 'tester',
            *args,
        ]

    def run(self, args, voice_fn=pass_voice, rule_fn=default_rule, inject_fail=None):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = CLI.main(self.argv(*args), voice_fn=voice_fn, rule_fn=rule_fn, inject_fail=inject_fail) or 0
        return code, out.getvalue(), err.getvalue()

    def packet(self, sample=0, out=None):
        dest = out or self.out
        return self.run(['packet', '--event', EVENT, '--beat', BEAT, '--cast', CAST,
                         '--sample', str(sample), '--out', str(dest)])

    def packet_hash(self):
        code, stdout, stderr = self.packet()
        if code != 0 or not stdout.startswith('NEW '):
            raise AssertionError(f'packet failed: {code} {stdout} {stderr}')
        return stdout.strip().split()[1]

    def write_run(self, run_id, output_obj=None, text=None, receipt=None, provider='grok', fence=False, extra_events=None):
        d = self.runs / run_id
        d.mkdir(parents=True, exist_ok=True)
        rec = base_receipt(run_id, provider=provider)
        if receipt:
            rec.update(receipt)
        (d / 'receipt.json').write_text(json.dumps(rec), encoding='utf-8')
        if text is None:
            payload = json.dumps(output_obj, ensure_ascii=False)
            text = f'```json\n{payload}\n```' if fence else payload
        if provider == 'codex':
            events = extra_events or [
                {'type': 'item.completed', 'item': {'type': 'agent_message', 'text': 'stale'}},
                {'type': 'item.completed', 'item': {'type': 'agent_message', 'text': text}},
            ]
        else:
            events = extra_events if extra_events is not None else [{'type': 'text', 'data': text}]
        (d / 'events.jsonl').write_text(''.join(json.dumps(e) + '\n' for e in events), encoding='utf-8')

    def ingest_ok(self, run_id='run.synthetic.1', sample=0, output_obj=None, **kwargs):
        h = self.packet_hash() if sample == 0 else None
        if sample != 0:
            code, stdout, err = self.packet(sample=sample)
            assert code == 0, err
            h = stdout.strip().split()[1]
        obj = output_obj or base_output(h)
        if 'packetHash' in obj and obj['packetHash'] == '<h>':
            obj['packetHash'] = h
        run_kw = {k: kwargs[k] for k in ('text', 'receipt', 'provider', 'fence', 'extra_events') if k in kwargs}
        self.write_run(run_id, output_obj=obj, **run_kw)
        voice_fn = kwargs.get('voice_fn', pass_voice)
        rule_fn = kwargs.get('rule_fn', default_rule)
        return self.run(
            ['ingest', '--run-id', run_id, '--packet', str(self.out / 'packet.json')],
            voice_fn=voice_fn, rule_fn=rule_fn,
        ), h

    def conn(self):
        c = sqlite3.connect(str(self.agent_db))
        c.row_factory = sqlite3.Row
        c.isolation_level = None
        c.execute('PRAGMA foreign_keys=ON')
        return c

    def seed_bytes(self):
        return {p.name: p.read_bytes() for p in sorted(self.seed.glob('*.jsonl'))}


def seed_snapshot(seed_dir):
    seed_dir = pathlib.Path(seed_dir)
    return {p.name: p.read_bytes() for p in sorted(seed_dir.glob('*.jsonl'))}

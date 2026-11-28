"""Shared synthetic fixture for agentq tests. Not a test module."""
import contextlib, importlib.util, io, json, pathlib, sqlite3, sys, tempfile

TESTS = pathlib.Path(__file__).resolve().parent
DB_DIR = TESTS.parent
REPO = DB_DIR.parent
TOOLS = DB_DIR / 'tools'
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))
import yeardb  # noqa: E402

def authored_manuscript(src, dst):
    """Copy the scene-fill manuscript and take the promoted lines back out.

    Since PR #57 (2026-11-28) the real manuscript carries reaction lines promoted by the review gate (items with a
    `generated` block whose candidate lives in the real shared agent.db). A test queue is empty, so those lines
    show up in `review verify` as `promoted_unknown_candidate` and every promotion in the test fails with R003.
    The tests start from the authored lines: each promoted item goes back to the line it replaced."""
    import shutil
    dst = pathlib.Path(dst)
    shutil.copytree(src, dst)
    for path in sorted(dst.glob('*.json')):
        doc = json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(doc, dict) or 'scenes' not in doc:
            continue
        changed = False
        for scene in doc['scenes']:
            for opt in scene.get('options', []):
                for i, item in enumerate(opt.get('reactions', [])):
                    if 'generated' in item:
                        opt['reactions'][i] = dict(item['generated']['replaced'])
                        changed = True
        if changed:
            path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    return dst


EVENT = 'ev.synthetic'
CHOICE_ID = 'ev.synthetic.choice'
BEAT = 'ev.synthetic.b0'
CAST = 'cast.synthetic'
SPEAKER = 'speaker.synthetic'
OPTIONS = [f'{CHOICE_ID}.a', f'{CHOICE_ID}.b', f'{CHOICE_ID}.c']
SPLIT_EVENT = 'ev.synthetic.split'
SPLIT_CHOICE_ID = 'ev.synthetic.split.choice'
SPLIT_BEAT = 'ev.synthetic.split.b0'
SPLIT_OPTIONS = [f'{SPLIT_CHOICE_ID}.a', f'{SPLIT_CHOICE_ID}.b', f'{SPLIT_CHOICE_ID}.c']
LINES = ['Synthetic line A', 'Synthetic line B', 'Synthetic line C']
CLASSES = ['match', 'opposite', 'neutral']
DELTAS = [5, -5, 0]
PERSONA_ID = 'persona.synthetic'
SECTION = 'love.approach'
RATIONALE = [f'persona:{PERSONA_ID}#{SECTION}']
PERSONA_TEXT = f'# Approach {{#{SECTION}}}\n\nSynthetic persona file.\n'
VOICE_TEXT = '# Synthetic voice\n\nSynthetic voice profile bytes.\n'
PROMPT_SRC = DB_DIR / 'prompts' / 'heroine_reaction.v3.md'
EMOTION_ROWS = (
    ('disappointment', 'capPositive', 'event'),
    ('flutter', 'negativeToNeutral', 'event'),
    ('hurt', 'capPositive', 'next_choice'),
    ('jealousy', 'neutralToNegative', 'event'),
    ('moved', 'negativeToNeutral', 'event'),
    ('sulk', 'capPositive', 'event'),
    ('wariness', 'none', 'event'),
)
RANGE_HASH = 'b' * 64
CALC_VERSION = 'eventsys.ranges.v1'
DEFAULT_SPEECH_TIERS = ['polite', 'casual']
DEFAULT_EVENT_MONTH = '2024-07'
DEFAULT_AFFECTION_STAGES = [20, 40]


def load_cli():
    spec = importlib.util.spec_from_file_location('agentq_cli', TOOLS / 'agentq.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


CLI = load_cli()


def pass_voice(variants, profile, ctx):
    if not isinstance(variants, dict):
        return []
    return {
        tier: {
            'schema': 'miyeonsi.voice_check_result.v1',
            'verdict': 'pass',
            'issues': [],
            'checkerVersion': '0.1.0',
        }
        for tier in variants
    }


def variant_lines(text):
    return {'polite': text, 'casual': text}


F20_POLITE = (
    'Synthetic response A, please.',
    'Synthetic response B, please.',
    'Synthetic response C, please.',
)
F20_CASUAL = (
    'Synthetic response A.',
    'Synthetic response B.',
    'Synthetic response C.',
)


def f20_lines(i):
    return {'polite': F20_POLITE[i], 'casual': F20_CASUAL[i]}


def f20_output(packet_hash, beat=BEAT, cast=CAST, options=None):
    options = options or OPTIONS
    return {
        'outputSchemaVersion': 3,
        'packetHash': packet_hash,
        'castID': cast,
        'beatID': beat,
        'reactions': [
            {
                'optionID': options[i],
                'reactionClass': CLASSES[i],
                'affectionDelta': DELTAS[i],
                'lines': f20_lines(i),
                'otherHeroines': [],
                'emotionTag': None,
                'rationale': list(RATIONALE),
            }
            for i in range(3)
        ],
    }


def default_rule(option_id, cast_id, beat_id, state):
    table = {OPTIONS[0]: (5, None), OPTIONS[1]: (-5, None), OPTIONS[2]: (0, None)}
    if option_id in table:
        return table[option_id]
    if option_id.endswith('.a'):
        return (5, None)
    if option_id.endswith('.b'):
        return (-5, None)
    if option_id.endswith('.c'):
        return (0, None)
    return (None, None)


def base_output(packet_hash, beat=BEAT, cast=CAST, options=None):
    options = options or OPTIONS
    return {
        'outputSchemaVersion': 3,
        'packetHash': packet_hash,
        'castID': cast,
        'beatID': beat,
        'reactions': [
            {
                'optionID': options[i],
                'reactionClass': CLASSES[i],
                'affectionDelta': DELTAS[i],
                'lines': variant_lines(LINES[i]),
                'otherHeroines': [],
                'emotionTag': None,
                'rationale': list(RATIONALE),
            }
            for i in range(3)
        ],
    }


def split_output(packet_hash, stages, beat=SPLIT_BEAT, cast=CAST, options=None):
    options = options or SPLIT_OPTIONS
    reactions = []
    for i, oid in enumerate(options):
        for st in stages:
            reactions.append({
                'optionID': oid,
                'stage': st,
                'reactionClass': CLASSES[i],
                'affectionDelta': DELTAS[i],
                'lines': variant_lines(f'{LINES[i]} s{st}'),
                'otherHeroines': [],
                'emotionTag': None,
                'rationale': list(RATIONALE),
            })
    return {
        'outputSchemaVersion': 3,
        'packetHash': packet_hash,
        'castID': cast,
        'beatID': beat,
        'reactions': reactions,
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


def _beat_row(event_id, stage_split=0):
    return {
        'beat_id': event_id + '.b0',
        'event_id': event_id,
        'order_key': 0,
        'title': None,
        'stage_split': stage_split,
        'location_id': None,
        'season': None,
        'weather': None,
        'time_of_day': None,
        'situation_tag_id': None,
        'note': None,
        'source': None,
    }


def _event_row(event_id, title, display_order, purpose):
    return {
        'event_id': event_id, 'title': title, 'type': 'mandatory', 'cast_id': CAST,
        'repeat_policy': 'mandatory-once', 'scene_id': 'scene.synthetic',
        'purpose': purpose, 'display_order': display_order, 'not_before': '2024-01-01',
        'not_after': '2024-01-01', 'requires_introduction': 0, 'requires_world_flag_id': None,
        'requires_selected_route_id': None, 'open_condition_id': None,
        'resolved_ending_id': None, 'activity_cost': None, 'extra_json': {},
    }


def _option_row(option_id, event_id, beat_id, display_order, text, appeal=None):
    return {
        'option_id': option_id, 'event_id': event_id, 'beat_id': beat_id,
        'display_order': display_order, 'appeal': appeal, 'intent_id': None, 'favors_slot': None,
        'soothe_for_emotion': None, 'flow': 'end_event', 'text': text, 'text_key': None,
        'requires_condition_id': None, 'visible_when_condition_id': None,
        'enabled_when_condition_id': None, 'response_contract': None, 'extra_json': {},
    }


def _seed_rows():
    rows = {t: [] for t in yeardb.CONTENT_TABLES}
    # Follow the schema header so a seed-format bump (15: quick endings, #52) does not break the synthetic seed.
    version = int((DB_DIR / 'schema.sql').read_text(encoding='utf-8').splitlines()[0].split(':')[1])
    rows['seed_meta'] = [{'id': 1, 'seed_format_version': version}]
    rows['registry_import'] = [
        {
            'registry': 'situation_tags',
            'source_repo_path': 'docs/research/mbti/registry/situation_tags.json',
            'source_commit': 'abc1234',
            'file_sha256': 'a' * 64,
            'registry_version': 1,
            'imported_on': '2026-11-25',
        },
        {
            'registry': 'type_traps',
            'source_repo_path': 'docs/research/mbti/registry/type_traps.json',
            'source_commit': 'abc1234',
            'file_sha256': 'b' * 64,
            'registry_version': None,
            'imported_on': '2026-11-25',
        },
    ]
    rows['personality_pole'] = [
        {'pole': 'E', 'axis': 'EI', 'opposite_pole': 'I'},
        {'pole': 'I', 'axis': 'EI', 'opposite_pole': 'E'},
    ]
    rows['emotion'] = [
        {
            'emotion_id': eid, 'read_shift': shift, 'lifetime': life,
            'note': None, 'source': None,
            'allowed_deltas': json.dumps(yeardb.PUBLISHED_ALLOWED_DELTAS[eid], separators=(',', ':')),
        }
        for eid, shift, life in EMOTION_ROWS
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
        {'speaker_id': SPEAKER, 'name': 'Synthetic', 'actor_id': 'actor.synthetic', 'sort_order': 0, 'name_color': None},
    ]
    rows['calendar_entry'] = [{
        'entry_id': 'cal.synthetic', 'date': '2024-01-01', 'title': 'Synthetic day',
        'scene_id': 'scene.synthetic', 'allow_activities': 0, 'activity_budget': 0,
        'time_meaning': None, 'gap_text_draft': None, 'gap_must_not_imply': None,
    }]
    rows['cast'] = [{
        'cast_id': CAST, 'role_mbti': None, 'relation': None,
        'speaker_id': SPEAKER, 'actor_id': 'actor.synthetic', 'assignment_kind': None,
        'assignment_status': 'unassigned', 'display_order': 0,
    }]
    rows['event'] = [
        _event_row(EVENT, 'Synthetic title', 0, 'Synthetic situation.'),
        _event_row(SPLIT_EVENT, 'Synthetic split', 1, 'Synthetic split situation.'),
    ]
    rows['event_cast_binding'] = [
        {'event_id': EVENT, 'cast_id': CAST, 'role': 'active', 'seq': 0},
        {'event_id': EVENT, 'cast_id': CAST, 'role': 'effect_target', 'seq': 0},
        {'event_id': SPLIT_EVENT, 'cast_id': CAST, 'role': 'active', 'seq': 0},
        {'event_id': SPLIT_EVENT, 'cast_id': CAST, 'role': 'effect_target', 'seq': 0},
    ]
    rows['template_beat'] = [
        _beat_row(EVENT, 0),
        _beat_row(SPLIT_EVENT, 1),
    ]
    rows['choice'] = [
        {'event_id': EVENT, 'beat_id': BEAT, 'choice_id': CHOICE_ID, 'prompt': 'Synthetic prompt', 'choice_family': 'authored'},
        {'event_id': SPLIT_EVENT, 'beat_id': SPLIT_BEAT, 'choice_id': SPLIT_CHOICE_ID, 'prompt': 'Synthetic split prompt', 'choice_family': 'authored'},
    ]
    poles = ['E', 'I', None]
    for i, oid in enumerate(OPTIONS):
        rows['choice_option'].append(_option_row(oid, EVENT, BEAT, i, f'Synthetic option {chr(65 + i)}', poles[i]))
    for i, oid in enumerate(SPLIT_OPTIONS):
        rows['choice_option'].append(_option_row(oid, SPLIT_EVENT, SPLIT_BEAT, i, f'Synthetic split {chr(65 + i)}', poles[i]))
    rows['effect'] = [{
        'effect_id': 41, 'option_id': OPTIONS[1], 'on_complete_event_id': None, 'seq': 0,
        'kind': 'bond', 'scope': None, 'cast_id': None, 'amount': 5,
        'world_flag_id': None, 'relationship_flag_id': None, 'clue_id': None, 'value': None, 'when_condition_id': None,
    }]
    rows['event_line'] = [{
        'line_id': f'{OPTIONS[2]}.body.002', 'event_id': EVENT, 'section': 'response',
        'option_id': OPTIONS[2], 'reason_variant': None, 'seq': 2, 'speaker_id': SPEAKER,
        'text': 'Synthetic existing line C', 'base_tier': None, 'emotion_tag': None, 'stage': None,
        'text_key': f'{OPTIONS[2]}.body.002', 'condition_id': None,
    }]
    return rows


def write_stage_ranges(
    path, event_id, beat_id, cast_id, stages, input_hash=RANGE_HASH, calc_version=CALC_VERSION,
    speech_tiers=None, event_month=DEFAULT_EVENT_MONTH, relation=None,
):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    # eventsys.ranges.v1 shape: design event / scene IDs in event_id/beat_id, seed IDs in game_*.
    row = {
        'event_id': 'ev.design.' + event_id,
        'beat_id': 'scene.' + beat_id,
        'game_event_id': event_id,
        'game_beat_id': beat_id,
        'game_cast_id': cast_id,
        'min_affection': min(stages) if stages else None,
        'max_affection': max(stages) if stages else None,
        'stages': stages,
        'stage_split': 1 if stages else 0,
        'cells': len(stages) if stages else 0,
        'input_hash': input_hash,
        'calc_version': calc_version,
    }
    if speech_tiers is not False:
        row['speech_tiers'] = list(speech_tiers) if speech_tiers is not None else list(DEFAULT_SPEECH_TIERS)
    if event_month is not False:
        row['event_month'] = event_month
    row['relation'] = relation
    path.write_text(json.dumps(row, ensure_ascii=False) + '\n', encoding='utf-8')
    return path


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
        self.prompt = self.repo / 'db' / 'prompts' / 'heroine_reaction.v3.md'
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
        write_stage_ranges(
            self.repo / 'build' / 'eventsys' / 'stage_ranges.jsonl',
            EVENT, BEAT, CAST, list(DEFAULT_AFFECTION_STAGES),
        )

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

    def packet(self, sample=0, out=None, event=None, beat=None, cast=None, stage_ranges=None):
        dest = out or self.out
        args = [
            'packet', '--event', event or EVENT, '--beat', beat or BEAT, '--cast', cast or CAST,
            '--sample', str(sample), '--out', str(dest),
        ]
        if stage_ranges is not None:
            args.extend(['--stage-ranges', str(stage_ranges)])
        return self.run(args)

    def packet_hash(self, **kwargs):
        code, stdout, stderr = self.packet(**kwargs)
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

    def ingest_ok(self, run_id='run.synthetic.1', sample=0, output_obj=None, event=None, beat=None, stage_ranges=None, **kwargs):
        dest = self.out if sample == 0 else self.root / f'out-s{sample}'
        code, stdout, err = self.packet(
            sample=sample, out=dest, event=event, beat=beat, stage_ranges=stage_ranges,
        )
        if code != 0 or not stdout.startswith('NEW '):
            raise AssertionError(f'packet failed: {code} {stdout} {err}')
        h = stdout.strip().split()[1]
        obj = output_obj or base_output(h, beat=beat or BEAT)
        if 'packetHash' in obj and obj['packetHash'] == '<h>':
            obj['packetHash'] = h
        run_kw = {k: kwargs[k] for k in ('text', 'receipt', 'provider', 'fence', 'extra_events') if k in kwargs}
        self.write_run(run_id, output_obj=obj, **run_kw)
        voice_fn = kwargs.get('voice_fn', pass_voice)
        rule_fn = kwargs.get('rule_fn', default_rule)
        args = ['ingest', '--run-id', run_id, '--packet', str(dest / 'packet.json')]
        if stage_ranges is not None:
            args.extend(['--stage-ranges', str(stage_ranges)])
        return self.run(args, voice_fn=voice_fn, rule_fn=rule_fn), h

    def rebuild_content(self):
        yeardb.build(str(self.content_db), self.seed).close()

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

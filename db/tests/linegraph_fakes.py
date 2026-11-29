"""Shared test helpers for the line graph and the batch tools. Not a test module.

`LineEnv` is a temporary copy of the seed, the authored manuscript, a content.db and a queue; `Ctx` points at it.
`FakeModel` replaces `runner.run`: it answers the generation, review and reading prompts from the packet inside the
prompt, so the whole chain runs offline through the real parsers and checks. Every answer is a synthetic fixture,
never model output; the receipt says so.
"""
import json, pathlib, shutil, sys, tempfile, threading, uuid

TESTS = pathlib.Path(__file__).resolve().parent
REPO = TESTS.parent.parent
sys.path.insert(0, str(TESTS))
sys.path.insert(0, str(REPO))
import agentq_fixture as fx  # noqa: E402

from db.tools.agentq import Ctx, store, runner, output, packet as packetmod  # noqa: E402

M16 = 'ev.2024-04.m16.meet'       # 모아 (cast.16), heroine_short, 2 beats x 3 options: +5, 0, -5 twice
M16_GAME = 'p3.m16.meet'
SUMMER = 'ev.2024-07.summer'      # common event, 5 beats, three heroines (cast.01, cast.04, cast.08)
SUMMER_GAME = 'p3.common.m07'


def pass_voice(variants, profile, ctx):
    """Voice stub: pass, except a line that carries the marker VOICEFAIL (fail with a real code)."""
    out = {}
    for tier, text in variants.items():
        bad = 'VOICEFAIL' in text
        out[tier] = {'schema': 'miyeonsi.voice_check_result.v1', 'verdict': 'fail' if bad else 'pass',
                     'checkerVersion': 'test',
                     'issues': [{'code': 'HON_MIXED', 'severity': 'fail', 'sentenceIndex': 0, 'stage': None,
                                 'evidence': text, 'expected': [], 'found': 'marker'}] if bad else []}
    return out


class LineEnv:
    """`repo_state`: copy the seed and the manuscript exactly as the repository has them (promoted lines included),
    for replaying a recording made against the repository; otherwise start from the authored lines only."""

    def __init__(self, root, repo_state=False):
        self.root = pathlib.Path(root)
        self.seed = self.root / 'seed'
        shutil.copytree(REPO / 'db/seed', self.seed)
        self.overrides = self.root / 'agent-approved.jsonl'
        self.lines = self.root / 'lines'
        from db.tools.eventsys import scene_seed, ranges
        if repo_state:
            shutil.copytree(REPO / 'docs/design/scene-fill/lines', self.lines)
            if pathlib.Path(scene_seed.OVERRIDES).exists():
                shutil.copy2(scene_seed.OVERRIDES, self.overrides)
        else:
            fx.authored_manuscript(REPO / 'docs/design/scene-fill/lines', self.lines)
            scene_seed.build(seed_dir=self.seed, overrides_path=self.overrides, lines_dir=self.lines)
        self.content = self.root / 'content.db'
        fx.yeardb.build(self.content, self.seed).close()
        self.ranges = self.root / 'stage_ranges.jsonl'
        self.ranges.write_text(ranges.render_jsonl(ranges.rows()), encoding='utf-8')
        self.agent_db = self.root / 'q' / 'agent.db'
        self.runs = self.root / 'runs'
        self.runs.mkdir()

    def ctx(self, **kw):
        base = dict(agent_db=self.agent_db, content_db=self.content, seed_dir=self.seed,
                    registry_path=store.REGISTRY_PATH, repo_root=store.REPO_ROOT, runs_dir=self.runs, actor='tester',
                    voice_stub=False, prompt_path=store.PROMPT_PATH, voice_fn=pass_voice,
                    stage_ranges_path=self.ranges, overrides_path=self.overrides, lines_dir=self.lines)
        base.update(kw)
        return Ctx(**base)

    def conn(self):
        return store.open_agent_db(self.agent_db)


def _prompt_json(prompt, prefix):
    for line in prompt.splitlines():
        if line.startswith(prefix):
            return json.loads(line[len(prefix):])
    raise AssertionError(f'no {prefix!r} line in the prompt')


class FakeModel:
    """Install with `with FakeModel(ctx) as fake:`. Kinds it answers: heroine_reaction (one beat, prompt v8),
    manuscript_gate (review, both routes), editor_reading (one candidate, prompt v5), and the unused batch options
    heroine_reaction_batch (v7) and editor_reading_batch (v4). Hooks (all optional):
      gen_text(cast, beat, option, tier, attempt) -> str | None   the line text (None: the default)
      gen_break(cast, beat, call_no) -> True: this call's reply is malformed (one reaction short)   [per-beat calls]
      gen_fail(cast, beat, call_no) -> True: the route gives no run at all (an AgentqError)            [per-beat calls]
      review(provider, lineID) -> ('pass'|'fail', score) or (verdict, score, axis) to flag an axis
      reading(candidate dict) -> dict(verdict=...) or None for pass; verdict: pass | revise | revise_same | reject
    `calls` lists (kind, provider, label) in order."""

    def __init__(self, ctx):
        self.ctx = ctx
        self.calls = []
        self.prompts = []               # (label, prompt text) of every call
        self.gen_text = None
        self.gen_break = None
        self.gen_fail = None
        self.gen_incomplete = None      # (cast, beat, call_no) -> True: the route ends without a completed run (network)
        self.inc_count = {}
        self.batch_break = None         # (cast, call no) -> set of beat IDs left malformed (the batch option, v7)
        self.review = None
        self.reading = None
        self.gen_count = {}
        self.attempts = {}
        self.lock = threading.Lock()

    def __enter__(self):
        self.saved = runner.run
        runner.run = self
        return self

    def __exit__(self, *exc):
        runner.run = self.saved

    # -- the runner.run signature
    def __call__(self, prompt_text, key, label, execution, repo_root, runs_dir, canned=None, record_dir=None,
                 timeout=None, meta=None):
        kind = meta['kind']
        provider = execution['provider']
        if kind == 'heroine_reaction' and self.gen_incomplete:
            with self.lock:
                n = self.inc_count[(meta['castID'], meta['beatID'])] = self.inc_count.get((meta['castID'], meta['beatID']), 0) + 1
            if self.gen_incomplete(meta['castID'], meta['beatID'], n):
                run_id = str(uuid.uuid4())
                d = pathlib.Path(runs_dir) / run_id
                d.mkdir(parents=True)
                (d / 'events.jsonl').write_text('', encoding='utf-8')
                receipt = {'run_id': run_id, 'provider': provider, 'model': execution['model'], 'effort': execution['effort'],
                           'status': 'incomplete', 'exit_code': 1, 'provider_completion': False,
                           'reported_model_ids': [], 'elapsed_seconds': 0.3, 'model_identity': 'synthetic_fixture'}
                (d / 'receipt.json').write_text(json.dumps(receipt), encoding='utf-8')
                with self.lock:
                    self.calls.append((kind, provider, label))
                    self.prompts.append((label, prompt_text))
                    runner.CALLS.append({'label': label, 'mode': 'live', 'provider': provider, 'model': execution['model'],
                                         'effort': execution['effort'], 'run_id': run_id, 'elapsed': 0.3, 'input_hash': key,
                                         'status': 'incomplete', 'usage': None, 'cost_usd': None})
                return run_id, receipt
        body = {'heroine_reaction': self._beat, 'heroine_reaction_batch': self._generate,
                'manuscript_gate': self._review, 'editor_reading': self._read_one,
                'editor_reading_batch': self._read}[kind](prompt_text, key, execution, meta)
        with self.lock:
            self.calls.append((kind, provider, label))
            self.prompts.append((label, prompt_text))
        run_id = str(uuid.uuid4())
        d = pathlib.Path(runs_dir) / run_id
        d.mkdir(parents=True)
        text = json.dumps(body, ensure_ascii=False) if not isinstance(body, str) else body
        event = {'type': 'result', 'result': text} if provider == 'claude' else {'type': 'text', 'data': text}
        usage = {'input_tokens': 1000, 'output_tokens': 200, 'cache_read_input_tokens': 100, 'cache_creation_input_tokens': 0}
        extra = '' if provider == 'claude' else json.dumps({'type': 'usage', 'usage': dict(usage, reasoning_tokens=150)}) + '\n'
        (d / 'events.jsonl').write_text(json.dumps(event, ensure_ascii=False) + '\n' + extra, encoding='utf-8')
        receipt = {'run_id': run_id, 'provider': provider, 'model': execution['model'], 'effort': execution['effort'],
                   'status': 'provider_completed', 'exit_code': 0, 'provider_completion': True,
                   'reported_model_ids': ['synthetic'], 'elapsed_seconds': 0.1, 'model_identity': 'synthetic_fixture'}
        if provider == 'claude':
            receipt['usage'] = usage          # the claude route reports usage in the receipt, the grok route in its events
        (d / 'receipt.json').write_text(json.dumps(receipt), encoding='utf-8')
        with self.lock:
          runner.CALLS.append({'label': label, 'mode': 'live', 'provider': provider, 'model': execution['model'],
                             'effort': execution['effort'], 'run_id': run_id, 'elapsed': 0.1, 'input_hash': key,
                             'status': 'provider_completed', 'usage': runner.usage_of(runs_dir, run_id, receipt),
                             'cost_usd': None})
        return run_id, receipt

    # -- generation, one beat: heroine_reaction.v8 (scene packet v3, outputSchemaVersion 3)
    def _beat(self, prompt, key, execution, meta):
        packet = _prompt_json(prompt, 'packet=')
        persona = _prompt_json(prompt, 'persona=')
        cast, beat = packet['castID'], packet['beatID']
        anchor = sorted(output.persona_inventory(persona, 'test'))[0]
        pid = packetmod.load_cast_assets(self.ctx, cast)['persona']['id']
        with self.lock:
            n = self.gen_count[(cast, beat)] = self.gen_count.get((cast, beat), 0) + 1
            attempts = {}
            for o in packet['options']:
                slot = (cast, beat, o['optionID'])
                attempts[o['optionID']] = self.attempts[slot] = self.attempts.get(slot, 0) + 1
        if self.gen_fail and self.gen_fail(cast, beat, n):
            from db.tools.agentq.hashing import AgentqError
            raise AgentqError('G002', 'loom-agent gave no run id (test)')
        reactions = []
        for o in packet['options']:
            lines = {}
            for t in packet['speechTiers']:
                custom = self.gen_text(cast, beat, o['optionID'], t, attempts[o['optionID']]) if self.gen_text else None
                lines[t] = custom or self.line(t, beat, o['optionID'], attempts[o['optionID']])
            reactions.append({'optionID': o['optionID'], 'reactionClass': 'neutral',
                              'affectionDelta': o['ruleDelta'] if o['ruleDelta'] is not None else 0, 'lines': lines,
                              'otherHeroines': [], 'emotionTag': o['ruleTag'], 'rationale': [f'persona:{pid}#{anchor}']})
        if self.gen_break and self.gen_break(cast, beat, n):
            reactions = reactions[:-1]                       # F005: a reaction is missing
        return {'outputSchemaVersion': 3, 'packetHash': key, 'castID': cast, 'beatID': beat, 'reactions': reactions}

    # -- generation, a whole event (unused option): heroine_reaction.v7
    @staticmethod
    def line(tier, beat, option, attempt=1, marker=''):
        key = f'{beat.rsplit(".", 1)[-1]}{option.rsplit(".", 1)[-1]}'
        if tier == 'casual':
            return f'{marker}응, 알겠어. 마음이 조금 접히네. 이건 {key} 번호야 {attempt}.'
        return f'{marker}네, 알겠어요. 마음이 조금 접히네요. 이건 {key} 번호예요 {attempt}.'

    def _generate(self, prompt, key, execution, meta):
        view = _prompt_json(prompt, 'packet=')
        persona = _prompt_json(prompt, 'persona=')
        cast = view['castID']
        anchor = sorted(output.persona_inventory(persona, 'test'))[0]
        pid = packetmod.load_cast_assets(self.ctx, cast)['persona']['id']
        n = self.gen_count[cast] = self.gen_count.get(cast, 0) + 1
        broken = (self.batch_break(cast, n) if self.batch_break else set()) or set()
        write = view.get('write') or {}
        beats = []
        for b in view['beats']:
            tiers = b.get('speechTiers') or view['shared']['speechTiers']
            reactions = []
            for o in b['options']:
                if b['beatID'] in write and o['optionID'] not in write[b['beatID']]:
                    continue
                slot = (cast, b['beatID'], o['optionID'])
                self.attempts[slot] = self.attempts.get(slot, 0) + 1
                lines = {}
                for t in tiers:
                    custom = self.gen_text(cast, b['beatID'], o['optionID'], t, self.attempts[slot]) if self.gen_text else None
                    lines[t] = custom or self.line(t, b['beatID'], o['optionID'], self.attempts[slot])
                reactions.append({'optionID': o['optionID'], 'reactionClass': 'neutral',
                                  'affectionDelta': o['ruleDelta'], 'lines': lines, 'otherHeroines': [],
                                  'emotionTag': o['ruleTag'], 'rationale': [f'persona:{pid}#{anchor}']})
            if b['beatID'] in broken:
                reactions = reactions[:-1]                       # F010: an option is missing
            beats.append({'beatID': b['beatID'], 'reactions': reactions})
        return {'outputSchemaVersion': 4, 'packetHash': key, 'castID': cast, 'eventID': view['eventID'],
                'beats': beats}

    # -- review: manuscript_gate.v1 (both routes)
    def _review(self, prompt, key, execution, meta):
        packet = _prompt_json(prompt, 'packet=')
        provider = execution['provider']
        verdicts, flags = [], []
        for c in packet['candidates']:
            got = self.review(provider, c['lineID']) if self.review else ('pass', 4)
            verdict, score = got[0], got[1]
            axis = got[2] if len(got) > 2 else 'tone'
            if verdict == 'fail':
                flags.append({'lineID': c['lineID'], 'axis': axis, 'fit': 'misfit', 'reason': '점수와 어조가 반대다.'})
            verdicts.append({'lineID': c['lineID'], 'verdict': verdict, 'score': score, 'note': '시험용 판정.'})
        return {'outputSchemaVersion': 2, 'kind': 'manuscript_gate', 'packetHash': key, 'eventID': packet['eventID'],
                'flowNote': '흐름은 이어진다.', 'flags': flags, 'verdicts': verdicts}

    # -- reading, one candidate: editor_reading.v5 (full revised line for every tier)
    def _read_one(self, prompt, key, execution, meta):
        packet = json.loads(prompt.rsplit('패킷:\n' if 'editor_reading.v7' in prompt else 'packet:\n', 1)[1].strip())
        spec = (self.reading(packet) if self.reading else None) or {'verdict': 'pass'}
        verdict, revision, note = spec['verdict'], None, '장면 흐름에 자연스럽게 이어진다.'
        if verdict in ('revise', 'revise_same'):
            drafts = packet['candidateLines']
            revision = {t: (x.replace('접히네', '무겁네') if verdict == 'revise' else x) for t, x in drafts.items()}
            verdict = 'revise'
            note = '「접히네」가 어색해서 고친다.'
        elif verdict == 'reject':
            note = '장면과 인물에 맞지 않는다.'
        schema = 7 if 'editor_reading.v7' in prompt else 5
        return {'outputSchemaVersion': schema, 'kind': 'editor_reading', 'packetHash': key,
                'candidateID': packet['candidateID'], 'reading': note, 'verdict': verdict, 'revision': revision}

    # -- reading, a whole event (unused option): editor_reading.v4
    def _read(self, prompt, key, execution, meta):
        packet = json.loads(prompt.rsplit('packet:\n', 1)[1].strip())
        readings = []
        for c in packet['candidates']:
            spec = (self.reading(c) if self.reading else None) or {'verdict': 'pass'}
            verdict = spec['verdict']
            edits = None
            note = '장면 흐름에 자연스럽게 이어진다.'
            if verdict == 'revise':
                edits = {}
                for tier, text in c['candidateLines'].items():
                    span = '접히네요' if tier == 'polite' else '접히네'
                    edits[tier] = [{'span': span, 'to': span.replace('접히', '무겁'), 'draftVerb': span,
                                    'editedVerb': span.replace('접히', '무겁'), 'sameAction': True}]
                base = c['baseTier']
                note = f'「{"접히네요" if base == "polite" else "접히네"}」가 어색해서 고친다.'
            elif verdict == 'revise_bad':
                verdict = 'revise'
                edits = {tier: [{'span': '알겠' + ('어요' if tier == 'polite' else '어'), 'to': '모르겠' + ('어요' if tier == 'polite' else '어'),
                                 'draftVerb': None, 'editedVerb': None, 'sameAction': False}]
                         for tier in c['candidateLines']}
                note = '「알겠어」가 어색하다.'
            elif verdict == 'reject':
                note = '장면과 인물에 맞지 않는다.'
            readings.append({'candidateID': c['candidateID'], 'reading': note, 'verdict': verdict, 'edits': edits})
        return {'outputSchemaVersion': 4, 'kind': 'editor_reading_batch', 'packetHash': key, 'readings': readings}

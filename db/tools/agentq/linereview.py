"""`agentq.py line-review`: automated review of the scene-fill lines with the criteria already built.

Two axes per line, both automated (no human judgement in the report):
  1. Speech level vs the stage range (scripts only): the voice checker run of `voice scene-report` (same rows:
     reachable affection stages from `eventsys ranges`, speech tiers, first-meeting rule, profiles). A line
     misfits when a real speech-level issue fires at some reachable stage (HON_*, STAGE_TOO_INTIMATE,
     REF_STAGE_MISMATCH, CTX_TIER_INVALID, VARIANT_TIER_LEVEL, END_FORBIDDEN) and is partial when only a tier
     variant is missing at a reachable stage (VARIANT_MISSING/EXTRA, a content to-do).
  2. Tone vs the scene mood and the event's emotional flow (model): one run per event through the HQ route.
     Packet: every scene's situation, mood, time, place and present roles in order (the event's flow), every
     line in play order with speaker, option text, the rule score and rule emotion tag of the speaking heroine,
     stage range, speech tier and voice verdict, plus the three voice profiles. The model returns flags only
     (lineID, axis mood|tone|flow, fit misfit|weak, reason); the output is parsed and validated (L-codes) and
     every flagged line ID must exist in the packet.
A line is reported in 「둘 다 안 맞음」 when it misfits on both axes.

Output: docs/design/voice/reports/line-review.{json,md}. Without a model run for an event (--no-model, or no
recording for --canned) its mood axis is reported as not run, never as passed.
"""
import json, pathlib, re
from collections import Counter, defaultdict
from .hashing import AgentqError, FormatError, canonical, input_hash, sha256_bytes, sha256_text
from . import contracts, output, runner

PROMPT_ID = 'line_review.v1'
REPORT_DIR = pathlib.Path('docs/design/voice/reports')
STAGE_CODES = ('HON_LEVEL_MISMATCH', 'HON_MIXED', 'HON_PLAY_UNTAGGED', 'HON_PLAY_FORBIDDEN_EMOTION', 'STAGE_TOO_INTIMATE',
               'REF_STAGE_MISMATCH', 'CTX_TIER_INVALID', 'VARIANT_TIER_LEVEL', 'END_FORBIDDEN')
AXES = ('mood', 'tone', 'flow')
FITS = ('misfit', 'weak')
NAMES = {'naingi': '나인기', 'narrator': '서술', 'player': '플레이어'}   # other speakers: the seed speaker name


def _table():
    return contracts.eventsys_module('event_table')


def _voice():
    return contracts.tools_module('voice.scene_report')


def stage_axis(row):
    """'fit' | 'partial' | 'misfit' | 'n/a' and the evidence codes, from one scene-report row."""
    if row.get('kind') != 'heroine':
        return 'n/a', []
    codes = sorted({i['code'] for i in row.get('issues', []) if i['code'] in STAGE_CODES and i['severity'] in ('fail', 'warn')})
    if codes:
        return 'misfit', codes
    todo = sorted({i['code'] for i in row.get('contentTodo', [])})
    if todo:
        return 'partial', todo
    return 'fit', []


def _seed(repo, name):
    path = pathlib.Path(repo) / 'db/seed' / (name + '.jsonl')
    return [json.loads(l) for l in path.read_text(encoding='utf-8').splitlines() if l.strip()]


def event_packets(repo):
    """{design eventID: packet} for the mood/flow review, built from scenes.json, the seed lines and the rule."""
    repo = pathlib.Path(repo)
    scene_report = _voice()
    meta, rows, _batches = scene_report.run()
    voice_by_line = {r['lineID']: r for r in rows}
    table = _table()
    scenes_doc = table.load_scenes()
    agent_rule = contracts.eventsys_module('agent_rule')
    game_events = {row['gameEventID'] for row in table.entries()}
    lines = [r for r in _seed(repo, 'event_line') if r['event_id'] in game_events]
    options = {r['option_id']: r for r in _seed(repo, 'choice_option')}
    beats = {r['beat_id']: r for r in _seed(repo, 'template_beat')}
    cast_of = table.speaker_casts()
    seed_cast = {r['cast_id']: r for r in _seed(repo, 'cast')}
    speaker_names = {r['speaker_id']: r['name'] for r in _seed(repo, 'speaker')}
    relations = contracts.tools_module('voice.relations')
    profile_of = {}      # castID -> profile file stem ('type.ENFP', 'cast.cast.04'), the stem the packet has always shown
    for row in table.entries():
        for cid in table.slot_cast(row).values():
            profile_of[cid] = relations.profile_path(cid, seed_cast[cid]['role_mbti']).name[:-len('.voice.json')]
    packets = {}
    for table_row in table.entries():
        ev_id = table_row['eventID']
        event = next((e for e in scenes_doc['events'] if e['eventID'] == ev_id), None)
        if event is None:
            continue   # registered (db.tools.register event) but no scene draft yet: nothing to review
        slots = table.slot_cast(table_row)
        profiles = {}
        for cid in slots.values():
            name = profile_of[cid]
            profiles[name] = json.loads((repo / 'db/voice/profiles' / f'{name}.voice.json').read_text(encoding='utf-8'))
        order = {r['beat_id']: i for i, r in enumerate(sorted((r for r in beats.values() if r['event_id'] == table_row['gameEventID']),
                                                   key=lambda r: r['order_key']))}
        scene_of_beat = {bid: (r.get('extra_json') or {}).get('sceneInfo', {}).get('sceneID') for bid, r in beats.items()}

        def play_key(r):
            bid = r['beat_id'] or r['option_id'].split('.choice.')[0]
            opt = options.get(r['option_id'])
            return (order.get(bid, 99), 0 if r['section'] == 'body' else 1,
                    opt['display_order'] if opt else -1, r['seq'])
        items = []
        for r in sorted((r for r in lines if r['event_id'] == table_row['gameEventID']), key=play_key):
            bid = r['beat_id'] or r['option_id'].split('.choice.')[0]
            v = voice_by_line.get(r['line_id'], {})
            item = {'lineID': r['line_id'], 'scene': scene_of_beat.get(bid), 'section': r['section'],
                    'speaker': NAMES.get(r['speaker_id'], speaker_names.get(r['speaker_id'], r['speaker_id'])), 'text': r['text'],
                    'conditional': r['condition_id'] is not None}
            if r['option_id']:
                item['optionText'] = options[r['option_id']]['text']
                cid = cast_of.get(r['speaker_id'])
                if cid:
                    delta, _trap = agent_rule.rule_delta(r['option_id'], cid, bid, {})
                    item['ruleDelta'] = delta
                    item['ruleTag'] = agent_rule.rule_tag(r['option_id'], cid, bid)
            if v.get('kind') == 'heroine':
                item.update({'tier': v.get('tier'), 'stages': v.get('stages'), 'voice': v.get('verdict'),
                             'voiceCodes': sorted({i['code'] for i in v.get('issues', [])})})
            items.append(item)
        packets[ev_id] = {
            'lineReviewPacketVersion': 1, 'eventID': ev_id, 'title': event['title'], 'date': event['date'],
            'flowBasis': event['flowBasis'],
            'scenes': [{k: s.get(k) for k in ('sceneID', 'kind', 'clock', 'weather', 'timeOfDay', 'situationKo',
                                               'moodKo', 'present', 'slotRoles')} | {'place': s['location']['nameKo']}
                       for s in event['scenes']],
            'castBinding': {slot: f"{cid} {speaker_names[seed_cast[cid]['speaker_id']]} {seed_cast[cid]['role_mbti']}"
                            for slot, cid in slots.items()},
            'voiceProfiles': profiles,
            'lines': items,
        }
    return meta, rows, packets


GATE_KIND = 'manuscript_gate'
GATE_AXES = AXES + ('speech', 'natural')   # `natural`: manuscript_gate.v2 (the Korean must read as speech)


def validate_review(text, packet, h, kind='line_review'):
    """Line review (kind line_review, v1) and the manuscript gate (kind manuscript_gate, v2) share one parser.

    The gate adds `verdicts` (one per candidate: pass|fail, score 1-5, note) and the axis `speech` (relation and
    speech level); its flags may name candidate line IDs only. A verdict is `fail` exactly when the candidate has
    a `misfit` flag (L011)."""
    obj = output.extract_json_object(text)
    gate = kind == GATE_KIND
    keys = ('outputSchemaVersion', 'kind', 'packetHash', 'eventID', 'flowNote', 'flags') + (('verdicts',) if gate else ())
    if set(obj) != set(keys):
        raise FormatError('L002', 'line review shape mismatch')
    if obj['outputSchemaVersion'] != (2 if gate else 1) or obj['kind'] != kind:
        raise FormatError('L003', 'unsupported line review version or kind')
    if obj['packetHash'] != h:
        raise FormatError('L004', 'packetHash mismatch')
    if obj['eventID'] != packet['eventID']:
        raise FormatError('L005', 'eventID mismatch')
    if not isinstance(obj['flowNote'], str) or not obj['flowNote'].strip():
        raise FormatError('L002', 'flowNote must be nonblank text')
    ids = {i['lineID'] for i in (packet['candidates'] if gate else packet['lines'])}
    axes = GATE_AXES if gate else AXES
    seen = set()
    if not isinstance(obj['flags'], list):
        raise FormatError('L002', 'flags must be a list')
    for f in obj['flags']:
        if not isinstance(f, dict) or set(f) != {'lineID', 'axis', 'fit', 'reason'}:
            raise FormatError('L006', 'flag shape mismatch')
        if f['lineID'] not in ids:
            raise FormatError('L007', f'unknown lineID: {f["lineID"]}')
        if f['axis'] not in axes or f['fit'] not in FITS:
            raise FormatError('L008', f'invalid axis/fit for {f["lineID"]}')
        if not isinstance(f['reason'], str) or not f['reason'].strip() or len(f['reason']) > 300:
            raise FormatError('L009', f'reason must be 1-300 characters for {f["lineID"]}')
        if (f['lineID'], f['axis']) in seen:
            raise FormatError('L010', f'duplicate flag {f["lineID"]} {f["axis"]}')
        seen.add((f['lineID'], f['axis']))
    if gate:
        _validate_verdicts(obj, ids)
    return obj


def _validate_verdicts(obj, ids):
    verdicts = obj['verdicts']
    if not isinstance(verdicts, list):
        raise FormatError('L011', 'verdicts must be a list')
    got = []
    misfit = {f['lineID'] for f in obj['flags'] if f['fit'] == 'misfit'}
    for v in verdicts:
        if not isinstance(v, dict) or set(v) != {'lineID', 'verdict', 'score', 'note'}:
            raise FormatError('L011', 'verdict shape mismatch')
        if v['lineID'] not in ids or v['verdict'] not in ('pass', 'fail'):
            raise FormatError('L011', f'invalid verdict for {v.get("lineID")}')
        if type(v['score']) is not int or not 1 <= v['score'] <= 5:
            raise FormatError('L011', f'score must be an integer 1-5 for {v["lineID"]}')
        if not isinstance(v['note'], str) or not v['note'].strip() or len(v['note']) > 300:
            raise FormatError('L009', f'note must be 1-300 characters for {v["lineID"]}')
        if (v['verdict'] == 'fail') != (v['lineID'] in misfit):
            raise FormatError('L011', f'verdict and misfit flags disagree for {v["lineID"]}')
        got.append(v['lineID'])
    if sorted(got) != sorted(ids):
        raise FormatError('L011', 'verdicts must cover every candidate exactly once')


def cmd_line_review(ctx, canned=None, record_dir=None, no_model=False, timeout=None, out_dir=None, live_missing=False):
    """live_missing: with --canned, an event without a recording runs live (and records with --record)."""
    repo = pathlib.Path(ctx.repo_root)
    prompt_bytes = pathlib.Path(ctx.prompt_path).with_name(PROMPT_ID + '.md').read_bytes()
    from .packet import load_registry
    execution = getattr(ctx, 'execution', None) or \
        {k: load_registry(ctx.registry_path)['execution'][k] for k in ('host', 'provider', 'model', 'effort')}
    meta, rows, packets = event_packets(repo)
    model = {}
    for ev_id, packet in packets.items():
        bundle = {'packet': packet, 'prompt': {'templateID': PROMPT_ID, 'sha256': sha256_bytes(prompt_bytes)},
                  'outputSchemaVersion': 1, 'execution': execution}
        h = input_hash(bundle)
        entry = {'inputHash': h, 'status': 'not_run'}
        model[ev_id] = entry
        if no_model:
            print(f'MOOD_REVIEW {ev_id} not_run (--no-model) hash={h}')
            continue
        prompt = (prompt_bytes.decode('utf-8')
                  .replace('{{packet}}', json.dumps(packet, ensure_ascii=False, sort_keys=True, separators=(',', ':')))
                  .replace('{{inputHash}}', h))
        try:
            use_canned = canned
            if canned and live_missing and not (pathlib.Path(canned) / h / 'receipt.json').is_file():
                use_canned = None
            run_id, receipt = runner.run(prompt, h, f'review.{ev_id}', execution, repo, ctx.runs_dir, canned=use_canned,
                                         record_dir=record_dir, timeout=timeout,
                                         meta={'kind': 'line_review', 'eventID': ev_id})
        except AgentqError as e:
            entry.update(status='not_run', error=f'{e.code}: {e.message}')
            print(f'MOOD_REVIEW {ev_id} not_run {e.code}: {e.message}')
            continue
        entry.update(runID=run_id, provider=receipt.get('provider'), model=receipt.get('model'),
                     effort=receipt.get('effort'), reportedModelIDs=receipt.get('reported_model_ids'),
                     receiptStatus=receipt.get('status'), exitCode=receipt.get('exit_code'))
        if not (receipt.get('exit_code') == 0 and receipt.get('status') == 'provider_completed'):
            entry['status'] = 'route_failed'
            print(f'MOOD_REVIEW {ev_id} route_failed status={receipt.get("status")} exit={receipt.get("exit_code")}')
            continue
        raw = runner.agent_text(ctx.runs_dir, run_id, receipt.get('provider'))
        entry['outputSha256'] = sha256_text(raw)
        try:
            obj = validate_review(raw, packet, h)
        except FormatError as e:
            entry.update(status='format_failed', error=f'{e.code}: {e.message}')
            print(f'MOOD_REVIEW {ev_id} format_failed {e.code}: {e.message}')
            continue
        entry.update(status='ok', flowNote=obj['flowNote'], flags=obj['flags'])
        print(f'MOOD_REVIEW {ev_id} ok flags={len(obj["flags"])}')
    report = build_report(meta, rows, packets, model)
    out = pathlib.Path(out_dir) if out_dir else repo / REPORT_DIR
    out.mkdir(parents=True, exist_ok=True)
    (out / 'line-review.json').write_text(json.dumps(report, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    (out / 'line-review.md').write_text(render_md(report), encoding='utf-8')
    s = report['summary']
    print(f'LINE_REVIEW lines={s["lines"]} stageMisfit={s["stageMisfit"]} moodMisfit={s["moodMisfit"]} '
          f'both={s["both"]} moodNotRun={s["moodNotRun"]} WROTE {out / "line-review.md"}')
    return 0


def build_report(meta, rows, packets, model):
    voice_rows = {r['lineID']: r for r in rows}
    out_lines = []
    for ev_id, packet in packets.items():
        flags = defaultdict(list)
        for f in model[ev_id].get('flags', []):
            flags[f['lineID']].append(f)
        for item in packet['lines']:
            v = voice_rows.get(item['lineID'], {})
            stage, codes = stage_axis(v) if v else ('n/a', [])
            mine = flags.get(item['lineID'], [])
            mood = 'not_run' if model[ev_id]['status'] != 'ok' else (
                'misfit' if any(f['fit'] == 'misfit' for f in mine) else 'weak' if mine else 'fit')
            out_lines.append({'eventID': ev_id, 'lineID': item['lineID'], 'scene': item['scene'],
                              'speaker': item['speaker'], 'text': item['text'], 'section': item['section'],
                              'ruleDelta': item.get('ruleDelta'), 'tier': item.get('tier'), 'stages': item.get('stages'),
                              'voice': v.get('verdict'), 'stageFit': stage, 'stageEvidence': codes,
                              'moodFit': mood, 'moodFlags': mine,
                              'both': stage == 'misfit' and mood == 'misfit'})
    count = Counter()
    for l in out_lines:
        count['lines'] += 1
        count['stageMisfit'] += l['stageFit'] == 'misfit'
        count['stagePartial'] += l['stageFit'] == 'partial'
        count['moodMisfit'] += l['moodFit'] == 'misfit'
        count['moodWeak'] += l['moodFit'] == 'weak'
        count['moodNotRun'] += l['moodFit'] == 'not_run'
        count['both'] += l['both']
    return {'schema': 'miyeonsi.line_review.v1', 'voiceChecker': meta.get('checkerVersion'),
            'voiceProfiles': meta.get('profiles'), 'stageRangesInputHash': meta['assumptions']['stageRangesInputHash'],
            'model': {ev: {k: v for k, v in m.items() if k not in ('flags',)} for ev, m in model.items()},
            'summary': {k: count[k] for k in ('lines', 'stageMisfit', 'stagePartial', 'moodMisfit', 'moodWeak',
                                              'moodNotRun', 'both')},
            'lines': out_lines}


def _cell(text):
    return str(text).replace('|', '\\|').replace('\n', ' ')


def render_md(report):
    s = report['summary']
    out = [f'# 대사 자동 검토: 장면 채우기 {len(report["model"])}개 사건', '',
           '자동 생성 파일이다. 고치지 말고 `python3 db/tools/agentq.py line-review`로 다시 만든다. 사람 검토가 아니다. 대사는 고치지 않았다.', '',
           '## 기준', '',
           '| 축 | 무엇으로 | 판정 |', '|---|---|---|',
           '| 말투 수준 ↔ 단계 범위 | 말투 검사기(`voice scene-report`와 같은 줄), 계산기 단계 범위(`eventsys ranges`), 말투 프로필, 첫 만남 규칙 | 닿는 단계에서 높임·단계 어긋남 코드가 나오면 「안 맞음」, 판 변형만 없으면 「일부」 |',
           '| 어조 ↔ 장면 분위기·사건 흐름 | 장면 `situationKo`·`moodKo`·시각·장소·자리 역할(사건 순서대로), 줄마다 규칙 점수·감정 꼬리표·단계·말투 판정, 말투 프로필 → 모델 한 번(사건마다) | 모델이 낸 표시만(안 맞음/약함). 형식·줄 ID를 검사한 출력만 씀 |', '',
           f'말투 검사기 {report["voiceChecker"]} · 단계 범위 입력 해시 `{",".join(h[:19] for h in report["stageRangesInputHash"])}`', '',
           '## 모델 실행', '',
           '| 사건 | 상태 | 실행 | 공급자/모델/노력 | 입력 해시 |', '|---|---|---|---|---|']
    for ev, m in report['model'].items():
        out.append(f'| {ev} | {m["status"]}{" — " + _cell(m["error"]) if m.get("error") else ""} | {m.get("runID", "-")} | '
                   f'{m.get("provider", "-")}/{m.get("model", "-")}/{m.get("effort", "-")} | `{m["inputHash"][:16]}` |')
    out += ['', '## 수', '', '| 줄 | 단계 안 맞음 | 단계 일부 | 분위기 안 맞음 | 분위기 약함 | 분위기 미실행 | 둘 다 안 맞음 |',
            '|---:|---:|---:|---:|---:|---:|---:|',
            f'| {s["lines"]} | {s["stageMisfit"]} | {s["stagePartial"]} | {s["moodMisfit"]} | {s["moodWeak"]} | '
            f'{s["moodNotRun"]} | {s["both"]} |', '']
    both = [l for l in report['lines'] if l['both']]
    out += ['## 둘 다 안 맞음', '']
    out += ['없음.' if not both else '| 줄 ID | 누구 | 문장 | 단계 근거 | 분위기 이유 |']
    if both:
        out.append('|---|---|---|---|---|')
        for l in both:
            out.append(f'| `{l["lineID"]}` | {l["speaker"]} | {_cell(l["text"])} | {", ".join(l["stageEvidence"])} | '
                       f'{_cell("; ".join(f["reason"] for f in l["moodFlags"]))} |')
    flagged = [l for l in report['lines'] if not l['both'] and (l['stageFit'] in ('misfit', 'partial') or l['moodFit'] in ('misfit', 'weak'))]
    out += ['', '## 한쪽만 걸린 줄', '', '| 줄 ID | 누구 | 문장 | 단계 | 분위기 | 이유 |', '|---|---|---|---|---|---|']
    for l in flagged:
        reason = '; '.join(f'{f["axis"]}: {f["reason"]}' for f in l['moodFlags']) or ', '.join(l['stageEvidence'])
        out.append(f'| `{l["lineID"]}` | {l["speaker"]} | {_cell(l["text"])} | {l["stageFit"]} | {l["moodFit"]} | {_cell(reason)} |')
    out += ['', '## 사건 흐름 메모 (모델)', '']
    for ev, m in report['model'].items():
        out.append(f'- **{ev}**: ' + (_cell(m['flowNote']) if m.get('flowNote') else f'미실행 ({m["status"]})'))
    return '\n'.join(out) + '\n'

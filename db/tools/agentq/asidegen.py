"""Asides (한마디), one heroine in one call (generation-frame PR 8; docs/design/generation-frame/README.md 9.1, 13.2).

An aside is one short sentence of hers that the game attaches to a reaction (docs/design/voice/README.md 3.5). It is not
bound to one event's script: the same line comes back wherever its moment holds. One call writes all of one heroine's
asides of three kinds (README 9.1):

  emotion   heroine x emotion x stage    slot emotion.<emotion>.s<stage>   (seed emotion_line)
  memory    heroine x memory             slot memory.<key>                 (seed memory_line)
  stage     heroine x stage x result     slot stage.s<stage>.r<result>     (seed stage_tail_line, the stage tail)

The call reads the outer blocks of the line context (README 13.2: blocks 1-3 + the aside list), built by the same
functions where they are the same:

  1 contract     the reaction forms and the output format (the aside frame is the prompt's own text)
  2 personality  the persona digest and the voice profile (the same text as her line-context calls)
  3 relation     the F134 table, her relation kind and the months of the year (no event, no stage range)
  4-6            none: an aside has no event card, option cards or script (`eventCard` null, `optionCards` [], the
                 script a fixed note), so the gates render those sections of the same prompts empty
  7 request      the asides to write: kind, the moment it is attached to (emotion, relationship name, memory with the
                 event and what the player said, the reaction's result), speech tiers, the length limits

contextHash = blocks 1-5 + this prompt (the gates rebuild it with `context_now`); scriptHash = the fixed note. Each
aside becomes one `candidate` row (unit_kind aside, no event and no beat, slot = the aside ID, variant key ''),
voice-checked as an aside (lineKind aside, asideKind, its stage or every stage, the emotion), then goes through the same
review (manuscript_gate.v4) and reading (editor_reading.v8) as the line-context lines (gatectx). Writing approved asides
into the seed tables is not part of this PR.
"""
import json, pathlib
from .hashing import AgentqError, FormatError, canonical, input_hash, sha256_bytes, sha256_text, utc_now
from . import cardgen, contracts, linegen, output, packet as packetmod, runner, store

PROMPT_ID = 'heroine_aside.v1'
CONTEXT_ID = 'aside_context.v1'
OUTPUT_SCHEMA = 6
PACKET_SCHEMA = 11
KINDS = ('emotion', 'memory', 'stage')
STAGES = (0, 20, 40, 60, 80)
RESULTS = (5, 0, -5)
# docs/design/voice/README.md 3.5: one sentence; a warning and a failure at these lengths (the voice checker decides)
LIMITS = {'sentences': 1, 'warnChars': 25, 'failChars': 35}
SCRIPT_NOTE = '(한마디는 한 사건의 대본 밖에 있는 줄이다. 칸마다 그 한마디가 붙는 때가 적혀 있다.)'
KIND_KO = {'emotion': '감정 한마디', 'memory': '기억 한마디', 'stage': '단계 한마디'}
RESULT_KO = {5: '+5', 0: '0', -5: '−5'}


def _seed(name):
    path = pathlib.Path(__file__).resolve().parents[2] / 'seed' / f'{name}.jsonl'
    return [json.loads(l) for l in path.read_text(encoding='utf-8').splitlines() if l.strip()]


def _relation_names():
    from db.tools.voice import relations
    return {r['stage']: r['relationKo'] for r in relations.relation_stages()}


def memories(cid, content_db=None):
    """[{key, event, date, situation, playerSaid}]: the memory keys an option writes in an event she is bound to, with
    the event title and date, the beat's situation and what the player said (the texts of the options that write it)."""
    model = contracts.eventsys_module('model')
    table = contracts.eventsys_module('event_table')
    out, option_ids = {}, {}
    for ev in model.registered_events():
        if not any(r['cast'] == cid for rows in ev.get('slotCandidates', {}).values() for r in rows):
            continue
        row = table.entry(ev['eventID'])
        scenes = json.loads((store.REPO_ROOT / row['sceneFile']).read_text(encoding='utf-8'))
        sev = next((e for e in scenes['events'] if e.get('eventID') == ev['eventID']), {})
        by_beat = {s['sceneID'].rsplit('.', 1)[-1]: s for s in sev.get('scenes') or ()}
        for b in ev['beats']:
            short = b['beatID'].split('.')[-1]
            for o in b.get('options') or ():
                for key in o.get('writes') or ():
                    out.setdefault(key, {'key': key, 'event': sev.get('title'), 'date': sev.get('date'),
                                         'situation': (by_beat.get(short) or {}).get('situationKo'), 'playerSaid': []})
                    option_ids.setdefault(key, []).append(f'{row["gameEventID"]}.{short}.choice.{o["key"]}')
    content = packetmod.open_content(content_db or store.CONTENT_DB)
    try:
        for key, ids in option_ids.items():
            texts = {r['option_id']: r['text'] for r in content.execute(
                f'SELECT option_id, text FROM choice_option WHERE option_id IN ({",".join("?" * len(ids))})', ids)}
            out[key]['playerSaid'] = [texts[i] for i in ids if texts.get(i)]
    finally:
        content.close()
    return [out[k] for k in sorted(out)]


def _profile(assets):
    voice = contracts.tools_module('voice')
    return voice.from_dict(json.loads(assets['voice']['text']), profiles_dir=voice.PROFILES_DIR, where=assets['voice']['id'])


def _months():
    return sorted({e['monthKey'] for e in contracts.eventsys_module('model').registered_events() if e.get('monthKey')})


def tiers_for(profile, relation, stages, months):
    """The speech tiers she can use at these stages in some month of the year (base tier order: polite first only when
    casual is not reachable), as the voice checker decides them (`tier_for`)."""
    voice = contracts.tools_module('voice')
    got = {voice.tier_for(profile, relation, s, m) for s in stages for m in months}
    tiers = [t for t in ('casual', 'polite') if t in got]
    return tiers or ['polite', 'casual']


def cells(ctx, cid, kinds=KINDS, assets=None):
    """The asides of one heroine, in request order (emotion, memory, stage tail)."""
    from db.tools.voice import relations
    assets = assets or packetmod.load_cast_assets(ctx, cid)
    profile, relation = _profile(assets), relations.cast(cid)['relation']
    months, names = _months(), _relation_names()
    out = []
    if 'emotion' in kinds:
        # F178 (2026-12-01): only the emotions that are on (emotion.enabled); the others keep their cells for later
        for e in (r['emotion_id'] for r in _seed('emotion') if r.get('enabled', 1) == 1):
            for s in STAGES:
                out.append({'unitKind': 'aside', 'slot': f'emotion.{e}.s{s}', 'variantKey': '', 'asideKind': 'emotion',
                            'emotion': e, 'emotionKo': cardgen.EMOTION_KO.get(e, e), 'stage': s, 'relation': names[s],
                            'tiers': tiers_for(profile, relation, [s], months), **LIMITS})
    if 'memory' in kinds:
        for m in memories(cid, ctx.content_db):
            out.append({'unitKind': 'aside', 'slot': f'memory.{m["key"]}', 'variantKey': '', 'asideKind': 'memory',
                        'memory': m, 'stage': None, 'relation': None,
                        'tiers': tiers_for(profile, relation, STAGES, months), **LIMITS})
    if 'stage' in kinds:
        for s in STAGES:
            for r in RESULTS:
                out.append({'unitKind': 'aside', 'slot': f'stage.s{s}.r{r}', 'variantKey': '', 'asideKind': 'stage',
                            'stage': s, 'relation': names[s], 'result': r,
                            'tiers': tiers_for(profile, relation, [s], months), **LIMITS})
    return out


def build_blocks(ctx, cid, cells_, assets):
    from db.tools.voice import relations
    cast = relations.cast(cid)
    return {
        'contract': {'contextID': CONTEXT_ID, 'reactionForms': linegen.REACTION_FORMS, 'outputSchemaVersion': OUTPUT_SCHEMA},
        'personality': {'persona': {'id': assets['persona']['id'], 'version': assets['persona']['version'],
                                    'text': assets['persona']['text']},
                        'voice': {'id': assets['voice']['id'], 'version': assets['voice']['version'],
                                  'text': assets['voice']['text']}},
        'relation': {'table': [{'stage': r['stage'], 'relationKo': r['relationKo']} for r in relations.relation_stages()],
                     'heroine': {'castID': cid, 'relation': cast['relation'], 'months': _months()}},
        'eventCard': None,
        'optionCards': [],
        'script': SCRIPT_NOTE,
        'request': {'castID': cid, 'name': cast['nameKo'], 'cells': cells_},
    }


def context_hash(blocks, prompt_sha):
    return linegen.context_hash(blocks, prompt_sha, PROMPT_ID)


def context_now(ctx, cid, prompt_sha):
    """Blocks 1-6 as they are now for her asides (no request), with contextHash and scriptHash (the gates' view)."""
    blocks = build_blocks(ctx, cid, [], packetmod.load_cast_assets(ctx, cid))
    blocks.pop('request')
    return blocks, context_hash(blocks, prompt_sha), linegen.script_hash(blocks)


def render(template, blocks, h):
    dump = lambda v: json.dumps(v, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return (template.replace('{{name}}', blocks['request']['name'])
            .replace('{{reactionForms}}', dump(blocks['contract']['reactionForms']))
            .replace('{{persona}}', blocks['personality']['persona']['text'])
            .replace('{{voice}}', blocks['personality']['voice']['text'])
            .replace('{{relation}}', dump(blocks['relation']))
            .replace('{{request}}', dump(blocks['request'])).replace('{{inputHash}}', h))


def validate_reply(obj, h, cid, cells_, persona_id, inventory):
    """Output schema 6: {outputSchemaVersion, packetHash, castID, cells: [one per asked aside, in request order]}."""
    want_root = {'outputSchemaVersion', 'packetHash', 'castID', 'cells'}
    if not isinstance(obj, dict) or set(obj) != want_root:
        raise FormatError('F005', 'output shape mismatch: ' + ','.join(sorted(set(obj or {}) ^ want_root)))
    if obj['outputSchemaVersion'] != OUTPUT_SCHEMA:
        raise FormatError('F006', 'unsupported outputSchemaVersion')
    if obj['packetHash'] != h:
        raise FormatError('F007', 'packetHash mismatch')
    if obj['castID'] != cid:
        raise FormatError('F008', 'castID mismatch')
    got = obj['cells']
    if not isinstance(got, list) or [c.get('slot') if isinstance(c, dict) else None for c in got] != \
            [c['slot'] for c in cells_]:
        raise FormatError('F010', 'cells must be the asked asides, once each, in request order')
    out = []
    for asked, cell in zip(cells_, got):
        keys = {'unitKind', 'slot', 'variantKey', 'lines', 'form', 'rationale'}
        if set(cell) != keys or cell['unitKind'] != 'aside' or cell['variantKey'] != '':
            raise FormatError('F005', f'{asked["slot"]}: cell keys differ: ' + ','.join(sorted(set(cell) ^ keys)))
        lines = cell['lines']
        if isinstance(lines, list) and len(lines) == len(asked['tiers']):
            lines = cell['lines'] = dict(zip(asked['tiers'], lines))
        if not isinstance(lines, dict) or list(lines) != asked['tiers'] or \
                not all(isinstance(v, str) and v.strip() for v in lines.values()):
            raise FormatError('F013', f'{asked["slot"]}: lines must hold {asked["tiers"]} in that order')
        if any('{slot:' in v or '{cast:' in v for v in lines.values()):
            raise FormatError('F013', f'{asked["slot"]}: an aside names nobody (no name token)')
        if cell['form'] is not None and cell['form'] not in linegen.FORM_IDS:
            raise FormatError('F020', f'{asked["slot"]}: form {cell["form"]!r} is not a reaction form ID')
        refs = cell['rationale']
        if not isinstance(refs, list) or any(not isinstance(r, str) for r in refs):
            raise FormatError('F014', f'{asked["slot"]}: rationale must be a list of persona refs')
        for ref in refs:
            m = output.RATIONALE_RE.match(ref)
            if not m or m.group(1) != persona_id or m.group(2) not in inventory:
                raise FormatError('F014', f'unknown persona section: {ref}')
        out.append((asked, cell))
    return out


def voice_ctx(ctx, cid, cand_or_cell):
    """The voice checker context of one aside (docs/design/voice/README.md 3.5): lineKind aside, its kind, its stage
    (every stage for a memory aside), its emotion; no month (an aside is used all year)."""
    from db.tools.voice import relations
    c = relations.cast(cid)
    slot = cand_or_cell['slot'] if 'slot' in cand_or_cell.keys() else cand_or_cell['slot_id']
    kind, rest = slot.split('.', 1)
    stage = None if kind == 'memory' else int(rest.split('.s', 1)[1].split('.', 1)[0]) if kind == 'emotion' \
        else int(rest.split('.', 1)[0][1:])
    content = packetmod.open_content(ctx.content_db)
    try:
        mbti = content.execute('SELECT role_mbti FROM "cast" WHERE cast_id=?', (cid,)).fetchone()['role_mbti']
    finally:
        content.close()
    return {'speakerID': c['speakerID'], 'roleMBTI': mbti, 'addressee': 'player', 'channel': 'spoken',
            'register': 'normal', 'lineKind': 'aside', 'asideKind': kind,
            'emotion': rest.split('.s', 1)[0] if kind == 'emotion' else None,
            'affectionStage': list(STAGES) if stage is None else [stage], 'relation': c['relation'], 'month': None,
            'stageBeat': False, 'voiced': False, 'lineID': f'aside.{cid}.{slot}'}


def voice_check(ctx, cid, cand_or_cell, lines, assets=None):
    assets = assets or packetmod.load_cast_assets(ctx, cid)
    profile = {'id': assets['voice']['id'], 'version': assets['voice']['version'], 'text': assets['voice']['text']}
    voice_fn = contracts.resolve_voice(getattr(ctx, 'voice_fn', None), getattr(ctx, 'voice_stub', False))
    return contracts.call_check_variants(voice_fn, lines, profile, voice_ctx(ctx, cid, cand_or_cell))


def insert_cells(ctx, conn, cid, run_id, parsed, assets, hashes):
    ids = []
    for asked, cell in parsed:
        status, findings, ver = voice_check(ctx, cid, asked, cell['lines'], assets)
        store.insert_candidate(conn, {
            'run_id': run_id, 'event_id': None, 'beat_id': None, 'cast_id': cid, 'slot_id': asked['slot'],
            'variant_key': '', 'unit_kind': 'aside', 'lines_json': canonical(cell['lines']),
            'rationale_json': canonical(cell['rationale']), 'review_status': 'pending', 'other_heroine_json': '[]',
            'voice_status': status, 'voice_findings_json': canonical(findings), 'voice_checker_version': ver,
            'context_hash': hashes[0], 'script_hash': hashes[1]})
        ids.append(conn.execute('SELECT max(candidate_id) FROM candidate').fetchone()[0])
    return ids


def _run_row(run_id, h, bundle, raw, receipt, status, errors, assets):
    row, _rr = linegen._run_row(run_id, h, bundle, raw, receipt, status, errors, assets)
    row.update(packet_schema_version=PACKET_SCHEMA, prompt_template_id=PROMPT_ID, output_schema_version=OUTPUT_SCHEMA)
    return row


def run(ctx, cid, kinds=KINDS, canned=None, record=None, timeout=None, dry_run=False, execution=None):
    """One call for all of one heroine's asides. Returns a report dict."""
    execution = execution or cardgen._execution(ctx)
    assets = packetmod.load_cast_assets(ctx, cid)
    cells_ = cells(ctx, cid, kinds, assets)
    prompt_bytes = pathlib.Path(ctx.prompt_path).with_name(PROMPT_ID + '.md').read_bytes()
    blocks = build_blocks(ctx, cid, cells_, assets)
    bundle = {'blocks': blocks, 'prompt': {'templateID': PROMPT_ID, 'sha256': sha256_bytes(prompt_bytes)},
              'outputSchemaVersion': OUTPUT_SCHEMA, 'execution': execution}
    h = input_hash(bundle)
    ch, sh = context_hash(blocks, bundle['prompt']['sha256']), linegen.script_hash(blocks)
    label = f'aside.{cid}'
    report = {'castID': cid, 'label': label, 'inputHash': h, 'contextHash': ch, 'scriptHash': sh, 'cells': len(cells_),
              'byKind': {k: sum(c['asideKind'] == k for c in cells_) for k in kinds},
              'promptChars': len(render(prompt_bytes.decode('utf-8'), blocks, h))}
    if dry_run:
        return dict(report, dry=True)
    inventory = output.persona_inventory(assets['persona']['text'], str(assets['persona']['path']))
    conn = store.open_agent_db(ctx.agent_db)
    try:
        hit = store.cached_ok_run(conn, h, 0)
        if hit is not None:
            ids = [r[0] for r in conn.execute('SELECT candidate_id FROM candidate WHERE run_id=? ORDER BY candidate_id',
                                              (hit['run_id'],))]
            print(f'CACHED {label} run={hit["run_id"]}')
            return dict(report, runID=hit['run_id'], cached=True, candidateIDs=ids)
    finally:
        conn.close()
    run_id, receipt = runner.run(render(prompt_bytes.decode('utf-8'), blocks, h), h, label, execution, ctx.repo_root,
                                 ctx.runs_dir, canned=canned, record_dir=record, timeout=timeout,
                                 meta={'kind': PROMPT_ID, 'castID': cid})
    raw = runner.agent_text(ctx.runs_dir, run_id, receipt.get('provider')) if receipt.get('provider') else ''
    conn = store.open_agent_db(ctx.agent_db)
    try:
        try:
            if not (receipt.get('exit_code') == 0 and receipt.get('status') == 'provider_completed'):
                raise FormatError('F017', f'receipt status {receipt.get("status")} exit {receipt.get("exit_code")}')
            if (receipt.get('provider'), receipt.get('model'), receipt.get('effort')) != \
                    (execution['provider'], execution['model'], execution['effort']):
                raise FormatError('F018', 'execution binding mismatch (nothing is substituted)')
            parsed = validate_reply(cardgen.parse_reply(raw), h, cid, cells_, assets['persona']['id'], inventory)
        except FormatError as e:
            with store.transaction(conn):
                if not store.run_exists(conn, run_id):
                    store.insert_run(conn, _run_row(run_id, h, bundle, raw, receipt, 'failed',
                                                    canonical([{'code': e.code, 'message': e.message}]), assets))
            return dict(report, runID=run_id, cached=False, error=f'{e.code}: {e.message}')
        with store.transaction(conn):
            store.insert_run(conn, _run_row(run_id, h, bundle, raw, receipt, 'ok', '[]', assets))
            ids = insert_cells(ctx, conn, cid, run_id, parsed, assets, (ch, sh))
        return dict(report, runID=run_id, cached=False, candidateIDs=ids,
                    lines={a['slot']: c['lines'] for a, c in parsed})
    finally:
        conn.close()


def cmd_aside(ctx, casts, kinds=KINDS, canned=None, record=None, timeout=None, dry_run=False, report=None):
    from . import driver
    driver.refresh_inputs(ctx)
    store.open_agent_db(ctx.agent_db).close()
    execution = cardgen._execution(ctx)
    print(f'ASIDE casts={",".join(casts)} kinds={",".join(kinds)} route={runner.route_label(execution)}')
    out, failed = {}, False
    for cid in casts:
        mark = len(runner.CALLS)
        try:
            r = run(ctx, cid, kinds, canned, record, timeout, dry_run, execution)
        except AgentqError as e:
            r = {'castID': cid, 'error': f'{e.code}: {e.message}'}
        r['calls'] = [{k: c.get(k) for k in ('label', 'mode', 'run_id', 'elapsed', 'usage', 'status')}
                      for c in runner.CALLS[mark:]]
        failed = failed or bool(r.get('error'))
        out[cid] = r
        print(f'ASIDES {cid} cells={r.get("cells")} ' + (f'error={r["error"]}' if r.get('error') else
              f'run={r.get("runID", "-")} candidates={len(r.get("candidateIDs") or [])} '
              f'context={(r.get("contextHash") or "")[:12]}'))
    if report:
        pathlib.Path(report).write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str) + '\n',
                                        encoding='utf-8')
        print(f'REPORT {report}')
    return 1 if failed else 0

"""Editor reading for a whole event in one call (editor_reading.v4, line graph PR, 2026-11-29).

`gate read` makes one model call per candidate and sends the whole event manuscript every time. The batch sends the
manuscript once, with every candidate and its slot, and asks for one reading per candidate. Nothing about the judgement
changes: every reading goes through `gate.reading_core`, the same code the one-candidate reply (editor_reading.v3) ends
in, so a revision is still a list of exact spans and the same local-edit validator decides whether it is a local edit
that keeps the action (`localedit.judge`); a revision it drops keeps the draft (`revise_rejected_overedit`), and a valid
revision is voice-checked again. The rows are the same `gate_reading` rows, now with prompt_id editor_reading.v4 and the
hash of the pinned editing rules they were made under.
"""
import json, pathlib
from .hashing import AgentqError, FormatError, canonical, input_hash, sha256_bytes, sha256_text, utc_now
from . import contracts, gate, output, runner, store
from .seedwrite import effective_lines

BATCH_KIND = 'editor_reading_batch'
BATCH_SCHEMA = 4
MAX_PER_CALL = 60    # candidates in one reply; a longer event is read in several calls


def reading_batch_packet(ctx, conn, cands, event_id, docs, seed_lines):
    """One packet for the candidates of one event: the whole manuscript once, the pinned editing rules once, the
    persona digest of each heroine once, and per candidate its slot, relation, rule cell and draft lines."""
    from . import persona as personamod
    relations = contracts.tools_module('voice.relations')
    items, personas = [], {}
    for cand in cands:
        item = gate.candidate_item(ctx, conn, cand, docs, seed_lines)
        _reactions, idx = gate.manuscript_slot(docs[event_id], cand)
        cast_id = cand['cast_id']
        if cast_id not in personas:
            mbti = relations.cast(cast_id)['mbti']
            personas[cast_id] = {'mbti': mbti, 'speaker': item['speaker'],
                                 'persona': personamod.build_digest(ctx.repo_root, mbti)}
        items.append({'candidateID': cand['candidate_id'], 'lineID': item['lineID'], 'beatID': cand['beat_id'],
                      'optionID': cand['option_id'], 'optionText': item['optionText'], 'scene': item['scene'],
                      'speaker': item['speaker'], 'castID': cast_id, 'relation': item['relation'],
                      'baseTier': item['baseTier'], 'candidateLines': item['lines'], 'ruleDelta': cand['rule_delta'],
                      'ruleTag': item['ruleTag'],
                      'slot': {'manuscriptIndex': idx, 'replacesText': item['manuscriptText']}})
    scene_order = {s['sceneID']: n for n, s in enumerate(docs[event_id]['scenes'])}
    items.sort(key=lambda i: (scene_order.get(i['scene'], 99), i['optionID'], i['castID'],
                              i['candidateID']))
    return {'readingPacketVersion': 3, 'eventID': event_id, 'personas': personas, 'candidates': items,
            'modelContext': contracts.tools_module('modelctx').block(gate.READING_RULE_GROUPS),
            'manuscript': docs[event_id]}


def validate_batch(text, packet, h):
    """The one parser of the batch reply. Root problems raise FormatError (E002-E005): the call is unusable.
    Returns (results, errors): results {candidateID: reading dict as `gate.reading_core` returns it}, errors
    {candidateID: FormatError} for a candidate whose entry is missing or malformed (that candidate stays unread)."""
    obj = output.extract_json_object(text)
    if set(obj) != {'outputSchemaVersion', 'kind', 'packetHash', 'readings'}:
        raise FormatError('E002', 'editor reading batch shape mismatch')
    if obj['outputSchemaVersion'] != BATCH_SCHEMA or obj['kind'] != BATCH_KIND:
        raise FormatError('E003', 'unsupported editor reading version or kind')
    if obj['packetHash'] != h:
        raise FormatError('E004', 'packetHash mismatch')
    readings = obj['readings']
    wanted = {c['candidateID']: c for c in packet['candidates']}
    if not isinstance(readings, list) or not all(isinstance(r, dict) for r in readings):
        raise FormatError('E002', 'readings must be a list of objects')
    seen = [r.get('candidateID') for r in readings]
    if len(seen) != len(set(seen)) or any(type(s) is not int or s not in wanted for s in seen):
        raise FormatError('E005', 'candidateID unknown or repeated in readings')
    results, errors = {}, {}
    for cid, cand in wanted.items():
        entry = next((r for r in readings if r['candidateID'] == cid), None)
        if entry is None:
            errors[cid] = FormatError('E005', 'no reading for this candidate')
            continue
        try:
            if set(entry) != {'candidateID', 'reading', 'verdict', 'edits'}:
                raise FormatError('E002', 'editor reading shape mismatch')
            results[cid] = gate.reading_core(entry, {'candidateLines': cand['candidateLines'],
                                                     'baseTier': cand['baseTier']})
        except FormatError as err:
            errors[cid] = err
    return results, errors


def _chunks(items, size):
    for n in range(0, len(items), size):
        yield items[n:n + size]


def read_batch(ctx, ids=None, event=None, canned=None, record_dir=None, timeout=None, max_per_call=MAX_PER_CALL):
    """Read every pending or approved candidate without a current reading on this route, one call per event (more
    when an event has more than `max_per_call` candidates). Returns {'runs': [...], 'cached': [ids], 'failures': n,
    'unread': [ids]}; each run is {'runID', 'inputHash', 'candidateIDs', 'verdicts': {id: status}, 'errors': {id:
    code}, 'elapsed'}."""
    execution = gate._execution(ctx)
    prompt_bytes = pathlib.Path(ctx.prompt_path).with_name(gate.BATCH_READING_PROMPT_ID + '.md').read_bytes()
    conn = store.open_agent_db(ctx.agent_db)
    out = {'runs': [], 'cached': [], 'failures': 0, 'unread': []}
    try:
        gate.ensure_tables(conn)
        sql = "SELECT * FROM candidate WHERE review_status IN ('pending','approved')"
        args = []
        if ids:
            sql += f' AND candidate_id IN ({",".join("?" for _ in ids)})'
            args += list(ids)
        if event:
            sql += ' AND event_id=?'
            args.append(event)
        rows = [r for r in conn.execute(sql + ' ORDER BY candidate_id', args) if r['event_id'] in gate.DESIGN_EVENT]
        rules_hash = gate.current_rules_hash()
        marks = ','.join('?' for _ in gate.CURRENT_READING_PROMPTS)
        todo = []
        for r in rows:
            have = conn.execute(
                'SELECT 1 FROM gate_reading WHERE candidate_id=? AND lines_sha256=? AND provider=? AND model=? '
                f'AND effort=? AND rules_hash=? AND prompt_id IN ({marks})',
                (r['candidate_id'], gate.lines_sha(effective_lines(r)), execution['provider'], execution['model'],
                 execution['effort'], rules_hash, *gate.CURRENT_READING_PROMPTS)).fetchone()
            if have is None:
                todo.append(r)
            else:
                out['cached'].append(r['candidate_id'])
                print(f'READ_CACHED {r["candidate_id"]}')
        by_event = {}
        for r in todo:
            by_event.setdefault(r['event_id'], []).append(r)
        for event_id, cands in sorted(by_event.items()):
            docs = {}
            seed_lines = gate._seed_lines(ctx, event_id)
            for chunk in _chunks(cands, max_per_call):
                packet = reading_batch_packet(ctx, conn, chunk, event_id, docs, seed_lines)
                bundle = {'packet': packet, 'prompt': {'templateID': gate.BATCH_READING_PROMPT_ID,
                                                       'sha256': sha256_bytes(prompt_bytes)},
                          'outputSchemaVersion': BATCH_SCHEMA, 'execution': execution}
                h = input_hash(bundle)
                prompt = (prompt_bytes.decode('utf-8')
                          .replace('{{packet}}', json.dumps(packet, ensure_ascii=False, sort_keys=True,
                                                            separators=(',', ':')))
                          .replace('{{inputHash}}', h))
                ids_in = [c['candidate_id'] for c in chunk]
                try:
                    run_id, receipt = runner.run(
                        prompt, h, f'readbatch.{event_id}', execution, ctx.repo_root, ctx.runs_dir, canned=canned,
                        record_dir=record_dir, timeout=timeout,
                        meta={'kind': BATCH_KIND, 'eventID': event_id, 'candidateIDs': ids_in})
                except AgentqError as e:
                    print(f'READ_BATCH {event_id} not_run {e.code}: {e.message}')
                    out['failures'] += 1
                    out['unread'] += ids_in
                    continue
                if not (receipt.get('exit_code') == 0 and receipt.get('status') == 'provider_completed'):
                    print(f'READ_BATCH {event_id} route_failed status={receipt.get("status")}')
                    out['failures'] += 1
                    out['unread'] += ids_in
                    continue
                raw = runner.agent_text(ctx.runs_dir, run_id, receipt.get('provider'))
                try:
                    results, errors = validate_batch(raw, packet, h)
                except FormatError as e:
                    print(f'READ_BATCH {event_id} format_failed {e.code}: {e.message} run={run_id}')
                    out['failures'] += 1
                    out['unread'] += ids_in
                    continue
                run_out = {'runID': run_id, 'inputHash': h, 'candidateIDs': ids_in, 'verdicts': {},
                           'errors': {cid: e.code for cid, e in errors.items()},
                           'elapsed': receipt.get('elapsed_seconds')}
                by_id = {c['candidate_id']: c for c in chunk}
                for cid, obj in results.items():
                    cand = by_id[cid]
                    revision, check = obj['revision'], None
                    if obj['status'] == 'revise':
                        check, _findings = gate._voice_check(ctx, conn, cand, revision)
                    proposal = canonical({'edits': obj['edits'], 'findings': obj['findings']}) if obj['edits'] else None
                    with store.transaction(conn):
                        conn.execute(
                            'INSERT OR REPLACE INTO gate_reading (candidate_id, lines_sha256, provider, model, effort, '
                            'prompt_id, run_id, input_hash, output_sha256, reported_model, verdict, reading, '
                            'revision_json, revision_check, proposal_json, read_at, rules_hash) '
                            'VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                            (cid, gate.lines_sha(effective_lines(cand)), execution['provider'], execution['model'],
                             execution['effort'], gate.BATCH_READING_PROMPT_ID, run_id, h, sha256_text(raw),
                             ','.join(receipt.get('reported_model_ids') or []) or None, obj['status'],
                             obj['reading'].strip(), canonical(revision) if revision is not None else None, check,
                             proposal, utc_now(), rules_hash))
                    run_out['verdicts'][cid] = obj['status']
                    why = ' ' + ','.join(sorted({f['code'] for f in obj['findings']})) if obj['findings'] else ''
                    print(f'READ {cid} verdict={obj["status"]} revision_check={check or "-"}{why} run={run_id}')
                for cid, e in errors.items():
                    out['unread'].append(cid)
                    print(f'READ {cid} format_failed {e.code}: {e.message} run={run_id}')
                out['runs'].append(run_out)
        print(f'READ_BATCH_DONE runs={len(out["runs"])}' + (f' failures={out["failures"]}' if out['failures'] else ''))
        return out
    finally:
        conn.close()


def cmd_read_batch(ctx, ids=None, event=None, canned=None, record_dir=None, timeout=None):
    result = read_batch(ctx, ids, event, canned, record_dir, timeout)
    return 1 if result['failures'] or result['unread'] else 0

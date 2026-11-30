"""Ingest one loom-agent run into agent.db."""
import json, pathlib
from .hashing import AgentqError, FormatError, canonical, sha256_text, utc_now, validate_run_id
from . import contracts, output, packet as packetmod, store


def _read_receipt(path):
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except OSError as e:
        raise AgentqError('I003', f'cannot read receipt.json: {e}') from e
    except json.JSONDecodeError as e:
        raise AgentqError('I003', f'invalid receipt.json: {e}') from e
    if not isinstance(data, dict):
        raise AgentqError('I003', 'receipt.json is not an object')
    return data


def _run_row(run_id, doc, h, bundle, raw, receipt, format_status, format_errors, ingested_at, output_schema_version=None):
    exe = bundle['execution']
    return {
        'run_id': run_id,
        'input_hash': h,
        'sample_index': doc['sampleIndex'],
        'packet_json': canonical(bundle['packet']),
        'packet_schema_version': bundle['packet']['packetSchemaVersion'],
        'prompt_template_id': bundle['prompt']['templateID'],
        'prompt_template_sha256': bundle['prompt']['sha256'],
        'persona_id': bundle['persona']['id'],
        'persona_version': bundle['persona']['version'],
        'persona_sha256': bundle['persona']['sha256'],
        'voice_profile_id': bundle['voice']['id'],
        'voice_profile_version': bundle['voice']['version'],
        'voice_profile_sha256': bundle['voice']['sha256'],
        'host': exe['host'],
        'provider': exe['provider'],
        'model': exe['model'],
        'effort': exe['effort'],
        'exact_model_match': output.exact_model_match_value(receipt),
        'native_session_id': receipt.get('native_session_id') if isinstance(receipt.get('native_session_id'), str) else None,
        'started_at': receipt.get('started_at') if isinstance(receipt.get('started_at'), str) else None,
        'ended_at': receipt.get('ended_at') if isinstance(receipt.get('ended_at'), str) else None,
        'exit_code': receipt.get('exit_code') if type(receipt.get('exit_code')) is int else None,
        'raw_output_json': raw,
        'raw_output_sha256': sha256_text(raw),
        'output_schema_version': output_schema_version,
        'format_status': format_status,
        'format_errors_json': format_errors,
        'ingested_at': ingested_at,
    }


def insert_reactions(conn, run_id, pkt, reactions, cast_row, stage_split, voice_fn, rule_fn, profile, allowed,
                     unit_kind='reaction'):
    """The checks every reaction of one beat gets, then its candidate row (status pending): voice check of all
    tiers, the rule table's score, the tag against the score. `pkt` is the beat's scene packet (v3). One place for the
    single-beat ingest below and the batch ingest (batch.py)."""
    state = pkt['state']
    flow_by_opt = {o['optionID']: o['flow'] for o in pkt['options']}
    for reaction in reactions:
        line_id = contracts.response_line_id(
            reaction['optionID'], pkt['castID'], reaction.get('stage'),
        )
        ctx_voice = contracts.speech_ctx(pkt, cast_row, reaction, line_id, stage_split=stage_split)
        status, findings, checker_ver = contracts.call_check_variants(
            voice_fn, reaction['lines'], profile, ctx_voice,
        )
        delta, trap = contracts.call_rule(rule_fn, reaction['optionID'], pkt['castID'], pkt['beatID'], state)
        tag = reaction.get('emotionTag')
        store.insert_candidate(conn, {
            'run_id': run_id,
            'event_id': pkt['eventID'],
            'beat_id': pkt['beatID'],
            'option_id': reaction['optionID'],
            'cast_id': pkt['castID'],
            'stage': reaction.get('stage'),
            'flow': flow_by_opt[reaction['optionID']],
            'reaction_class': reaction['reactionClass'],
            'agent_delta': reaction['affectionDelta'],
            'rule_delta': delta,
            'rule_trap_id': trap,
            'score_status': contracts.score_status(reaction['affectionDelta'], delta),
            'other_heroine_json': canonical(reaction['otherHeroines']),
            'emotion_tag': tag,
            'tag_status': contracts.tag_status(tag, delta, allowed),
            'lines_json': canonical(reaction['lines']),
            'rationale_json': canonical(reaction['rationale']),
            'voice_status': status,
            'voice_findings_json': canonical(findings),
            'voice_checker_version': checker_ver,
            'review_status': 'pending',
            'unit_kind': unit_kind,
        })


def ingest_run(ctx, run_id, packet_path, only_options=None):
    """Parse and check one run of a one-beat packet, queue its candidates. Returns {'status': 'ingested' | 'already' |
    'format_failed', 'candidateIDs': [...], 'error': {code, message} | None}.

    `only_options`: the options whose reactions become candidates (the reply is still checked in full). The graph uses
    it for a regeneration (only the rejected options) and for options the rule table gives no score."""
    validate_run_id(run_id)
    conn = store.open_agent_db(ctx.agent_db)
    try:
        with store.transaction(conn):
            if store.run_exists(conn, run_id):
                return {'status': 'already', 'candidateIDs': _run_candidates(conn, run_id), 'error': None}
        # New ID: preflight outside the insert transaction, then insert in one transaction.
    finally:
        conn.close()

    doc, h = packetmod.load_packet_doc(packet_path)
    bundle = doc['bundle']
    pkt = bundle['packet']
    packetmod.refuse_packet_v1(pkt)
    if not isinstance(pkt, dict) or pkt.get('packetSchemaVersion') not in (2, packetmod.SCENE_PACKET_SCHEMA_VERSION):
        raise AgentqError('I006', 'packet object is not packetSchemaVersion 2')
    contracts.packet_state(pkt)
    packetmod.check_packet_against_content(ctx, pkt)
    assets, prompt = packetmod.verify_on_disk_hashes(ctx, bundle)
    inventory = output.persona_inventory(assets['persona']['text'], str(assets['persona']['path']))
    voice_fn = contracts.resolve_voice(ctx.voice_fn, ctx.voice_stub)
    rule_fn = contracts.resolve_rule(ctx.rule_fn)
    content = packetmod.open_content(ctx.content_db)
    try:
        emotion_ids = contracts.load_emotion_ids(content)
        allowed = contracts.load_emotion_allowed(content)
        cast_row = content.execute(
            'SELECT * FROM "cast" WHERE cast_id=?', (pkt['castID'],),
        ).fetchone()
        beat_row = content.execute(
            'SELECT * FROM template_beat WHERE event_id=? AND beat_id=?',
            (pkt['eventID'], pkt['beatID']),
        ).fetchone()
        stage_split = bool(beat_row is not None and int(beat_row['stage_split'] or 0) == 1)
    finally:
        content.close()

    run_dir = pathlib.Path(ctx.runs_dir) / run_id
    receipt_path = run_dir / 'receipt.json'
    events_path = run_dir / 'events.jsonl'
    if not run_dir.is_dir():
        raise AgentqError('I003', f'run directory not found: {run_id}')
    receipt = _read_receipt(receipt_path)
    provider = receipt.get('provider')
    if provider not in ('grok', 'codex', 'claude'):
        raise AgentqError('I004', f'unsupported provider: {provider}')
    raw = output.extract_agent_text(provider, events_path)
    ingested_at = utc_now()

    conn = store.open_agent_db(ctx.agent_db)
    try:
        with store.transaction(conn):
            if store.run_exists(conn, run_id):
                return {'status': 'already', 'candidateIDs': _run_candidates(conn, run_id), 'error': None}
            try:
                reactions = output.validate_parsed(
                    raw, pkt, h, bundle['persona']['id'], inventory, receipt, run_id, bundle['execution'],
                    emotion_ids=emotion_ids,
                )
            except FormatError as err:
                store.insert_run(conn, _run_row(
                    run_id, doc, h, bundle, raw, receipt, 'failed', output.format_errors_json(err), ingested_at,
                ))
                return {'status': 'format_failed', 'candidateIDs': [],
                        'error': {'code': err.code, 'message': err.message}}
            hit = store.cached_ok_run(conn, h, doc['sampleIndex'])
            if hit is not None and hit['run_id'] != run_id:
                raise AgentqError('I001', f'cache key already bound to run {hit["run_id"]}')
            voice_id, voice_ver = bundle['voice']['id'], bundle['voice']['version']
            profile = {
                'id': voice_id,
                'version': voice_ver,
                'text': assets['voice']['text'],
            }
            store.insert_run(conn, _run_row(
                run_id, doc, h, bundle, raw, receipt, 'ok', '[]', ingested_at, output_schema_version=3,
            ))
            kept = [r for r in reactions if only_options is None or r['optionID'] in set(only_options)]
            insert_reactions(conn, run_id, pkt, kept, cast_row, stage_split, voice_fn, rule_fn, profile, allowed)
            ids = _run_candidates(conn, run_id)
        return {'status': 'ingested', 'candidateIDs': ids, 'error': None}
    finally:
        conn.close()


def _run_candidates(conn, run_id):
    return [r[0] for r in conn.execute('SELECT candidate_id FROM candidate WHERE run_id=? ORDER BY candidate_id',
                                       (run_id,))]


def cmd_ingest(ctx, run_id, packet_path):
    res = ingest_run(ctx, run_id, packet_path)
    if res['status'] == 'already':
        print(f'ALREADY_INGESTED {run_id}')
        return 0
    if res['status'] == 'format_failed':
        print(f'FORMAT_FAILED {run_id} {res["error"]["code"]}: {res["error"]["message"]}')
        return 2
    print(f'INGESTED {run_id} candidates={len(res["candidateIDs"])}')
    return 0

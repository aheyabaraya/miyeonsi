"""Batch generation (line graph PR, 2026-11-29): the reactions of one heroine to every beat of one event, one call.

`driver.cmd_generate` makes one model call per (beat, heroine). The batch makes one per (event, heroine): the scene
packets (v3) of every beat the heroine reacts to are built exactly as before (`packet.build_packet_object`), kept whole
inside one batch packet (packetSchemaVersion 4), and the model answers all of them (heroine_reaction.v7,
outputSchemaVersion 4). Nothing about the checks changes:

  - the reply is checked by `output.validate_batch`, which hands every beat's reactions to the same
    `output.validate_object` a one-beat run gets (format codes F001-F021);
  - every accepted reaction goes through `ingest.insert_reactions`: the voice checker, the rule table's score, the tag
    against the score. The candidate rows are the same rows with the same statuses;
  - the run is one `agent_run` row (the model ran once), and `packet.beat_packet` gives every reader of the stored
    packet the exact v3 beat packet back.

A retry (some beats failed the format check) and a regeneration (a draft was rejected) are the same request over fewer
beats or options: the batch packet carries `write` (the options to write per beat), `feedback` (a rejected draft and
why) and `retryErrors` (the format error of the previous reply), so the input hash pins them.
"""
import json, pathlib
from .hashing import AgentqError, FormatError, canonical, utc_now, validate_run_id
from . import contracts, driver, ingest as ingestmod, output, packet as packetmod, runner, store

# Keys of a beat packet the model does not need: bookkeeping, registry pins and fields that repeat sceneContext.
VIEW_DROP = ('registryProvenance', 'rangeInputHash', 'calcVersion', 'beatPhase', 'stateKinds', 'state',
             'situationTag', 'location', 'situation')


def _present(beat_pkt, cast_id):
    scene = beat_pkt.get('sceneContext')
    if not isinstance(scene, dict) or 'present' not in scene:
        return True
    return any(p.get('castID') == cast_id for p in scene['present'])


def beat_ids_for(ctx, event_id, cast_id, with_skipped=False):
    """The beats she reacts to: every choice beat of the event with an active binding for her where she is present,
    except a stage-split beat. A stage-split beat asks for one reaction per affection stage, and the manuscript and the
    scene seed have no slot for a stage yet (DB-03: `linesonly` refuses it, R012), so a candidate for it could never be
    promoted: it is not generated. `with_skipped` also returns {beatID: reason} for the beats left out."""
    conn = packetmod.open_content(ctx.content_db)
    try:
        out, skipped = [], {}
        split = {r['beat_id'] for r in conn.execute('SELECT beat_id FROM template_beat WHERE event_id=? AND '
                                                    'stage_split=1', (event_id,))}
        for bid in driver.scene_beats(ctx, event_id, cast_id):
            rng = packetmod.stage_range_row(ctx, event_id, bid, cast_id)
            pk, _speaker = packetmod.build_packet_object(conn, event_id, bid, cast_id, stage_range=rng)
            if not _present(pk, cast_id):
                skipped[bid] = 'not present in the scene'
            elif bid in split:
                skipped[bid] = 'stage-split beat: no manuscript or seed slot for a stage yet (DB-03)'
            elif not any(o['ruleDelta'] is not None for o in pk['options']):
                skipped[bid] = 'no rule score for any option'
            else:
                out.append(bid)
        return (out, skipped) if with_skipped else out
    finally:
        conn.close()


def _compat(packet):
    """Top-level fields readers written before the batch packet look for (month, relation, tiers, stages, options,
    the relation block, state). They are display-only summaries of the beats; every reader in this repository asks
    `packet.beat_packet` for the exact beat packet instead."""
    beats = packet['beats']
    first = beats[0]
    tiers = list(first['speechTiers'])
    for b in beats:
        tiers += [t for t in b['speechTiers'] if t not in tiers]
    packet.update({
        'month': first['month'], 'relation': first['relation'], 'speechTiers': tiers,
        'affectionStage': sorted({s for b in beats for s in b['affectionStage']}),
        'options': [o for b in beats for o in b['options']],
        'sceneContext': {'relation': (first.get('sceneContext') or {}).get('relation')},
        'stateKinds': [], 'state': {},
    })
    return packet


def build_batch_packet(ctx, event_id, cast_id, beat_ids=None, write=None, feedback=None, retry_errors=None):
    """Batch packet (v4) of the given beats (default: every beat she reacts to), built from content.db."""
    wanted = beat_ids or beat_ids_for(ctx, event_id, cast_id)
    if not wanted:
        raise AgentqError('P008', f'no beat of {event_id} has a reaction for {cast_id}')
    conn = packetmod.open_content(ctx.content_db)
    try:
        beats = []
        for bid in wanted:
            rng = packetmod.stage_range_row(ctx, event_id, bid, cast_id)
            pk, _speaker = packetmod.build_packet_object(conn, event_id, bid, cast_id, stage_range=rng,
                                                         model_context=True)   # prompt v7 reads the editing rules
            beats.append(pk)
    finally:
        conn.close()
    packet = _compat({'packetSchemaVersion': packetmod.BATCH_PACKET_SCHEMA_VERSION, 'eventID': event_id,
                      'castID': cast_id, 'beats': beats})
    if write is None:
        # An option the rule table gives no score (a memory option, say) has nothing to score a reaction against:
        # it is not asked for (the approval of a line needs its rule score).
        write = {b['beatID']: [o['optionID'] for o in b['options'] if o['ruleDelta'] is not None]
                 for b in beats if any(o['ruleDelta'] is None for o in b['options'])}
    if write:
        packet['write'] = {b: sorted(o) for b, o in sorted(write.items())}
    if feedback:
        packet['feedback'] = feedback
    if retry_errors:
        packet['retryErrors'] = retry_errors
    return packet


def prompt_view(packet):
    """The packet as the model reads it: what every beat has in common once (`shared`), what is specific per beat.

    A deterministic function of the batch packet, so the input hash (which covers the packet and the template)
    still pins exactly what the model saw. With one beat nothing is hoisted."""
    beats = [{k: v for k, v in b.items() if k not in VIEW_DROP} for b in packet['beats']]
    shared, shared_scene = {}, {}
    if len(beats) > 1:
        for key in beats[0]:
            if key != 'sceneContext' and all(key in b and canonical(b[key]) == canonical(beats[0][key]) for b in beats):
                shared[key] = beats[0][key]
        scenes = [b.get('sceneContext') or {} for b in beats]
        for key in scenes[0]:
            if all(key in s and canonical(s[key]) == canonical(scenes[0][key]) for s in scenes):
                shared_scene[key] = scenes[0][key]
    out_beats = []
    for b in beats:
        beat = {k: v for k, v in b.items() if k not in shared and k != 'sceneContext'}
        scene = {k: v for k, v in (b.get('sceneContext') or {}).items() if k not in shared_scene}
        if scene:
            beat['sceneContext'] = scene
        out_beats.append(beat)
    if shared_scene:
        shared['sceneContext'] = shared_scene
    view = {'batchPacketVersion': 1, 'eventID': packet['eventID'], 'castID': packet['castID'], 'shared': shared,
            'beats': out_beats}
    for key in ('write', 'feedback', 'retryErrors'):
        if key in packet:
            view[key] = packet[key]
    return view


def render_prompt(template, packet, assets, h):
    rendered = (template
                .replace('{{packet}}', json.dumps(prompt_view(packet), ensure_ascii=False, sort_keys=True,
                                                  separators=(',', ':')))
                .replace('{{persona}}', json.dumps(assets['persona']['text'], ensure_ascii=False))
                .replace('{{voice}}', json.dumps(assets['voice']['text'], ensure_ascii=False))
                .replace('{{inputHash}}', h))
    if any(p in rendered for p in packetmod.PLACEHOLDER) or '{{' in rendered:
        raise AgentqError('P007', 'unresolved prompt placeholders')
    return rendered if rendered.endswith('\n') else rendered + '\n'


def prepare(ctx, event_id, cast_id, beat_ids=None, write=None, feedback=None, retry_errors=None, sample=0):
    """Build the batch packet and its prompt. {'cached': True, 'runID', 'inputHash'} when a successful run of the same
    input exists (no model call), else {'cached': False, 'inputHash', 'packet', 'packetDoc', 'promptText',
    'execution', 'beatIDs'}."""
    packet = build_batch_packet(ctx, event_id, cast_id, beat_ids, write, feedback, retry_errors)
    assets = packetmod.load_cast_assets(ctx, cast_id)
    prompt = packetmod.load_prompt(ctx, packetmod.BATCH_PROMPT_TEMPLATE_ID)
    bundle, h = packetmod.build_bundle(packet, assets, prompt, getattr(ctx, 'execution', None),
                                       packetmod.BATCH_OUTPUT_SCHEMA_VERSION)
    agent = store.open_agent_db(ctx.agent_db)
    try:
        hit = store.cached_ok_run(agent, h, sample)
    finally:
        agent.close()
    beat_list = [b['beatID'] for b in packet['beats']]
    if hit is not None:
        return {'cached': True, 'runID': hit['run_id'], 'inputHash': h, 'beatIDs': beat_list}
    return {'cached': False, 'inputHash': h, 'packet': packet, 'beatIDs': beat_list,
            'packetDoc': {'inputHash': h, 'sampleIndex': sample, 'bundle': bundle},
            'promptText': render_prompt(prompt['text'], packet, assets, h), 'execution': bundle['execution']}


def write_packet(ctx, prep):
    """packet.json under <agent db folder>/packets/batch/<hash>/ (what ingest reads). Returns the path."""
    out = pathlib.Path(ctx.agent_db).resolve().parent / 'packets' / 'batch' / prep['inputHash'][:16]
    out.mkdir(parents=True, exist_ok=True)
    path = out / 'packet.json'
    path.write_text(canonical(prep['packetDoc']) + '\n', encoding='utf-8')
    return path


def call(ctx, prep, label, canned=None, record_dir=None, timeout=None):
    """One model call (or an offline replay) for a prepared batch. Returns (run_id, receipt, packet path)."""
    path = write_packet(ctx, prep)
    packet = prep['packet']
    run_id, receipt = runner.run(
        prep['promptText'], prep['inputHash'], label, prep['execution'], ctx.repo_root, ctx.runs_dir, canned=canned,
        record_dir=record_dir, timeout=timeout,
        meta={'kind': 'heroine_reaction_batch', 'eventID': packet['eventID'], 'castID': packet['castID'],
              'beatIDs': prep['beatIDs']})
    if record_dir and not canned and (pathlib.Path(record_dir) / prep['inputHash']).is_dir():
        # Keep the packet next to the recording, so an offline replay can show what was asked.
        (pathlib.Path(record_dir) / prep['inputHash'] / 'packet.json').write_bytes(path.read_bytes())
    return run_id, receipt, path


def check_against_content(ctx, packet):
    """Ingest preflight of a batch packet: every beat packet is checked like a one-beat packet (packet v3 against
    content.db and the range artifact), and the batch must be exactly what the builder makes from the same beats and
    requests (order, write, feedback, retry errors)."""
    if not packetmod.is_batch_packet(packet):
        raise AgentqError('I006', 'packet object is not packetSchemaVersion 4')
    for beat in packet.get('beats') or []:
        packetmod.check_packet_against_content(ctx, beat)
    rebuilt = build_batch_packet(ctx, packet['eventID'], packet['castID'], [b['beatID'] for b in packet['beats']],
                                 packet.get('write'), packet.get('feedback'), packet.get('retryErrors'))
    if rebuilt != packet:
        raise AgentqError('I303', f'batch packet differs from content for {packet["eventID"]} {packet["castID"]}')


def ingest(ctx, run_id, packet_path):
    """Parse a batch run, run every check, queue the candidates. The batch twin of `ingest.cmd_ingest`.

    Returns {'status': 'ingested' | 'already' | 'format_failed', 'candidateIDs': [...], 'beatErrors': {beat: {code,
    message}}, 'rootError': {code, message} | None}. A reply with a root problem stores a failed run and no
    candidate; a reply where only some beats fail stores the run (ok) with the beat errors, and the beats that
    passed are queued."""
    validate_run_id(run_id)
    conn = store.open_agent_db(ctx.agent_db)
    try:
        if store.run_exists(conn, run_id):
            ids = [r[0] for r in conn.execute('SELECT candidate_id FROM candidate WHERE run_id=? ORDER BY candidate_id',
                                              (run_id,))]
            return {'status': 'already', 'candidateIDs': ids, 'beatErrors': {}, 'rootError': None}
    finally:
        conn.close()
    doc, h = packetmod.load_packet_doc(packet_path)
    bundle = doc['bundle']
    pkt = bundle['packet']
    contracts.packet_state(pkt)
    check_against_content(ctx, pkt)
    assets, _prompt = packetmod.verify_on_disk_hashes(ctx, bundle)
    inventory = output.persona_inventory(assets['persona']['text'], str(assets['persona']['path']))
    voice_fn = contracts.resolve_voice(ctx.voice_fn, ctx.voice_stub)
    rule_fn = contracts.resolve_rule(ctx.rule_fn)
    content = packetmod.open_content(ctx.content_db)
    try:
        emotion_ids = contracts.load_emotion_ids(content)
        allowed = contracts.load_emotion_allowed(content)
        cast_row = content.execute('SELECT * FROM "cast" WHERE cast_id=?', (pkt['castID'],)).fetchone()
        split = {r['beat_id']: int(r['stage_split'] or 0) == 1 for r in content.execute(
            'SELECT beat_id, stage_split FROM template_beat WHERE event_id=?', (pkt['eventID'],))}
    finally:
        content.close()
    run_dir = pathlib.Path(ctx.runs_dir) / run_id
    if not run_dir.is_dir():
        raise AgentqError('I003', f'run directory not found: {run_id}')
    receipt = ingestmod._read_receipt(run_dir / 'receipt.json')
    provider = receipt.get('provider')
    if provider not in ('grok', 'codex', 'claude'):
        raise AgentqError('I004', f'unsupported provider: {provider}')
    raw = output.extract_agent_text(provider, run_dir / 'events.jsonl')
    ingested_at = utc_now()
    profile = {'id': bundle['voice']['id'], 'version': bundle['voice']['version'], 'text': assets['voice']['text']}
    conn = store.open_agent_db(ctx.agent_db)
    try:
        with store.transaction(conn):
            if store.run_exists(conn, run_id):
                return {'status': 'already', 'candidateIDs': [], 'beatErrors': {}, 'rootError': None}
            try:
                accepted, errors = output.validate_batch(raw, pkt, h, bundle['persona']['id'], inventory, receipt,
                                                         run_id, bundle['execution'], emotion_ids=emotion_ids)
            except FormatError as err:
                store.insert_run(conn, ingestmod._run_row(run_id, doc, h, bundle, raw, receipt, 'failed',
                                                          output.format_errors_json(err), ingested_at))
                return {'status': 'format_failed', 'candidateIDs': [], 'beatErrors': {},
                        'rootError': {'code': err.code, 'message': err.message}}
            beat_errors = {b: {'code': e.code, 'message': e.message} for b, e in errors.items()}
            if not accepted:
                store.insert_run(conn, ingestmod._run_row(
                    run_id, doc, h, bundle, raw, receipt, 'failed',
                    canonical([{'beatID': b, **e} for b, e in beat_errors.items()]), ingested_at))
                return {'status': 'format_failed', 'candidateIDs': [], 'beatErrors': beat_errors, 'rootError': None}
            hit = store.cached_ok_run(conn, h, doc['sampleIndex'])
            if hit is not None and hit['run_id'] != run_id:
                raise AgentqError('I001', f'cache key already bound to run {hit["run_id"]}')
            store.insert_run(conn, ingestmod._run_row(
                run_id, doc, h, bundle, raw, receipt, 'ok',
                canonical([{'beatID': b, **e} for b, e in beat_errors.items()]), ingested_at,
                output_schema_version=packetmod.BATCH_OUTPUT_SCHEMA_VERSION))
            for beat in pkt['beats']:
                if beat['beatID'] in accepted:
                    ingestmod.insert_reactions(conn, run_id, beat, accepted[beat['beatID']], cast_row,
                                               split.get(beat['beatID'], False), voice_fn, rule_fn, profile, allowed)
            ids = [r[0] for r in conn.execute('SELECT candidate_id FROM candidate WHERE run_id=? ORDER BY candidate_id',
                                              (run_id,))]
        return {'status': 'ingested', 'candidateIDs': ids, 'beatErrors': beat_errors, 'rootError': None}
    finally:
        conn.close()

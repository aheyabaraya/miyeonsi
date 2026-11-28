"""`agentq.py generate`: packet -> model run -> ingest (format, voice, rule checks) -> review queue.

One command per event x cast (x beats). Every step is the existing single path:
  1. content.db and the stage-range file are rebuilt from the seed when the defaults are used (cheap; a stale
     content.db would make every packet fail the ingest content check I303/I008);
  2. `packet.prepare_packet` builds packet v3 (scene beats) and its input hash; a cached successful run for the
     same hash and sample is reused (R3) and no model is called;
  3. `runner.run` calls bin/loom-agent with the registry binding (or replays a recording with --canned);
  4. `ingest.cmd_ingest` parses and validates the output (F-codes), runs the voice checker and the rule adapter,
     and queues the candidates as `pending`;
  5. the new candidates are printed; approval stays a separate human step (`review approve`).
"""
import json, pathlib
from .hashing import AgentqError
from . import ingest as ingestmod, packet as packetmod, runner, store


def refresh_inputs(ctx):
    """Rebuild db/content.db and build/eventsys/stage_ranges.jsonl when the tool defaults are in use."""
    if pathlib.Path(ctx.content_db).resolve() == store.CONTENT_DB.resolve():
        from .seedwrite import yeardb
        yeardb.main(['build'])
    if ctx.stage_ranges_path is None and pathlib.Path(ctx.repo_root).resolve() == store.REPO_ROOT.resolve():
        from . import contracts
        ranges = contracts.eventsys_module('ranges')
        ranges.write(ranges.calculate())


def scene_beats(ctx, event_id, cast_id):
    """Beats of the event that have a choice and an active binding for the cast, in order."""
    conn = packetmod.open_content(ctx.content_db)
    try:
        if conn.execute("SELECT 1 FROM event_cast_binding WHERE event_id=? AND cast_id=? AND role='active'",
                        (event_id, cast_id)).fetchone() is None:
            raise AgentqError('G010', f'cast {cast_id} is not active in {event_id}')
        return [r['beat_id'] for r in conn.execute(
            'SELECT b.beat_id FROM template_beat b JOIN choice c ON c.event_id=b.event_id AND c.beat_id=b.beat_id '
            'WHERE b.event_id=? ORDER BY b.order_key, b.beat_id', (event_id,))]
    finally:
        conn.close()


def _print_candidates(ctx, run_id):
    conn = store.open_agent_db(ctx.agent_db)
    try:
        for r in conn.execute('SELECT * FROM candidate WHERE run_id=? ORDER BY candidate_id', (run_id,)):
            print(f'CANDIDATE {r["candidate_id"]} {r["option_id"]} {r["cast_id"]} status={r["review_status"]} '
                  f'voice={r["voice_status"]} score={r["score_status"]} agent={r["agent_delta"]} '
                  f'rule={"-" if r["rule_delta"] is None else r["rule_delta"]} tag={r["emotion_tag"] or "-"}/'
                  f'{r["tag_status"]} lines={r["lines_json"]}')
    finally:
        conn.close()


def cmd_generate(ctx, event_id, casts, beats=None, sample=0, canned=None, record_dir=None, timeout=None,
                 dry_run=False, refresh=True):
    if refresh:
        refresh_inputs(ctx)
    failures = 0
    for cast_id in casts:
        wanted = beats or scene_beats(ctx, event_id, cast_id)
        for beat_id in wanted:
            label = f'{beat_id}.{cast_id}'
            out = pathlib.Path(ctx.agent_db).resolve().parent / 'packets' / label
            prep = packetmod.prepare_packet(ctx, event_id, beat_id, cast_id, sample, out)
            if prep['cached']:
                print(f'CACHED {label} run={prep["runID"]}')
                _print_candidates(ctx, prep['runID'])
                continue
            print(f'PACKET {label} hash={prep["inputHash"]} file={prep["packetPath"]}')
            if dry_run:
                continue
            run_id, receipt = runner.run(
                prep['promptText'], prep['inputHash'], label, prep['execution'], ctx.repo_root, ctx.runs_dir,
                canned=canned, record_dir=record_dir, timeout=timeout,
                meta={'kind': 'heroine_reaction', 'eventID': event_id, 'beatID': beat_id, 'castID': cast_id,
                      'sampleIndex': sample})
            if record_dir and not canned and (pathlib.Path(record_dir) / prep['inputHash']).is_dir():
                # Keep the packet next to the recording, so an offline replay can show what was asked.
                (pathlib.Path(record_dir) / prep['inputHash'] / 'packet.json').write_bytes(prep['packetPath'].read_bytes())
            code = ingestmod.cmd_ingest(ctx, run_id, str(prep['packetPath']))
            if code != 0:
                failures += 1
                continue
            _print_candidates(ctx, run_id)
    print('GENERATE_DONE' + (f' failures={failures}' if failures else ''))
    return 1 if failures else 0

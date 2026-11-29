"""Per-beat generation for the line graph: ONE model call per heroine and beat (heroine_reaction.v8, scene packet v3).

This is the path `driver.cmd_generate` always had, kept as the graph's default after the batched calls (batch.py,
heroine_reaction.v7) read worse than the one-call-per-beat lines. The packet is the scene packet v3 without the editing
rules block, the prompt is the v5 text plus one sentence for the -5 hurt, the reply is parsed by `output.validate_parsed`
and queued by `ingest.ingest_run`, so every check is the one a one-beat run always had. What this module adds is only
what the graph needs around that:

  - `plan`: the beats a heroine reacts to (the same filter as batch.beat_ids_for: present, not stage-split);
  - `prepare` with an optional `correction` (a retry after a format error, or a regeneration of rejected options). The
    correction is part of the bundle, so the input hash pins it, and goes after the prompt text; the template is
    unchanged;
  - `scored_options`: the options the rule table gives a score. A reply covers all three options of the beat (the
    packet and the format have three), but only a scored option becomes a candidate (a candidate needs its rule
    score to be approved), and a regeneration queues only the options it was asked to redo.
"""
import pathlib
from . import batch, ingest as ingestmod, packet as packetmod, runner


def plan(ctx, event_id, cast_id, with_skipped=False):
    return batch.beat_ids_for(ctx, event_id, cast_id, with_skipped=with_skipped)


def scored_options(packet):
    """Option IDs of a beat packet that have a rule delta."""
    return [o['optionID'] for o in packet['options'] if o['ruleDelta'] is not None]


def packet_dir(ctx, beat_id, cast_id, correction=None):
    suffix = '' if not correction else '.' + correction['kind']
    return pathlib.Path(ctx.agent_db).resolve().parent / 'packets' / f'{beat_id}.{cast_id}{suffix}'


def prepare(ctx, event_id, beat_id, cast_id, correction=None, only=None):
    """Packet and prompt of one (beat, heroine). `only`: the options that become candidates (default: the scored
    options). Returns packetmod.prepare_packet's dict plus 'beatID', 'castID', 'only'."""
    prep = packetmod.prepare_packet(ctx, event_id, beat_id, cast_id, 0, packet_dir(ctx, beat_id, cast_id, correction),
                                    correction)
    prep.update({'eventID': event_id, 'beatID': beat_id, 'castID': cast_id,
                 'only': list(only) if only is not None else scored_options(prep['packet'])})
    return prep


def call(ctx, prep, label, canned=None, record_dir=None, timeout=None):
    """One model call (or an offline replay). Returns (run_id, receipt, packet path)."""
    run_id, receipt = runner.run(
        prep['promptText'], prep['inputHash'], label, prep['execution'], ctx.repo_root, ctx.runs_dir, canned=canned,
        record_dir=record_dir, timeout=timeout,
        meta={'kind': 'heroine_reaction', 'eventID': prep['eventID'], 'beatID': prep['beatID'],
              'castID': prep['castID'], 'sampleIndex': 0})
    if record_dir and not canned and (pathlib.Path(record_dir) / prep['inputHash']).is_dir():
        # Keep the packet next to the recording, so an offline replay can show what was asked.
        (pathlib.Path(record_dir) / prep['inputHash'] / 'packet.json').write_bytes(prep['packetPath'].read_bytes())
    return run_id, receipt, prep['packetPath']


def ingest(ctx, run_id, packet_path, only=None):
    return ingestmod.ingest_run(ctx, run_id, packet_path, only_options=only)

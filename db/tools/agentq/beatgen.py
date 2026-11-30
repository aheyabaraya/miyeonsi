"""Per-beat generation for the line graph: one model call per heroine, beat and draft (heroine_reaction.v5, scene packet v3).

This is the path `driver.cmd_generate` always had, kept as the graph's default after the batched calls (batch.py,
heroine_reaction.v7) read worse than the one-call-per-beat lines. The packet is the scene packet v3 without the editing
rules block, the prompt is the v5 text exactly (the -5 sentence of v8 made lines name the feeling and was dropped), the
reply is parsed by `output.validate_parsed` and queued by `ingest.ingest_run`, so every check is the one a one-beat run
always had. What this module adds is only what the graph needs around that:

  - drafts: the graph asks for several independent drafts of a beat (`draft`, stored as agent_run.sample_index); the
    draft index is in the input hash only, the prompt text is the template, so each draft is its own recorded run;
  - unscored options are not in the packet (`scored_only`): the model is never asked for a reaction that has no rule
    score, so it cannot answer a missing score (F005); the graph lists those options as not generated;
  - `plan`: the beats a heroine reacts to (the same filter as batch.beat_ids_for: present, not stage-split);
  - `prepare` with an optional `correction` (a retry after a format error, or a regeneration of rejected options). The
    correction is part of the bundle, so the input hash pins it, and goes after the prompt text; the template is
    unchanged;
  - `scored_options`: the options of a packet that have a rule score (all of them, with `scored_only`). A reply covers
    every option of the packet, and a regeneration queues only the options it was asked to redo.
"""
import pathlib
from . import batch, ingest as ingestmod, packet as packetmod, runner


def plan(ctx, event_id, cast_id, with_skipped=False):
    return batch.beat_ids_for(ctx, event_id, cast_id, with_skipped=with_skipped)


def scored_options(packet):
    """Option IDs of a beat packet that have a rule delta."""
    return [o['optionID'] for o in packet['options'] if o['ruleDelta'] is not None]


def packet_dir(ctx, beat_id, cast_id, correction=None, draft=None, script=False):
    suffix = ('' if correction is None else '.' + correction['kind']) + ('' if draft is None else f'.d{draft}') \
        + ('.script' if script else '')
    return pathlib.Path(ctx.agent_db).resolve().parent / 'packets' / f'{beat_id}.{cast_id}{suffix}'


def prepare(ctx, event_id, beat_id, cast_id, correction=None, only=None, draft=None, script=False, skip_authored=False):
    """Packet and prompt of one (beat, heroine, draft). `only`: the options that become candidates (default: every
    option of the packet). `draft`: the independent draft number (also the sample index of the run). Returns
    packetmod.prepare_packet's dict plus 'beatID', 'castID', 'only', 'draft'.

    `script` / `skip_authored` (experiment, `scriptgen`): ask with the beat as a script (template v9) and leave out the
    options the heroine has an authored line for. Off by default; nothing about a v5 call changes."""
    prep = packetmod.prepare_packet(ctx, event_id, beat_id, cast_id, draft or 0,
                                    packet_dir(ctx, beat_id, cast_id, correction, draft, script), correction,
                                    scored_only=True, draft=draft, script=script, skip_authored=skip_authored)
    prep.update({'eventID': event_id, 'beatID': beat_id, 'castID': cast_id, 'draft': draft,
                 'only': list(only) if only is not None else scored_options(prep['packet'])})
    return prep


def call(ctx, prep, label, canned=None, record_dir=None, timeout=None):
    """One model call (or an offline replay). Returns (run_id, receipt, packet path)."""
    run_id, receipt = runner.run(
        prep['promptText'], prep['inputHash'], label, prep['execution'], ctx.repo_root, ctx.runs_dir, canned=canned,
        record_dir=record_dir, timeout=timeout,
        meta={'kind': 'heroine_reaction', 'eventID': prep['eventID'], 'beatID': prep['beatID'],
              'castID': prep['castID'], 'sampleIndex': prep.get('draft') or 0})
    if record_dir and not canned and (pathlib.Path(record_dir) / prep['inputHash']).is_dir():
        # Keep the packet next to the recording, so an offline replay can show what was asked.
        (pathlib.Path(record_dir) / prep['inputHash'] / 'packet.json').write_bytes(prep['packetPath'].read_bytes())
    return run_id, receipt, prep['packetPath']


def ingest(ctx, run_id, packet_path, only=None):
    return ingestmod.ingest_run(ctx, run_id, packet_path, only_options=only)

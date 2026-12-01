"""Agent result queue and generation pipeline: packet, ingest, review, generate, scene-gen, line-review."""
import argparse, getpass, os, pathlib, sys
from dataclasses import dataclass
from .hashing import AgentqError
from . import ingest as ingestmod, packet as packetmod, review as reviewmod, store


@dataclass
class Ctx:
    agent_db: pathlib.Path
    content_db: pathlib.Path
    seed_dir: pathlib.Path
    registry_path: pathlib.Path
    repo_root: pathlib.Path
    runs_dir: pathlib.Path
    actor: str
    voice_stub: bool
    prompt_path: pathlib.Path
    voice_fn: object = None
    rule_fn: object = None
    inject_fail: str | None = None
    stage_ranges_path: pathlib.Path | None = None
    overrides_path: pathlib.Path | None = None
    execution: dict | None = None   # explicit --route binding; None = registry binding (grok-4.6 xhigh)
    lines_dir: pathlib.Path | None = None   # authored manuscript (review gate promotion target)


def _actor_default():
    try:
        return getpass.getuser()
    except Exception:
        return 'unknown'


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise AgentqError('A001', message)


def _build_parser():
    p = _Parser(prog='agentq.py', add_help=True)
    p.add_argument('--agent-db', default=os.environ.get('MIYEONSI_AGENT_DB', str(store.DEFAULT_AGENT_DB)))
    p.add_argument('--content-db', default=str(store.CONTENT_DB))
    p.add_argument('--seed-dir', default=str(store.REPO_SEED))
    p.add_argument('--registry', default=str(store.REGISTRY_PATH))
    p.add_argument('--repo-root', default=str(store.REPO_ROOT))
    p.add_argument('--runs-dir', default=str(store.DEFAULT_RUNS_DIR))
    p.add_argument('--prompt', default=str(store.PROMPT_PATH))
    p.add_argument('--actor', default=None)
    p.add_argument('--voice-stub', action='store_true')
    p.add_argument('--route', default=None,
                   help='explicit model route provider:model:effort (grok:grok-4.7:xhigh, claude:claude-opus-5-5:xhigh); '
                        'default is the registry binding. Never a fallback.')
    p.add_argument('--overrides', default=None,
                   help='approved-override source for scene-fill lines (default docs/design/scene-fill/lines/agent-approved.jsonl)')
    sub = p.add_subparsers(dest='command', required=True)

    spe = sub.add_parser('persona')
    spe.add_argument('action', choices=['build', 'check'])

    sg = sub.add_parser('generate')
    sg.add_argument('--event', required=True)
    sg.add_argument('--cast', required=True, action='append')
    sg.add_argument('--beats', default=None, help='comma-separated seed beat IDs (default: every choice beat)')
    sg.add_argument('--sample', type=int, default=0)
    sg.add_argument('--stage-ranges', default=None)
    sg.add_argument('--canned', default=None, help='replay recorded runs from this directory (offline)')
    sg.add_argument('--record', default=None, help='store a trimmed copy of each live run here')
    sg.add_argument('--timeout', type=int, default=None)
    sg.add_argument('--dry-run', action='store_true', help='build packets only')
    sg.add_argument('--no-refresh', action='store_true', help='do not rebuild content.db and stage ranges first')

    ssg = sub.add_parser('scene-gen')
    ssg.add_argument('--event', required=True, help='design event ID, e.g. ev.2024-05.festival')
    ssg.add_argument('--canned', default=None)
    ssg.add_argument('--record', default=None)
    ssg.add_argument('--timeout', type=int, default=None)

    ssc = sub.add_parser('scenes')
    ssc.add_argument('action', choices=['list', 'show', 'approve', 'reject'])
    ssc.add_argument('id', type=int, nargs='?')
    ssc.add_argument('--write-source', action='store_true')

    slr = sub.add_parser('line-review')
    slr.add_argument('--canned', default=None)
    slr.add_argument('--record', default=None)
    slr.add_argument('--no-model', action='store_true')
    slr.add_argument('--timeout', type=int, default=None)
    slr.add_argument('--out', default=None)
    slr.add_argument('--live-missing', action='store_true', help='with --canned: run live for events without a recording')

    sas = sub.add_parser('aside', help='asides of one heroine in one call (generation frame PR 8)')
    sas.add_argument('--cast', required=True, action='append')
    sas.add_argument('--kinds', default='emotion,memory,stage', help='comma-separated: emotion, memory, stage')
    sas.add_argument('--canned', default=None)
    sas.add_argument('--record', default=None)
    sas.add_argument('--timeout', type=int, default=None)
    sas.add_argument('--dry-run', action='store_true')
    sas.add_argument('--report', default=None)
    sgt = sub.add_parser('gate', help='manuscript review gate: automatic review, decision, promotion')
    gsub = sgt.add_subparsers(dest='gate_cmd', required=True)
    gr = gsub.add_parser('review')
    gr.add_argument('--event')
    gr.add_argument('--ids', default=None, help='comma-separated candidate IDs')
    gr.add_argument('--canned', default=None)
    gr.add_argument('--record', default=None)
    gr.add_argument('--live-missing', action='store_true')
    gread = gsub.add_parser('read', help='editor reading: a model reads each candidate in its event flow')
    gread.add_argument('--event')
    gread.add_argument('--ids', default=None, help='comma-separated candidate IDs')
    gread.add_argument('--canned', default=None)
    gread.add_argument('--record', default=None)
    gread.add_argument('--timeout', type=int, default=None)
    gread.add_argument('--batch', action='store_true',
                       help='editor_reading.v4: read every candidate of an event in one call (readbatch.py; not the default)')
    gread.add_argument('--reading-prompt', default='editor_reading.v7',
                       choices=('editor_reading.v7', 'editor_reading.v6', 'editor_reading.v5', 'editor_reading.v3'),
                       help='the reading prompt: v7 (default: the wording of editor_reading.v1, one call per candidate, '
                            'a revised line per speech tier), v6 / v5 (the English prompts of the last rounds) or v3 '
                            '(span edits with the local-edit check, for old readings)')
    gread.add_argument('--workers', type=int, default=1, help='readings side by side (default 1)')
    gread.add_argument('--unit', choices=['event', 'candidate'], default='event',
                       help='lines of the line context (editor_reading.v8): one call per heroine x event (default, F174) '
                            'or, to re-read one disputed line, one per candidate')
    gr.add_argument('--timeout', type=int, default=None)
    gr.add_argument('--workers', type=int, default=1, help='reviews side by side (default 1)')
    gr.add_argument('--needs-second', action='store_true',
                    help='only the -5 candidates that wait for a second route (F127: Grok and Claude must both pass); '
                         'pick the missing route with the global --route, e.g. --route claude:claude-opus-5-5:xhigh')
    gsub.add_parser('list')
    gd = gsub.add_parser('decide')
    gd.add_argument('id', type=int)
    gd.add_argument('decision', choices=['pass', 'reject', 'edit-pass'])
    gd.add_argument('--tier', action='append', choices=['polite', 'casual'])
    gd.add_argument('--text', action='append')
    gd.add_argument('--note')
    gd.add_argument('--over-auto', action='store_true', help='promote even though the automatic review failed')
    gp = gsub.add_parser('promote')
    gp.add_argument('ids', nargs='*', type=int)
    gp.add_argument('--write-manuscript', action='store_true')
    gw = gsub.add_parser('withdraw', help='make a human reject of an approved line take effect '
                                          '(removes its approved-override row, candidate -> rejected)')
    gw.add_argument('ids', nargs='*', type=int)
    gw.add_argument('--write-manuscript', action='store_true')
    gv = gsub.add_parser('revert')
    gv.add_argument('id', type=int)
    gv.add_argument('--write-manuscript', action='store_true')
    ge = gsub.add_parser('export')
    ge.add_argument('--out', required=True)

    slg = sub.add_parser('linegen', help='line context v10: one heroine x one whole event (generation frame PR 4)')
    slg.add_argument('--event', required=True, action='append', help='seed event ID; repeat for several')
    slg.add_argument('--unit', choices=['event', 'beat'], default='event', help='A/B: one call per heroine x event (default) or x beat')
    slg.add_argument('--stage', choices=['same', 'split'], default='same', help='A/B (F154): stage variants in the same call or a call per stage')
    slg.add_argument('--all-cells', action='store_true', help='comparison only: also ask the cells the manuscript already has')
    slg.add_argument('--heroines', default=None, help='comma-separated cast IDs (default: every present heroine, in order)')
    slg.add_argument('--beats', default=None, help='comma-separated beat suffixes (b2,b3) to keep')
    slg.add_argument('--canned', default=None)
    slg.add_argument('--record', default=None)
    slg.add_argument('--timeout', type=int, default=None)
    slg.add_argument('--workers', type=int, default=4)
    slg.add_argument('--dry-run', action='store_true', help='build the contexts and list the cells; no model call')
    slg.add_argument('--report', default=None)
    slg.add_argument('--no-refresh', action='store_true', help='do not rebuild content.db and the ranges first (runs side by side)')
    slg.add_argument('--reingest', action='store_true',
                     help='check the stored v10 replies of the events again (current checks, stored requests); no model call')

    sem = sub.add_parser('emotion', help='F175: the batch review\'s emotion corrections (list, revert, redo once)')
    esub = sem.add_subparsers(dest='emotion_command', required=True)
    el = esub.add_parser('list', help='every correction: run, old -> new, reason, status')
    el.add_argument('--event', default=None)
    er = esub.add_parser('revert', help='put the seed row back as it was before one applied correction')
    er.add_argument('correction_id', type=int)
    ed = esub.add_parser('redo', help='one correction round: rewrite the corrected beats\' option cards, regenerate '
                                      'the corrected cells, review once more (a second disagreement goes to the Founder)')
    ed.add_argument('--event', required=True, help='seed event ID')
    ed.add_argument('--canned', default=None)
    ed.add_argument('--record', default=None)
    ed.add_argument('--timeout', type=int, default=None)
    ed.add_argument('--workers', type=int, default=4)
    scd = sub.add_parser('card', help='generation-frame cards: drafts, checks, decisions, the card promote job')
    csub = scd.add_subparsers(dest='card_command', required=True)
    cgen = csub.add_parser('gen', help='card stage: event card, body plan, option cards and card review (model calls)')
    cgen.add_argument('--event', required=True, action='append', help='seed event ID (p3.common.m07); repeat for several')
    cgen.add_argument('--canned', default=None, help='replay recorded runs from this directory (offline)')
    cgen.add_argument('--record', default=None, help='store a trimmed copy of each live run here')
    cgen.add_argument('--timeout', type=int, default=None)
    cgen.add_argument('--workers', type=int, default=4, help='events side by side (default 4)')
    cgen.add_argument('--no-review', action='store_true', help='skip the card review call')
    cgen.add_argument('--beats', default=None, help='comma-separated decision beats (b4,b5): only their option cards, '
                      'against the approved event card')
    cgen.add_argument('--fresh', action='store_true', help='call the model even when the input is unchanged (the '
                      'cached run stays as history)')
    cgen.add_argument('--report', default=None, help='write the run summary here as JSON')
    cadd = csub.add_parser('add', help='store a card draft from a JSON file (a human revision or a test draft)')
    cadd.add_argument('--file', required=True)
    cadd.add_argument('--revision-of', type=int, default=None)
    clst = csub.add_parser('list')
    clst.add_argument('--event', default=None, help='seed event ID')
    cshow = csub.add_parser('show')
    cshow.add_argument('card_id', type=int)
    cdec = csub.add_parser('decide')
    cdec.add_argument('card_id', type=int)
    cdec.add_argument('decision', choices=['approve', 'reject'])
    cdec.add_argument('--note', default=None)
    cchk = csub.add_parser('check', help='re-run the card checks on the queue, or with --seed on the seed card rows')
    cchk.add_argument('card_ids', nargs='*', type=int)
    cchk.add_argument('--seed', action='store_true')
    cpro = csub.add_parser('promote', help='write approved cards into the seed tables (one approval job)')
    cpro.add_argument('card_ids', nargs='*', type=int)
    cpro.add_argument('--write-seed', action='store_true')

    stt = sub.add_parser('trial', help='multi-model generation trial + reviewer comparison (throwaway queues)')
    stt.add_argument('--out-dir', required=True)
    stt.add_argument('--canned', default=None)
    stt.add_argument('--record', default=None)
    stt.add_argument('--report-dir', default=None)
    stt.add_argument('--extra-db', action='append', default=[], help='label=path: also review this queue (copy)')
    stt.add_argument('--timeout', type=int, default=None)
    stt.add_argument('--stage-ranges', default=None)

    sp = sub.add_parser('packet')
    sp.add_argument('--event', required=True)
    sp.add_argument('--beat', required=True)
    sp.add_argument('--cast', required=True)
    sp.add_argument('--sample', type=int, default=0)
    sp.add_argument('--stage-ranges', default=None)
    sp.add_argument('--out', required=True)

    si = sub.add_parser('ingest')
    si.add_argument('--run-id', required=True)
    si.add_argument('--packet', required=True)
    si.add_argument('--stage-ranges', default=None)

    svg = sub.add_parser('voicegen', help='voice profiles for the 13 types without one (Founder 2026-11-28)')
    svg.add_argument('--canned', default=None)
    svg.add_argument('--record', default=None)
    svg.add_argument('--timeout', type=int, default=None)
    svg.add_argument('--apply', default=None, metavar='RUN_ID')
    svg.add_argument('--review', action='store_true', help='model read-review of the generated profiles (records only)')
    srg = sub.add_parser('relgen', help='relation proposals for the 13 heroines without a relation (Founder 2026-11-28)')
    srg.add_argument('--canned', default=None)
    srg.add_argument('--record', default=None)
    srg.add_argument('--timeout', type=int, default=None)
    srg.add_argument('--apply', default=None, metavar='RUN_ID', help='write a reviewed proposal into relations.json and the seed')
    srg.add_argument('--seed', action='store_true', help='write the seed rows for the generated casts (cast, actor, speaker, portraits)')
    sr = sub.add_parser('review')
    rsub = sr.add_subparsers(dest='review_cmd', required=True)

    sl = rsub.add_parser('list')
    sl.add_argument('--status')
    sl.add_argument('--event')
    sl.add_argument('--beat')
    sl.add_argument('--cast')

    ss = rsub.add_parser('show')
    ss.add_argument('id', type=int)

    sa = rsub.add_parser('approve')
    sa.add_argument('ids', nargs='*', type=int)
    sa.add_argument('--write-seed', action='store_true')
    sa.add_argument('--clean', action='store_true')
    sa.add_argument('--event')
    sa.add_argument('--beat')

    sre = rsub.add_parser('reject')
    sre.add_argument('id', type=int)
    sre.add_argument('--note', required=True)

    se = rsub.add_parser('edit')
    se.add_argument('id', type=int)
    se.add_argument('--tier', required=True, choices=['polite', 'casual'])
    se.add_argument('--text', required=True)

    stg = rsub.add_parser('edit-tag')
    stg.add_argument('id', type=int)
    stg.add_argument('--tag', required=True)

    st = rsub.add_parser('propose-trap')
    st.add_argument('id', type=int)
    st.add_argument('--note', required=True)

    sx = rsub.add_parser('export-trap-proposals')
    sx.add_argument('--out', required=True)

    sv = rsub.add_parser('verify')

    rsub.add_parser('recover')

    sst = rsub.add_parser('stale')
    sst.add_argument('--packets')

    srvt = rsub.add_parser('revert')
    srvt.add_argument('id', type=int)
    srvt.add_argument('--write-seed', action='store_true')
    return p


def _ctx_from_args(args, voice_fn=None, rule_fn=None, inject_fail=None):
    actor = args.actor if args.actor is not None else _actor_default()
    if not isinstance(actor, str) or actor.strip() == '':
        raise AgentqError('R006', 'actor must be non-empty')
    sr = getattr(args, 'stage_ranges', None)
    return Ctx(
        agent_db=pathlib.Path(args.agent_db),
        content_db=pathlib.Path(args.content_db),
        seed_dir=pathlib.Path(args.seed_dir),
        registry_path=pathlib.Path(args.registry),
        repo_root=pathlib.Path(args.repo_root),
        runs_dir=pathlib.Path(args.runs_dir),
        actor=actor.strip(),
        voice_stub=bool(args.voice_stub),
        prompt_path=pathlib.Path(args.prompt),
        voice_fn=voice_fn,
        rule_fn=rule_fn,
        inject_fail=inject_fail,
        stage_ranges_path=pathlib.Path(sr) if sr else None,
        overrides_path=pathlib.Path(args.overrides) if args.overrides else _default_overrides(args.seed_dir),
        execution=_route(args.route),
        lines_dir=_default_lines_dir(args.seed_dir),
    )


def _default_lines_dir(seed_dir):
    """The repository manuscript pairs with the repository seed; a temporary seed uses a sibling `lines` folder
    when it has one (tests), else no manuscript (promotion refuses with G022, verify skips promoted items)."""
    if pathlib.Path(seed_dir).resolve() == store.REPO_SEED.resolve():
        return store.REPO_ROOT / 'docs' / 'design' / 'scene-fill' / 'lines'
    sibling = pathlib.Path(seed_dir).resolve().parent / 'lines'
    return sibling if sibling.is_dir() else None


def _route(text):
    if not text:
        return None
    from .runner import parse_route
    return parse_route(text)


def _default_overrides(seed_dir):
    """The repository override source pairs with the repository seed; any other seed directory gets a sibling
    file, so a temporary seed never reads or writes the repository's approved lines."""
    if pathlib.Path(seed_dir).resolve() == store.REPO_SEED.resolve():
        from . import linesonly
        return pathlib.Path(linesonly.default_overrides_path())
    return pathlib.Path(seed_dir).resolve().parent / 'agent-approved.jsonl'


def dispatch(args, ctx):
    if args.command == 'packet':
        if args.sample < 0:
            raise AgentqError('P009', 'sample_index must be >= 0')
        return packetmod.cmd_packet(ctx, args.event, args.beat, args.cast, args.sample, args.out)
    if args.command == 'ingest':
        return ingestmod.cmd_ingest(ctx, args.run_id, args.packet)
    if args.command == 'persona':
        from . import persona
        return persona.cmd_persona(ctx, args.action)
    if args.command == 'generate':
        from . import driver
        if args.sample < 0:
            raise AgentqError('P009', 'sample_index must be >= 0')
        beats = [b.strip() for b in args.beats.split(',') if b.strip()] if args.beats else None
        return driver.cmd_generate(ctx, args.event, args.cast, beats, args.sample, args.canned, args.record,
                                   args.timeout, args.dry_run, refresh=not args.no_refresh)
    if args.command == 'scene-gen':
        from . import scenegen
        return scenegen.cmd_scene_gen(ctx, args.event, args.canned, args.record, args.timeout)
    if args.command == 'scenes':
        from . import scenegen
        if args.action != 'list' and args.id is None:
            raise AgentqError('A001', f'scenes {args.action} needs a candidate ID')
        return scenegen.cmd_scenes(ctx, args.action, args.id, args.write_source)
    if args.command == 'linegen':
        from . import linegen
        if args.reingest:
            for e in args.event:
                linegen.reingest(ctx, e)
            return 0
        return linegen.cmd_linegen(ctx, args.event, args.unit, args.stage, args.all_cells,
                                   [h for h in (args.heroines or '').split(',') if h] or None,
                                   [b for b in (args.beats or '').split(',') if b] or None, args.canned, args.record,
                                   args.timeout, args.workers, args.dry_run, args.report, not args.no_refresh)
    if args.command == 'emotion':
        from . import emotion_review
        if args.emotion_command == 'list':
            return emotion_review.cmd_list(ctx, args.event)
        if args.emotion_command == 'revert':
            return emotion_review.revert(ctx, args.correction_id)
        return emotion_review.redo(ctx, args.event, args.canned, args.record, args.timeout, args.workers)
    if args.command == 'card':
        from . import cards
        return cards.cmd_card(ctx, args)
    if args.command == 'trial':
        from . import trial
        extra = dict(x.split('=', 1) for x in args.extra_db)
        return trial.cmd_trial(ctx, args.out_dir, args.canned, args.record, args.report_dir, timeout=args.timeout,
                               extra=extra)
    if args.command == 'voicegen':
        from . import voicegen
        if args.review:
            return voicegen.cmd_review(ctx, args.canned, args.record, args.timeout)
        if args.apply:
            return voicegen.apply_proposal(ctx, args.apply)
        return voicegen.cmd_propose(ctx, args.canned, args.record, args.timeout)
    if args.command == 'relgen':
        from . import relgen
        if args.seed:
            return relgen.seed_casts(ctx)
        if args.apply:
            return relgen.apply_proposal(ctx, args.apply)
        return relgen.cmd_propose(ctx, args.canned, args.record, args.timeout)
    if args.command == 'aside':
        from . import asidegen
        kinds = tuple(k for k in args.kinds.split(',') if k)
        if not set(kinds) <= set(asidegen.KINDS):
            raise AgentqError('A001', f'--kinds must be among {asidegen.KINDS}')
        return asidegen.cmd_aside(ctx, args.cast, kinds, args.canned, args.record, args.timeout, args.dry_run,
                                  args.report)
    if args.command == 'gate':
        from . import gate
        g = args.gate_cmd
        if g == 'review':
            ids = [int(x) for x in args.ids.split(',') if x.strip()] if args.ids else None
            return gate.cmd_review(ctx, ids, args.event, args.canned, args.record, args.timeout, args.live_missing,
                                   args.needs_second, workers=args.workers)
        if g == 'read':
            ids = [int(x) for x in args.ids.split(',') if x.strip()] if args.ids else None
            if args.batch:
                from . import readbatch
                return readbatch.cmd_read_batch(ctx, ids, args.event, args.canned, args.record, args.timeout)
            return gate.cmd_read(ctx, ids, args.event, args.canned, args.record, args.timeout,
                                 args.reading_prompt, args.workers, args.unit)
        if g == 'list':
            return gate.cmd_list(ctx)
        if g == 'decide':
            if len(args.tier or []) != len(args.text or []):
                raise AgentqError('G033', 'give one --text per --tier')
            return gate.cmd_decide(ctx, args.id, args.decision.replace('-', '_'), args.tier, args.text, args.note,
                                   args.over_auto)
        if g == 'promote':
            return gate.cmd_promote(ctx, args.ids, args.write_manuscript)
        if g == 'withdraw':
            return gate.cmd_withdraw(ctx, args.ids or None, args.write_manuscript)
        if g == 'revert':
            return gate.cmd_revert(ctx, args.id, args.write_manuscript)
        if g == 'export':
            return gate.cmd_export(ctx, args.out)
    if args.command == 'line-review':
        from . import linereview
        return linereview.cmd_line_review(ctx, args.canned, args.record, args.no_model, args.timeout, args.out,
                                          args.live_missing)
    cmd = args.review_cmd
    if cmd == 'list':
        return reviewmod.cmd_list(ctx, args.status, args.event, args.beat, args.cast)
    if cmd == 'show':
        return reviewmod.cmd_show(ctx, args.id)
    if cmd == 'approve':
        return reviewmod.cmd_approve(ctx, args.ids, args.write_seed, args.clean, args.event, args.beat)
    if cmd == 'reject':
        return reviewmod.cmd_reject(ctx, args.id, args.note)
    if cmd == 'edit':
        return reviewmod.cmd_edit(ctx, args.id, args.tier, args.text)
    if cmd == 'edit-tag':
        return reviewmod.cmd_edit_tag(ctx, args.id, args.tag)
    if cmd == 'propose-trap':
        return reviewmod.cmd_propose_trap(ctx, args.id, args.note)
    if cmd == 'export-trap-proposals':
        return reviewmod.cmd_export_trap_proposals(ctx, args.out)
    if cmd == 'verify':
        return reviewmod.cmd_verify(ctx)
    if cmd == 'recover':
        return reviewmod.cmd_recover(ctx)
    if cmd == 'stale':
        return reviewmod.cmd_stale(ctx, args.packets)
    if cmd == 'revert':
        return reviewmod.cmd_revert(ctx, args.id, args.write_seed)
    raise AgentqError('A001', f'unknown review command: {cmd}')


def main(argv=None, voice_fn=None, rule_fn=None, inject_fail=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        args = _build_parser().parse_args(argv)
        ctx = _ctx_from_args(args, voice_fn=voice_fn, rule_fn=rule_fn, inject_fail=inject_fail)
        if pathlib.Path(ctx.seed_dir).resolve() != store.REPO_SEED.resolve():
            # F175: the rules read the emotion overrides of the seed this run writes (a queue copy reads its own)
            os.environ['MIYEONSI_SEED_DIR'] = str(ctx.seed_dir)
        return dispatch(args, ctx) or 0
    except AgentqError as e:
        sys.stderr.write(f'ERROR {e.code}: {e.message}\n')
        return e.exit_code

"""Agent result queue: packet, ingest, review."""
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
    sub = p.add_subparsers(dest='command', required=True)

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
    )


def dispatch(args, ctx):
    if args.command == 'packet':
        if args.sample < 0:
            raise AgentqError('P009', 'sample_index must be >= 0')
        return packetmod.cmd_packet(ctx, args.event, args.beat, args.cast, args.sample, args.out)
    if args.command == 'ingest':
        return ingestmod.cmd_ingest(ctx, args.run_id, args.packet)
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
        return dispatch(args, ctx) or 0
    except AgentqError as e:
        sys.stderr.write(f'ERROR {e.code}: {e.message}\n')
        return e.exit_code

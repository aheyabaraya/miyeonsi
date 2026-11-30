"""The line graph: one LangGraph run turns an event of the event table into every heroine reaction line of it.

  python3.14 -m db.tools.agentq.graph run --event ev.2024-04.m16.meet [--heroines cast.01,cast.04]
        [--canned DIR | --record DIR] [--dry-run] [--thread ID] [--fresh]
  python3.14 -m db.tools.agentq.graph resume --event <id> [--allow-partial]     # after `collab pull --accept-reviews`
  python3.14 -m db.tools.agentq.graph status --event <id>

The event's beats, options (rule delta +5, 0 and -5) and present heroines are the grid; the graph fills it:

    context -> generate -> checks -+-> review -+-> select -> read -> export -> human -> promote
                  ^  (1 draft per   |  (1 call per |  (names the  (1 call    (interrupt)
                  |   heroine and  |   heroine)    |   lines the   per kept
                  |   beat)        |               |   review      line)
                  |                |               |   failed)
                  |                |               +-- review_second (-5 drafts only, Claude, 1 call per heroine)
         retry_format <-- format --+
         regen_line  <--- a cell failed the checks or the review, or the reading rejected the kept line (once per cell)

Generation and reading are the model-judgment steps and are not batched (one draft per heroine and beat by default,
one call each; one call per kept candidate). The review only filters: it never chooses between drafts (with the
`--drafts N` option, `select` keeps the best of N per cell). workers=4 model calls run side by side. With `--cards`
(generation frame, PR 3) the context node first holds (GraphHold) until the event's cards are approved.

The nodes are in graphnodes.py (plain Python; every check is the existing code). This module is the LangGraph wiring,
the SQLite checkpointer next to agent.db (graph.db) and the command line. LangGraph is needed here only (Python 3.14 on
this Mac); the rest of agentq runs on any Python. A run is resumable at the node that stopped it, and a rerun of the same
inputs finds every model result already stored (input-hash caches in agent.db), so it costs no model call.
"""
import argparse, json, pathlib, sqlite3, sys
from typing import TypedDict

try:
    from langgraph.checkpoint.sqlite import SqliteSaver
    from langgraph.graph import END, START, StateGraph
    from langgraph.types import Command
except ImportError as _e:   # pragma: no cover - exercised only on an interpreter without LangGraph
    raise SystemExit('the line graph needs LangGraph (python3.14 on this Mac: /opt/homebrew/bin/python3.14); '
                     f'import failed: {_e}')

from .hashing import AgentqError, utc_now
from . import gate, graphdb, graphnodes, store
from .graphnodes import Config, GraphHold, Nodes

NODE_ORDER = graphdb.NODES
DEFAULT_GRAPH_DB = pathlib.Path('/Users/yuminseog/loom_hq/.work/miyeonsi-agent/graph.db')


class LineState(TypedDict, total=False):
    event: str            # the event ID the run was asked for (design ID or game ID)
    thread_id: str
    graph_run_id: str
    game_event: str
    design_event: str
    heroines: list
    context_hash: str
    plan: dict
    pending: list         # model replies waiting for `checks`
    candidates: list      # candidate IDs of this run
    beats: dict           # {cast: [beatIDs she reacts to]}: one call each
    drafts: int           # independent drafts per heroine and beat (default 1)
    draft_base: int       # the first draft number (sample_index)
    review_failed: list   # candidates the review failed: written again once
    drafts_done: list     # keys of the drafts whose reply was ingested
    errors: dict          # {'cast|beat|dN': {code, message, call}} a call whose reply failed the format check
    call_errors: dict     # {'cast|beat|dN': {code, message, kind}} a call that gave no reply
    retry_done: list
    regen_used: list
    check_failed: list
    rejected: list
    second_ids: list
    export: dict
    human: dict
    promote: dict


def build_graph(ctx, cfg, checkpointer):
    nodes = Nodes(ctx, cfg)
    g = StateGraph(LineState)
    for name in NODE_ORDER:
        g.add_node(name, getattr(nodes, name))
    g.add_edge(START, 'context')
    g.add_edge('context', 'generate')
    g.add_edge('generate', 'checks')
    g.add_conditional_edges('checks', graphnodes.route_after_checks,
                            {'retry_format': 'retry_format', 'regen_line': 'regen_line', 'review': 'review'})
    g.add_edge('retry_format', 'checks')
    g.add_conditional_edges('review', graphnodes.route_after_review, {'review_second': 'review_second', 'select': 'select'})
    g.add_edge('review_second', 'select')
    g.add_conditional_edges('select', graphnodes.route_after_select, {'regen_line': 'regen_line', 'read': 'read'})
    g.add_conditional_edges('read', graphnodes.route_after_read, {'regen_line': 'regen_line', 'export': 'export'})
    g.add_edge('regen_line', 'checks')
    g.add_edge('export', 'human')
    g.add_conditional_edges('human', graphnodes.route_after_human, {'promote': 'promote', 'human': 'human'})
    g.add_edge('promote', END)
    return g.compile(checkpointer=checkpointer)


def open_saver(path):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), check_same_thread=False)
    saver = SqliteSaver(conn)
    saver.setup()
    return saver


def thread_id_for(ctx, cfg, event, fresh=False):
    """One thread per (event, pinned context): the same inputs resume the same run; changed inputs start a new one."""
    info = graphnodes.build_context(ctx, cfg, event)
    tid = f'{info["designEvent"]}:{info["hash"][:12]}'
    return tid + (f':{utc_now()}' if fresh else ''), info


def run_graph(ctx, cfg, event, thread_id=None, fresh=False, graph_db=None, resume=None, printer=print):
    """Start, continue or finish the run of an event. Returns {'status': 'waiting_human' | 'done' | 'failed',
    'graphRunID', 'thread', 'state'}. `resume` is None (start or continue) or {'allowPartial': bool} (answer the human
    interrupt)."""
    info = None
    if not thread_id:
        thread_id, info = thread_id_for(ctx, cfg, event, fresh)
    saver = open_saver(graph_db or pathlib.Path(ctx.agent_db).resolve().parent / 'graph.db')
    graph = build_graph(ctx, cfg, saver)
    config = {'configurable': {'thread_id': thread_id}, 'recursion_limit': 80}
    snap = graph.get_state(config)
    waiting = bool(snap.next) and any(t.interrupts for t in snap.tasks)
    if resume is not None:
        if not waiting:
            raise AgentqError('G090', 'resume: this run is not waiting for a human')
        feed = Command(resume={'allowPartial': bool((resume or {}).get('allowPartial'))})
    elif waiting:
        printer(f'GRAPH_WAITING thread={thread_id} (answer with `resume` after the site decisions are pulled)')
        return _result(ctx, graph, config, thread_id, 'waiting_human')
    elif snap.next:
        feed = None                      # a node stopped the run: continue at that node
        printer(f'GRAPH_RESUME thread={thread_id} at {",".join(snap.next)}')
    elif snap.values:
        printer(f'GRAPH_COMPLETE thread={thread_id} (checkpoint; nothing to run)')
        return _result(ctx, graph, config, thread_id, 'done')
    else:
        feed = {'event': event, 'thread_id': thread_id}
    try:
        for chunk in graph.stream(feed, config, stream_mode='updates'):
            for node, update in chunk.items():
                if node == '__interrupt__':
                    printer('GRAPH_INTERRUPT human: waiting for the site decisions')
                else:
                    printer(f'GRAPH_NODE {node} done')
    except GraphHold as e:
        printer(f'GRAPH_HOLD {e}')
        return _result(ctx, graph, config, thread_id, 'failed', str(e))
    snap = graph.get_state(config)
    waiting = bool(snap.next) and any(t.interrupts for t in snap.tasks)
    return _result(ctx, graph, config, thread_id, 'waiting_human' if waiting else 'done')


def _result(ctx, graph, config, thread_id, status, error=None):
    state = graph.get_state(config).values
    return {'status': status, 'graphRunID': state.get('graph_run_id'), 'thread': thread_id, 'state': state,
            'error': error}


# ------------------------------------------------------------------ report

def report(ctx, graph_run_id, samples=8):
    """The run's report from agent.db: calls and time per node, the counts of its lines, a few lines with the notes."""
    conn = store.open_agent_db(ctx.agent_db)
    out = {}
    try:
        run = graphdb.get_run(conn, graph_run_id)
        if run is None:
            return {'error': f'no graph run {graph_run_id}'}
        cands = graphdb.candidate_ids(conn, graph_run_id)
        out['run'] = {k: run[k] for k in ('graph_run_id', 'event_id', 'design_event_id', 'status', 'approval_job_id',
                                           'context_hash', 'started_at', 'ended_at')}
        out['heroines'] = json.loads(run['heroines_json'])
        out['calls'] = graphdb.calls_by_node(conn, graph_run_id)
        ctx_step = next((json.loads(s['counts_json']) for s in graphdb.steps(conn, graph_run_id)
                         if s['node'] == 'context'), {})
        out['expectedLines'] = ctx_step.get('lines')
        out['notGenerated'] = ctx_step.get('notGenerated') or {}
        out['liveCalls'] = sum(v['calls'] for v in out['calls'].values())
        out['replays'] = sum(v['replays'] for v in out['calls'].values())
        out['seconds'] = round(sum(v['seconds'] for v in out['calls'].values()), 1)
        out['steps'] = [{'node': s['node'], 'scope': s['scope'], 'attempt': s['attempt'], 'status': s['status'],
                         'calls': s['calls'], 'replays': s['replays'], 'seconds': s['seconds'],
                         'model': '/'.join(x for x in (s['provider'], s['model'], s['effort']) if x) or None,
                         'counts': json.loads(s['counts_json'])} for s in graphdb.steps(conn, graph_run_id)]
        export_step = next((json.loads(s['counts_json']) for s in graphdb.steps(conn, graph_run_id)
                            if s['node'] == 'export'), {})
        out['summary'] = graphnodes.event_summary(conn, cands, range(export_step.get('exportedFromThisRun', 0)))
        out['efficiency'] = efficiency(graphdb.steps(conn, graph_run_id))
        out['lines'] = line_table(conn, cands)
        out['samples'] = sample_lines(conn, cands, samples)
        out['selection'] = [json.loads(s['counts_json']).get('choices', []) for s in graphdb.steps(conn, graph_run_id)
                            if s['node'] == 'select']
    finally:
        conn.close()
    return out


def efficiency(steps):
    """What the run cost, from the step records: per node the calls, replays, wall seconds (the node's elapsed time), serial
    seconds (the sum of its call times: what the same calls take one after another), tokens as the routes report them
    (null when no call of the node reported; `tokensReportedFor` says how many did), cache hits, route failures and the
    retries by reason (route: the identical input again; format: the reply failed the format check, a correction is added)."""
    nodes, tot = {}, {'wallSeconds': 0.0, 'serialSeconds': 0.0, 'liveCalls': 0, 'cacheHits': 0, 'routeFailures': 0,
                      'routeRetries': 0, 'formatRetries': 0, 'reReads': 0}
    for st in steps:
        c = json.loads(st['counts_json'])
        d = nodes.setdefault(st['node'], {'calls': 0, 'replays': 0, 'wallSeconds': 0.0, 'serialSeconds': 0.0, 'tokens': None,
                                          'tokensReportedFor': None, 'cacheHits': 0, 'routeFailures': 0, 'routeRetries': 0,
                                          'formatRetries': 0, 'reReads': 0, 'costUsd': None})
        d['calls'] += st['calls']
        d['replays'] += st['replays']
        d['wallSeconds'] += st['seconds'] or 0.0
        d['serialSeconds'] += c.get('modelSeconds') or 0.0
        if c.get('tokens'):
            d['tokens'] = {k: (d['tokens'] or {}).get(k, 0) + v for k, v in c['tokens'].items()}
        if c.get('tokensReportedFor'):
            a, b = (int(x) for x in c['tokensReportedFor'].split('/'))
            x, y = (int(v) for v in (d['tokensReportedFor'] or '0/0').split('/'))
            d['tokensReportedFor'] = f'{a + x}/{b + y}'
        if c.get('costUsd') is not None:
            d['costUsd'] = round((d['costUsd'] or 0) + c['costUsd'], 4)
        d['cacheHits'] += (c.get('cacheHits') or 0) + (1 if st['status'] == 'cached' else 0)
        d['reReads'] += c.get('reReadCalls') or 0         # a reading whose call or reply failed: asked again, same input
        if st['status'] == 'failed' and c.get('failure') == 'route':
            d['routeFailures'] += 1
        if st['node'] == 'retry_format' and c.get('reason'):
            d['routeRetries' if c.get('reason') == 'route' else 'formatRetries'] += 1
    for d in nodes.values():
        d['wallSeconds'], d['serialSeconds'] = round(d['wallSeconds'], 1), round(d['serialSeconds'], 1)
        for k, tk in (('wallSeconds', 'wallSeconds'), ('serialSeconds', 'serialSeconds'), ('liveCalls', 'calls'),
                      ('cacheHits', 'cacheHits'), ('routeFailures', 'routeFailures'), ('routeRetries', 'routeRetries'),
                      ('formatRetries', 'formatRetries'), ('reReads', 'reReads')):
            tot[k] += d[tk]
    tot['wallSeconds'], tot['serialSeconds'] = round(tot['wallSeconds'], 1), round(tot['serialSeconds'], 1)
    ctx = next((json.loads(s_['counts_json']) for s_ in steps if s_['node'] == 'context'), {})
    return dict(tot, workers=ctx.get('workers'), nodes=nodes)


def line_table(conn, cand_ids):
    """Every line of the run that is still in the queue: its rule score, the score and verdict of each review route, the
    automatic status (`review_state`: pass, fail, needs_second_review, needs_human) and the reading verdict."""
    from .seedwrite import effective_lines
    rows = []
    for c in graphnodes._cands(conn, cand_ids):
        if c['review_status'] in ('rejected', 'superseded'):
            continue
        sha = gate.lines_sha(effective_lines(c))
        st = gate.review_state(conn, c)
        rd = gate._latest_reading(conn, c['candidate_id'], sha, current=True)
        rows.append({'candidateID': c['candidate_id'], 'cast': c['cast_id'], 'beat': c['beat_id'].rsplit('.', 1)[-1],
                     'option': c['option_id'].rsplit('.', 1)[-1], 'ruleDelta': c['rule_delta'],
                     'status': st['status'] if st else 'unreviewed',
                     'reviews': [{'route': r['provider'], 'verdict': r['verdict'], 'score': r['score']}
                                 for r in (st['reviews'] if st else [])],
                     'reading': rd['verdict'] if rd else None})
    return rows


def sample_lines(conn, cand_ids, n=8):
    """A few lines covering +5, 0 and -5 with the review and reading notes (the verdict mix decides the rest)."""
    from .seedwrite import effective_lines
    rows = []
    for c in graphnodes._cands(conn, cand_ids):
        if c['review_status'] in ('rejected', 'superseded'):
            continue
        sha = gate.lines_sha(effective_lines(c))
        rd = gate._latest_reading(conn, c['candidate_id'], sha, current=True)
        rv = conn.execute('SELECT * FROM gate_review WHERE candidate_id=? AND lines_sha256=? ORDER BY review_id',
                          (c['candidate_id'], sha)).fetchall()
        st = gate.review_state(conn, c)
        rows.append({'candidateID': c['candidate_id'], 'status': st['status'] if st else 'unreviewed',
                     'beat': c['beat_id'].rsplit('.', 1)[-1],
                     'option': c['option_id'].rsplit('.', 1)[-1], 'cast': c['cast_id'], 'ruleDelta': c['rule_delta'],
                     'tag': c['emotion_tag'], 'voice': c['voice_status'], 'lines': effective_lines(c),
                     'review': [f'{r["provider"]}:{r["verdict"]}/{r["score"]} {r["note"]}' for r in rv],
                     'reading': None if rd is None else {
                         'verdict': rd['verdict'], 'note': rd['reading'], 'revision': json.loads(rd['revision_json'])
                         if rd['revision_json'] else None, 'revisionCheck': rd['revision_check']}})
    picked, seen = [], set()
    # one of each rule delta first, then lines whose reading is not a plain pass, then the rest in order
    for want in (5, 0, -5):
        for r in rows:
            if r['ruleDelta'] == want and r['candidateID'] not in seen:
                picked.append(r); seen.add(r['candidateID']); break
    for r in sorted(rows, key=lambda r: (r['reading'] or {}).get('verdict') in (None, 'pass')):
        if len(picked) >= n:
            break
        if r['candidateID'] not in seen:
            picked.append(r); seen.add(r['candidateID'])
    return picked[:n]


MANIFEST = 'line-graph-runs.json'


def write_manifest(ctx, record_dir, graph_run_id):
    """Note, next to the recordings of a run, what an offline replay needs to rebuild the queue they were made
    against: the first candidate ID (the review and reading packets carry candidate IDs), the model run of each step."""
    conn = store.open_agent_db(ctx.agent_db)
    try:
        run = graphdb.get_run(conn, graph_run_id)
        cands = graphdb.candidate_ids(conn, graph_run_id)
        # `recorded`: the run has a recording next to the manifest (a run whose route failed, a network error say, is not
        # recorded; its retry is, under its own input hash)
        steps = [{'node': s['node'], 'scope': s['scope'], 'attempt': s['attempt'], 'status': s['status'],
                  'inputHash': s['input_hash'], 'modelRunID': s['model_run_id'], 'calls': s['calls'],
                  'seconds': s['seconds'],
                  'recorded': (pathlib.Path(record_dir) / (s['input_hash'] or '-') / 'receipt.json').is_file()}
                 for s in graphdb.steps(conn, graph_run_id) if s['model_run_id']]
        entry = {'graphRunID': graph_run_id, 'gameEvent': run['event_id'], 'heroines': json.loads(run['heroines_json']),
                 'contextHash': run['context_hash'], 'firstCandidateID': min(cands) if cands else None,
                 'candidateIDs': cands, 'steps': steps}
        design = run['design_event_id']
    finally:
        conn.close()
    path = pathlib.Path(record_dir) / MANIFEST
    doc = json.loads(path.read_text(encoding='utf-8')) if path.is_file() else \
        {'schema': 'miyeonsi.line_graph_recordings.v1', 'runs': {}}
    doc['runs'][design] = entry
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=1, sort_keys=True) + '\n', encoding='utf-8')
    return path


def format_report(rep):
    if 'error' in rep:
        return rep['error']
    lines = [f'RUN {rep["run"]["graph_run_id"]} event={rep["run"]["design_event_id"]} status={rep["run"]["status"]} '
             f'heroines={",".join(rep["heroines"])}',
             f'{"node":<14}{"calls":>6}{"replays":>8}{"seconds":>9}']
    for node, v in rep['calls'].items():
        lines.append(f'{node:<14}{v["calls"]:>6}{v["replays"]:>8}{v["seconds"]:>9.1f}')
    lines.append(f'{"total":<14}{rep["liveCalls"]:>6}{rep["replays"]:>8}{rep["seconds"]:>9.1f}')
    eff = rep.get('efficiency') or {}
    if eff:
        lines.append(f'EFFICIENCY workers={eff.get("workers")} wall={eff["wallSeconds"]}s serial={eff["serialSeconds"]}s '
                     f'liveCalls={eff["liveCalls"]} cacheHits={eff["cacheHits"]} routeFailures={eff["routeFailures"]} '
                     f'routeRetries={eff["routeRetries"]} formatRetries={eff["formatRetries"]} reReads={eff["reReads"]}')
        for node, d in eff['nodes'].items():
            if d['calls'] or d['cacheHits']:
                tk = d['tokens']
                tks = 'null' if not tk else f'in={tk.get("input_tokens")} out={tk.get("output_tokens")} ' \
                    f'cacheRead={tk.get("cache_read_input_tokens")} reasoning={tk.get("reasoning_tokens", "-")}'
                lines.append(f'  {node:<14} calls={d["calls"]} wall={d["wallSeconds"]}s serial={d["serialSeconds"]}s '
                             f'tokens[{d["tokensReportedFor"]}]={tks} cacheHits={d["cacheHits"]}')
    lines.append(f'LINES expected={rep.get("expectedLines")} ' + json.dumps(rep['summary'], ensure_ascii=False, sort_keys=True))
    for ln in rep.get('lines', []):
        rv = ' '.join(f'{r["route"]}:{r["verdict"]}/{r["score"]}' for r in ln['reviews'])
        lines.append(f'LINE #{ln["candidateID"]} {ln["cast"]} {ln["beat"]}.{ln["option"]} rule={ln["ruleDelta"]:+d} '
                     f'review={rv} status={ln["status"]} reading={ln["reading"]}')
    for choices in rep.get('selection') or []:
        for ch in choices:
            ds = ' '.join(f'#{d["candidateID"]}(d{d["draft"]} {d["status"]} '
                          + '/'.join(f'{k[0].upper()}{v}' for k, v in sorted(d['scores'].items(), key=lambda kv: kv[0] != 'grok'))
                          + (' checkfail' if d['checkFailed'] else '') + ')' for d in ch['drafts'])
            lines.append(f'CELL {ch["cell"]} chosen=#{ch["chosen"]} drafts: {ds}')
    for cast, why in (rep.get('notGenerated') or {}).items():
        lines.append(f'NOT_GENERATED {cast} ' + json.dumps(why, ensure_ascii=False, sort_keys=True))
    return '\n'.join(lines)


# ------------------------------------------------------------------ command line

def _ctx(args):
    from . import _build_parser, _ctx_from_args
    base = []
    for flag, value in (('--agent-db', args.agent_db), ('--runs-dir', args.runs_dir), ('--seed-dir', args.seed_dir),
                        ('--content-db', args.content_db), ('--actor', args.actor), ('--repo-root', args.repo_root)):
        if value:
            base += [flag, value]
    return _ctx_from_args(_build_parser().parse_args(base + ['gate', 'list']))


def _config(args):
    return Config(canned=getattr(args, 'canned', None), record=getattr(args, 'record', None),
                  timeout=getattr(args, 'timeout', None), workers=getattr(args, 'workers', 4),
                  second_route=getattr(args, 'second_route', None) or graphnodes.SECOND_ROUTE,
                  drafts=getattr(args, 'drafts', None) or 1, draft_base=getattr(args, 'draft_base', None) or 0,
                  require_cards=bool(getattr(args, 'cards', False)),
                  heroines=[h for h in (getattr(args, 'heroines', None) or '').split(',') if h] or None)


def build_parser():
    p = argparse.ArgumentParser(prog='python3.14 -m db.tools.agentq.graph')
    sub = p.add_subparsers(dest='cmd', required=True)
    for name in ('run', 'resume', 'status', 'manifest'):
        s = sub.add_parser(name)
        s.add_argument('--event', required=True, help='event ID of the event table (ev.2024-04.m16.meet) or its game ID')
        s.add_argument('--thread', default=None)
        s.add_argument('--agent-db', default=None)
        s.add_argument('--runs-dir', default=None)
        s.add_argument('--seed-dir', default=None)
        s.add_argument('--content-db', default=None)
        s.add_argument('--repo-root', default=None)
        s.add_argument('--actor', default=None)
        s.add_argument('--graph-db', default=None)
        s.add_argument('--json', default=None, help='write the run report here as JSON')
        if name == 'manifest':
            s.add_argument('--record', required=True, help='the folder of the recordings (db/tests/fixtures/agentq_canned)')
        if name not in ('status', 'manifest'):
            s.add_argument('--heroines', default=None, help='comma-separated cast IDs (default: every present heroine)')
            s.add_argument('--canned', default=None, help='replay recorded runs from this directory (offline)')
            s.add_argument('--record', default=None, help='store a trimmed copy of each live run here')
            s.add_argument('--timeout', type=int, default=None)
            s.add_argument('--workers', type=int, default=4, help='model calls side by side (default 4)')
            s.add_argument('--drafts', type=int, default=1, help='independent drafts per heroine and beat (default 1; more: best of N by review)')
            s.add_argument('--draft-base', type=int, default=0, help='the first draft number / sample index (a fresh base asks for new drafts)')
            s.add_argument('--second-route', default=None, help=f'second review route (default {graphnodes.SECOND_ROUTE})')
            s.add_argument('--cards', action='store_true',
                           help='generation frame: hold until the event\'s cards are approved (card decide)')
        if name == 'run':
            s.add_argument('--dry-run', action='store_true', help='context and packets only: no model call, no record')
            s.add_argument('--fresh', action='store_true', help='a new thread even for the same inputs (all caches still hit)')
        if name == 'resume':
            s.add_argument('--allow-partial', action='store_true', help='go on although some exported lines are undecided')
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        sys.stdout.reconfigure(line_buffering=True)     # progress lines show up while a model call is running
        ctx, cfg = _ctx(args), _config(args)
        if args.cmd == 'run' and args.dry_run:
            return _dry_run(ctx, cfg, args.event)
        graph_db = pathlib.Path(args.graph_db) if args.graph_db else None
        if args.cmd == 'manifest':
            thread = args.thread or thread_id_for(ctx, cfg, args.event)[0]
            conn = store.open_agent_db(ctx.agent_db)
            try:
                run = graphdb.run_for_thread(conn, thread)
            finally:
                conn.close()
            if run is None:
                print(f'GRAPH_MANIFEST none thread={thread}')
                return 1
            print(f'MANIFEST {write_manifest(ctx, args.record, run["graph_run_id"])}')
            return 0
        if args.cmd == 'status':
            thread = args.thread or thread_id_for(ctx, cfg, args.event)[0]
            conn = store.open_agent_db(ctx.agent_db)
            try:
                run = graphdb.run_for_thread(conn, thread)
            finally:
                conn.close()
            if run is None:
                print(f'GRAPH_STATUS none thread={thread}')
                return 1
            rep = report(ctx, run['graph_run_id'])
            print(format_report(rep))
            return 0
        result = run_graph(ctx, cfg, args.event, args.thread, getattr(args, 'fresh', False), graph_db,
                           resume={'allowPartial': args.allow_partial} if args.cmd == 'resume' else None)
        if result['graphRunID'] and cfg.record:
            print(f'MANIFEST {write_manifest(ctx, cfg.record, result["graphRunID"])}')
        if result['graphRunID']:
            rep = report(ctx, result['graphRunID'])
            print(format_report(rep))
            if args.json:
                pathlib.Path(args.json).write_text(json.dumps(rep, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
        return 1 if result['status'] == 'failed' else 0
    except AgentqError as e:
        sys.stderr.write(f'ERROR {e.code}: {e.message}\n')
        return e.exit_code
    except GraphHold as e:
        sys.stderr.write(f'GRAPH_HOLD {e}\n')
        return 1


def _dry_run(ctx, cfg, event):
    """Context and the packet of every (heroine, beat): what a run would ask, no model call, nothing recorded."""
    from . import beatgen
    info = graphnodes.build_context(ctx, cfg, event)
    print(f'CONTEXT event={info["designEvent"]} heroines={",".join(info["heroines"])} lines={info["plan"]["lines"]} '
          f'calls={info["plan"]["calls"]} byDelta={info["plan"]["byDelta"]} hash={info["hash"]}')
    for cast in info['heroines']:
        for beat in info['pins']['beats'][cast]:
            for n in range(cfg.draft_base, cfg.draft_base + cfg.drafts):
                prep = beatgen.prepare(ctx, info['gameEvent'], beat, cast, draft=n)
                if prep['cached']:
                    print(f'CACHED {cast} {beat} d{n} run={prep["runID"]} hash={prep["inputHash"]}')
                else:
                    print(f'PACKET {cast} {beat} d{n} hash={prep["inputHash"]} prompt_chars={len(prep["promptText"])}')
    return 0


if __name__ == '__main__':
    sys.exit(main())

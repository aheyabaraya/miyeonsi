"""Run records of the line graph (graph.py): one `graph_run` per event run and one `graph_step` per node call.

The queue (agent.db) already records every model run (agent_run, gate_review, gate_reading), every decision and every
approval job. These two tables record how a graph run used them: which node ran, with which model and effort, on which
input hash, what it produced (verdict counts), how long it took, which model run it points at, and which approval job
the run's promotion became. They are additive (created on open, nothing else changes) and read-only evidence: no
decision, status or file is derived from them. `verify` is part of `review verify`.
"""
import json
from .hashing import utc_now

GRAPH_VERSION = 'line_graph.v4'   # v1: batched generation and reading (withdrawn); v2: one call per beat and per candidate;
# v3: best of three drafts per beat, the best kept by review score (select), review by score class;
# v4: the v5-era chain: one draft, the review only filters (fail: written again once; score <= 3: human check),
# editor_reading.v7 (the v1 wording), and per-call measurements (time, tokens, cache hits, route and format retries)
NODES = ('context', 'generate', 'checks', 'retry_format', 'review', 'review_second', 'select', 'read', 'regen_line',
         'export', 'human', 'promote')
GRAPH_DDL = """
CREATE TABLE IF NOT EXISTS graph_run (
  graph_run_id    TEXT PRIMARY KEY,
  thread_id       TEXT NOT NULL,
  graph_version   TEXT NOT NULL,
  event_id        TEXT NOT NULL,
  design_event_id TEXT NOT NULL,
  unit_kind       TEXT NOT NULL DEFAULT 'reaction',
  heroines_json   TEXT NOT NULL CHECK (json_valid(heroines_json)),
  context_hash    TEXT,
  status          TEXT NOT NULL CHECK (status IN ('running','waiting_human','done','failed')),
  approval_job_id TEXT REFERENCES approval_job(job_id),
  started_at      TEXT NOT NULL,
  updated_at      TEXT NOT NULL,
  ended_at        TEXT
);
CREATE TABLE IF NOT EXISTS graph_step (
  step_id       INTEGER PRIMARY KEY,
  graph_run_id  TEXT NOT NULL REFERENCES graph_run(graph_run_id),
  node          TEXT NOT NULL,
  scope         TEXT NOT NULL DEFAULT '',
  attempt       INTEGER NOT NULL DEFAULT 1,
  status        TEXT NOT NULL CHECK (status IN ('ok','cached','failed','skipped','waiting')),
  provider      TEXT,
  model         TEXT,
  effort        TEXT,
  calls         INTEGER NOT NULL DEFAULT 0,
  replays       INTEGER NOT NULL DEFAULT 0,
  input_hash    TEXT,
  output_hash   TEXT,
  model_run_id  TEXT,
  counts_json   TEXT NOT NULL DEFAULT '{}' CHECK (json_valid(counts_json)),
  started_at    TEXT NOT NULL,
  ended_at      TEXT,
  seconds       REAL,
  note          TEXT
);
CREATE INDEX IF NOT EXISTS graph_step_run ON graph_step(graph_run_id, step_id);
CREATE TABLE IF NOT EXISTS graph_candidate (
  graph_run_id TEXT NOT NULL REFERENCES graph_run(graph_run_id),
  candidate_id INTEGER NOT NULL REFERENCES candidate(candidate_id),
  origin       TEXT NOT NULL CHECK (origin IN ('generate','retry_format','regen_line')),
  PRIMARY KEY (graph_run_id, candidate_id)
);
"""


def ensure_tables(conn):
    conn.executescript(GRAPH_DDL)


def _tx(conn):
    from .store import transaction
    return transaction(conn)


def start_run(conn, graph_run_id, thread_id, event_id, design_event_id, heroines, context_hash):
    now = utc_now()
    with _tx(conn):
        conn.execute(
            'INSERT INTO graph_run (graph_run_id, thread_id, graph_version, event_id, design_event_id, heroines_json, '
            "context_hash, status, started_at, updated_at) VALUES (?,?,?,?,?,?,?,'running',?,?)",
            (graph_run_id, thread_id, GRAPH_VERSION, event_id, design_event_id, json.dumps(list(heroines)),
             context_hash, now, now))


def get_run(conn, graph_run_id):
    return conn.execute('SELECT * FROM graph_run WHERE graph_run_id=?', (graph_run_id,)).fetchone()


def run_for_thread(conn, thread_id):
    return conn.execute('SELECT * FROM graph_run WHERE thread_id=? ORDER BY started_at DESC LIMIT 1',
                        (thread_id,)).fetchone()


def set_status(conn, graph_run_id, status, approval_job_id=None):
    now = utc_now()
    with _tx(conn):
        conn.execute('UPDATE graph_run SET status=?, updated_at=?, ended_at=?, '
                     'approval_job_id=coalesce(?, approval_job_id) WHERE graph_run_id=?',
                     (status, now, now if status in ('done', 'failed') else None, approval_job_id, graph_run_id))


def add_step(conn, graph_run_id, node, status, *, scope='', attempt=1, execution=None, calls=0, replays=0,
             input_hash=None, output_hash=None, model_run_id=None, counts=None, started_at=None, seconds=None,
             note=None):
    if node not in NODES:
        raise ValueError(f'unknown graph node: {node}')
    execution = execution or {}
    now = utc_now()
    with _tx(conn):
        cur = conn.execute(
            'INSERT INTO graph_step (graph_run_id, node, scope, attempt, status, provider, model, effort, calls, '
            'replays, input_hash, output_hash, model_run_id, counts_json, started_at, ended_at, seconds, note) '
            'VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
            (graph_run_id, node, scope, attempt, status, execution.get('provider'), execution.get('model'),
             execution.get('effort'), calls, replays, input_hash, output_hash, model_run_id,
             json.dumps(counts or {}, ensure_ascii=False, sort_keys=True), started_at or now, now,
             None if seconds is None else round(seconds, 2), note))
        conn.execute('UPDATE graph_run SET updated_at=? WHERE graph_run_id=?', (now, graph_run_id))
    return cur.lastrowid


def link_candidates(conn, graph_run_id, candidate_ids, origin):
    with _tx(conn):
        for cid in candidate_ids:
            conn.execute('INSERT OR IGNORE INTO graph_candidate (graph_run_id, candidate_id, origin) VALUES (?,?,?)',
                         (graph_run_id, cid, origin))


def candidate_ids(conn, graph_run_id):
    return [r[0] for r in conn.execute('SELECT candidate_id FROM graph_candidate WHERE graph_run_id=? '
                                       'ORDER BY candidate_id', (graph_run_id,))]


def steps(conn, graph_run_id):
    return conn.execute('SELECT * FROM graph_step WHERE graph_run_id=? ORDER BY step_id', (graph_run_id,)).fetchall()


def calls_by_node(conn, graph_run_id):
    """{node: {'calls': live model calls, 'replays': offline replays}} in node order, for the run's report."""
    out = {}
    for r in steps(conn, graph_run_id):
        d = out.setdefault(r['node'], {'calls': 0, 'replays': 0, 'seconds': 0.0})
        d['calls'] += r['calls']
        d['replays'] += r['replays']
        d['seconds'] += r['seconds'] or 0.0
    return {n: out[n] for n in NODES if n in out}


def _table_exists(conn, name):
    return conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone() is not None


# Where the model run of a step lives (table, run column, input-hash column).
RUN_HOME = {'generate': ('agent_run', 'run_id', 'input_hash'), 'retry_format': ('agent_run', 'run_id', 'input_hash'),
            'regen_line': ('agent_run', 'run_id', 'input_hash'),
            'review': ('gate_review', 'run_id', 'input_hash'), 'review_second': ('gate_review', 'run_id', 'input_hash'),
            'read': ('gate_reading', 'run_id', 'input_hash')}


def verify(conn):
    """MISMATCH lines (the format `review verify` prints) for the graph records: a step names a node the graph does
    not have, a step's model run is not in the queue or was run on another input, a run's approval job is missing or
    not finished."""
    out = []
    if not _table_exists(conn, 'graph_run'):
        return out
    for r in conn.execute('SELECT * FROM graph_step ORDER BY step_id'):
        if r['node'] not in NODES:
            out.append(f'MISMATCH graph_step_node {r["step_id"]} {r["node"]}')
            continue
        home = RUN_HOME.get(r['node'])
        if home is None or not r['model_run_id'] or r['status'] == 'failed':
            continue
        table, run_col, hash_col = home
        if not _table_exists(conn, table):
            out.append(f'MISMATCH graph_step_run {r["step_id"]} {r["node"]} (no {table} table)')
            continue
        found = conn.execute(f'SELECT {hash_col} FROM {table} WHERE {run_col}=? LIMIT 1', (r['model_run_id'],)).fetchone()
        if found is None:
            out.append(f'MISMATCH graph_step_run {r["step_id"]} {r["node"]} run {r["model_run_id"]} not in {table}')
        elif r['input_hash'] and found[0] != r['input_hash']:
            out.append(f'MISMATCH graph_step_input {r["step_id"]} {r["node"]} run {r["model_run_id"]}')
    for r in conn.execute('SELECT * FROM graph_run WHERE approval_job_id IS NOT NULL ORDER BY started_at'):
        job = conn.execute('SELECT kind, state FROM approval_job WHERE job_id=?', (r['approval_job_id'],)).fetchone()
        if job is None or job['kind'] != 'manuscript_promote' or job['state'] != 'done':
            out.append(f'MISMATCH graph_run_job {r["graph_run_id"]} {r["approval_job_id"]}')
    return out

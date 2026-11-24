"""Open agent.db, bootstrap schema, and run transactions."""
import pathlib, sqlite3
from contextlib import contextmanager
from .hashing import AgentqError

DB_DIR = pathlib.Path(__file__).resolve().parents[2]
AGENT_SCHEMA = DB_DIR / 'agent_schema.sql'
DEFAULT_AGENT_DB = pathlib.Path('/Users/yuminseog/loom_hq/.work/miyeonsi-agent/agent.db')
DEFAULT_RUNS_DIR = pathlib.Path('/Users/yuminseog/loom_hq/.work/agent-runs')
REPO_SEED = DB_DIR / 'seed'
REPO_ROOT = DB_DIR.parent
REGISTRY_PATH = DB_DIR / 'agent_registry.json'
PROMPT_PATH = DB_DIR / 'prompts' / 'heroine_reaction.v1.md'
CONTENT_DB = DB_DIR / 'content.db'


def open_agent_db(path):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.isolation_level = None  # explicit BEGIN in transaction()
    conn.execute('PRAGMA foreign_keys=ON')
    conn.execute('PRAGMA busy_timeout=5000')
    n = conn.execute("SELECT count(*) FROM sqlite_master WHERE type='table' AND name='agent_run'").fetchone()[0]
    if n == 0:
        conn.executescript(AGENT_SCHEMA.read_text(encoding='utf-8'))
    return conn


@contextmanager
def transaction(conn):
    conn.execute('BEGIN IMMEDIATE')
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def run_exists(conn, run_id):
    return conn.execute('SELECT 1 FROM agent_run WHERE run_id=?', (run_id,)).fetchone() is not None


def cached_ok_run(conn, input_hash, sample_index):
    return conn.execute(
        "SELECT run_id FROM agent_run WHERE input_hash=? AND sample_index=? AND format_status='ok'",
        (input_hash, sample_index),
    ).fetchone()


def insert_run(conn, row):
    cols = [
        'run_id', 'input_hash', 'sample_index', 'packet_json', 'packet_schema_version',
        'prompt_template_id', 'prompt_template_sha256', 'persona_id', 'persona_version',
        'persona_sha256', 'voice_profile_id', 'voice_profile_version', 'voice_profile_sha256',
        'host', 'provider', 'model', 'effort', 'exact_model_match', 'native_session_id',
        'started_at', 'ended_at', 'exit_code', 'raw_output_json', 'raw_output_sha256',
        'output_schema_version', 'format_status', 'format_errors_json', 'ingested_at',
    ]
    conn.execute(
        f'INSERT INTO agent_run ({",".join(cols)}) VALUES ({",".join("?" * len(cols))})',
        [row.get(c) for c in cols],
    )


def insert_candidate(conn, row):
    cols = [
        'run_id', 'event_id', 'beat_id', 'option_id', 'cast_id', 'reaction_class',
        'agent_delta', 'rule_delta', 'rule_trap_id', 'score_status', 'other_heroine_json',
        'emotion_json', 'line_draft', 'rationale_json', 'voice_status', 'voice_findings_json',
        'review_status',
    ]
    conn.execute(
        f'INSERT INTO candidate ({",".join(cols)}) VALUES ({",".join("?" * len(cols))})',
        [row.get(c) for c in cols],
    )


def append_log(conn, candidate_id, action, actor, at, note=None):
    conn.execute(
        'INSERT INTO review_log (candidate_id, action, actor, at, note) VALUES (?,?,?,?,?)',
        (candidate_id, action, actor, at, note),
    )


def get_candidate(conn, candidate_id):
    return conn.execute('SELECT * FROM candidate WHERE candidate_id=?', (candidate_id,)).fetchone()


def require_candidate(conn, candidate_id):
    row = get_candidate(conn, candidate_id)
    if row is None:
        raise AgentqError('R001', f'candidate not found: {candidate_id}')
    return row


def counts(conn):
    return {
        'agent_run': conn.execute('SELECT count(*) FROM agent_run').fetchone()[0],
        'candidate': conn.execute('SELECT count(*) FROM candidate').fetchone()[0],
        'review_log': conn.execute('SELECT count(*) FROM review_log').fetchone()[0],
    }

"""Open agent.db, bootstrap schema, and run transactions."""
import pathlib, shutil, sqlite3
from contextlib import contextmanager
from .hashing import AgentqError
from . import contracts

DB_DIR = pathlib.Path(__file__).resolve().parents[2]
AGENT_SCHEMA = DB_DIR / 'agent_schema.sql'
DEFAULT_AGENT_DB = pathlib.Path('/Users/yuminseog/loom_hq/.work/miyeonsi-agent/agent.db')
DEFAULT_RUNS_DIR = pathlib.Path('/Users/yuminseog/loom_hq/.work/agent-runs')
REPO_SEED = DB_DIR / 'seed'
REPO_ROOT = DB_DIR.parent
REGISTRY_PATH = DB_DIR / 'agent_registry.json'
PROMPT_PATH = DB_DIR / 'prompts' / 'heroine_reaction.v2.md'
CONTENT_DB = DB_DIR / 'content.db'
CANDIDATE_COLS = [
    'run_id', 'event_id', 'beat_id', 'option_id', 'cast_id', 'stage', 'flow',
    'reaction_class', 'agent_delta', 'rule_delta', 'rule_trap_id', 'score_status',
    'other_heroine_json', 'emotion_tag', 'tag_status', 'line_draft', 'rationale_json',
    'voice_status', 'voice_findings_json', 'review_status',
]


def _columns(conn, table):
    return [r[1] for r in conn.execute(f'PRAGMA table_info("{table}")')]


def _rowdicts(conn, table):
    cols = _columns(conn, table)
    out = []
    for r in conn.execute(f'SELECT * FROM "{table}"'):
        if isinstance(r, sqlite3.Row):
            out.append({c: r[c] for c in r.keys()})
        else:
            out.append(dict(zip(cols, r)))
    return out


def _i007(n):
    raise AgentqError('I007', f'agent.db schema version {n} needs manual upgrade')


def _logical_v1(ver, cols):
    if ver == 1:
        return True
    return ver == 0 and 'emotion_json' in cols


def _upgrade_v1(conn, path, ver):
    cols = _columns(conn, 'candidate')
    if 'emotion_json' in cols:
        for row in conn.execute('SELECT emotion_json FROM candidate'):
            val = row[0]
            if val not in (None, '[]'):
                _i007(ver if ver else 1)
    bak = path.with_name(path.name + '.v1.bak')
    if bak.exists():
        _i007(ver if ver else 1)
    shutil.copy2(path, bak)
    try:
        runs = _rowdicts(conn, 'agent_run')
        cands = _rowdicts(conn, 'candidate')
        logs = _rowdicts(conn, 'review_log')
        conn.execute('PRAGMA foreign_keys=OFF')
        conn.execute('DROP TABLE IF EXISTS review_log')
        conn.execute('DROP TABLE IF EXISTS candidate')
        conn.execute('DROP TABLE IF EXISTS agent_run')
        conn.executescript(AGENT_SCHEMA.read_text(encoding='utf-8'))
        run_cols = _columns(conn, 'agent_run')
        for row in runs:
            conn.execute(
                f'INSERT INTO agent_run ({",".join(run_cols)}) VALUES ({",".join("?" * len(run_cols))})',
                [row.get(c) for c in run_cols],
            )
        cand_cols = _columns(conn, 'candidate')
        for row in cands:
            converted = dict(row)
            converted.pop('emotion_json', None)
            converted['stage'] = None
            converted['flow'] = converted.get('flow') or 'end_event'
            converted['emotion_tag'] = None
            converted['tag_status'] = contracts.tag_status(None, converted.get('rule_delta'))
            conn.execute(
                f'INSERT INTO candidate ({",".join(cand_cols)}) VALUES ({",".join("?" * len(cand_cols))})',
                [converted.get(c) for c in cand_cols],
            )
        log_cols = _columns(conn, 'review_log')
        for row in logs:
            conn.execute(
                f'INSERT INTO review_log ({",".join(log_cols)}) VALUES ({",".join("?" * len(log_cols))})',
                [row.get(c) for c in log_cols],
            )
        conn.execute('PRAGMA user_version=2')
        conn.execute('PRAGMA foreign_keys=ON')
    except Exception:
        try:
            conn.close()
        except Exception:
            pass
        shutil.copy2(bak, path)
        bak.unlink(missing_ok=True)
        raise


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
    ver = conn.execute('PRAGMA user_version').fetchone()[0]
    cols = _columns(conn, 'candidate') if n else []
    if 'emotion_tag' in cols:
        if ver != 2:
            conn.execute('PRAGMA user_version=2')
        return conn
    if _logical_v1(ver, cols):
        _upgrade_v1(conn, path, ver)
        return conn
    conn.close()
    _i007(ver)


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
    conn.execute(
        f'INSERT INTO candidate ({",".join(CANDIDATE_COLS)}) VALUES ({",".join("?" * len(CANDIDATE_COLS))})',
        [row.get(c) for c in CANDIDATE_COLS],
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

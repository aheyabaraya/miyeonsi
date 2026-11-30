"""Open agent.db, bootstrap schema, and run transactions."""
import json, pathlib, shutil, sqlite3
from contextlib import contextmanager
from .hashing import AgentqError, canonical
from . import contracts

DB_DIR = pathlib.Path(__file__).resolve().parents[2]
AGENT_SCHEMA = DB_DIR / 'agent_schema.sql'
DEFAULT_AGENT_DB = pathlib.Path('/Users/yuminseog/loom_hq/.work/miyeonsi-agent/agent.db')
DEFAULT_RUNS_DIR = pathlib.Path('/Users/yuminseog/loom_hq/.work/agent-runs')
REPO_SEED = DB_DIR / 'seed'
REPO_ROOT = DB_DIR.parent
REGISTRY_PATH = DB_DIR / 'agent_registry.json'
PROMPT_PATH = DB_DIR / 'prompts' / 'heroine_reaction.v3.md'
CONTENT_DB = DB_DIR / 'content.db'
CANDIDATE_COLS = [
    'run_id', 'event_id', 'beat_id', 'option_id', 'cast_id', 'stage', 'flow',
    'reaction_class', 'agent_delta', 'rule_delta', 'rule_trap_id', 'score_status',
    'other_heroine_json', 'emotion_tag', 'tag_status', 'lines_json', 'rationale_json',
    'voice_status', 'voice_findings_json', 'voice_checker_version', 'review_status', 'unit_kind',
    'slot_id', 'variant_key',
]
# v3 queues (line graph PR) know the first four; schema v4 (generation-frame PR 2) adds the heroine body units of the
# heroine x event call (beat_line, entry_line) and asides (F155, docs/design/generation-frame/README.md 9.1, 13.2).
UNIT_KINDS_V3 = ('reaction', 'narration', 'option_text', 'conclusion')
UNIT_KINDS = UNIT_KINDS_V3 + ('beat_line', 'entry_line', 'aside')
SCHEMA_VERSION = 4

# Frozen v2 DDL used only to land 1→2 before the 2→3 candidate rebuild.
V2_SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE agent_run (
  run_id                  TEXT PRIMARY KEY,
  input_hash              TEXT NOT NULL,
  sample_index            INTEGER NOT NULL DEFAULT 0 CHECK (sample_index >= 0),
  packet_json             TEXT NOT NULL CHECK (json_valid(packet_json)),
  packet_schema_version   INTEGER NOT NULL,
  prompt_template_id      TEXT NOT NULL,
  prompt_template_sha256  TEXT NOT NULL,
  persona_id              TEXT NOT NULL,
  persona_version         TEXT NOT NULL,
  persona_sha256          TEXT NOT NULL,
  voice_profile_id        TEXT NOT NULL,
  voice_profile_version   TEXT NOT NULL,
  voice_profile_sha256    TEXT NOT NULL,
  host                    TEXT NOT NULL,
  provider                TEXT NOT NULL,
  model                   TEXT NOT NULL,
  effort                  TEXT NOT NULL,
  exact_model_match       INTEGER CHECK (exact_model_match IN (0,1)),
  native_session_id       TEXT,
  started_at              TEXT,
  ended_at                TEXT,
  exit_code               INTEGER,
  raw_output_json         TEXT,
  raw_output_sha256       TEXT,
  output_schema_version   INTEGER,
  format_status           TEXT NOT NULL CHECK (format_status IN ('ok','failed')),
  format_errors_json      TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(format_errors_json)),
  ingested_at             TEXT NOT NULL
);
CREATE UNIQUE INDEX agent_run_cache_key ON agent_run(input_hash, sample_index) WHERE format_status = 'ok';
CREATE TABLE candidate (
  candidate_id          INTEGER PRIMARY KEY,
  run_id                TEXT NOT NULL REFERENCES agent_run(run_id),
  event_id              TEXT NOT NULL,
  beat_id               TEXT NOT NULL,
  option_id             TEXT NOT NULL,
  cast_id               TEXT NOT NULL,
  stage                 INTEGER CHECK (stage IN (0,20,40,60,80)),
  flow                  TEXT NOT NULL CHECK (flow IN ('next_beat','end_event','next_if_positive')),
  reaction_class        TEXT NOT NULL CHECK (reaction_class IN ('match','opposite','neutral','sulk','unexpected')),
  agent_delta           INTEGER NOT NULL CHECK (agent_delta IN (-5,0,5)),
  rule_delta            INTEGER CHECK (rule_delta IN (-5,0,5)),
  rule_trap_id          TEXT,
  score_status          TEXT NOT NULL CHECK (score_status IN ('match','mismatch','no_rule')),
  other_heroine_json    TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(other_heroine_json)),
  emotion_tag           TEXT CHECK (emotion_tag IN ('sulk','jealousy','hurt','disappointment','wariness','flutter','moved')),
  tag_status            TEXT NOT NULL CHECK (tag_status IN ('ok','conflict','no_rule')),
  line_draft            TEXT NOT NULL,
  rationale_json        TEXT NOT NULL CHECK (json_valid(rationale_json)),
  voice_status          TEXT NOT NULL CHECK (voice_status IN ('pass','warn','fail')),
  voice_findings_json   TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(voice_findings_json)),
  review_status         TEXT NOT NULL DEFAULT 'pending'
                        CHECK (review_status IN ('pending','approved','rejected','superseded')),
  approved_delta        INTEGER CHECK (approved_delta IN (-5,0,5)),
  edited_text           TEXT,
  edited_voice_status   TEXT CHECK (edited_voice_status IN ('pass','warn','fail')),
  CHECK (review_status IS NOT 'approved' OR (rule_delta IS NOT NULL AND approved_delta IS rule_delta)),
  CHECK (review_status IS NOT 'approved' OR
         coalesce(CASE WHEN edited_text IS NULL THEN voice_status ELSE edited_voice_status END, 'fail') <> 'fail'),
  CHECK (edited_text IS NULL OR edited_voice_status IS NOT NULL),
  CHECK (review_status IS NOT 'approved' OR tag_status = 'ok')
);
CREATE UNIQUE INDEX candidate_run_slot
  ON candidate(run_id, beat_id, option_id, cast_id, coalesce(stage, -1));
CREATE UNIQUE INDEX candidate_one_approved_per_slot
  ON candidate(event_id, beat_id, option_id, cast_id, coalesce(stage, -1)) WHERE review_status = 'approved';
CREATE TABLE review_log (
  log_id        INTEGER PRIMARY KEY,
  candidate_id  INTEGER NOT NULL REFERENCES candidate(candidate_id),
  action        TEXT NOT NULL CHECK (action IN ('approve','reject','edit','edit_tag','supersede','reopen','propose_trap','revert')),
  actor         TEXT NOT NULL,
  at            TEXT NOT NULL,
  note          TEXT
);
CREATE TRIGGER review_log_no_update BEFORE UPDATE ON review_log
BEGIN SELECT RAISE(ABORT, 'review_log is append-only'); END;
CREATE TRIGGER review_log_no_delete BEFORE DELETE ON review_log
BEGIN SELECT RAISE(ABORT, 'review_log is append-only'); END;
PRAGMA user_version = 2;
"""

V3_CANDIDATE_SQL = """
CREATE TABLE candidate (
  candidate_id          INTEGER PRIMARY KEY,
  run_id                TEXT NOT NULL REFERENCES agent_run(run_id),
  event_id              TEXT NOT NULL,
  beat_id               TEXT NOT NULL,
  option_id             TEXT NOT NULL,
  cast_id               TEXT NOT NULL,
  stage                 INTEGER CHECK (stage IN (0,20,40,60,80)),
  flow                  TEXT NOT NULL CHECK (flow IN ('next_beat','end_event','next_if_positive')),
  reaction_class        TEXT NOT NULL CHECK (reaction_class IN ('match','opposite','neutral','sulk','unexpected')),
  agent_delta           INTEGER NOT NULL CHECK (agent_delta IN (-5,0,5)),
  rule_delta            INTEGER CHECK (rule_delta IN (-5,0,5)),
  rule_trap_id          TEXT,
  score_status          TEXT NOT NULL CHECK (score_status IN ('match','mismatch','no_rule')),
  other_heroine_json    TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(other_heroine_json)),
  emotion_tag           TEXT,
  tag_status            TEXT NOT NULL CHECK (tag_status IN ('ok','conflict','no_rule')),
  lines_json            TEXT NOT NULL CHECK (json_valid(lines_json) AND json_type(lines_json)='object'),
  rationale_json        TEXT NOT NULL CHECK (json_valid(rationale_json)),
  voice_status          TEXT NOT NULL CHECK (voice_status IN ('pass','warn','fail')),
  voice_findings_json   TEXT NOT NULL DEFAULT '{}' CHECK (json_valid(voice_findings_json)),
  voice_checker_version TEXT,
  review_status         TEXT NOT NULL DEFAULT 'pending'
                        CHECK (review_status IN ('pending','approved','rejected','superseded')),
  approved_delta        INTEGER CHECK (approved_delta IN (-5,0,5)),
  edited_lines_json     TEXT CHECK (edited_lines_json IS NULL OR (json_valid(edited_lines_json) AND json_type(edited_lines_json)='object')),
  edited_voice_status   TEXT CHECK (edited_voice_status IN ('pass','warn','fail')),
  CHECK (review_status IS NOT 'approved' OR (rule_delta IS NOT NULL AND approved_delta IS rule_delta)),
  CHECK (review_status IS NOT 'approved' OR
         coalesce(CASE WHEN edited_lines_json IS NULL THEN voice_status ELSE edited_voice_status END, 'fail') <> 'fail'),
  CHECK (edited_lines_json IS NULL OR edited_voice_status IS NOT NULL),
  CHECK (review_status IS NOT 'approved' OR tag_status = 'ok')
);
CREATE UNIQUE INDEX candidate_run_slot
  ON candidate(run_id, beat_id, option_id, cast_id, coalesce(stage, -1));
CREATE UNIQUE INDEX candidate_one_approved_per_slot
  ON candidate(event_id, beat_id, option_id, cast_id, coalesce(stage, -1)) WHERE review_status = 'approved';
"""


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


def _close_and_i007(conn, n):
    try:
        conn.close()
    except Exception:
        pass
    _i007(n)


def _logical_v1(ver, cols):
    if ver == 1:
        return True
    return ver == 0 and 'emotion_json' in cols


def _packet_obj(packet_json):
    if isinstance(packet_json, dict):
        return packet_json
    if not isinstance(packet_json, str) or not packet_json:
        return {}
    try:
        obj = json.loads(packet_json)
    except json.JSONDecodeError:
        return {}
    return obj if isinstance(obj, dict) else {}


def casual_only_proof(packet_json):
    """True when the stored packet proves casual was the sole reachable tier."""
    pkt = _packet_obj(packet_json)
    tiers = pkt.get('speechTiers')
    if tiers == ['casual']:
        return True
    nested = pkt.get('packet')
    if isinstance(nested, dict) and nested.get('speechTiers') == ['casual']:
        return True
    return False


def _findings_for_casual(raw):
    if raw in (None, ''):
        return canonical({'casual': []})
    try:
        obj = json.loads(raw) if isinstance(raw, str) else raw
    except json.JSONDecodeError:
        return canonical({'casual': []})
    if isinstance(obj, dict):
        return canonical(obj)
    if isinstance(obj, list):
        return canonical({'casual': obj})
    return canonical({'casual': []})


def _upgrade_v1(conn, path, ver):
    cols = _columns(conn, 'candidate')
    if 'emotion_json' in cols:
        for row in conn.execute('SELECT emotion_json FROM candidate'):
            val = row[0]
            if val not in (None, '[]'):
                _close_and_i007(conn, ver if ver else 1)
    bak = path.with_name(path.name + '.v1.bak')
    if bak.exists():
        _close_and_i007(conn, ver if ver else 1)
    shutil.copy2(path, bak)
    try:
        runs = _rowdicts(conn, 'agent_run')
        cands = _rowdicts(conn, 'candidate')
        logs = _rowdicts(conn, 'review_log')
        conn.execute('PRAGMA foreign_keys=OFF')
        conn.execute('DROP TABLE IF EXISTS review_log')
        conn.execute('DROP TABLE IF EXISTS candidate')
        conn.execute('DROP TABLE IF EXISTS agent_run')
        conn.executescript(V2_SCHEMA)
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


def _map_v2_candidate(row, packet_json):
    if not casual_only_proof(packet_json):
        return None
    converted = dict(row)
    converted['lines_json'] = canonical({'casual': row['line_draft']})
    edited = row.get('edited_text')
    converted['edited_lines_json'] = None if edited is None else canonical({'casual': edited})
    converted['voice_findings_json'] = _findings_for_casual(row.get('voice_findings_json'))
    converted['voice_checker_version'] = row.get('voice_checker_version')
    converted.pop('line_draft', None)
    converted.pop('edited_text', None)
    return converted


def _upgrade_v2(conn, path, ver):
    quick = conn.execute('PRAGMA quick_check').fetchone()
    if quick is None or quick[0] != 'ok':
        _close_and_i007(conn, ver)
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if not {'agent_run', 'candidate', 'review_log'}.issubset(tables):
        _close_and_i007(conn, ver)
    cols = _columns(conn, 'candidate')
    if 'line_draft' not in cols or 'lines_json' in cols:
        _close_and_i007(conn, ver)
    bak = path.with_name(path.name + '.v2.bak')
    if bak.exists():
        _close_and_i007(conn, ver)
    runs = {r['run_id']: r for r in _rowdicts(conn, 'agent_run')}
    cands = _rowdicts(conn, 'candidate')
    mapped = []
    for row in cands:
        run = runs.get(row['run_id'])
        packet_json = run['packet_json'] if run else None
        converted = _map_v2_candidate(row, packet_json)
        if converted is None:
            _close_and_i007(conn, ver)
        mapped.append(converted)
    shutil.copy2(path, bak)
    try:
        logs = _rowdicts(conn, 'review_log')
        run_rows = _rowdicts(conn, 'agent_run')
        conn.execute('PRAGMA foreign_keys=OFF')
        conn.execute('DROP TABLE IF EXISTS candidate')
        conn.executescript(V3_CANDIDATE_SQL)
        cand_cols = _columns(conn, 'candidate')
        for row in mapped:
            conn.execute(
                f'INSERT INTO candidate ({",".join(cand_cols)}) VALUES ({",".join("?" * len(cand_cols))})',
                [row.get(c) for c in cand_cols],
            )
        conn.execute('PRAGMA user_version=3')
        conn.execute('PRAGMA foreign_keys=ON')
        fk = conn.execute('PRAGMA foreign_key_check').fetchall()
        if fk:
            raise sqlite3.IntegrityError(f'foreign_key_check {fk[:5]}')
        integrity = conn.execute('PRAGMA integrity_check').fetchone()
        if integrity is None or integrity[0] != 'ok':
            raise sqlite3.IntegrityError('integrity_check failed')
        if len(run_rows) != conn.execute('SELECT count(*) FROM agent_run').fetchone()[0]:
            raise sqlite3.IntegrityError('agent_run row count changed')
        if len(logs) != conn.execute('SELECT count(*) FROM review_log').fetchone()[0]:
            raise sqlite3.IntegrityError('review_log row count changed')
    except Exception:
        try:
            conn.close()
        except Exception:
            pass
        shutil.copy2(bak, path)
        raise


def open_agent_db(path):
    conn = _open_agent_db(path)
    from . import cards, graphdb, jobs
    upgrade_v4(conn, path)    # generation-frame PR 2: slot_id, variant_key, new unit kinds (candidate rebuild, first:
                              # its .v3.bak is the queue exactly as it was before this open)
    jobs.ensure_table(conn)   # DB-06 approval jobs (additive table; no candidate schema change)
    ensure_unit_kind(conn)    # line graph PR: candidate.unit_kind (additive column, default 'reaction')
    graphdb.ensure_tables(conn)   # line graph PR: graph_run / graph_step (additive tables)
    cards.ensure_table(conn)  # generation-frame PR 2: card_candidate (additive table)
    ensure_relation_read(conn)    # generation-frame PR 4: agent_run.relation_read (additive column)
    ensure_hashes(conn)           # generation-frame PR 5: candidate.context_hash / script_hash (additive columns)
    return conn


HASH_COLS = ('context_hash', 'script_hash')


def ensure_hashes(conn):
    """candidate.context_hash and candidate.script_hash (generation frame PR 5, README 10): the contextHash (blocks 1-5
    + the generation prompt) and the scriptHash (block 6) a line of the line context was written under. The review and
    the reading compare the context they rebuild with the first (CONTEXT_MISMATCH) and the script with the second
    (「대본 바뀜」). Additive; NULL for every other candidate. A queue from before the columns gets them filled from its
    stored v10 run packets (the same hash functions linegen uses), once."""
    have = _columns(conn, 'candidate')
    if all(c in have for c in HASH_COLS):
        return
    from . import linegen
    with transaction(conn):
        for c in HASH_COLS:
            if c not in have:
                conn.execute(f'ALTER TABLE candidate ADD COLUMN {c} TEXT')
        for run in conn.execute("SELECT run_id, packet_json, prompt_template_sha256 FROM agent_run WHERE "
                                "prompt_template_id=? AND format_status='ok'", (linegen.PROMPT_ID,)).fetchall():
            blocks = json.loads(run['packet_json'])
            conn.execute('UPDATE candidate SET context_hash=?, script_hash=? WHERE run_id=?',
                         (linegen.context_hash(blocks, run['prompt_template_sha256']), linegen.script_hash(blocks),
                          run['run_id']))


def ensure_relation_read(conn):
    """agent_run.relation_read (generation frame PR 4, F151): the relationRead line of a heroine x event run. Additive:
    older rows read NULL, older writers never name the column."""
    if 'relation_read' in _columns(conn, 'agent_run'):
        return
    conn.execute("ALTER TABLE agent_run ADD COLUMN relation_read TEXT CHECK (relation_read IS NULL OR "
                 "(length(trim(relation_read)) > 0 AND instr(relation_read, char(10)) = 0))")


def _v4_block():
    """(table DDL, trigger + index DDL) of the v4 candidate, cut from agent_schema.sql (one copy of the DDL)."""
    text = AGENT_SCHEMA.read_text(encoding='utf-8')
    block = text[text.index('-- BEGIN candidate v4'):text.index('-- END candidate v4')]
    table = block[block.index('CREATE TABLE candidate ('):]
    table, rest = table.split('\n);\n', 1)
    return table + '\n);\n', rest


def upgrade_v4(conn, path):
    """Schema v3 -> v4 (generation-frame PR 2, 2026-11-30): rebuild `candidate` with slot_id and variant_key, the
    unit kinds beat_line / entry_line / aside, and the reaction-only columns relaxed for the other kinds.

    SQLite cannot change a CHECK or NOT NULL in place, so the table is rebuilt: a copy of the file goes to
    <agent.db>.v3.bak first, every row keeps its candidate_id (gate, graph and review rows point at it), a reaction's
    slot_id is its option_id and its variant key is '' (or `stage=N` when the row has a stage). Rows, the run and log
    tables and every other table are kept; foreign keys and integrity are checked before the version moves to 4.
    A failure before the commit changes nothing; a failure after it restores the backup."""
    if 'variant_key' in _columns(conn, 'candidate'):
        return
    path = pathlib.Path(path)
    bak = path.with_name(path.name + '.v3.bak')
    if bak.exists():
        _close_and_i007(conn, 3)
    quick = conn.execute('PRAGMA quick_check').fetchone()
    if quick is None or quick[0] != 'ok':
        _close_and_i007(conn, 3)
    shutil.copy2(path, bak)
    old_cols = _columns(conn, 'candidate')
    before = conn.execute('SELECT count(*) FROM candidate').fetchone()[0]
    table_sql, rest_sql = _v4_block()
    copied = [c for c in old_cols if c not in ('slot_id', 'variant_key', 'unit_kind')]
    unit = 'coalesce(unit_kind, \'reaction\')' if 'unit_kind' in old_cols else "'reaction'"
    insert = (f'INSERT INTO candidate_v4 ({", ".join(copied)}, unit_kind, slot_id, variant_key) '
              f'SELECT {", ".join(copied)}, {unit}, option_id, '
              "CASE WHEN stage IS NULL THEN '' ELSE 'stage=' || stage END FROM candidate")
    conn.execute('PRAGMA foreign_keys=OFF')
    committed = False
    try:
        conn.execute('BEGIN IMMEDIATE')
        try:
            conn.execute(table_sql.replace('CREATE TABLE candidate (', 'CREATE TABLE candidate_v4 (', 1))
            conn.execute(insert)
            conn.execute('DROP TABLE candidate')
            conn.execute('ALTER TABLE candidate_v4 RENAME TO candidate')
            for statement in _statements(rest_sql):
                conn.execute(statement)
            conn.execute(f'PRAGMA user_version={SCHEMA_VERSION}')
            conn.commit()
            committed = True
        except Exception:
            conn.rollback()
            raise
        conn.execute('PRAGMA foreign_keys=ON')
        fk = conn.execute('PRAGMA foreign_key_check').fetchall()
        if fk:
            raise sqlite3.IntegrityError(f'foreign_key_check {fk[:5]}')
        integrity = conn.execute('PRAGMA integrity_check').fetchone()
        if integrity is None or integrity[0] != 'ok':
            raise sqlite3.IntegrityError('integrity_check failed')
        if conn.execute('SELECT count(*) FROM candidate').fetchone()[0] != before:
            raise sqlite3.IntegrityError('candidate row count changed')
    except Exception:
        conn.execute('PRAGMA foreign_keys=ON')
        if committed:
            try:
                conn.close()
            except Exception:
                pass
            shutil.copy2(bak, path)
        else:
            bak.unlink(missing_ok=True)
        raise


def _statements(sql):
    """Split trigger and index DDL into statements (a trigger body ends with `END;`)."""
    out, current = [], []
    for line in sql.splitlines():
        if line.startswith('--') or not line.strip():
            continue
        current.append(line)
        joined = '\n'.join(current)
        in_trigger = joined.lstrip().upper().startswith('CREATE TRIGGER')
        if (in_trigger and joined.rstrip().upper().endswith('END;')) or (not in_trigger and joined.rstrip().endswith(';')):
            out.append(joined)
            current = []
    if current:
        raise ValueError('unterminated statement in agent_schema.sql candidate block')
    return out


def ensure_unit_kind(conn):
    """Body units (line graph PR, 2026-11-29): a candidate is one unit of text, and today every unit is a heroine
    `reaction`. The column names the unit kind so narration, option text and conclusions can join the same queue
    later without a rebuild. Additive: existing rows read 'reaction', the two slot indexes keep their meaning for
    them (the kind is added to the key, and every row has the same kind). Nothing else about a kind other than
    `reaction` is built here: those kinds will relax option_id / cast_id with their own migration."""
    if 'unit_kind' in _columns(conn, 'candidate'):
        return
    kinds = ','.join(f"'{k}'" for k in UNIT_KINDS)
    with transaction(conn):
        conn.execute(f"ALTER TABLE candidate ADD COLUMN unit_kind TEXT NOT NULL DEFAULT 'reaction' "
                     f"CHECK (unit_kind IN ({kinds}))")
        conn.execute('DROP INDEX IF EXISTS candidate_run_slot')
        conn.execute('CREATE UNIQUE INDEX candidate_run_slot '
                     'ON candidate(run_id, unit_kind, beat_id, option_id, cast_id, coalesce(stage, -1))')
        conn.execute('DROP INDEX IF EXISTS candidate_one_approved_per_slot')
        conn.execute("CREATE UNIQUE INDEX candidate_one_approved_per_slot "
                     "ON candidate(unit_kind, event_id, beat_id, option_id, cast_id, coalesce(stage, -1)) "
                     "WHERE review_status = 'approved'")


def _open_agent_db(path):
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
    if 'lines_json' in cols:
        # v3 until open_agent_db rebuilds the candidate table (upgrade_v4); a queue that already has the v4 columns is
        # v4 even if an older checkout reset the version number.
        target = SCHEMA_VERSION if 'variant_key' in cols else 3
        if ver != target:
            conn.execute(f'PRAGMA user_version={target}')
        return conn
    if _logical_v1(ver, cols):
        _upgrade_v1(conn, path, ver)
        try:
            conn.close()
        except Exception:
            pass
        conn = sqlite3.connect(str(path))
        conn.row_factory = sqlite3.Row
        conn.isolation_level = None
        conn.execute('PRAGMA foreign_keys=ON')
        conn.execute('PRAGMA busy_timeout=5000')
        ver = conn.execute('PRAGMA user_version').fetchone()[0]
        cols = _columns(conn, 'candidate')
    if 'line_draft' in cols or ver == 2:
        _upgrade_v2(conn, path, 2 if ver == 2 else ver)
        try:
            conn.close()
        except Exception:
            pass
        conn = sqlite3.connect(str(path))
        conn.row_factory = sqlite3.Row
        conn.isolation_level = None
        conn.execute('PRAGMA foreign_keys=ON')
        conn.execute('PRAGMA busy_timeout=5000')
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
    """Insert one cell. The variant key and the stage column mirror each other (a caller may give either); a
    reaction's slot is its option."""
    from . import variants
    row = dict(row)
    row.setdefault('unit_kind', 'reaction')
    axes = variants.parse(row.get('variant_key') or variants.DEFAULT)
    if row.get('stage') is not None and axes.get('stage', row['stage']) != row['stage']:
        raise AgentqError('V001', f'stage {row["stage"]} differs from variant key {row.get("variant_key")!r}')
    if row.get('stage') is not None:
        axes['stage'] = row['stage']
    row['variant_key'] = variants.key(axes)
    row['stage'] = axes.get('stage')
    if row.get('slot_id') is None and row['unit_kind'] in ('reaction', 'option_text'):
        row['slot_id'] = row.get('option_id')
    for column, default in (('other_heroine_json', '[]'), ('voice_findings_json', '{}')):
        if row.get(column) is None:
            row[column] = default
    cols = CANDIDATE_COLS + [c for c in HASH_COLS if row.get(c) is not None]   # a line-context cell's hashes
    conn.execute(f'INSERT INTO candidate ({",".join(cols)}) VALUES ({",".join("?" * len(cols))})',
                 [row.get(c) for c in cols])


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

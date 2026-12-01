"""Crash-safe approval jobs (DB-06, minimal): one job record per approval that writes git-tracked files.

Order of one approval that writes files:
  1. stage every new file's bytes and validate them (nothing in git changed yet);
  2. `begin`: copy the current bytes of every file the job will touch into <jobs>/<job_id>/before/, write
     manifest.json (path, existed, before sha256, after sha256), insert `approval_job` (state 'started'), commit;
  3. `apply`: replace each file atomically (temp file + os.replace), then state 'files_written';
  4. the queue transaction that approves the candidates also sets the job to 'done' (`finish`), so the queue
     commit and the job's end are one SQLite commit.

A crash before step 4 leaves a job in 'started' or 'files_written' and the queue unchanged (the queue commit is
the last step). `recover` (run at the start of every approve/revert --write-seed and by `review recover`) rolls
such a job back: each file whose bytes equal the job's after-hash is restored to its before-bytes; a file already
at its before-hash is left alone; any other bytes mean someone edited it after the crash, so recovery stops with
J002 and changes nothing more (manual repair). Rollback rather than resume: the queue never approved, so
restoring the before-bytes makes files and queue agree again without re-running any step.
"""
import json, os, pathlib, uuid
from .hashing import AgentqError, sha256_bytes, utc_now

JOB_DDL = """
CREATE TABLE IF NOT EXISTS approval_job (
  job_id        TEXT PRIMARY KEY,
  kind          TEXT NOT NULL CHECK (kind IN ('scene_lines','scene_draft','manuscript_promote','card_promote')),
  candidate_ids TEXT NOT NULL CHECK (json_valid(candidate_ids)),
  state         TEXT NOT NULL CHECK (state IN ('started','files_written','done','rolled_back')),
  manifest_path TEXT NOT NULL,
  created_at    TEXT NOT NULL,
  updated_at    TEXT NOT NULL
);
"""
OPEN_STATES = ('started', 'files_written')


def ensure_table(conn):
    row = conn.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='approval_job'").fetchone()
    if row is not None and 'card_promote' not in row[0]:
        # Widen the kind CHECK (review gate PR 2026-11-28: manuscript_promote; generation-frame PR 2 2026-11-30:
        # card_promote). SQLite cannot alter a CHECK, so the table is rebuilt with every row. The new table is built
        # under a temporary name and renamed onto the old one: renaming the old table away would make SQLite rewrite
        # graph_run's REFERENCES approval_job to the temporary name.
        conn.execute('PRAGMA foreign_keys=OFF')
        try:
            conn.execute('BEGIN IMMEDIATE')
            try:
                conn.execute(JOB_DDL.replace('IF NOT EXISTS approval_job', 'approval_job_new'))
                conn.execute('INSERT INTO approval_job_new SELECT * FROM approval_job')
                conn.execute('DROP TABLE approval_job')
                conn.execute('ALTER TABLE approval_job_new RENAME TO approval_job')
                conn.commit()
            except Exception:
                conn.rollback()
                raise
        finally:
            conn.execute('PRAGMA foreign_keys=ON')
        return
    conn.executescript(JOB_DDL)


def jobs_root(agent_db):
    return pathlib.Path(agent_db).resolve().parent / 'jobs'


def _sha(data):
    return None if data is None else sha256_bytes(data)


def _read(path):
    path = pathlib.Path(path)
    return path.read_bytes() if path.exists() else None


def _write_fsync(path, data):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name('.' + path.name + '.job.tmp')
    with open(tmp, 'wb') as fh:
        fh.write(data)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)


def _set_state(conn, job_id, state):
    conn.execute('BEGIN IMMEDIATE')
    try:
        conn.execute('UPDATE approval_job SET state=?, updated_at=? WHERE job_id=?', (state, utc_now(), job_id))
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def begin(conn, agent_db, kind, candidate_ids, after):
    """after: {absolute path: new bytes or None (delete)}. Returns the job dict."""
    ensure_table(conn)
    job_id = str(uuid.uuid4())
    root = jobs_root(agent_db) / job_id
    (root / 'before').mkdir(parents=True)
    entries = []
    for n, (path, new) in enumerate(sorted(after.items(), key=lambda kv: str(kv[0]))):
        old = _read(path)
        backup = None
        if old is not None:
            backup = f'before/{n}'
            _write_fsync(root / backup, old)
        entries.append({'path': str(pathlib.Path(path).resolve()), 'existed': old is not None, 'backup': backup,
                        'beforeSha256': _sha(old), 'afterSha256': _sha(new)})
    manifest = {'jobID': job_id, 'kind': kind, 'candidateIDs': list(candidate_ids), 'files': entries}
    _write_fsync(root / 'manifest.json', (json.dumps(manifest, ensure_ascii=False, indent=1) + '\n').encode('utf-8'))
    now = utc_now()
    conn.execute('BEGIN IMMEDIATE')
    try:
        conn.execute('INSERT INTO approval_job VALUES (?,?,?,?,?,?,?)',
                     (job_id, kind, json.dumps(list(candidate_ids)), 'started', str(root / 'manifest.json'), now, now))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return {'jobID': job_id, 'manifest': manifest, 'after': after}


def apply(conn, job, inject_fail=None):
    replaced = 0
    for path, new in sorted(job['after'].items(), key=lambda kv: str(kv[0])):
        if new is None:
            pathlib.Path(path).unlink(missing_ok=True)
        else:
            _write_fsync(path, new)
        replaced += 1
        if inject_fail == 'job_after_first_file' and replaced == 1:
            raise AgentqError('J900', 'injected crash after first job file')
    _set_state(conn, job['jobID'], 'files_written')


def finish(conn, job_id):
    """Call inside the queue transaction that approves the candidates."""
    conn.execute("UPDATE approval_job SET state='done', updated_at=? WHERE job_id=?", (utc_now(), job_id))


def open_jobs(conn):
    ensure_table(conn)
    return list(conn.execute(
        "SELECT * FROM approval_job WHERE state IN ('started','files_written') ORDER BY created_at, job_id"))


def recover(conn):
    """Roll back every open job. Returns the list of rolled-back job IDs."""
    done = []
    for job in open_jobs(conn):
        manifest_path = pathlib.Path(job['manifest_path'])
        try:
            manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
        except (OSError, json.JSONDecodeError) as e:
            raise AgentqError('J001', f'job {job["job_id"]} manifest unreadable; manual repair: {e}') from e
        plan = []
        for entry in manifest['files']:
            cur = _sha(_read(entry['path']))
            if cur == entry['beforeSha256']:
                continue
            if cur != entry['afterSha256']:
                raise AgentqError('J002', f'job {job["job_id"]}: {entry["path"]} changed outside the job; manual repair')
            plan.append(entry)
        for entry in plan:
            if entry['existed']:
                _write_fsync(entry['path'], (manifest_path.parent / entry['backup']).read_bytes())
            else:
                pathlib.Path(entry['path']).unlink(missing_ok=True)
        _set_state(conn, job['job_id'], 'rolled_back')
        done.append(job['job_id'])
    return done

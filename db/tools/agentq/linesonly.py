"""DB-03 lines-only approval for scene-fill events (template/common events built by `seed-scenes`).

The rows of those events are owned by `eventsys seed-scenes` (one writer per row). An approved agent line is
therefore never written into db/seed by agentq. agentq writes only the approved-override source
(docs/design/scene-fill/lines/agent-approved.jsonl, one row per event x beat x option x cast; agentq is its only
writer), then runs `seed-scenes` on a staged copy of the seed, validates it, and replaces the changed seed files
under a crash-safe job (jobs.py, DB-06). No score rows: the score is the rule value seed-scenes already writes.

Replace-or-add (applied inside seed-scenes): the heroine's first authored reaction line for the option is
replaced in place (same line ID, seq, presence condition, beat_id), otherwise the line is added after the
authored reactions with the same presence guard. A newer approval of the same slot replaces the override row
(the old candidate is superseded in the queue by the same transaction).
"""
import json, pathlib, shutil, tempfile
from .hashing import AgentqError, canonical, sha256_bytes
from . import contracts, jobs, store

OVERRIDE_KEYS = ('eventID', 'beatID', 'optionID', 'castID', 'stage', 'speakerID', 'baseTier', 'lines',
                 'emotionTag', 'candidateID', 'runID', 'inputHash', 'approvedAt')


def scene_seed():
    return contracts.eventsys_module('scene_seed')


def is_lines_only(event_id):
    return bool(scene_seed().owned_event(event_id))


def default_overrides_path():
    return scene_seed().OVERRIDES


def load_rows(path):
    path = pathlib.Path(path)
    if not path.exists():
        return []
    rows = []
    for n, raw in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
        if raw.strip():
            row = json.loads(raw)
            if set(row) != set(OVERRIDE_KEYS):
                raise AgentqError('R020', f'{path.name}:{n}: override keys differ from the contract')
            rows.append(row)
    return rows


def dump_rows(rows):
    ordered = sorted(rows, key=lambda r: (r['eventID'], r['beatID'], r['optionID'], r['castID'],
                                          -1 if r['stage'] is None else r['stage']))
    return ''.join(canonical(r) + '\n' for r in ordered)


def _slot(r):
    return (r['eventID'], r['beatID'], r['optionID'], r['castID'], r['stage'])


def override_row(cand, run_row, speaker_id, approved_at, lines):
    from . import packet as packetmod
    pkt = packetmod.beat_packet(json.loads(run_row['packet_json']), cand['beat_id'])   # a batch run holds one per beat
    tiers = pkt.get('speechTiers') or []
    if not tiers or set(lines) != set(tiers) or any(not isinstance(lines[t], str) or not lines[t].strip() for t in tiers):
        raise AgentqError('R002', f'approval refused for candidate {cand["candidate_id"]}: lines differ from packet tiers')
    return {'eventID': cand['event_id'], 'beatID': cand['beat_id'], 'optionID': cand['option_id'],
            'castID': cand['cast_id'], 'stage': cand['stage'], 'speakerID': speaker_id, 'baseTier': tiers[0],
            'lines': {t: lines[t] for t in tiers}, 'emotionTag': cand['emotion_tag'],
            'candidateID': cand['candidate_id'], 'runID': cand['run_id'], 'inputHash': run_row['input_hash'],
            'approvedAt': approved_at}


def plan_overrides(path, candidates, run_by_id, speakers, approved_at, effective_lines):
    rows = load_rows(path)
    by_slot = {_slot(r): r for r in rows}
    for cand in candidates:
        if cand['stage'] is not None:
            raise AgentqError('R012', f'approval refused for candidate {cand["candidate_id"]}: '
                                      'stage-split reactions have no scene seed slot yet (DB-03)')
        new = override_row(cand, run_by_id[cand['run_id']], speakers[cand['cast_id']], approved_at,
                           effective_lines(cand))
        old = by_slot.get(_slot(new))
        if old is not None and old['candidateID'] == cand['candidate_id']:
            new['approvedAt'] = old['approvedAt']   # idempotent re-write keeps the first approval time
        by_slot[_slot(new)] = new
    return list(by_slot.values())


def stage(seed_dir, overrides_path, override_rows, lines_dir=None, lines_changes=None):
    """Run seed-scenes on a staged copy; return {absolute path: new bytes} for every file that changes.

    lines_changes: {lines file name: new bytes} (manuscript review gate promotion), staged in a copy of
    `lines_dir` (default: the repository manuscript) so seed-scenes builds from the promoted manuscript."""
    seed_dir = pathlib.Path(seed_dir).resolve()
    overrides_path = pathlib.Path(overrides_path).resolve()
    lines_dir = pathlib.Path(lines_dir).resolve() if lines_dir else pathlib.Path(scene_seed().SCENE_DIR / 'lines')
    work = pathlib.Path(tempfile.mkdtemp(prefix='agentq-lines-', dir=str(seed_dir.parent)))
    try:
        staged_seed = work / 'seed'
        shutil.copytree(seed_dir, staged_seed)
        staged_ov = work / overrides_path.name
        ov_bytes = dump_rows(override_rows).encode('utf-8')
        staged_ov.write_bytes(ov_bytes)
        staged_lines = None
        if lines_changes:
            staged_lines = work / 'lines'
            shutil.copytree(lines_dir, staged_lines)
            for name, data in lines_changes.items():
                (staged_lines / name).write_bytes(data)
        try:
            scene_seed().build(seed_dir=staged_seed, overrides_path=staged_ov, lines_dir=staged_lines or lines_dir)
        except ValueError as e:
            raise AgentqError('R002', f'approval refused: seed-scenes refused the approved lines: {e}') from e
        _validate(staged_seed)
        after = {}
        old_ov = overrides_path.read_bytes() if overrides_path.exists() else None
        if old_ov != ov_bytes:
            after[overrides_path] = ov_bytes
        for name, data in (lines_changes or {}).items():
            if (lines_dir / name).read_bytes() != data:
                after[lines_dir / name] = data
        names = {p.name for p in seed_dir.glob('*.jsonl')} | {p.name for p in staged_seed.glob('*.jsonl')}
        for name in sorted(names):
            new = (staged_seed / name).read_bytes() if (staged_seed / name).exists() else None
            old = (seed_dir / name).read_bytes() if (seed_dir / name).exists() else None
            if new != old:
                after[seed_dir / name] = new
        rows = _staged_rows(staged_seed)
        return after, rows
    finally:
        shutil.rmtree(work, ignore_errors=True)


def _validate(seed_dir):
    from .seedwrite import yeardb
    conn = yeardb.new_db()
    try:
        yeardb.load_seed(conn, seed_dir)
        yeardb.check_rules(conn)
    except (yeardb.ExportError, yeardb.CliError) as e:
        raise AgentqError('R002', f'approval refused: seed validation failed: {e}') from e
    finally:
        conn.close()


def _staged_rows(seed_dir):
    def load(name):
        path = pathlib.Path(seed_dir) / (name + '.jsonl')
        return [json.loads(l) for l in path.read_text(encoding='utf-8').splitlines() if l.strip()] if path.exists() else []
    return {'event_line': {r['line_id']: r for r in load('event_line')},
            'line_variant': {(r['line_id'], r['speech_tier']): r for r in load('line_variant')},
            'content_provenance': load('content_provenance')}


def preview_rows(override_rows, staged, candidate_ids):
    """SEED_PREVIEW rows: the override rows and the seed rows seed-scenes would write for these candidates."""
    ids = set(candidate_ids)
    out = [dict({'table': 'agent-approved.jsonl'}, **r) for r in override_rows if r['candidateID'] in ids]
    for p in staged['content_provenance']:
        if p['candidate_id'] not in ids:
            continue
        key = json.loads(p['seed_row_key'])
        row = staged['event_line'].get(key['line_id']) if p['seed_table'] == 'event_line' else \
            staged['line_variant'].get((key['line_id'], key.get('speech_tier')))
        out.append(dict({'table': p['seed_table']}, **(row or {})))
        out.append(dict({'table': 'content_provenance'}, **p))
    return sorted(out, key=lambda r: (r['table'], canonical(r)))


def apply(ctx, conn, after, candidate_ids, commit):
    """Job-guarded file replacement, then `commit(conn)` inside the queue transaction that ends the job."""
    job = jobs.begin(conn, ctx.agent_db, 'scene_lines', candidate_ids, after)
    jobs.apply(conn, job, inject_fail=ctx.inject_fail)
    if ctx.inject_fail == 'job_before_queue_commit':
        raise AgentqError('J900', 'injected crash before the queue commit')
    with store.transaction(conn):
        commit(conn)
        jobs.finish(conn, job['jobID'])
    return job['jobID']


def verify(conn, seed_dir, overrides_path, effective_lines, promoted=None):
    """MISMATCH lines for the lines-only path: override rows vs queue, and seed provenance vs override rows.

    promoted: {candidateID: override-shaped row} of manuscript-promoted lines (gate.promoted_rows); they own
    their seed provenance like override rows, and a slot may not be in both."""
    out = []
    rows = load_rows(overrides_path)
    promoted = promoted or {}
    held = {(r['eventID'], r['beatID'], r['optionID'], r['castID'], r['stage']) for r in rows}
    for cid, prow in sorted(promoted.items()):
        if (prow['eventID'], prow['beatID'], prow['optionID'], prow['castID'], prow['stage']) in held:
            out.append(f'MISMATCH slot_twice {cid} (promoted in the manuscript and still in the override source)')
    by_cand = {}
    for r in rows:
        by_cand[r['candidateID']] = r
        cand = store.get_candidate(conn, r['candidateID'])
        if cand is None:
            out.append(f'MISMATCH unknown_candidate override {r["optionID"]} {r["castID"]}')
            continue
        if cand['review_status'] != 'approved':
            out.append(f'MISMATCH not_approved {cand["candidate_id"]}')
        run = conn.execute('SELECT input_hash FROM agent_run WHERE run_id=?', (cand['run_id'],)).fetchone()
        if run is None or r['runID'] != cand['run_id'] or run['input_hash'] != r['inputHash']:
            out.append(f'MISMATCH run_id {cand["candidate_id"]}')
        if r['lines'] != effective_lines(cand) or r['emotionTag'] != cand['emotion_tag']:
            out.append(f'MISMATCH override_bytes {cand["candidate_id"]}')
        if (r['eventID'], r['beatID'], r['optionID'], r['castID'], r['stage']) != \
                (cand['event_id'], cand['beat_id'], cand['option_id'], cand['cast_id'], cand['stage']):
            out.append(f'MISMATCH override_slot {cand["candidate_id"]}')
    seed_dir = pathlib.Path(seed_dir)
    staged = _staged_rows(seed_dir)
    seeded = set()
    for p in staged['content_provenance']:
        key = json.loads(p['seed_row_key'])
        if not scene_seed()._owned_line(key.get('line_id')):
            continue
        cid = p['candidate_id']
        seeded.add(cid)
        r = by_cand.get(cid) or promoted.get(cid)
        if r is None:
            out.append(f'MISMATCH seed_without_override {cid}')
            continue
        if p['seed_table'] == 'event_line':
            line = staged['event_line'].get(key['line_id'])
            if line is None or line['text'] != r['lines'][r['baseTier']] or line['base_tier'] != r['baseTier'] \
                    or line['emotion_tag'] != r['emotionTag']:
                out.append(f'MISMATCH seed_bytes event_line {p["seed_row_key"]}')
        elif p['seed_table'] == 'line_variant':
            var = staged['line_variant'].get((key['line_id'], key.get('speech_tier')))
            if var is None or var['text'] != r['lines'].get(key.get('speech_tier')):
                out.append(f'MISMATCH seed_bytes line_variant {p["seed_row_key"]}')
        if p['run_id'] != r['runID'] or p['input_hash'] != r['inputHash']:
            out.append(f'MISMATCH input_hash {cid}')
    for cid in sorted((set(by_cand) | set(promoted)) - seeded):
        out.append(f'MISMATCH not_seeded {cid} (run seed-scenes)')
    for job in jobs.open_jobs(conn):
        out.append(f'MISMATCH open_job {job["job_id"]} (run review recover)')
    return out


def file_sha(path):
    path = pathlib.Path(path)
    return sha256_bytes(path.read_bytes()) if path.exists() else None

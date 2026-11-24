"""Review commands: list/show/approve/reject/edit/propose-trap/export/verify."""
import fcntl, json, pathlib, sys
from contextlib import contextmanager
from .hashing import AgentqError, canonical, utc_now
from . import contracts, store
from .seedwrite import (
    SEED_WARNING, effective_line, is_repo_seed, refuse_repo_authority, verify as verify_seed,
    would_write_rows, write_seed,
)

LIST_HEADER = 'ID\tSTATUS\tEVENT\tBEAT\tOPTION\tCAST\tVOICE\tSCORE\tAGENT\tRULE\tTRAP'
STATUSES = {'pending', 'approved', 'rejected', 'superseded'}


@contextmanager
def process_lock(agent_db):
    path = pathlib.Path(agent_db).resolve()
    lock_path = path.with_name(path.name + '.lock')
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    fh = open(lock_path, 'a+')
    try:
        fcntl.flock(fh, fcntl.LOCK_EX)
        yield
    finally:
        fcntl.flock(fh, fcntl.LOCK_UN)
        fh.close()


def _dash(v):
    return '-' if v is None else str(v)


def _effective_voice(row):
    return row['edited_voice_status'] if row['edited_text'] is not None else row['voice_status']


def cmd_list(ctx, status=None, event=None, beat=None, cast=None):
    if status is not None and status not in STATUSES:
        raise AgentqError('R005', f'invalid status filter: {status}')
    conn = store.open_agent_db(ctx.agent_db)
    try:
        sql = 'SELECT * FROM candidate WHERE 1=1'
        args = []
        if status is not None:
            sql += ' AND review_status=?'; args.append(status)
        if event is not None:
            sql += ' AND event_id=?'; args.append(event)
        if beat is not None:
            sql += ' AND beat_id=?'; args.append(beat)
        if cast is not None:
            sql += ' AND cast_id=?'; args.append(cast)
        sql += ' ORDER BY candidate_id ASC'
        print(LIST_HEADER)
        for r in conn.execute(sql, args):
            print('\t'.join([
                str(r['candidate_id']), r['review_status'], r['event_id'], r['beat_id'], r['option_id'],
                r['cast_id'], r['voice_status'], r['score_status'], str(r['agent_delta']),
                _dash(r['rule_delta']), _dash(r['rule_trap_id']),
            ]))
        return 0
    finally:
        conn.close()


def cmd_show(ctx, candidate_id):
    conn = store.open_agent_db(ctx.agent_db)
    try:
        row = store.require_candidate(conn, candidate_id)
        run = conn.execute('SELECT * FROM agent_run WHERE run_id=?', (row['run_id'],)).fetchone()
        packet = json.loads(run['packet_json']) if run is not None else {}
        option_text = ''
        for o in packet.get('options') or []:
            if o.get('optionID') == row['option_id']:
                option_text = o.get('text') or ''
                break
        findings = row['voice_findings_json']
        try:
            findings = canonical(json.loads(findings))
        except Exception:
            findings = canonical([])
        rationale = row['rationale_json']
        try:
            rationale = canonical(json.loads(rationale))
        except Exception:
            rationale = canonical([])
        print(f'ID: {row["candidate_id"]}')
        print(f'Run: {row["run_id"]}')
        print(f'Status: {row["review_status"]}')
        print(f'Slot: {row["event_id"]} / {row["beat_id"]} / {row["option_id"]} / {row["cast_id"]}')
        print(f'Situation: {packet.get("situation", "")}')
        print(f'Option: {option_text}')
        print(f'Line: {effective_line(row)}')
        print(f'Voice: {_effective_voice(row)}')
        print(f'Voice findings: {findings}')
        print(f'Score: agent={row["agent_delta"]} rule={_dash(row["rule_delta"])} status={row["score_status"]}')
        print(f'Trap: {_dash(row["rule_trap_id"])}')
        print(f'Rationale: {rationale}')
        return 0
    finally:
        conn.close()


def _approval_reason(row):
    status = row['review_status']
    if status in ('rejected', 'superseded'):
        return f'status is {status}'
    if status not in ('pending', 'approved'):
        return f'status is {status}'
    if row['rule_delta'] is None:
        return 'rule delta is missing'
    voice = _effective_voice(row)
    if voice == 'fail' or voice is None:
        return 'effective voice is fail'
    if voice not in ('pass', 'warn'):
        return f'effective voice is {voice}'
    return None


def _slot(row):
    return (row['event_id'], row['beat_id'], row['option_id'], row['cast_id'])


def _clean_ids(conn, event, beat):
    sql = ("SELECT * FROM candidate WHERE review_status='pending' AND voice_status='pass' "
           "AND score_status='match' AND event_id=?")
    args = [event]
    if beat is not None:
        sql += ' AND beat_id=?'; args.append(beat)
    sql += ' ORDER BY candidate_id ASC'
    rows = list(conn.execute(sql, args))
    best = {}
    for r in rows:
        best[_slot(r)] = r['candidate_id']  # greatest id wins because we iterate ASC
    return sorted(best.values())


def _print_seed_preview(rows):
    for r in rows:
        print('SEED_PREVIEW ' + canonical(r))


def cmd_approve(ctx, ids, write_seed_flag=False, clean=False, event=None, beat=None):
    if clean:
        if ids:
            raise AgentqError('R002', 'approval refused: --clean does not take candidate IDs')
        if not event:
            raise AgentqError('R002', 'approval refused: --clean requires --event')
    else:
        if not ids:
            raise AgentqError('R002', 'approval refused: no candidate IDs')
    if write_seed_flag:
        print(SEED_WARNING, end='', file=sys.stderr)
        refuse_repo_authority(ctx.seed_dir)

    with process_lock(ctx.agent_db):
        conn = store.open_agent_db(ctx.agent_db)
        try:
            if write_seed_flag:
                mismatches = verify_seed(conn, ctx.seed_dir)
                if mismatches:
                    raise AgentqError('R003', 'provenance and queue disagree; run review verify')
            if clean:
                ids = _clean_ids(conn, event, beat)
            ids = sorted(set(int(i) for i in ids))
            rows = []
            for i in ids:
                row = store.get_candidate(conn, i)
                if row is None:
                    raise AgentqError('R002', f'approval refused for candidate {i}: candidate not found')
                reason = _approval_reason(row)
                if reason:
                    raise AgentqError('R002', f'approval refused for candidate {i}: {reason}')
                rows.append(row)
            slots = [_slot(r) for r in rows]
            if len(slots) != len(set(slots)):
                raise AgentqError('R002', 'approval refused: selected candidates share a slot')

            at = utc_now()
            # Build the post-approval candidate dicts for seed planning (approved_delta = rule_delta).
            planned = []
            for r in rows:
                d = dict(r)
                d['approved_delta'] = r['rule_delta']
                planned.append(d)
            run_by_id = {}
            for r in planned:
                if r['run_id'] not in run_by_id:
                    run_by_id[r['run_id']] = dict(conn.execute(
                        'SELECT * FROM agent_run WHERE run_id=?', (r['run_id'],)
                    ).fetchone())

            seed_rows = []
            if planned:
                try:
                    seed_rows = would_write_rows(ctx.seed_dir, planned, run_by_id, at)
                except AgentqError:
                    if write_seed_flag:
                        raise
                    seed_rows = []

            if write_seed_flag and planned:
                try:
                    write_seed(ctx.seed_dir, planned, run_by_id, at, inject_fail=ctx.inject_fail)
                except AgentqError:
                    raise
                except Exception as e:
                    raise AgentqError('R002', f'approval refused: seed write failed: {e}') from e

            with store.transaction(conn):
                # Re-read and re-check the same IDs inside the transaction.
                fresh = []
                for i in ids:
                    row = store.get_candidate(conn, i)
                    if row is None:
                        raise AgentqError('R002', f'approval refused for candidate {i}: candidate not found')
                    reason = _approval_reason(row)
                    if reason:
                        raise AgentqError('R002', f'approval refused for candidate {i}: {reason}')
                    fresh.append(row)
                if len({_slot(r) for r in fresh}) != len(fresh):
                    raise AgentqError('R002', 'approval refused: selected candidates share a slot')
                for row in fresh:
                    if row['review_status'] == 'approved':
                        continue
                    occupants = conn.execute(
                        "SELECT * FROM candidate WHERE event_id=? AND beat_id=? AND option_id=? AND cast_id=? "
                        "AND review_status='approved' AND candidate_id<>?",
                        (row['event_id'], row['beat_id'], row['option_id'], row['cast_id'], row['candidate_id']),
                    ).fetchall()
                    for occ in occupants:
                        conn.execute(
                            "UPDATE candidate SET review_status='superseded' WHERE candidate_id=?",
                            (occ['candidate_id'],),
                        )
                        store.append_log(conn, occ['candidate_id'], 'supersede', ctx.actor, at, None)
                    conn.execute(
                        "UPDATE candidate SET review_status='approved', approved_delta=? WHERE candidate_id=?",
                        (row['rule_delta'], row['candidate_id']),
                    )
                    store.append_log(conn, row['candidate_id'], 'approve', ctx.actor, at, None)

            for i in ids:
                print(f'APPROVED {i}')
            if clean:
                print(f'APPROVED_COUNT {len(ids)}')
            if not write_seed_flag:
                _print_seed_preview(seed_rows)
            return 0
        finally:
            conn.close()


def cmd_reject(ctx, candidate_id, note):
    if not isinstance(note, str) or note.strip() == '':
        raise AgentqError('R007', 'note must be non-empty')
    conn = store.open_agent_db(ctx.agent_db)
    try:
        with store.transaction(conn):
            row = store.require_candidate(conn, candidate_id)
            if row['review_status'] not in ('pending', 'approved'):
                raise AgentqError('R002', f'cannot reject candidate {candidate_id}: status is {row["review_status"]}')
            conn.execute("UPDATE candidate SET review_status='rejected' WHERE candidate_id=?", (candidate_id,))
            store.append_log(conn, candidate_id, 'reject', ctx.actor, utc_now(), note)
        print(f'REJECTED {candidate_id}')
        return 0
    finally:
        conn.close()


def cmd_edit(ctx, candidate_id, text):
    if not isinstance(text, str) or text.strip() == '':
        raise AgentqError('R007', 'edited text is empty')
    conn = store.open_agent_db(ctx.agent_db)
    try:
        row = store.require_candidate(conn, candidate_id)
        run = conn.execute('SELECT * FROM agent_run WHERE run_id=?', (row['run_id'],)).fetchone()
        voice_fn = contracts.resolve_voice(ctx.voice_fn, ctx.voice_stub)
        status, _findings = contracts.call_voice(voice_fn, text, run['voice_profile_id'], run['voice_profile_version'])
        with store.transaction(conn):
            store.require_candidate(conn, candidate_id)
            conn.execute(
                'UPDATE candidate SET edited_text=?, edited_voice_status=? WHERE candidate_id=?',
                (text, status, candidate_id),
            )
            store.append_log(conn, candidate_id, 'edit', ctx.actor, utc_now(), None)
        print(f'EDITED {candidate_id} voice={status}')
        return 0
    finally:
        conn.close()


def cmd_propose_trap(ctx, candidate_id, note):
    if not isinstance(note, str) or note.strip() == '':
        raise AgentqError('R007', 'note must be non-empty')
    conn = store.open_agent_db(ctx.agent_db)
    try:
        with store.transaction(conn):
            store.require_candidate(conn, candidate_id)
            store.append_log(conn, candidate_id, 'propose_trap', ctx.actor, utc_now(), note)
        print(f'PROPOSED_TRAP {candidate_id}')
        return 0
    finally:
        conn.close()


def cmd_export_trap_proposals(ctx, out_file):
    conn = store.open_agent_db(ctx.agent_db)
    try:
        rows = list(conn.execute(
            "SELECT l.log_id, l.candidate_id, c.event_id, c.beat_id, c.option_id, c.cast_id, "
            "c.agent_delta, c.rule_delta, c.rule_trap_id, l.note, l.actor, l.at "
            "FROM review_log l JOIN candidate c ON c.candidate_id=l.candidate_id "
            "WHERE l.action='propose_trap' ORDER BY l.log_id"
        ))
        lines = []
        for r in rows:
            obj = {
                'logID': r['log_id'], 'candidateID': r['candidate_id'],
                'eventID': r['event_id'], 'beatID': r['beat_id'], 'optionID': r['option_id'],
                'castID': r['cast_id'], 'agentDelta': r['agent_delta'],
                'ruleDelta': r['rule_delta'], 'ruleTrapID': r['rule_trap_id'],
                'note': r['note'] or '', 'actor': r['actor'], 'at': r['at'],
            }
            lines.append(canonical(obj))
        text = ('\n'.join(lines) + ('\n' if lines else ''))
        pathlib.Path(out_file).parent.mkdir(parents=True, exist_ok=True)
        pathlib.Path(out_file).write_text(text, encoding='utf-8')
        print(f'EXPORTED {len(rows)} {out_file}')
        return 0
    finally:
        conn.close()


def cmd_verify(ctx):
    conn = store.open_agent_db(ctx.agent_db)
    try:
        mismatches = verify_seed(conn, ctx.seed_dir)
        if mismatches:
            for line in mismatches:
                print(line)
            return 1
        print('OK')
        return 0
    finally:
        conn.close()

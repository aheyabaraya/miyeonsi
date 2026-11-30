"""Review commands: list/show/approve/reject/edit/propose-trap/export/verify/stale/revert."""
import fcntl, json, os, pathlib, sys
from contextlib import contextmanager
from .hashing import AgentqError, canonical, utc_now
from . import contracts, jobs, linesonly, packet as packetmod, store
from .seedwrite import (
    SEED_WARNING, _cast_speaker, effective_line, effective_lines, is_repo_seed, refuse_repo_authority,
    verify as verify_legacy_seed, would_write_rows, write_seed,
)


def verify_seed(conn, seed_dir, overrides_path=None, lines_dir=None):
    """Both seed paths: legacy provenance rows (seedwrite) and scene-fill approved lines (linesonly, DB-03), plus
    the lines promoted into the manuscript by the review gate (gate.verify) and the line graph's run records."""
    out = verify_legacy_seed(conn, seed_dir)
    if overrides_path is not None:
        from . import gate
        gate_out, promoted = gate.verify(conn, lines_dir)
        out += gate_out
        out += linesonly.verify(conn, seed_dir, overrides_path, effective_lines, promoted)
    from . import graphdb
    out += graphdb.verify(conn)
    return out


def _recover(conn):
    for job_id in jobs.recover(conn):
        print(f'RECOVERED {job_id} rolled_back')

STALE_HEADER = 'ID\tEVENT\tBEAT\tOPTION\tCAST\tREASONS'
STALE_REASON_ORDER = ('persona', 'voice', 'prompt', 'host', 'provider', 'model', 'effort', 'range', 'rule')

LIST_HEADER = 'ID\tSTATUS\tEVENT\tBEAT\tOPTION\tCAST\tSTAGE\tFLOW\tTIERS\tVOICE\tSCORE\tAGENT\tRULE\tTRAP\tTAG\tTAG_STATUS'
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
    return row['edited_voice_status'] if row['edited_lines_json'] is not None else row['voice_status']


def _packet_from_run(run, beat_id=None):
    """The run's stored packet; with `beat_id`, the scene packet of that beat (a batch run holds one per beat)."""
    if run is None or not run['packet_json']:
        return {}
    try:
        obj = json.loads(run['packet_json'])
    except json.JSONDecodeError:
        return {}
    if not isinstance(obj, dict):
        return {}
    return packetmod.beat_packet(obj, beat_id) if beat_id is not None else obj


def _tier_cell(packet):
    tiers = packet.get('speechTiers')
    if not isinstance(tiers, list) or not tiers:
        return '-'
    return ','.join(str(t) for t in tiers)


def _load_content_emotions(ctx):
    conn = packetmod.open_content(ctx.content_db)
    try:
        return contracts.load_emotion_ids(conn), contracts.load_emotion_allowed(conn)
    finally:
        conn.close()


def _load_emotion_allowed(ctx):
    conn = packetmod.open_content(ctx.content_db)
    try:
        return contracts.load_emotion_allowed(conn)
    finally:
        conn.close()


def _current_rule_result(ctx, row, run, allowed_by_id):
    packet = _packet_from_run(run, row['beat_id'])
    contracts.packet_state(packet)
    rule_fn = contracts.resolve_rule(ctx.rule_fn)
    delta, trap = contracts.call_rule(
        rule_fn, row['option_id'], row['cast_id'], row['beat_id'], packet['state'],
    )
    if delta is None:
        raise AgentqError(
            'R304',
            f'approval refused: no current rule result for candidate {row["candidate_id"]}',
        )
    status = contracts.tag_status(row['emotion_tag'], delta, allowed_by_id)
    return delta, trap, status


def _rule_changed_line(row, stored, current):
    stored_delta, stored_trap, stored_tag = stored
    current_delta, current_trap, current_tag = current
    return (
        f'RULE_CHANGED {row["candidate_id"]} stored_delta={_dash(stored_delta)} '
        f'current_delta={_dash(current_delta)} stored_trap={_dash(stored_trap)} '
        f'current_trap={_dash(current_trap)} stored_tag={stored_tag} current_tag={current_tag}\n'
    )


def _rule_mismatch(stored, current):
    stored_delta, stored_trap, stored_tag = stored
    current_delta, current_trap, current_tag = current
    return (
        current_delta != stored_delta
        or current_trap != stored_trap
        or current_tag != stored_tag
        or current_tag != 'ok'
    )


def cmd_list(ctx, status=None, event=None, beat=None, cast=None):
    if status is not None and status not in STATUSES:
        raise AgentqError('R005', f'invalid status filter: {status}')
    conn = store.open_agent_db(ctx.agent_db)
    try:
        sql = (
            'SELECT c.*, r.packet_json AS run_packet_json FROM candidate c '
            'LEFT JOIN agent_run r ON r.run_id=c.run_id WHERE 1=1'
        )
        args = []
        if status is not None:
            sql += ' AND c.review_status=?'; args.append(status)
        if event is not None:
            sql += ' AND c.event_id=?'; args.append(event)
        if beat is not None:
            sql += ' AND c.beat_id=?'; args.append(beat)
        if cast is not None:
            sql += ' AND c.cast_id=?'; args.append(cast)
        sql += ' ORDER BY c.candidate_id ASC'
        print(LIST_HEADER)
        for r in conn.execute(sql, args):
            stage = '공통' if r['stage'] is None else str(r['stage'])
            packet = {}
            if r['run_packet_json']:
                try:
                    packet = packetmod.beat_packet(json.loads(r['run_packet_json']), r['beat_id'])
                except json.JSONDecodeError:
                    packet = {}
            print('\t'.join([
                str(r['candidate_id']), r['review_status'], r['event_id'], r['beat_id'], r['option_id'],
                r['cast_id'], stage, r['flow'], _tier_cell(packet), r['voice_status'], r['score_status'],
                str(r['agent_delta']), _dash(r['rule_delta']), _dash(r['rule_trap_id']),
                _dash(r['emotion_tag']), r['tag_status'],
            ]))
        return 0
    finally:
        conn.close()


def cmd_show(ctx, candidate_id):
    conn = store.open_agent_db(ctx.agent_db)
    try:
        row = store.require_candidate(conn, candidate_id)
        run = conn.execute('SELECT * FROM agent_run WHERE run_id=?', (row['run_id'],)).fetchone()
        packet = packetmod.beat_packet(json.loads(run['packet_json']), row['beat_id']) if run is not None else {}
        option_text = ''
        for o in packet.get('options') or []:
            if o.get('optionID') == row['option_id']:
                option_text = o.get('text') or ''
                break
        findings = row['voice_findings_json']
        try:
            findings = canonical(json.loads(findings))
        except Exception:
            findings = canonical({})
        rationale = row['rationale_json']
        try:
            rationale = canonical(json.loads(rationale))
        except Exception:
            rationale = canonical([])
        print(f'ID: {row["candidate_id"]}')
        print(f'Run: {row["run_id"]}')
        print(f'Status: {row["review_status"]}')
        print(f'Slot: {row["event_id"]} / {row["beat_id"]} / {row["option_id"]} / {row["cast_id"]}')
        print(f'Stage: {"common" if row["stage"] is None else row["stage"]}')
        print(f'Flow: {row["flow"]}')
        print(f'Situation: {packet.get("situation", "")}')
        print(f'Option: {option_text}')
        print(f'Lines: {canonical(effective_lines(row))}')
        print(f'Tiers: {_tier_cell(packet)}')
        print(f'Month: {_dash(packet.get("month"))}')
        rel = packet.get('relation')
        print(f'Relation: {rel if rel not in (None, "") else "-"}')
        stages = packet.get('affectionStage')
        if isinstance(stages, list) and stages:
            print('Affection stages: ' + ','.join(str(s) for s in stages))
        else:
            print('Affection stages: -')
        print(f'Voice: {_effective_voice(row)}')
        print(f'Voice findings: {findings}')
        print(f'Score: agent={row["agent_delta"]} rule={_dash(row["rule_delta"])} status={row["score_status"]}')
        print(f'Emotion tag: {_dash(row["emotion_tag"])}')
        print(f'Tag status: {row["tag_status"]}')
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
    if row['tag_status'] != 'ok':
        return f'tag status is {row["tag_status"]}'
    voice = _effective_voice(row)
    if voice == 'fail' or voice is None:
        return 'effective voice is fail'
    if voice not in ('pass', 'warn'):
        return f'effective voice is {voice}'
    return None


def _slot(row):
    return (row['event_id'], row['beat_id'], row['option_id'], row['cast_id'], row['stage'])


def _clean_ids(conn, event, beat):
    sql = ("SELECT * FROM candidate WHERE review_status='pending' AND voice_status='pass' "
           "AND score_status='match' AND tag_status='ok' AND event_id=?")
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
                _recover(conn)
                mismatches = verify_seed(conn, ctx.seed_dir, ctx.overrides_path, ctx.lines_dir)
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

            allowed = _load_emotion_allowed(ctx)
            changed = []
            for r in rows:
                run = conn.execute('SELECT * FROM agent_run WHERE run_id=?', (r['run_id'],)).fetchone()
                current = _current_rule_result(ctx, r, run, allowed)
                stored = (r['rule_delta'], r['rule_trap_id'], r['tag_status'])
                if _rule_mismatch(stored, current):
                    changed.append(_rule_changed_line(r, stored, current))
            if changed:
                for line in changed:
                    sys.stderr.write(line)
                raise AgentqError(
                    'R302',
                    'approval refused: current rule or emotion tag differs; re-ingest',
                )

            at = utc_now()
            scene = [linesonly.is_lines_only(r['event_id']) for r in rows]
            if any(scene):
                if not all(scene):
                    raise AgentqError('R013', 'approval refused: scene-fill and other events in one approval')
                return _approve_lines_only(ctx, conn, ids, rows, write_seed_flag, clean, at)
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
                _commit_approval(ctx, conn, ids, at)

            for i in ids:
                print(f'APPROVED {i}')
            if clean:
                print(f'APPROVED_COUNT {len(ids)}')
            if not write_seed_flag:
                _print_seed_preview(seed_rows)
            return 0
        finally:
            conn.close()


def _commit_approval(ctx, conn, ids, at):
    """Inside the queue transaction: re-check the IDs, supersede slot occupants, approve, log."""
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
            "AND stage IS ? AND review_status='approved' AND candidate_id<>?",
            (row['event_id'], row['beat_id'], row['option_id'], row['cast_id'], row['stage'], row['candidate_id']),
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


def _lines_only_plan(ctx, conn, rows, at):
    planned, run_by_id, speakers = [], {}, {}
    for r in rows:
        d = dict(r)
        d['approved_delta'] = r['rule_delta']
        planned.append(d)
        if r['run_id'] not in run_by_id:
            run_by_id[r['run_id']] = dict(conn.execute('SELECT * FROM agent_run WHERE run_id=?', (r['run_id'],)).fetchone())
        speakers[r['cast_id']] = _cast_speaker(ctx.seed_dir, r['cast_id'])
    ov_rows = linesonly.plan_overrides(ctx.overrides_path, planned, run_by_id, speakers, at, effective_lines)
    after, staged = linesonly.stage(ctx.seed_dir, ctx.overrides_path, ov_rows, lines_dir=ctx.lines_dir)
    return ov_rows, after, staged


def _approve_lines_only(ctx, conn, ids, rows, write_seed_flag, clean, at):
    """DB-03: scene-fill events take approved lines through the override source and seed-scenes."""
    if not write_seed_flag:
        held = {(r['eventID'], r['beatID'], r['optionID'], r['castID'], r['stage']): r['candidateID']
                for r in linesonly.load_rows(ctx.overrides_path)}
        for r in rows:
            owner = held.get(_slot(r))
            if owner is not None and owner != r['candidate_id']:
                raise AgentqError('R016', f'approval refused for candidate {r["candidate_id"]}: the slot holds '
                                          f'approved line {owner} in the seed; approve with --write-seed')
    ov_rows, after, staged = _lines_only_plan(ctx, conn, rows, at)
    if write_seed_flag and after:
        job_id = linesonly.apply(ctx, conn, after, ids, lambda c: _commit_approval(ctx, c, ids, at))
        print(f'JOB {job_id} done files={len(after)}')
    else:
        with store.transaction(conn):
            _commit_approval(ctx, conn, ids, at)
    for i in ids:
        print(f'APPROVED {i}')
    if clean:
        print(f'APPROVED_COUNT {len(ids)}')
    if not write_seed_flag:
        _print_seed_preview(linesonly.preview_rows(ov_rows, staged, ids))
    return 0


def cmd_recover(ctx):
    with process_lock(ctx.agent_db):
        conn = store.open_agent_db(ctx.agent_db)
        try:
            rolled = jobs.recover(conn)
            for job_id in rolled:
                print(f'RECOVERED {job_id} rolled_back')
            print(f'RECOVER_OK rolled_back={len(rolled)}')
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


def cmd_edit_tag(ctx, candidate_id, tag):
    emotion_ids, allowed = _load_content_emotions(ctx)
    if tag != 'none' and tag not in emotion_ids:
        raise AgentqError('R009', f'invalid emotion tag: {tag}')
    new_tag = None if tag == 'none' else tag
    conn = store.open_agent_db(ctx.agent_db)
    try:
        with store.transaction(conn):
            row = store.require_candidate(conn, candidate_id)
            if row['review_status'] != 'pending':
                raise AgentqError('R008', f'edit-tag requires a pending candidate: {candidate_id}')
            delta = row['rule_delta']
            if delta is not None and not contracts.rule_delta_ok(delta):
                raise AgentqError('R010', f'tag status requires a rule delta for candidate {candidate_id}')
            status = contracts.tag_status(new_tag, delta, allowed)
            old = row['emotion_tag'] if row['emotion_tag'] is not None else 'none'
            new_disp = new_tag if new_tag is not None else 'none'
            conn.execute(
                'UPDATE candidate SET emotion_tag=?, tag_status=? WHERE candidate_id=?',
                (new_tag, status, candidate_id),
            )
            store.append_log(
                conn, candidate_id, 'edit_tag', ctx.actor, utc_now(),
                f'tag {old} -> {new_disp}',
            )
        print(f'EDITED_TAG {candidate_id} tag={new_disp} status={status}')
        return 0
    finally:
        conn.close()


def cmd_edit(ctx, candidate_id, tier, text):
    if tier not in contracts.SPEECH_TIERS:
        raise AgentqError('R012', f'tier is not reachable for candidate {candidate_id}: {tier}')
    if not isinstance(text, str) or text.strip() == '':
        raise AgentqError('R013', f'empty edit for tier {tier}')
    conn = store.open_agent_db(ctx.agent_db)
    try:
        row = store.require_candidate(conn, candidate_id)
        if row['review_status'] != 'pending':
            raise AgentqError('R008', f'edit requires a pending candidate: {candidate_id}')
        run = conn.execute('SELECT * FROM agent_run WHERE run_id=?', (row['run_id'],)).fetchone()
        packet = _packet_from_run(run)
        reachable = packet.get('speechTiers')
        if not isinstance(reachable, list) or tier not in reachable:
            raise AgentqError('R012', f'tier is not reachable for candidate {candidate_id}: {tier}')
        current = effective_lines(row)
        updated = dict(current)
        updated[tier] = text
        voice_fn = contracts.resolve_voice(ctx.voice_fn, ctx.voice_stub)
        profile = {
            'id': run['voice_profile_id'] if run else None,
            'version': run['voice_profile_version'] if run else None,
        }
        try:
            # The repository checker needs the profile text (as ingest passes it); without it every edit failed
            # CTX_PROFILE_MISMATCH. Use the registry file of the same profile ID.
            voice = packetmod.load_cast_assets(ctx, row['cast_id'])['voice']
            if voice['id'] == profile['id']:
                profile['text'] = voice['text']
        except AgentqError:
            pass
        line_id = contracts.response_line_id(row['option_id'], row['cast_id'], row['stage'])
        reaction = {'emotionTag': row['emotion_tag']}
        content = packetmod.open_content(ctx.content_db)
        try:
            cast_row = content.execute('SELECT * FROM "cast" WHERE cast_id=?', (row['cast_id'],)).fetchone()
            beat_row = content.execute(
                'SELECT * FROM template_beat WHERE event_id=? AND beat_id=?',
                (row['event_id'], row['beat_id']),
            ).fetchone()
            stage_split = bool(beat_row is not None and int(beat_row['stage_split'] or 0) == 1)
        finally:
            content.close()
        ctx_voice = contracts.speech_ctx(packet, cast_row, reaction, line_id, stage_split=stage_split)
        status, findings, _ver = contracts.call_check_variants(voice_fn, updated, profile, ctx_voice)
        with store.transaction(conn):
            fresh = store.require_candidate(conn, candidate_id)
            if fresh['review_status'] != 'pending':
                raise AgentqError('R008', f'edit requires a pending candidate: {candidate_id}')
            conn.execute(
                'UPDATE candidate SET edited_lines_json=?, edited_voice_status=?, voice_findings_json=? '
                'WHERE candidate_id=?',
                (canonical(updated), status, canonical(findings), candidate_id),
            )
            store.append_log(conn, candidate_id, 'edit', ctx.actor, utc_now(), None)
        print(f'EDITED {candidate_id} tier={tier} voice={status}')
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
        mismatches = verify_seed(conn, ctx.seed_dir, ctx.overrides_path, ctx.lines_dir)
        if mismatches:
            for line in mismatches:
                print(line)
            return 1
        print('OK')
        return 0
    finally:
        conn.close()


def _current_receipt(ctx, cast_id):
    try:
        assets = packetmod.load_cast_assets(ctx, cast_id)
        prompt = packetmod.load_prompt(ctx)
    except AgentqError as e:
        raise AgentqError('R101', f'current registry unresolved for {cast_id}') from e
    exe = assets['execution']
    return {
        'persona_id': assets['persona']['id'],
        'persona_version': assets['persona']['version'],
        'persona_sha256': assets['persona']['sha256'],
        'voice_profile_id': assets['voice']['id'],
        'voice_profile_version': assets['voice']['version'],
        'voice_profile_sha256': assets['voice']['sha256'],
        'prompt_template_id': prompt['templateID'],
        'prompt_template_sha256': prompt['sha256'],
        'host': exe['host'], 'provider': exe['provider'], 'model': exe['model'], 'effort': exe['effort'],
    }, assets, prompt


def _stale_reasons(run, current, ctx, beat_id=None):
    reasons = []
    if (run['persona_id'] != current['persona_id'] or run['persona_version'] != current['persona_version']
            or run['persona_sha256'] != current['persona_sha256']):
        reasons.append('persona')
    if (run['voice_profile_id'] != current['voice_profile_id']
            or run['voice_profile_version'] != current['voice_profile_version']
            or run['voice_profile_sha256'] != current['voice_profile_sha256']):
        reasons.append('voice')
    if (run['prompt_template_id'] != current['prompt_template_id']
            or run['prompt_template_sha256'] != current['prompt_template_sha256']):
        reasons.append('prompt')
    for key in ('host', 'provider', 'model', 'effort'):
        if run[key] != current[key]:
            reasons.append(key)
    packet = {}
    if run['packet_json']:
        try:
            packet = json.loads(run['packet_json'])
            if beat_id is not None:
                packet = packetmod.beat_packet(packet, beat_id)
        except Exception:
            packet = {}
    if packet.get('rangeInputHash') is not None or packet.get('stages') is not None:
        rng = packetmod.stage_range_row(ctx, packet.get('eventID'), packet.get('beatID'), packet.get('castID'))
        current_hash = rng.get('input_hash') if rng else None
        if packet.get('rangeInputHash') != current_hash:
            reasons.append('range')
    return [r for r in STALE_REASON_ORDER if r in reasons]


def _next_sample(agent_conn, input_hash):
    sample = 0
    while store.cached_ok_run(agent_conn, input_hash, sample) is not None:
        sample += 1
    return sample


def _stage_packet(ctx, event_id, beat_id, cast_id, candidate_id):
    try:
        conn = packetmod.open_content(ctx.content_db)
        try:
            rng = packetmod.stage_range_row(ctx, event_id, beat_id, cast_id)
            packet_obj, _speaker = packetmod.build_packet_object(
                conn, event_id, beat_id, cast_id, stage_range=rng,
            )
        finally:
            conn.close()
        assets = packetmod.load_cast_assets(ctx, cast_id)
        prompt = packetmod.load_prompt(ctx)
    except AgentqError as e:
        if e.code in ('P001', 'P002', 'P003', 'P004', 'P005', 'P006', 'P007', 'P008'):
            raise AgentqError('R102', f'cannot rebuild packet for candidate {candidate_id}') from e
        raise
    bundle, h = packetmod.build_bundle(packet_obj, assets, prompt)
    agent = store.open_agent_db(ctx.agent_db)
    try:
        sample = _next_sample(agent, h)
    finally:
        agent.close()
    rendered = packetmod.render_prompt(prompt['text'], packet_obj, assets, h)
    doc = {'inputHash': h, 'sampleIndex': sample, 'bundle': bundle}
    pkt_text = canonical(doc) + '\n'
    prompt_text = rendered if rendered.endswith('\n') else rendered + '\n'
    return pkt_text, prompt_text


def cmd_stale(ctx, packets_dir=None):
    conn = store.open_agent_db(ctx.agent_db)
    try:
        rows = list(conn.execute("SELECT * FROM candidate WHERE review_status='approved' ORDER BY candidate_id"))
        stale = []
        current_by_cast = {}
        allowed = _load_emotion_allowed(ctx) if rows else None
        for row in rows:
            cid = row['cast_id']
            if cid not in current_by_cast:
                current_by_cast[cid] = _current_receipt(ctx, cid)[0]
            run = conn.execute('SELECT * FROM agent_run WHERE run_id=?', (row['run_id'],)).fetchone()
            if run is None:
                raise AgentqError('R101', f'current registry unresolved for {cid}')
            reasons = _stale_reasons(run, current_by_cast[cid], ctx, row['beat_id'])
            current = _current_rule_result(ctx, row, run, allowed)
            stored = (row['rule_delta'], row['rule_trap_id'], row['tag_status'])
            if _rule_mismatch(stored, current):
                reasons = [r for r in STALE_REASON_ORDER if r in reasons or r == 'rule']
            if reasons:
                stale.append((row, reasons))
        staged = []
        if packets_dir is not None:
            for row, _reasons in stale:
                pkt_text, prompt_text = _stage_packet(
                    ctx, row['event_id'], row['beat_id'], row['cast_id'], row['candidate_id'],
                )
                staged.append((row['candidate_id'], pkt_text, prompt_text))
        print(STALE_HEADER)
        for row, reasons in stale:
            print('\t'.join([
                str(row['candidate_id']), row['event_id'], row['beat_id'], row['option_id'],
                row['cast_id'], ','.join(reasons),
            ]))
        if packets_dir is not None:
            root = pathlib.Path(packets_dir)
            for cid, pkt_text, prompt_text in staged:
                dest = root / str(cid)
                dest.mkdir(parents=True, exist_ok=True)
                (dest / 'packet.json').write_text(pkt_text, encoding='utf-8')
                (dest / 'prompt.md').write_text(prompt_text, encoding='utf-8')
        return 0
    finally:
        conn.close()


def _predecessor(conn, row):
    logs = list(conn.execute(
        "SELECT l.candidate_id FROM review_log l JOIN candidate c ON c.candidate_id=l.candidate_id "
        "WHERE l.action='supersede' AND c.event_id=? AND c.beat_id=? AND c.option_id=? AND c.cast_id=? "
        "AND c.stage IS ? ORDER BY l.log_id DESC",
        (row['event_id'], row['beat_id'], row['option_id'], row['cast_id'], row['stage']),
    ))
    if not logs:
        return None
    return store.get_candidate(conn, logs[0]['candidate_id'])


def _revert_lines_only(ctx, conn, row, prev, delta, at, write_seed_flag):
    candidate_id = row['candidate_id']
    ov_rows, after, staged = _lines_only_plan(ctx, conn, [prev], at)
    if not write_seed_flag:
        print(f'REVERT_PREVIEW {candidate_id} -> {prev["candidate_id"]}')
        _print_seed_preview(linesonly.preview_rows(ov_rows, staged, [prev['candidate_id']]))
        return 0
    _recover(conn)
    if verify_seed(conn, ctx.seed_dir, ctx.overrides_path, ctx.lines_dir):
        raise AgentqError('R003', 'provenance and queue disagree; run review verify')

    def commit(c):
        fresh = store.require_candidate(c, candidate_id)
        if fresh['review_status'] != 'approved':
            raise AgentqError('R203', f'candidate is not the current approval: {candidate_id}')
        c.execute("UPDATE candidate SET review_status='superseded' WHERE candidate_id=?", (candidate_id,))
        c.execute("UPDATE candidate SET review_status='approved', approved_delta=? WHERE candidate_id=?",
                  (delta, prev['candidate_id']))
        store.append_log(c, candidate_id, 'revert', ctx.actor, at, f'restore {prev["candidate_id"]}')
    linesonly.apply(ctx, conn, after, [candidate_id, prev['candidate_id']], commit)
    print(f'REVERTED {candidate_id} -> {prev["candidate_id"]}')
    return 0


def cmd_revert(ctx, candidate_id, write_seed_flag=False):
    with process_lock(ctx.agent_db):
        conn = store.open_agent_db(ctx.agent_db)
        try:
            row = store.require_candidate(conn, candidate_id)
            if row['review_status'] != 'approved':
                raise AgentqError('R203', f'candidate is not the current approval: {candidate_id}')
            prev = _predecessor(conn, row)
            if prev is None:
                raise AgentqError('R201', f'no previous approved candidate for {candidate_id}')
            run = conn.execute('SELECT * FROM agent_run WHERE run_id=?', (prev['run_id'],)).fetchone()
            if run is None:
                raise AgentqError('R202', f'previous candidate rule or voice is no longer valid: {candidate_id}')
            voice_fn = contracts.resolve_voice(ctx.voice_fn, ctx.voice_stub)
            packet = packetmod.beat_packet(json.loads(run['packet_json']), prev['beat_id']) if run['packet_json'] else {}
            profile = {'id': run['voice_profile_id'], 'version': run['voice_profile_version']}
            line_id = contracts.response_line_id(prev['option_id'], prev['cast_id'], prev['stage'])
            status, _findings, _ver = contracts.call_check_variants(
                voice_fn, effective_lines(prev), profile,
                contracts.speech_ctx(packet, None, {'emotionTag': prev['emotion_tag']}, line_id),
            )
            if status == 'fail':
                raise AgentqError('R202', f'previous candidate rule or voice is no longer valid: {candidate_id}')
            try:
                allowed = _load_emotion_allowed(ctx)
                delta, trap, tag = _current_rule_result(ctx, prev, run, allowed)
            except AgentqError as e:
                if e.code in ('R304', 'P010', 'P001'):
                    raise AgentqError(
                        'R202',
                        f'previous candidate rule or voice is no longer valid: {candidate_id}',
                    ) from e
                raise
            if (
                delta != prev['approved_delta']
                or trap != prev['rule_trap_id']
                or tag != 'ok'
                or tag != prev['tag_status']
            ):
                raise AgentqError('R202', f'previous candidate rule or voice is no longer valid: {candidate_id}')
            # Warn and gate only once the revert itself is valid (R201-R203 print no warning).
            if write_seed_flag:
                print(SEED_WARNING, end='', file=sys.stderr)
                refuse_repo_authority(ctx.seed_dir)
            planned = dict(prev)
            planned['approved_delta'] = delta
            run_by_id = {planned['run_id']: dict(run)}
            at = utc_now()
            if linesonly.is_lines_only(prev['event_id']):
                return _revert_lines_only(ctx, conn, row, prev, delta, at, write_seed_flag)
            seed_rows = would_write_rows(ctx.seed_dir, [planned], run_by_id, at)
            if write_seed_flag:
                mismatches = verify_seed(conn, ctx.seed_dir)
                if mismatches:
                    raise AgentqError('R003', 'provenance and queue disagree; run review verify')
                write_seed(ctx.seed_dir, [planned], run_by_id, at, inject_fail=ctx.inject_fail)
                with store.transaction(conn):
                    fresh = store.require_candidate(conn, candidate_id)
                    if fresh['review_status'] != 'approved':
                        raise AgentqError('R203', f'candidate is not the current approval: {candidate_id}')
                    conn.execute(
                        "UPDATE candidate SET review_status='superseded' WHERE candidate_id=?",
                        (candidate_id,),
                    )
                    conn.execute(
                        "UPDATE candidate SET review_status='approved', approved_delta=? WHERE candidate_id=?",
                        (delta, prev['candidate_id']),
                    )
                    store.append_log(
                        conn, candidate_id, 'revert', ctx.actor, at, f'restore {prev["candidate_id"]}',
                    )
                print(f'REVERTED {candidate_id} -> {prev["candidate_id"]}')
                return 0
            print(f'REVERT_PREVIEW {candidate_id} -> {prev["candidate_id"]}')
            _print_seed_preview(seed_rows)
            return 0
        finally:
            conn.close()


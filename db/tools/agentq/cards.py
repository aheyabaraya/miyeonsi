"""Card queue and the `card promote` job (generation-frame PR 2; F152, F158; docs/design/generation-frame/README.md 11).

Cards are drafted into the agent queue (agent.db `card_candidate`, outside git), checked, decided by a person, and only
then written to the seed tables `event_card` / `option_card` by one writer, the `card promote` job (DB-06 approval job:
before-bytes backup, file replace, queue commit with the job's end; rollback on a crash). Nobody edits card seed rows by
hand: a human change is a new revision row (`revision_of`), decided like any draft.

Checks have two layers:
  - the contract (db/tools/yeardb/cards.py): fields, values, hash binding, leadIn = speech plan (a v1 draft also feel =
    ruleDelta direction); the same code runs in `yeardb check` on the seed rows;
  - the repository (here): the skeleton, scene and manuscript the card was made from are still current (C011), and the
    read-only deterministic fields equal what the calculator computes now (C012): carryIn per heroine (previous event,
    presence, reachable conclusions and end emotions, recall keys, relation range), relation names per beat, and every
    option x heroine `ruleDelta` / `closedByFocus` / `reachableGiven` and, for option_card.v2 (F173), the `emotion` the
    rules light for her and the `reachableEmotions` (eventsys reach): a card emotion that is not the rules tag fails.
`deterministic(game_event_id)` is the single builder of those fields; the card stage (PR 3) fills cards from it.

check_status: ok, hold (approvable; options whose fit is not ok hold their lines, GraphHold) or fail (not approvable).
review_status: pending -> approved | rejected; approved -> superseded (a newer revision approved) or stale (the event
card changed under an option card, or a recheck found the inputs changed).
"""
import json, pathlib, sys
from .hashing import AgentqError, canonical, sha256_bytes, utc_now
from . import jobs, store

_TOOLS = pathlib.Path(__file__).resolve().parents[1]
if str(_TOOLS) not in sys.path:
    sys.path.insert(0, str(_TOOLS))
from yeardb import cards as contract  # noqa: E402

CARD_DDL = """
CREATE TABLE IF NOT EXISTS card_candidate (
  card_id              INTEGER PRIMARY KEY,
  kind                 TEXT NOT NULL CHECK (kind IN ('event_card','option_card')),
  event_id             TEXT NOT NULL,                       -- seed (game) event ID
  beat_id              TEXT,                                -- seed beat ID of an option card; NULL for an event card
  contract             TEXT NOT NULL CHECK (contract IN ('event_card.v1','option_card.v1','option_card.v2')),
  draft_json           TEXT NOT NULL CHECK (json_valid(draft_json) AND json_type(draft_json) = 'object'),
  card_hash            TEXT NOT NULL,
  check_status         TEXT NOT NULL CHECK (check_status IN ('ok','hold','fail')),
  check_findings_json  TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(check_findings_json)),
  review_status        TEXT NOT NULL DEFAULT 'pending'
                       CHECK (review_status IN ('pending','approved','rejected','superseded','stale')),
  input_hash           TEXT,                                -- generation input hash; NULL for a human revision
  context_hash         TEXT,
  run_id               TEXT REFERENCES agent_run(run_id),   -- the model run; NULL for a human revision
  revision_of          INTEGER REFERENCES card_candidate(card_id),
  author               TEXT NOT NULL,
  created_at           TEXT NOT NULL,
  decided_by           TEXT,
  decided_at           TEXT,
  decision_note        TEXT,
  promoted_job         TEXT REFERENCES approval_job(job_id),
  CHECK ((kind = 'event_card') = (beat_id IS NULL)),
  CHECK (contract = kind || '.v1' OR (kind = 'option_card' AND contract = 'option_card.v2')),
  CHECK (review_status IS NOT 'approved' OR check_status IN ('ok','hold')),
  CHECK (review_status NOT IN ('approved','rejected') OR (decided_by IS NOT NULL AND decided_at IS NOT NULL))
);
CREATE UNIQUE INDEX IF NOT EXISTS card_one_approved
  ON card_candidate(kind, event_id, coalesce(beat_id, '')) WHERE review_status = 'approved';
CREATE INDEX IF NOT EXISTS card_by_event ON card_candidate(event_id, kind, beat_id);
"""
SEED_TABLES = ('event_card', 'option_card')


def ensure_table(conn):
    sql = conn.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='card_candidate'").fetchone()
    if sql is not None and "'option_card.v2'" not in sql[0]:
        widen_contracts(conn)
    conn.executescript(CARD_DDL)


def widen_contracts(conn):
    """card_candidate from before option_card.v2 (F173): its CHECKs allow only the v1 contracts. SQLite cannot change a
    CHECK in place, so the table is rebuilt with every row and card_id kept (the v1 drafts stay v1). A copy of the file
    goes to <agent.db>.cards-v1.bak first (an in-memory queue has none); foreign keys are checked after the commit and a
    failure restores the copy."""
    import shutil
    path = next((r[2] for r in conn.execute('PRAGMA database_list') if r[1] == 'main'), '')
    bak = pathlib.Path(path).with_name(pathlib.Path(path).name + '.cards-v1.bak') if path else None
    if bak is not None and not bak.exists():
        shutil.copy2(path, bak)
    before = conn.execute('SELECT count(*) FROM card_candidate').fetchone()[0]
    table = CARD_DDL[CARD_DDL.index('CREATE TABLE IF NOT EXISTS card_candidate ('):CARD_DDL.index('CREATE UNIQUE INDEX')]
    if conn.in_transaction:
        conn.commit()
    conn.execute('PRAGMA foreign_keys=OFF')
    try:
        conn.execute('BEGIN IMMEDIATE')
        try:
            conn.execute(table.replace('CREATE TABLE IF NOT EXISTS card_candidate (', 'CREATE TABLE card_candidate_v2 (', 1))
            conn.execute('INSERT INTO card_candidate_v2 SELECT * FROM card_candidate ORDER BY card_id')
            conn.execute('DROP TABLE card_candidate')
            conn.execute('ALTER TABLE card_candidate_v2 RENAME TO card_candidate')
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        conn.execute('PRAGMA foreign_keys=ON')
        after = conn.execute('SELECT count(*) FROM card_candidate').fetchone()[0]
        if after != before or conn.execute('PRAGMA foreign_key_check(card_candidate)').fetchall():
            raise AgentqError('K050', f'card_candidate rebuild lost rows or references ({before} -> {after})')
    except Exception:
        conn.execute('PRAGMA foreign_keys=ON')
        if bak is not None and bak.exists():
            conn.close()
            shutil.copy2(bak, path)
        raise


# ------------------------------------------------------------------------------------------------ queue rows

def _key(card):
    contract_id = card.get('contract')
    if contract_id == contract.EVENT_CARD:
        return 'event_card', card.get('gameEventID'), None
    if contract_id in contract.OPTION_CONTRACTS:
        return 'option_card', card.get('gameEventID'), card.get('beatID')
    raise AgentqError('K001', f'unknown card contract {contract_id!r}')


def insert_draft(conn, card, findings, author, *, run_id=None, input_hash=None, context_hash=None, revision_of=None,
                 at=None, replace_pending=False):
    """Store one draft with its check result. Returns the card_id.

    replace_pending (the card stage's model drafts): a pending draft of the same card with the same content is kept
    (its findings refreshed) instead of a duplicate row, and an older pending model draft of the same card is
    superseded by the new one, so the person deciding sees one current draft per card. Decided rows never change."""
    kind, event_id, beat_id = _key(card)
    if not event_id or (kind == 'option_card' and not beat_id):
        raise AgentqError('K001', 'a card needs gameEventID (and beatID for an option card)')
    if replace_pending:
        h = contract.card_hash(card)
        same = conn.execute("SELECT card_id FROM card_candidate WHERE review_status='pending' AND kind=? AND event_id=? "
                            "AND beat_id IS ? AND card_hash=? AND author=?", (kind, event_id, beat_id, h, author)).fetchone()
        if same is not None:
            conn.execute('UPDATE card_candidate SET draft_json=?, check_status=?, check_findings_json=? WHERE card_id=?',
                         (canonical(card), contract.status(findings), canonical(findings), same['card_id']))
            return same['card_id']
        conn.execute("UPDATE card_candidate SET review_status='superseded' WHERE review_status='pending' AND kind=? AND "
                     "event_id=? AND beat_id IS ? AND author=?", (kind, event_id, beat_id, author))
    cur = conn.execute(
        'INSERT INTO card_candidate (kind, event_id, beat_id, contract, draft_json, card_hash, check_status, '
        'check_findings_json, input_hash, context_hash, run_id, revision_of, author, created_at) '
        'VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
        (kind, event_id, beat_id, card['contract'], canonical(card), contract.card_hash(card),
         contract.status(findings), canonical(findings), input_hash, context_hash, run_id, revision_of, author,
         at or utc_now()))
    return cur.lastrowid


def get(conn, card_id):
    row = conn.execute('SELECT * FROM card_candidate WHERE card_id=?', (card_id,)).fetchone()
    if row is None:
        raise AgentqError('K002', f'card not found: {card_id}')
    return row


def card_of(row):
    return json.loads(row['draft_json'])


def approved(conn, kind, event_id, beat_id=None):
    return conn.execute("SELECT * FROM card_candidate WHERE review_status='approved' AND kind=? AND event_id=? AND "
                        "beat_id IS ?", (kind, event_id, beat_id)).fetchone()


def decide(conn, card_id, decision, actor, note=None, at=None):
    """approve / reject one pending draft. Approving supersedes the earlier approved card of the same key; approving
    an event card makes the approved option cards bound to another event card hash stale. An option card can be
    approved only against the approved event card of its event (same eventCardHash)."""
    if decision not in ('approve', 'reject'):
        raise AgentqError('K003', f'unknown card decision {decision!r}')
    at = at or utc_now()
    with store.transaction(conn):
        row = get(conn, card_id)
        if row['review_status'] != 'pending':
            raise AgentqError('K004', f'card {card_id} is {row["review_status"]}, not pending')
        if decision == 'reject':
            conn.execute("UPDATE card_candidate SET review_status='rejected', decided_by=?, decided_at=?, "
                         'decision_note=? WHERE card_id=?', (actor, at, note, card_id))
            return
        if row['check_status'] == contract.FAIL:
            raise AgentqError('K005', f'card {card_id} failed its checks; fix it as a new revision first')
        card = card_of(row)
        if row['kind'] == 'option_card':
            event = approved(conn, 'event_card', row['event_id'])
            if event is None:
                raise AgentqError('K006', f'approve the event card of {row["event_id"]} before its option cards')
            if card.get('eventCardHash') != event['card_hash']:
                raise AgentqError('K006', f'card {card_id} is bound to another event card (stale); redo it')
        old = approved(conn, row['kind'], row['event_id'], row['beat_id'])
        if old is not None:
            conn.execute("UPDATE card_candidate SET review_status='superseded' WHERE card_id=?", (old['card_id'],))
        conn.execute("UPDATE card_candidate SET review_status='approved', decided_by=?, decided_at=?, decision_note=? "
                     'WHERE card_id=?', (actor, at, note, card_id))
        if row['kind'] == 'event_card':
            conn.execute("UPDATE card_candidate SET review_status='stale' WHERE kind='option_card' AND event_id=? AND "
                         "review_status IN ('approved','pending') AND json_extract(draft_json, '$.eventCardHash') <> ?",
                         (row['event_id'], row['card_hash']))


# ------------------------------------------------------------------------------------------------ repository facts

def _eventsys(name):
    import importlib
    return importlib.import_module(f'db.tools.eventsys.{name}')


def _design_event(game_event_id):
    table = _eventsys('event_table')
    row = table.by_game(game_event_id)
    if row is None:
        raise AgentqError('K007', f'{game_event_id} is not in the event table')
    model = _eventsys('model')
    event = next((e for e in model.registered_events() if e['eventID'] == row['eventID']), None)
    if event is None:
        raise AgentqError('K007', f'{row["eventID"]} has no calculator template')
    return row, event


def current_hashes(repo_root, game_event_id, content_conn):
    """The skeleton, scene and manuscript hashes a card of this event must carry today."""
    row, _event = _design_event(game_event_id)
    scenes = _eventsys('event_table').load_scenes()
    scene_doc = next((e for e in scenes['events'] if e['eventID'] == row['eventID']), None)
    lines = pathlib.Path(repo_root) / 'docs/design/scene-fill/lines' / f'{row["eventID"]}.json'
    return {'skeletonHash': contract.skeleton_hash(contract.skeleton_rows(content_conn, game_event_id)),
            'scenesHash': contract.sha256_of(scene_doc),
            'manuscriptHash': 'sha256:' + sha256_bytes(lines.read_bytes()) if lines.is_file()
            else contract.sha256_of(None)}


def _relation_names(cid, month, before_meeting, stages):
    from db.tools.voice import relations
    if before_meeting:
        return [relations.relation_at(0, True)['relationKo']]     # F151: before the first meeting, stage 0 only
    by_stage = {row['stage']: row['relationKo'] for row in relations.relation_stages()}
    return [by_stage[s] for s in stages]


def _before_meeting(cid, game_event_id):
    from db.tools.voice.scene_report import first_meetings
    meetings, order = first_meetings()
    meet = meetings.get(cid)
    return bool(meet) and order.get(game_event_id, ('9999', 0)) <= order[meet['last']]


def deterministic(game_event_id, range_rows=None):
    """The read-only card fields of one event, computed now (the card stage copies them; the checks compare them).

    {'eventID', 'gameEventID', 'previousEvent': {...} | None, 'carryIn': {castID: {...}},
     'relationByBeat': {castID: {beatID: [names]}},
     'facts': {(beatID, optionID, castID): {'ruleDelta', 'closedByFocus', 'reachableGiven', 'emotion',
                                             'reachableEmotions'}}}
    Beat and option IDs are the seed (game) IDs. A heroine's relation names are [처음 보는 사이] for every beat of
    her first-meeting event (F151); otherwise one name per reachable stage at that beat."""
    ranges, reach = _eventsys('ranges'), _eventsys('reach')
    row, event = _design_event(game_event_id)
    range_rows = range_rows if range_rows is not None else ranges.calculate()['rows']
    mine = [r for r in range_rows if r['event_id'] == row['eventID']]
    recall = reach._recalled(event)
    carry, by_beat = {}, {}
    for r in mine:
        cid = r['game_cast_id']
        before = _before_meeting(cid, game_event_id)
        names = _relation_names(cid, r['event_month'], before, r['stages'])
        by_beat.setdefault(cid, {})[r['game_beat_id']] = names
        if r['scene_kind'] == 'entry':
            c = r.get('carry_in') or reach.carry_in(None, None, None, (), ())
            carry[cid] = {'previousEventID': c['previous_event'], 'previousPresent': c['previous_present'],
                          'conclusions': c['conclusions'], 'endEmotions': c['end_emotions'], 'recall': recall,
                          'relationRange': {'stages': [0] if before else list(r['stages']), 'relationKo': names}}
    facts = {}
    for cell in reach.cells([event], range_rows):
        facts[(cell['gameBeatID'], cell['optionID'], cell['castID'])] = {
            'ruleDelta': cell['ruleDelta'], 'closedByFocus': cell['closedByFocus'],
            'reachableGiven': cell['reachableGiven'], 'emotion': cell['emotion'],
            'reachableEmotions': cell['reachableEmotions']}
    from .scenegen import previous_event
    return {'eventID': row['eventID'], 'gameEventID': game_event_id,
            'previousEvent': previous_event(row['eventID'], event['date']),
            'carryIn': carry, 'relationByBeat': by_beat, 'facts': facts}


def check_repository(card, event_card, ctx_repo_root, content_conn, facts=None):
    """Contract findings plus the repository findings (C011 stale inputs, C012 deterministic fields differ)."""
    findings = contract.check_card(card, event_card)
    if contract.status(findings) == contract.FAIL and any(f['code'] == 'C001' for f in findings):
        return findings          # the shape is broken; comparing fields would only repeat it
    game_event = card.get('gameEventID')
    try:
        facts = facts or deterministic(game_event)
    except AgentqError as e:
        return findings + [contract.finding('C012', contract.FAIL, 'gameEventID', e.message)]
    if card['contract'] == contract.EVENT_CARD:
        now = current_hashes(ctx_repo_root, game_event, content_conn)
        for key, value in now.items():
            if card.get(key) != value:
                findings.append(contract.finding('C011', contract.FAIL, key, 'the input changed since the card was made'))
        if card.get('eventID') != facts['eventID']:
            findings.append(contract.finding('C012', contract.FAIL, 'eventID', f'expected {facts["eventID"]}'))
        if card.get('carryIn', {}).get('previousEvent') != facts['previousEvent']:
            findings.append(contract.finding('C012', contract.FAIL, 'carryIn.previousEvent',
                                             'differs from the previous event\'s end scene: '
                                             + canonical(facts['previousEvent'])))
        got = card.get('carryIn', {}).get('heroines', {})
        if set(got) != set(facts['carryIn']):
            findings.append(contract.finding('C012', contract.FAIL, 'carryIn.heroines',
                                             f'expected heroines {sorted(facts["carryIn"])}'))
        for cid, want in facts['carryIn'].items():
            if cid in got and got[cid] != want:
                findings.append(contract.finding('C012', contract.FAIL, f'carryIn.heroines.{cid}',
                                                 'differs from the calculator: ' + canonical(want)))
        for h in card.get('heroines', []):
            want = facts['relationByBeat'].get(h.get('castID'), {})
            if h.get('relationByBeat') != want:
                findings.append(contract.finding('C012', contract.FAIL, f'heroines.{h.get("castID")}.relationByBeat',
                                                 'differs from the stage ranges: ' + canonical(want)))
    else:
        for option in card.get('options', []):
            for cid, part in (option.get('heroines') or {}).items():
                want = facts['facts'].get((card.get('beatID'), option.get('optionID'), cid))
                keys = contract.RULE_FACTS_V1 if card.get('contract') == contract.OPTION_CARD_V1 else contract.RULE_FACTS
                want = {k: want[k] for k in keys} if want is not None else None
                got = {k: part.get(k) for k in keys}
                if want is None:
                    findings.append(contract.finding('C012', contract.FAIL, f'options.{option.get("optionID")}.{cid}',
                                                     'no rule cell for this heroine here'))
                elif got != want:
                    findings.append(contract.finding('C012', contract.FAIL, f'options.{option.get("optionID")}.{cid}',
                                                     'differs from the score rule: ' + canonical(want)))
    return findings


def recheck(conn, ctx, card_ids=None):
    """Re-run every check on pending and approved cards. Pending cards get the new findings; an approved card whose
    checks now fail becomes stale. Returns [(card_id, old status, new status)]."""
    from .packet import open_content
    content = open_content(ctx.content_db)
    out = []
    try:
        rows = list(conn.execute("SELECT * FROM card_candidate WHERE review_status IN ('pending','approved') "
                                 'ORDER BY kind, event_id, beat_id, card_id'))
        cache = {}
        for row in rows:
            if card_ids and row['card_id'] not in card_ids:
                continue
            card = card_of(row)
            event_card = None
            if row['kind'] == 'option_card':
                event = approved(conn, 'event_card', row['event_id'])
                event_card = card_of(event) if event is not None else None
            if row['event_id'] not in cache:
                try:
                    cache[row['event_id']] = deterministic(row['event_id'])
                except AgentqError:
                    cache[row['event_id']] = None
            findings = check_repository(card, event_card, ctx.repo_root, content, cache[row['event_id']])
            if event_card is None and row['kind'] == 'option_card':
                findings.append(contract.finding('C003', contract.FAIL, 'eventCardHash',
                                                 'no approved event card for this event yet'))
            new = contract.status(findings)
            with store.transaction(conn):
                conn.execute('UPDATE card_candidate SET check_status=?, check_findings_json=? WHERE card_id=?',
                             (new, canonical(findings), row['card_id']))
                if row['review_status'] == 'approved' and new == contract.FAIL:
                    conn.execute("UPDATE card_candidate SET review_status='stale' WHERE card_id=?", (row['card_id'],))
            out.append((row['card_id'], row['check_status'], new))
    finally:
        content.close()
    return out


# ------------------------------------------------------------------------------------------------ promote job

def _seed_tables(seed_dir):
    from . import seedwrite
    out, meta = {}, {}
    for table in SEED_TABLES:
        cols, pk = seedwrite._schema_cols(table)
        meta[table] = (cols, pk)
        out[table] = seedwrite._read_jsonl(pathlib.Path(seed_dir) / f'{table}.jsonl', cols)
    return out, meta


def plan_promotion(conn, seed_dir, card_ids=None):
    """New bytes of event_card.jsonl / option_card.jsonl for the approved, not yet promoted cards.

    Returns (after {path: bytes}, promoted card rows, dropped [(event_id, beat_id)]). A seed option card left bound to
    an event card this job replaces is dropped from the seed (its queue row becomes stale)."""
    from . import seedwrite
    sql = "SELECT * FROM card_candidate WHERE review_status='approved' AND promoted_job IS NULL"
    rows = [r for r in conn.execute(sql + ' ORDER BY kind, event_id, beat_id') if not card_ids or r['card_id'] in card_ids]
    if card_ids:
        missing = set(card_ids) - {r['card_id'] for r in rows}
        if missing:
            raise AgentqError('K008', f'not approved or already promoted: {sorted(missing)}')
    tables, meta = _seed_tables(seed_dir)
    keyed = {t: {tuple(r[c] for c in meta[t][1]): r for r in tables[t]} for t in SEED_TABLES}
    for row in rows:
        card = card_of(row)
        table, seed = contract.seed_row(card, {
            'cardID': row['card_id'], 'author': row['author'], 'runID': row['run_id'], 'inputHash': row['input_hash'],
            'contextHash': row['context_hash'], 'approvedBy': row['decided_by'], 'approvedAt': row['decided_at'],
            'cardHash': row['card_hash'], 'source': card.get('provenance') or {}})
        keyed[table][tuple(seed[c] for c in meta[table][1])] = seed
    events = {k[0]: contract.card_hash(contract.card_from_seed_row('event_card', r)) for k, r in keyed['event_card'].items()}
    dropped = []
    for key, seed in list(keyed['option_card'].items()):
        if events.get(seed['event_id']) != seed['event_card_hash']:
            dropped.append(key)
            del keyed['option_card'][key]
    after = {}
    for table in SEED_TABLES:
        cols, pk = meta[table]
        text = seedwrite._write_jsonl_bytes(list(keyed[table].values()), cols, pk)
        path = (pathlib.Path(seed_dir) / f'{table}.jsonl').resolve()
        if not path.exists() or path.read_text(encoding='utf-8') != text:
            after[path] = text.encode('utf-8')
    return after, rows, dropped


def _validate_staged(seed_dir, after):
    """Load and check a copy of the seed with the new card files (contract, hash binding, FKs) before any write."""
    import shutil, tempfile
    from . import seedwrite
    staged = pathlib.Path(tempfile.mkdtemp(prefix='agentq-cards-', dir=str(pathlib.Path(seed_dir).resolve().parent)))
    try:
        for src in pathlib.Path(seed_dir).glob('*.jsonl'):
            (staged / src.name).write_bytes(src.read_bytes())
        for path, data in after.items():
            (staged / pathlib.Path(path).name).write_bytes(data)
        seedwrite._validate_seed_dir(staged)
    finally:
        shutil.rmtree(staged, ignore_errors=True)


def promote(conn, ctx, card_ids=None, write_seed=False):
    """`card promote`: preview, or with write_seed write the approved cards into the seed as one approval job."""
    from . import seedwrite
    jobs.recover(conn)
    after, rows, dropped = plan_promotion(conn, ctx.seed_dir, card_ids)
    if not rows:
        print('CARD_PROMOTE nothing to promote')
        return 0
    for row in rows:
        print(f'CARD_PROMOTE_PREVIEW {row["card_id"]} {row["kind"]} {row["event_id"]} {row["beat_id"] or "-"} '
              f'{row["card_hash"]}')
    for event_id, beat_id in dropped:
        print(f'CARD_DROP_STALE option_card {event_id} {beat_id}')
    for path in sorted(after, key=str):
        print(f'FILE {path}')
    _validate_staged(ctx.seed_dir, after)
    if not write_seed:
        return 0
    seedwrite.refuse_repo_authority(ctx.seed_dir)
    ids = [row['card_id'] for row in rows]
    job = jobs.begin(conn, ctx.agent_db, 'card_promote', ids, after)
    jobs.apply(conn, job, inject_fail=ctx.inject_fail)
    if ctx.inject_fail == 'job_before_queue_commit':
        raise AgentqError('J900', 'injected crash before the queue commit')
    with store.transaction(conn):
        for card_id in ids:
            conn.execute('UPDATE card_candidate SET promoted_job=? WHERE card_id=?', (job['jobID'], card_id))
        for event_id, beat_id in dropped:
            conn.execute("UPDATE card_candidate SET review_status='stale' WHERE kind='option_card' AND event_id=? AND "
                         "beat_id=? AND review_status='approved'", (event_id, beat_id))
        jobs.finish(conn, job['jobID'])
    for card_id in ids:
        print(f'CARD_PROMOTED {card_id}')
    print(f'JOB {job["jobID"]} done files={len(after)}')
    return 0


# ------------------------------------------------------------------------------------------------ CLI

def cmd_card(ctx, args):
    conn = store.open_agent_db(ctx.agent_db)
    try:
        action = args.card_command
        if action == 'gen':
            conn.close()
            from . import cardgen
            return cardgen.cmd_card_gen(ctx, args.event, args.canned, args.record, args.timeout, args.workers,
                                        not args.no_review, args.report,
                                        [b.strip() for b in args.beats.split(',') if b.strip()] if args.beats else None,
                                        args.fresh)
        if action == 'add':
            card = json.loads(pathlib.Path(args.file).read_text(encoding='utf-8'))
            event_card = None
            if card.get('contract') in contract.OPTION_CONTRACTS:
                event = approved(conn, 'event_card', card.get('gameEventID'))
                event_card = card_of(event) if event is not None else None
            from .packet import open_content
            content = open_content(ctx.content_db)
            try:
                findings = check_repository(card, event_card, ctx.repo_root, content)
            finally:
                content.close()
            with store.transaction(conn):
                card_id = insert_draft(conn, card, findings, ctx.actor, revision_of=args.revision_of)
            print(f'CARD_ADDED {card_id} {contract.status(findings)}')
            for f in findings:
                print(f'  {f["severity"].upper()} {f["code"]} {f["where"]}: {f["message"]}')
            return 0
        if action == 'list':
            sql = 'SELECT card_id, kind, event_id, beat_id, check_status, review_status, promoted_job FROM card_candidate'
            params = ()
            if args.event:
                sql, params = sql + ' WHERE event_id=?', (args.event,)
            for r in conn.execute(sql + ' ORDER BY event_id, kind, beat_id, card_id', params):
                print(f'{r["card_id"]}\t{r["kind"]}\t{r["event_id"]}\t{r["beat_id"] or "-"}\t{r["check_status"]}\t'
                      f'{r["review_status"]}\t{"promoted" if r["promoted_job"] else ""}')
            return 0
        if action == 'show':
            row = get(conn, args.card_id)
            print(json.dumps({**{k: row[k] for k in row.keys() if k not in ('draft_json', 'check_findings_json')},
                              'card': card_of(row), 'findings': json.loads(row['check_findings_json'])},
                             ensure_ascii=False, indent=1))
            return 0
        if action == 'decide':
            decide(conn, args.card_id, args.decision, ctx.actor, args.note)
            print(f'CARD_{args.decision.upper()}D {args.card_id}')
            return 0
        if action == 'check':
            if args.seed:
                conn_seed = __import__('yeardb').build(':memory:', ctx.seed_dir)
                try:
                    problems, warnings = contract.check_seed_cards(conn_seed)
                finally:
                    conn_seed.close()
                for p in problems:
                    print('FAIL ' + p)
                for code, _eid, message in warnings:
                    print(f'WARN {code}: {message}')
                print(f'SEED CARDS {"FAIL" if problems else "OK"}: {len(problems)} problems, {len(warnings)} warnings')
                return 1 if problems else 0
            results = recheck(conn, ctx, set(args.card_ids) if args.card_ids else None)
            for card_id, old, new in results:
                print(f'CARD_CHECK {card_id} {old} -> {new}')
            return 1 if any(new == contract.FAIL for _c, _o, new in results) else 0
        if action == 'promote':
            return promote(conn, ctx, set(args.card_ids) if args.card_ids else None, args.write_seed)
        raise AgentqError('A001', f'unknown card command: {action}')
    finally:
        conn.close()


# ------------------------------------------------------------------------------------------------ line graph gate

def gate(conn, game_event_id):
    """What the line graph needs before it writes lines for an event (README 5.2, 17 PR 3): the approved event card and
    an approved option card bound to it for every decision beat. Returns {'ready', 'missing', 'eventCard', 'optionCards',
    'held'}: `held` lists the options whose fit is not ok; their lines hold (GraphHold) until a person fixes the option
    or the event and the cards are redone."""
    event = approved(conn, 'event_card', game_event_id)
    missing, options, held = [], {}, []
    if event is None:
        missing.append(f'event card of {game_event_id}')
        return {'ready': False, 'missing': missing, 'eventCard': None, 'optionCards': {}, 'held': []}
    event_card = card_of(event)
    for beat in event_card.get('beats', ()):
        if beat.get('kind') != 'beat' or not beat.get('choiceID'):
            continue
        row = approved(conn, 'option_card', game_event_id, beat['beatID'])
        if row is None or card_of(row).get('eventCardHash') != event['card_hash']:
            missing.append(f'option card of {beat["beatID"]}')
            continue
        card = card_of(row)
        options[beat['beatID']] = {'cardID': row['card_id'], 'cardHash': row['card_hash']}
        held += [{'beatID': beat['beatID'], 'optionID': o['optionID'], 'fit': o['fit'], 'fitReason': o.get('fitReason')}
                 for o in card.get('options', ()) if o.get('fit') != 'ok']
    return {'ready': not missing, 'missing': missing,
            'eventCard': {'cardID': event['card_id'], 'cardHash': event['card_hash']}, 'optionCards': options,
            'held': held}

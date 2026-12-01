"""F175 emotion review: the batch review's emotion corrections, applied at once and recorded (generation frame PR 11).

Founder 2026-12-01: whether an emotion fits the scene is a model's judgment, made over the event's generated lines in
one batch (manuscript_gate.v5, one call per heroine x event; gatectx.review), not per draft. A correction applies at
once ("바로 반영"); every correction keeps its run, old -> new, reason and a revert path. Code checks shape only.

- cells(): the option cells of one heroine the review judges: every option of a decision beat where she is scored
  (not closed by the score focus), with the rule emotion her approved option card carries, the emotions that score
  allows (emotion.allowed_deltas, plus none) and the card reviewer's emotion-fit notes on that cell (K102).
- apply(): each `change` verdict becomes a correction row (agent DB `emotion_correction`): `applied` (the seed row
  emotion_override is written; eventsys.rules reads it ahead of every other tag), `rejected` (the emotion does not
  allow the cell's score: recorded, nothing written) or, in the second review of a batch, `founder` (one correction
  round per cell per batch: no loop, the Founder decides).
- revert(): puts the seed row back as it was before that correction.
- redo(): for the applied first-round corrections of one event, rewrites the option cards of those beats
  (`card gen --beats --fresh`, approved as part of the correction by actor `emotion-review`; the earlier card is
  superseded), regenerates every heroine's reaction cells of those beats (F176: the rewritten card changed all of
  their contexts) and reviews them once more (round 2).
"""
import json
import os
import pathlib

from .hashing import AgentqError, utc_now
from . import contracts, seedwrite, store

NONE = 'none'
TABLE = 'emotion_override'
ACTOR = 'emotion-review'
FOUNDER_NOTE = 'second review still disagrees: one correction round per cell per batch, the Founder decides'

SCHEMA = """
CREATE TABLE IF NOT EXISTS emotion_correction (
  correction_id    INTEGER PRIMARY KEY,
  run_id           TEXT NOT NULL,
  event_id         TEXT NOT NULL,
  beat_id          TEXT NOT NULL,
  option_id        TEXT NOT NULL,
  cast_id          TEXT NOT NULL,
  rule_delta       INTEGER,
  old_emotion      TEXT NOT NULL,
  new_emotion      TEXT NOT NULL,
  reason           TEXT NOT NULL,
  round            INTEGER NOT NULL CHECK (round IN (1, 2)),
  status           TEXT NOT NULL CHECK (status IN ('applied', 'rejected', 'founder', 'reverted')),
  check_note       TEXT,
  seed_before_json TEXT,
  created_at       TEXT NOT NULL,
  redone_at        TEXT,
  reverted_at      TEXT
);
CREATE INDEX IF NOT EXISTS emotion_correction_cell ON emotion_correction(event_id, option_id, cast_id);
"""


def ensure_tables(conn):
    conn.executescript(SCHEMA)


def _rules():
    return contracts.tools_module('eventsys.rules')


def allowed(rule_delta):
    """The emotions that are on (emotion.enabled) and light at this score (emotion.allowed_deltas), then none."""
    emotions, on = _rules().data()[1], _rules().enabled_emotions()
    return sorted(e for e, row in emotions.items()
                  if e in on and rule_delta in json.loads(row['allowed_deltas'] or '[]')) + [NONE]


def cells(conn, frame, cid):
    """[{optionID, beatID, optionText, playerAct, ruleDelta, emotion, allowed, cardNotes}] in play order."""
    from . import linegen
    out = []
    for beat_id, card in sorted(frame['optionCards'].items(), key=lambda kv: linegen._beat_order(frame, kv[0])):
        notes = []
        row = conn.execute("SELECT check_findings_json FROM card_candidate WHERE kind='option_card' AND "
                           "review_status='approved' AND beat_id=?", (beat_id,)).fetchone()
        if row is not None:
            notes = [f for f in json.loads(row['check_findings_json'] or '[]') if f.get('code') == 'K102']
        for i, option in enumerate(card['options']):
            her = option['heroines'].get(cid)
            if her is None or her.get('closedByFocus'):
                continue
            oid = option['optionID']
            mine = [f['message'] for f in notes if cid in f['where'] and (oid in f['where'] or f'options[{i}]' in f['where'])]
            out.append({'optionID': oid, 'beatID': beat_id, 'optionText': frame['ec']['options'][oid]['text'],
                        'playerAct': option['playerAct'], 'ruleDelta': her['ruleDelta'], 'emotion': her['emotion'],
                        'allowed': allowed(her['ruleDelta']), 'cardNotes': mine})
    return out


# ------------------------------------------------------------------------------------------------ seed rows

def _cols():
    return seedwrite._schema_cols(TABLE)


def _write_override(seed_dir, option_id, cast_id, emotion, run_id, reason, at):
    """Upsert one seed row; returns the row it replaced (None if there was none)."""
    seedwrite.refuse_repo_authority(seed_dir)
    cols, pk = _cols()
    path = pathlib.Path(seed_dir) / f'{TABLE}.jsonl'
    rows = seedwrite._read_jsonl(path, cols)
    before = next((r for r in rows if (r['option_id'], r['cast_id']) == (option_id, cast_id)), None)
    rows = [r for r in rows if (r['option_id'], r['cast_id']) != (option_id, cast_id)]
    rows.append({'option_id': option_id, 'cast_id': cast_id, 'emotion_id': None if emotion == NONE else emotion,
                 'run_id': run_id, 'reason': reason, 'applied_at': at})
    _replace(path, seedwrite._write_jsonl_bytes(rows, cols, pk))
    return before


def _restore_override(seed_dir, option_id, cast_id, before):
    seedwrite.refuse_repo_authority(seed_dir)
    cols, pk = _cols()
    path = pathlib.Path(seed_dir) / f'{TABLE}.jsonl'
    rows = [r for r in seedwrite._read_jsonl(path, cols) if (r['option_id'], r['cast_id']) != (option_id, cast_id)]
    if before is not None:
        rows.append(before)
    _replace(path, seedwrite._write_jsonl_bytes(rows, cols, pk))


def _replace(path, text):
    tmp = path.with_name(path.name + '.tmp')
    tmp.write_text(text, encoding='utf-8')
    os.replace(tmp, path)


# ------------------------------------------------------------------------------------------------ apply · revert

def apply(ctx, conn, event_id, cid, cell_rows, verdicts, run_id, round_=1):
    """Record and apply the `change` verdicts of one review reply. Returns the correction rows (dicts)."""
    ensure_tables(conn)
    by = {c['optionID']: c for c in cell_rows}
    out = []
    for v in verdicts:
        if v['verdict'] != 'change':
            continue
        c = by[v['optionID']]
        at = utc_now()
        row = {'run_id': run_id, 'event_id': event_id, 'beat_id': c['beatID'], 'option_id': c['optionID'],
               'cast_id': cid, 'rule_delta': c['ruleDelta'], 'old_emotion': c['emotion'], 'new_emotion': v['emotion'],
               'reason': v['reason'], 'round': round_, 'check_note': None, 'seed_before_json': None, 'created_at': at}
        if round_ >= 2:
            row['status'], row['check_note'] = 'founder', FOUNDER_NOTE
        elif v['emotion'] not in c['allowed']:
            row['status'] = 'rejected'
            row['check_note'] = f'{v["emotion"]} does not allow score {c["ruleDelta"]} (emotion.allowed_deltas)'
        else:
            before = _write_override(ctx.seed_dir, c['optionID'], cid, v['emotion'], run_id, v['reason'], at)
            row['status'], row['seed_before_json'] = 'applied', json.dumps(before, ensure_ascii=False) if before else None
        cur = conn.execute('INSERT INTO emotion_correction (run_id, event_id, beat_id, option_id, cast_id, rule_delta, '
                           'old_emotion, new_emotion, reason, round, status, check_note, seed_before_json, created_at) '
                           'VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                           tuple(row[k] for k in ('run_id', 'event_id', 'beat_id', 'option_id', 'cast_id',
                                                  'rule_delta', 'old_emotion', 'new_emotion', 'reason', 'round',
                                                  'status', 'check_note', 'seed_before_json', 'created_at')))
        row['correction_id'] = cur.lastrowid
        out.append(row)
    return out


def revert(ctx, correction_id):
    conn = store.open_agent_db(ctx.agent_db)
    try:
        ensure_tables(conn)
        row = conn.execute('SELECT * FROM emotion_correction WHERE correction_id=?', (correction_id,)).fetchone()
        if row is None or row['status'] != 'applied':
            raise AgentqError('E301', f'correction {correction_id} is not an applied correction')
        later = conn.execute("SELECT max(correction_id) FROM emotion_correction WHERE status='applied' AND option_id=? "
                             'AND cast_id=?', (row['option_id'], row['cast_id'])).fetchone()[0]
        if later != correction_id:
            raise AgentqError('E302', f'correction {later} came later on this cell; revert that one first')
        before = json.loads(row['seed_before_json']) if row['seed_before_json'] else None
        _restore_override(ctx.seed_dir, row['option_id'], row['cast_id'], before)
        with store.transaction(conn):
            conn.execute("UPDATE emotion_correction SET status='reverted', reverted_at=? WHERE correction_id=?",
                         (utc_now(), correction_id))
        print(f'EMOTION_REVERTED {correction_id} {row["option_id"]} {row["cast_id"]} '
              f'{row["new_emotion"]} -> {(before or {}).get("emotion_id") or row["old_emotion"]}')
        return 0
    finally:
        conn.close()


def report_rows(conn, event=None):
    ensure_tables(conn)
    sql, args = 'SELECT * FROM emotion_correction', ()
    if event:
        sql, args = sql + ' WHERE event_id=?', (event,)
    return [dict(r) for r in conn.execute(sql + ' ORDER BY correction_id', args)]


def line(r):
    return (f'EMOTION {r["status"]} #{r["correction_id"]} round={r["round"]} {r["option_id"]} {r["cast_id"]} '
            f'{r["old_emotion"]} -> {r["new_emotion"]}: {r["reason"]}' + (f' [{r["check_note"]}]' if r['check_note'] else ''))


def cmd_list(ctx, event=None):
    conn = store.open_agent_db(ctx.agent_db)
    try:
        for r in report_rows(conn, event):
            print(line(r))
        return 0
    finally:
        conn.close()


# ------------------------------------------------------------------------------------------------ redo

def redo(ctx, event, canned=None, record=None, timeout=None, workers=4):
    """One correction round for the applied first-round corrections of one seed event (see the module doc)."""
    from . import cardgen, cards, gatectx, linegen
    conn = store.open_agent_db(ctx.agent_db)
    try:
        ensure_tables(conn)
        todo = [dict(r) for r in conn.execute("SELECT * FROM emotion_correction WHERE event_id=? AND status='applied' "
                                              'AND round=1 AND redone_at IS NULL ORDER BY correction_id', (event,))]
        if not todo:
            print(f'EMOTION_REDO {event} none')
            return 0
        beats = sorted({r['beat_id'] for r in todo})
        last_card = conn.execute('SELECT coalesce(max(card_id), 0) FROM card_candidate').fetchone()[0]
        last_cand = conn.execute('SELECT coalesce(max(candidate_id), 0) FROM candidate').fetchone()[0]
    finally:
        conn.close()
    ids = ','.join(str(r['correction_id']) for r in todo)
    print(f'EMOTION_REDO {event} corrections={ids} beats={",".join(b.split(".")[-1] for b in beats)}')
    code = cardgen.cmd_card_gen(ctx, [event], canned=canned, record=record, timeout=timeout, workers=workers,
                                beats=[b.split('.')[-1] for b in beats], fresh=True)
    if code:
        print(f'EMOTION_REDO_HOLD {event}: card gen failed')
        return code
    conn = store.open_agent_db(ctx.agent_db)
    try:
        new_cards = conn.execute("SELECT * FROM card_candidate WHERE kind='option_card' AND event_id=? AND card_id>? "
                                 "AND review_status='pending' ORDER BY card_id", (event, last_card)).fetchall()
        held = []
        with store.transaction(conn):
            for card in new_cards:
                if card['check_status'] == 'fail':
                    held.append(card['card_id'])
                    continue
                cards.decide(conn, card['card_id'], 'approve', ACTOR,
                             f'F175 correction round (corrections {ids}): the rule emotion changed, card rewritten')
                print(f'EMOTION_CARD_APPROVED {card["card_id"]} {card["beat_id"]} by {ACTOR}')
        if held:
            print(f'EMOTION_REDO_HOLD {event}: new option cards {held} fail their checks; the Founder decides')
            return 1
    finally:
        conn.close()
    # F176 (Founder: 「이건 당연한 것」): a rewritten card changes every heroine's context in that beat, so every
    # heroine's reaction lines of the rewritten beats are regenerated and reviewed again, not only the corrected cells
    options = sorted({o for card in new_cards for o in json.loads(card['draft_json'])['optionIDs']})
    code = linegen.cmd_linegen(ctx, [event], options=options, canned=canned, record=record, timeout=timeout,
                               workers=workers, refresh=False)
    conn = store.open_agent_db(ctx.agent_db)
    try:
        q = ','.join('?' for _ in options)
        rows = conn.execute(f"SELECT * FROM candidate WHERE event_id=? AND candidate_id>? AND unit_kind='reaction' "
                            f"AND slot_id IN ({q}) AND review_status='pending' ORDER BY candidate_id",
                            (event, last_cand, *options)).fetchall()
    finally:
        conn.close()
    if not rows:
        print(f'EMOTION_REDO_HOLD {event}: no new line for the corrected cells (linegen exit {code})')
        return 1
    got = gatectx.review(ctx, rows, canned, record, timeout, workers, round_=2)
    conn = store.open_agent_db(ctx.agent_db)
    try:
        with store.transaction(conn):
            conn.executemany('UPDATE emotion_correction SET redone_at=? WHERE correction_id=?',
                             [(utc_now(), r['correction_id']) for r in todo])
    finally:
        conn.close()
    founder = [c for c in got.get('corrections', []) if c['status'] == 'founder']
    print(f'EMOTION_REDO_DONE {event} lines={len(rows)} founder={len(founder)}')
    return 1 if got['failures'] else 0

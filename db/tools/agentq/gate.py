"""Manuscript review gate (Founder 2026-11-27): AI candidate -> automatic reviewer -> human decision -> promotion.

Line graph PR revision (Founder 2026-11-29): the automatic reviewer is `manuscript_gate.v3` (the packet and axes of v1 plus
the `natural` axis: the Korean must read as speech; the `tone` axis has its own criteria per score class, +5, 0 and -5).
v2 (natural axis, one criterion for all classes) stays stored and no longer counts. A review row records its prompt; the status of a candidate looks at
the reviews of the CURRENT prompt only (older reviews stay stored, and a decision is checked with the prompt of the review
it was made on). A current review whose score is HUMAN_CHECK_SCORE or lower (for -5, the lower score of the two routes)
makes the status `needs_human`: a label for the site (「사람 확인」), not a machine reject and not a refusal: the human
decision is the resolution. The editor reading is `editor_reading.v7` by default (the wording of editor_reading.v1, the v5-era reader, with a revision
per speech tier): one call per candidate, the full revised line of every tier on `revise`; the v3 span edits with the local-edit check (below) are the old path (`--reading-prompt`).

Flow (one implementation; the collab site and the CLI write the same decision rows):
  1. `gate review`: one reviewer run per event (and generator route) over every pending or approved candidate that
     has no review for its current lines on this route. The packet is the line-review event packet (same scenes,
     mood, flow, manuscript lines, rule cells, voice profiles; linereview.event_packets) plus `candidates`
     (lines per tier, base tier first, the manuscript line it replaces, rule delta and tag, the relation-source
     block, reachable stages, voice verdict). Output kind `manuscript_gate` v2 is parsed by linereview.validate_review
     (L-codes; L011 verdicts). Stored in `gate_review` with host/provider/model/effort, run ID, input and output
     hashes. The automatic status is pass only when the model verdict is pass, the voice checker is not fail and the
     emotion tag fits the rule (tag_status ok).
     Automatic status of a candidate (`review_state`, the one place it is computed; `gate list`, `gate export`,
     `gate decide`, `gate promote` and `review verify` all read it): a reaction whose rule delta is -5 is the one
     reviewers disagree on most, so it is auto pass only when BOTH route families (Grok and Claude) have a current
     review and both pass (Founder decision F127). With only one family reviewed and no fail the status is
     `needs_second_review`; `gate review --needs-second` runs the missing family for exactly those candidates.
     Every other candidate is judged by its latest review, as before.
  1b. `gate read` (Founder 2026-11-28, before the collab site): a model reads each candidate in its event flow. The
     packet is the whole event manuscript with the candidate in its slot, the heroine's persona digest, the relation
     block, the rule delta and tag (editor_reading.v3, one run per candidate). The reply is `pass`, `reject` or
     `revise`. A revise reply is not a rewritten line: it names, for EVERY speech tier the candidate has, the exact
     span of that tier's draft to change and the replacement for that span only (`edits`). The one parser
     (`validate_reading`) builds each tier's revision from those spans and hands draft and revision to `localedit`:
     a revision that is not a local edit (other words changed, sentences reordered or added, a question turned into
     a statement, over the edit budget, a tier left out or edited differently) is dropped and the candidate keeps
     its draft with status `revise_rejected_overedit`. A valid revision is voice-checked again (all tiers together).
     Stored in `gate_reading`. `gate export` and the collab site carry only candidates whose current reading passes
     (pass, revise_rejected_overedit, or revise with a voice check of pass or warn), together with the reading and
     any proposed revision.
  2. `gate decide ID pass|reject|edit-pass` (or a collab `review.decision` pulled by `collab pull --accept-reviews`):
     the human decision, with edited lines voice-checked like `review edit`. Stored in `gate_decision`.
  3. `gate promote [IDS] --write-manuscript`: the passing candidate becomes the heroine's reaction item in the
     authored lines file (docs/design/scene-fill/lines/<event>.json), same position (so the same seed line ID,
     presence condition and beat_id), text in the event's register for her (relation base tier), the other tiers
     and the provenance in `generated`. Its override row (if any) is removed in the same job, seed-scenes rebuilds
     the seed from the manuscript on a staged copy, the seed is validated, and the files are replaced under a DB-06
     job (`manuscript_promote`): a crash rolls back to the before-bytes. One writer per row: promoted items are
     written only here (`collab apply` refuses to edit them), override rows only by `review approve`.
  4. `gate revert ID --write-manuscript` puts back the item the promotion replaced (same job and rollback).
  5. `gate withdraw [IDS] --write-manuscript` makes a human reject of an approved line take effect: its override row
     leaves `agent-approved.jsonl`, the seed is rebuilt and the candidate becomes rejected (same job and rollback).
`review verify` covers promoted items: queue status, run and input hash, lines and tag, decision and job, and the
seed provenance rows (a slot may not be both promoted and in the override source).
"""
import json, pathlib
from .hashing import AgentqError, FormatError, canonical, input_hash, sha256_bytes, sha256_text, utc_now
from . import contracts, jobs, linereview, linesonly, localedit, output, packet as packetmod, runner, store
from .seedwrite import SEED_WARNING, effective_lines, refuse_repo_authority

# manuscript_gate.v2 (line graph PR revision, 2026-11-29): v1 plus the `natural` axis (the Korean must read as speech);
# v3: the `tone` axis with its own criteria per score class (+5 warm and specific, 0 neutral, -5 hurt shown not named).
# A review row records the prompt it was made with (rows from before the column are v1). The status of a candidate is
# computed from the reviews of the CURRENT prompt only; older reviews stay stored. A decision keeps the review it was
# made on, and that review's own prompt decides how the decision is checked afterwards.
PROMPT_ID = 'manuscript_gate.v3'
LEGACY_PROMPT_ID = 'manuscript_gate.v1'
# A current-prompt review whose score is this or lower asks for a human check (status `needs_human`), even when the
# model's verdict is pass. For a -5 candidate the lower score of the two routes counts. It is a label, not a gate:
# the human decision on the site (pass, edit-pass or reject) is the resolution, so decide and promote do not refuse it.
HUMAN_CHECK_SCORE = 3
NEEDS_HUMAN = 'needs_human'
OUTPUT_SCHEMA_VERSION = 2
DESIGN_EVENT = contracts.eventsys_module('event_table').design_event_by_game()   # game event ID -> design event ID
TIER_KO = {'polite': '해요체', 'casual': '반말'}
TAG_KO = {'sulk': '삐짐', 'jealousy': '질투', 'hurt': '서운함', 'disappointment': '실망', 'wariness': '경계',
          'flutter': '설렘', 'moved': '감동'}
# F127: -5 reactions need both route families to pass before they count as auto pass.
TWO_ROUTE_DELTA = -5
REQUIRED_ROUTES = ('grok', 'claude')
NEEDS_SECOND = 'needs_second_review'
GATE_DDL = """
CREATE TABLE IF NOT EXISTS gate_review (
  review_id      INTEGER PRIMARY KEY,
  candidate_id   INTEGER NOT NULL REFERENCES candidate(candidate_id),
  lines_sha256   TEXT NOT NULL,
  host           TEXT NOT NULL,
  provider       TEXT NOT NULL,
  model          TEXT NOT NULL,
  effort         TEXT NOT NULL,
  run_id         TEXT NOT NULL,
  input_hash     TEXT NOT NULL,
  output_sha256  TEXT NOT NULL,
  reported_model TEXT,
  verdict        TEXT NOT NULL CHECK (verdict IN ('pass','fail')),
  auto_status    TEXT NOT NULL CHECK (auto_status IN ('pass','fail')),
  score          INTEGER NOT NULL CHECK (score BETWEEN 1 AND 5),
  flags_json     TEXT NOT NULL CHECK (json_valid(flags_json)),
  note           TEXT NOT NULL,
  reviewed_at    TEXT NOT NULL,
  prompt_id      TEXT,
  context_hash   TEXT,   -- manuscript_gate.v4 (generation frame PR 5): blocks 1-5 + generation prompt it read
  script_hash    TEXT    -- and the script (block 6) it read; NULL for the reviews of scene packets
);
CREATE UNIQUE INDEX IF NOT EXISTS gate_review_once ON gate_review(candidate_id, lines_sha256, provider, model, effort,
  coalesce(prompt_id, 'manuscript_gate.v1'));
CREATE TABLE IF NOT EXISTS gate_decision (
  decision_id    INTEGER PRIMARY KEY,
  candidate_id   INTEGER NOT NULL REFERENCES candidate(candidate_id),
  review_id      INTEGER REFERENCES gate_review(review_id),
  decision       TEXT NOT NULL CHECK (decision IN ('pass','reject','edit_pass')),
  lines_json     TEXT CHECK (lines_json IS NULL OR json_valid(lines_json)),
  voice_status   TEXT CHECK (voice_status IN ('pass','warn','fail')),
  over_auto      INTEGER NOT NULL DEFAULT 0 CHECK (over_auto IN (0,1)),
  actor          TEXT NOT NULL,
  source         TEXT NOT NULL CHECK (source IN ('cli','collab')),
  source_ref     TEXT,
  note           TEXT,
  decided_at     TEXT NOT NULL,
  promoted_job   TEXT,
  reverted_job   TEXT,
  reviewer       TEXT,
  CHECK (decision <> 'edit_pass' OR (lines_json IS NOT NULL AND voice_status IN ('pass','warn')))
);
CREATE UNIQUE INDEX IF NOT EXISTS gate_decision_source ON gate_decision(source_ref) WHERE source_ref IS NOT NULL;
CREATE TABLE IF NOT EXISTS gate_reading (
  reading_id     INTEGER PRIMARY KEY,
  candidate_id   INTEGER NOT NULL REFERENCES candidate(candidate_id),
  lines_sha256   TEXT NOT NULL,
  provider       TEXT NOT NULL,
  model          TEXT NOT NULL,
  effort         TEXT NOT NULL,
  prompt_id      TEXT NOT NULL DEFAULT 'editor_reading.v1',
  run_id         TEXT NOT NULL,
  input_hash     TEXT NOT NULL,
  output_sha256  TEXT NOT NULL,
  reported_model TEXT,
  verdict        TEXT NOT NULL CHECK (verdict IN ('pass','revise','reject','revise_rejected_overedit')),
  reading        TEXT NOT NULL,
  revision_json  TEXT CHECK (revision_json IS NULL OR json_valid(revision_json)),
  revision_check TEXT CHECK (revision_check IS NULL OR revision_check IN ('pass','warn','fail')),
  proposal_json  TEXT CHECK (proposal_json IS NULL OR json_valid(proposal_json)),
  read_at        TEXT NOT NULL,
  rules_hash     TEXT,
  context_hash   TEXT,   -- editor_reading.v8 (generation frame PR 5): the context and script hashes it read,
  script_hash    TEXT,
  read_unit      TEXT CHECK (read_unit IS NULL OR read_unit IN ('candidate','event')),   -- NULL = one per candidate
  CHECK ((verdict = 'revise') = (revision_json IS NOT NULL))
);
CREATE UNIQUE INDEX IF NOT EXISTS gate_reading_once ON gate_reading(candidate_id, lines_sha256, provider, model, effort,
  prompt_id, coalesce(read_unit, 'candidate'));
"""


_READING_COLS = ('reading_id, candidate_id, lines_sha256, provider, model, effort, run_id, input_hash, output_sha256, '
                 'reported_model, verdict, reading, revision_json, revision_check, read_at')


def _migrate_reading_table(conn):
    """gate_reading v1 -> v2 (editor_reading.v2): adds prompt_id and proposal_json, widens the verdict check with
    revise_rejected_overedit, and makes the unique key include the prompt so a new prompt re-reads without losing the
    old reading. SQLite cannot alter a CHECK, so the table is rebuilt; every row is kept (prompt_id editor_reading.v1)."""
    cols = [r[1] for r in conn.execute('PRAGMA table_info(gate_reading)')]
    if not cols or 'prompt_id' in cols:
        return
    new_table = GATE_DDL[GATE_DDL.index('CREATE TABLE IF NOT EXISTS gate_reading'):
                         GATE_DDL.index('CREATE UNIQUE INDEX IF NOT EXISTS gate_reading_once')]
    script = ('BEGIN IMMEDIATE;\nDROP INDEX IF EXISTS gate_reading_once;\nALTER TABLE gate_reading RENAME TO gate_reading_v1;\n'
              + new_table.replace('IF NOT EXISTS ', '') +
              f"INSERT INTO gate_reading ({_READING_COLS}, prompt_id) SELECT {_READING_COLS}, 'editor_reading.v1' "
              'FROM gate_reading_v1;\nDROP TABLE gate_reading_v1;\n'
              'CREATE UNIQUE INDEX gate_reading_once ON gate_reading(candidate_id, lines_sha256, provider, model, effort, '
              'prompt_id);\nCOMMIT;')
    try:
        conn.executescript(script)
    except Exception:
        if conn.in_transaction:
            conn.execute('ROLLBACK')
        raise


def _add_columns(conn):
    """Line graph PR (2026-11-29), additive columns on queues that already have the gate tables.
    gate_decision.reviewer: who decided (the site reviewer's name from the change store for a site decision; the actor
    for a CLI decision), while `actor` stays the account that wrote the row (the one running `collab pull`).
    gate_reading.rules_hash: the hash of the pinned editing rules the reading was made under (readings made before
    the column existed have none and do not count for the export)."""
    for table, column in (('gate_decision', 'reviewer'), ('gate_reading', 'rules_hash'),
                          ('gate_review', 'context_hash'), ('gate_review', 'script_hash'),
                          ('gate_reading', 'context_hash'), ('gate_reading', 'script_hash')):
        if column not in [r[1] for r in conn.execute(f'PRAGMA table_info({table})')]:
            conn.execute(f'ALTER TABLE {table} ADD COLUMN {column} TEXT')
    # generation frame PR 5: the reading A/B stores a per-candidate and a heroine x event reading of the same lines
    if 'read_unit' not in [r[1] for r in conn.execute('PRAGMA table_info(gate_reading)')]:
        conn.execute("ALTER TABLE gate_reading ADD COLUMN read_unit TEXT CHECK (read_unit IS NULL OR "
                     "read_unit IN ('candidate','event'))")
    sql = conn.execute("SELECT sql FROM sqlite_master WHERE type='index' AND name='gate_reading_once'").fetchone()
    if sql is not None and 'read_unit' not in sql[0]:
        conn.execute('DROP INDEX gate_reading_once')
        conn.execute("CREATE UNIQUE INDEX gate_reading_once ON gate_reading(candidate_id, lines_sha256, provider, model, "
                     "effort, prompt_id, coalesce(read_unit, 'candidate'))")


def _add_review_prompt(conn):
    """gate_review.prompt_id (additive column; rows from before it are manuscript_gate.v1) and the unique key that
    includes it, so a review under a new prompt is a new row and the older review stays stored."""
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='gate_review'").fetchone():
        return
    if 'prompt_id' not in [r[1] for r in conn.execute('PRAGMA table_info(gate_review)')]:
        conn.execute('ALTER TABLE gate_review ADD COLUMN prompt_id TEXT')
    sql = conn.execute("SELECT sql FROM sqlite_master WHERE type='index' AND name='gate_review_once'").fetchone()
    if sql is not None and 'prompt_id' not in sql[0]:
        conn.execute('DROP INDEX gate_review_once')


def ensure_tables(conn):
    _migrate_reading_table(conn)
    _add_review_prompt(conn)
    conn.executescript(GATE_DDL)
    _add_columns(conn)


def lines_sha(lines):
    return sha256_text(canonical(lines))


# ------------------------------------------------------------------ manuscript helpers

def lines_dir_for(ctx):
    path = getattr(ctx, 'lines_dir', None)
    return pathlib.Path(path) if path else None


def _design(event_id):
    ev = DESIGN_EVENT.get(event_id)
    if ev is None:
        raise AgentqError('G020', f'not a scene-fill event: {event_id}')
    return ev


def _scene_id(beat_id):
    """Design scene ID of a seed beat ID (p3.common.m05.b3 -> m05.b3), by the event table."""
    row = contracts.eventsys_module('event_table').by_game(beat_id)
    return row['prefix'] + '.' + beat_id[len(row['gameEventID']) + 1:] if row else beat_id


def _option_key(option_id):
    return option_id.split('.choice.', 1)[1]


def _speaker(cast_id):
    return contracts.tools_module('voice.relations').cast(cast_id)['speakerID']


def read_doc(lines_dir, event_id):
    return json.loads((pathlib.Path(lines_dir) / f'{_design(event_id)}.json').read_text(encoding='utf-8'))


def dump_doc(doc):
    return (json.dumps(doc, ensure_ascii=False, indent=1) + '\n').encode('utf-8')


def _scene(doc, beat_id):
    scene = next((s for s in doc['scenes'] if s['sceneID'] == _scene_id(beat_id)), None)
    if scene is None:
        raise AgentqError('G021', f'scene not in the manuscript: {beat_id}')
    return scene


def _reactions(doc, beat_id, option_id):
    scene = _scene(doc, beat_id)
    opt = next((o for o in scene.get('options', []) if o.get('key') == _option_key(option_id)), None)
    if opt is None or 'textByFocus' in opt:
        raise AgentqError('G021', f'option has no reaction list in the manuscript: {option_id}')
    return opt.setdefault('reactions', [])


def _field(cand, name, default):
    return cand[name] if name in cand.keys() and cand[name] is not None else default


def cell_key(cand):
    """The candidate's cell (F157, design 9.1): unit kind, event, beat, slot, cast, variant key."""
    return (_field(cand, 'unit_kind', 'reaction'), cand['event_id'], cand['beat_id'],
            _field(cand, 'slot_id', cand['option_id']), cand['cast_id'], _field(cand, 'variant_key', ''))


def _turn_order(turn):
    """Sort key of a turn ID: `<beat>.t<order>` by order, then `<beat>.talk<k>.<key>` answers (design 9.1)."""
    tail = turn.rsplit('.t', 1)[-1] if '.talk' not in turn else ''
    if tail.isdigit():
        return (0, int(tail), turn)
    return (1, 0, turn)


def manuscript_slot(doc, cand, create=False):
    """(item list, index of the cell's item or None) for a candidate cell in the manuscript.

    reaction with the base key '': the option's reaction list and the heroine's reaction item (one per option and
    heroine). reaction with a variant key: that item's `variants` and the entry with the key; the base reaction item
    must be there (a variant folds into it, design 9.2). beat_line: the scene's body `lines` and the line with that
    `turn`. Other unit kinds are not promoted into the manuscript yet. create: attach an empty `variants` list to the
    base item when it has none (promotion only; reads never change the document)."""
    kind, key = _field(cand, 'unit_kind', 'reaction'), _field(cand, 'variant_key', '')
    if kind == 'beat_line':
        lines = _scene(doc, cand['beat_id']).setdefault('lines', [])
        slot = _field(cand, 'slot_id', None)
        return lines, next((i for i, item in enumerate(lines) if item.get('turn') == slot), None)
    if kind != 'reaction':
        raise AgentqError('G021', f'{kind} cells are not promoted into the manuscript yet: candidate {cand["candidate_id"]}')
    reactions = _reactions(doc, cand['beat_id'], cand['option_id'])
    sp = _speaker(cand['cast_id'])
    idx = next((i for i, item in enumerate(reactions) if item.get('speaker') == sp), None)
    if key == '':
        return reactions, idx
    if idx is None:
        raise AgentqError('G021', f'variant {key!r} of {cand["option_id"]} {cand["cast_id"]} needs her base reaction '
                                  'line in the manuscript first')
    if create:
        reactions[idx].setdefault('variants', [])
    variants = reactions[idx].get('variants', [])
    return variants, next((i for i, item in enumerate(variants) if item.get('key') == key), None)


def promoted_rows(lines_dir):
    """{candidateID: override-shaped row} for every promoted manuscript item (`generated`)."""
    out = {}
    if lines_dir is None or not pathlib.Path(lines_dir).is_dir():
        return out
    seed_mod = contracts.eventsys_module('scene_seed')
    for ev_seed, ev in DESIGN_EVENT.items():
        path = pathlib.Path(lines_dir) / f'{ev}.json'
        if not path.exists():
            continue
        doc = json.loads(path.read_text(encoding='utf-8'))
        for scene in doc['scenes']:
            beat = f"{ev_seed}.{scene['sceneID'].split('.', 1)[1]}"
            for item in scene.get('lines', []):
                if 'generated' in item:   # a promoted beat_line (body line with its turn)
                    cid = seed_mod.SPEAKER_CAST.get(item['speaker'])
                    row = seed_mod.promoted_override(item, cid, doc['registers'][cid])
                    row.update({'eventID': ev_seed, 'beatID': beat, 'optionID': None, 'speakerID': item['speaker'],
                                'turn': item.get('turn')})
                    out[row['candidateID']] = row
            for opt in scene.get('options', []):
                for item in opt.get('reactions', []):
                    cid = seed_mod.SPEAKER_CAST.get(item['speaker'])
                    keyed = [(v['key'], v) for v in item.get('variants', []) if 'generated' in v]
                    for key, source in ([('', item)] if 'generated' in item else []) + keyed:
                        row = seed_mod.promoted_override(source, cid, doc['registers'][cid])
                        # The slot tuple linesonly compares carries the cell's variant key in `stage` for a keyed
                        # line (an override row is always a base cell, stage None), so a keyed cell never collides.
                        row.update({'eventID': ev_seed, 'beatID': beat, 'optionID': f'{beat}.choice.{opt["key"]}',
                                    'speakerID': item['speaker'], 'variantKey': key, 'stage': key or None})
                        out[row['candidateID']] = row
    return out


# ------------------------------------------------------------------ automatic review

def review_prompt(row):
    """The prompt a review row was made with (a row from before the column is v1)."""
    return row['prompt_id'] or LEGACY_PROMPT_ID


# generation frame PR 5: a line written by the line context (heroine_reaction.v10) is reviewed by manuscript_gate.v4,
# which reads the generation's own context (gatectx.py); every other candidate keeps manuscript_gate.v3.
CONTEXT_PROMPT_ID = 'manuscript_gate.v7'   # F176 one review that also edits; v7 reads the word-choice rule (2026-12-01)
CONTEXT_REVIEW_PROMPTS = ('manuscript_gate.v6', CONTEXT_PROMPT_ID)   # v6 still counts for heroine_reaction.v10 lines
CURRENT_REVIEW_PROMPTS = (PROMPT_ID, *CONTEXT_REVIEW_PROMPTS)


def current_review_prompt(conn, cand):
    """The review prompt whose reviews count for this candidate now."""
    from . import gatectx
    return gatectx.gate_id_for(conn, cand) if gatectx.is_v10(conn, cand) else PROMPT_ID


def _latest_review(conn, cand_id, sha=None, prompt=None):
    """The latest review of a candidate under `prompt` (default: the current review prompt)."""
    sql = ('SELECT * FROM gate_review WHERE candidate_id=? AND coalesce(prompt_id, ?)=?'
           + (' AND lines_sha256=?' if sha else '') + ' ORDER BY review_id DESC LIMIT 1')
    args = (cand_id, LEGACY_PROMPT_ID, prompt or PROMPT_ID) + ((sha,) if sha else ())
    return conn.execute(sql, args).fetchone()


def _auto_of(cand, edit_voice=None):
    """Automatic status of one review row. A human edit keeps the model's judgement and re-takes the voice part
    from the edit (`edit_voice`: the edited lines' voice status)."""
    if edit_voice is None:
        return lambda r: r['auto_status']
    return lambda r: 'pass' if (r['verdict'] == 'pass' and edit_voice != 'fail' and cand['tag_status'] == 'ok') else 'fail'


def review_state(conn, cand, sha=None, auto_of=None, prompt=None):
    """The one place the automatic status of a candidate is computed (F127, and the human check below).

    Looks at the reviews of the candidate's lines (`sha`, default the current lines) made with `prompt` (default: the
    current review prompt; a decision made on an older review asks with that review's prompt). A -5 candidate uses
    the latest review of each route family; `fail` if any of them fails, `needs_second_review` if the rest pass but
    a family in REQUIRED_ROUTES has no review, `needs_human` if every review passes but the score (for -5, the
    lower of the two routes) is HUMAN_CHECK_SCORE or lower (current prompt only: the scores of an older prompt were
    not given for this rule), else `pass`. Any other candidate uses its latest review alone.
    Returns None without a review, else {status, reviews (oldest first), latest, missing (route families)}."""
    sha = sha or lines_sha(effective_lines(cand))
    prompt = prompt or current_review_prompt(conn, cand)
    rows = conn.execute('SELECT * FROM gate_review WHERE candidate_id=? AND lines_sha256=? AND '
                        'coalesce(prompt_id, ?)=? ORDER BY review_id',
                        (cand['candidate_id'], sha, LEGACY_PROMPT_ID, prompt)).fetchall()
    if not rows:
        return None
    verdict_of = auto_of or _auto_of(cand)
    if cand['rule_delta'] == TWO_ROUTE_DELTA and prompt not in CONTEXT_REVIEW_PROMPTS:   # F176: one review, v10 lines
        by_route = {}
        for r in rows:
            by_route[r['provider']] = r
        used = sorted(by_route.values(), key=lambda r: r['review_id'])
        missing = [p for p in REQUIRED_ROUTES if p not in by_route]
    else:
        used, missing = [rows[-1]], []
    if any(verdict_of(r) != 'pass' for r in used):
        status = 'fail'
    elif missing:
        status = NEEDS_SECOND
    elif prompt in CURRENT_REVIEW_PROMPTS and min(r['score'] for r in used) <= HUMAN_CHECK_SCORE:
        status = NEEDS_HUMAN
    else:
        status = 'pass'
    return {'status': status, 'reviews': used, 'latest': used[-1], 'missing': missing}


def _latest_decision(conn, cand_id):
    return conn.execute('SELECT * FROM gate_decision WHERE candidate_id=? ORDER BY decision_id DESC LIMIT 1',
                        (cand_id,)).fetchone()


def final_lines(cand, decision=None):
    if decision is not None and decision['decision'] == 'edit_pass':
        return json.loads(decision['lines_json'])
    return effective_lines(cand)


def _ordered(lines, base):
    order = [base] + [t for t in contracts.SPEECH_TIERS if t != base]
    return {t: lines[t] for t in order if t in lines}


def _voice_effective(cand):
    return cand['edited_voice_status'] if cand['edited_lines_json'] is not None else cand['voice_status']


def candidate_item(ctx, conn, cand, docs, seed_lines):
    run = conn.execute('SELECT * FROM agent_run WHERE run_id=?', (cand['run_id'],)).fetchone()
    pkt = packetmod.beat_packet(json.loads(run['packet_json']), cand['beat_id']) if run else {}
    rel = (pkt.get('sceneContext') or {}).get('relation')
    if not rel:
        relmod = contracts.tools_module('voice.relations')
        # The same pre-F134 block a stored run packet carries, so the review/reading packets do not change.
        rel = relmod.without_relation_table(
            relmod.spec(cand['cast_id'], pkt.get('month'), relmod.before_meeting_for(cand['cast_id'], cand['event_id'])))
    option = next((o for o in pkt.get('options') or [] if o.get('optionID') == cand['option_id']), {})
    doc = docs.setdefault(cand['event_id'], read_doc(ctx_lines_dir(ctx), cand['event_id']))
    reactions, idx = manuscript_slot(doc, cand)
    sp = _speaker(cand['cast_id'])
    replaced_id = next((r['line_id'] for r in sorted(seed_lines, key=lambda r: r['seq'])
                        if r['option_id'] == cand['option_id'] and r['speaker_id'] == sp), None) if idx is not None else None
    findings = json.loads(cand['voice_findings_json'] or '{}')
    codes = sorted({i.get('code') for v in (findings.values() if isinstance(findings, dict) else [])
                    for i in (v if isinstance(v, list) else []) if isinstance(i, dict) and i.get('code')})
    return {'lineID': f'cand.{cand["candidate_id"]}', 'candidateID': cand['candidate_id'],
            'scene': _scene_id(cand['beat_id']), 'optionID': cand['option_id'], 'optionText': option.get('text'),
            'speaker': linereview.NAMES.get(sp, sp), 'castID': cand['cast_id'],
            'replacesLineID': replaced_id, 'manuscriptText': reactions[idx]['text'] if idx is not None else None,
            'lines': _ordered(effective_lines(cand), rel['baseTier']), 'baseTier': rel['baseTier'],
            'ruleDelta': cand['rule_delta'], 'ruleTag': option.get('ruleTag', cand['emotion_tag']),
            'relation': rel, 'stages': pkt.get('affectionStage'), 'voice': _voice_effective(cand),
            'voiceCodes': codes,
            # Generation frame (design 4, 5.4): stored once generation PR 4-5 add the columns; None before.
            'relationRead': run['relation_read'] if run is not None and 'relation_read' in run.keys() else None,
            'scriptHash': cand['script_hash'] if 'script_hash' in cand.keys() else None}


def ctx_lines_dir(ctx):
    path = lines_dir_for(ctx)
    if path is None:
        raise AgentqError('G022', 'no manuscript folder for this seed (lines_dir)')
    return path


def _seed_lines(ctx, event_id):
    path = pathlib.Path(ctx.seed_dir) / 'event_line.jsonl'
    return [r for r in (json.loads(l) for l in path.read_text(encoding='utf-8').splitlines() if l.strip())
            if r['event_id'] == event_id and r['section'] == 'response']


def _execution(ctx):
    if getattr(ctx, 'execution', None):
        return dict(ctx.execution)
    reg = packetmod.load_registry(ctx.registry_path)
    return {k: reg['execution'][k] for k in ('host', 'provider', 'model', 'effort')}


def gate_bundle(packet, execution, prompt_bytes):
    return {'packet': packet, 'prompt': {'templateID': PROMPT_ID, 'sha256': sha256_bytes(prompt_bytes)},
            'outputSchemaVersion': OUTPUT_SCHEMA_VERSION, 'execution': execution}


def cmd_review(ctx, ids=None, event=None, canned=None, record_dir=None, timeout=None, live_missing=False,
               needs_second=False, split_by_cast=False, workers=1):
    """Automatic reviewer over candidates without a current review on this route. Exit 1 if any run failed.
    `needs_second`: only the -5 candidates whose status is `needs_second_review` and that lack a review from this
    route's family (choose the missing family with the global `--route`, e.g. `--route claude:<model>:<effort>`).
    `split_by_cast`: one run per event AND heroine instead of one per event (the line graph asks for several drafts of
    every line, so an event holds three times the candidates); `workers` of those runs side by side."""
    execution = _execution(ctx)
    prompt_bytes = pathlib.Path(ctx.prompt_path).with_name(PROMPT_ID + '.md').read_bytes()
    conn = store.open_agent_db(ctx.agent_db)
    try:
        ensure_tables(conn)
        sql = "SELECT * FROM candidate WHERE review_status IN ('pending','approved')"
        args = []
        if ids:
            sql += f' AND candidate_id IN ({",".join("?" for _ in ids)})'
            args += list(ids)
        if event:
            sql += ' AND event_id=?'
            args.append(event)
        rows = [r for r in conn.execute(sql + ' ORDER BY candidate_id', args)
                if r['event_id'] in DESIGN_EVENT or r['unit_kind'] == 'aside']    # an aside has no event (PR 8)
        from . import gatectx
        v10, rows = gatectx.split_v10(conn, rows)
        if needs_second:
            v10 = [r for r in v10 for st in [review_state(conn, r)]
                   if st is not None and st['status'] == NEEDS_SECOND and execution['provider'] in st['missing']]
        v10_failures = 0
        if v10:    # lines of the line context: manuscript_gate.v4 on their own context (PR 5)
            got = gatectx.review(ctx, v10, canned, record_dir, timeout, workers, execution)
            v10_failures = got['failures']
            print(f'GATE_REVIEW_DONE v10 runs={got["runs"]}' + (f' failures={got["failures"]}' if got['failures'] else ''))
        if needs_second:
            waiting = []
            for r in rows:
                st = review_state(conn, r)
                if st is not None and st['status'] == NEEDS_SECOND:
                    waiting.append((r, st))
            rows = [r for r, st in waiting if execution['provider'] in st['missing']]
            if waiting and not rows:
                missing = sorted({p for _r, st in waiting for p in st['missing']})
                print(f'GATE_NEEDS_SECOND none for route {runner.route_label(execution)}: {len(waiting)} candidate(s) '
                      f'wait for {",".join(missing)}; pass --route <{missing[0]}>:<model>:<effort>')
            elif not waiting:
                print('GATE_NEEDS_SECOND none')
        todo = []
        for r in rows:
            sha = lines_sha(effective_lines(r))
            have = conn.execute('SELECT 1 FROM gate_review WHERE candidate_id=? AND lines_sha256=? AND provider=? '
                                'AND model=? AND effort=? AND coalesce(prompt_id, ?)=?',
                                (r['candidate_id'], sha, execution['provider'], execution['model'],
                                 execution['effort'], LEGACY_PROMPT_ID, PROMPT_ID)).fetchone()
            if have is None:
                todo.append(r)
            else:
                print(f'GATE_CACHED {r["candidate_id"]}')
        if not todo:
            print('GATE_REVIEW_DONE runs=0')
            return 1 if v10_failures else 0
        _meta, _rows, event_packets = linereview.event_packets(ctx.repo_root)
        failures = 0
        by_event = {}
        for r in todo:
            key = (r['event_id'], r['cast_id'] if split_by_cast else None)
            by_event.setdefault(key, []).append(r)
        jobs_ = []
        for (event_id, cast_key), cands in sorted(by_event.items(), key=lambda kv: (kv[0][0], kv[0][1] or '')):
            docs = {}
            seed_lines = _seed_lines(ctx, event_id)
            items = [candidate_item(ctx, conn, c, docs, seed_lines) for c in cands]
            packet = dict(event_packets[_design(event_id)], gatePacketVersion=1, candidates=items)
            bundle = gate_bundle(packet, execution, prompt_bytes)
            h = input_hash(bundle)
            prompt = (prompt_bytes.decode('utf-8')
                      .replace('{{packet}}', json.dumps(packet, ensure_ascii=False, sort_keys=True, separators=(',', ':')))
                      .replace('{{inputHash}}', h))
            use_canned = canned
            if canned and live_missing and not (pathlib.Path(canned) / h / 'receipt.json').is_file():
                use_canned = None
            jobs_.append({'event_id': event_id, 'label': event_id + (f'.{cast_key}' if cast_key else ''), 'cands': cands,
                          'items': items, 'packet': packet, 'h': h, 'prompt': prompt, 'canned': use_canned})

        def run_one(job):
            try:
                return runner.run(job['prompt'], job['h'], f'gate.{job["label"]}', execution, ctx.repo_root, ctx.runs_dir,
                                  canned=job['canned'], record_dir=record_dir, timeout=timeout,
                                  meta={'kind': 'manuscript_gate', 'eventID': job['event_id'],
                                        'candidateIDs': [c['candidate_id'] for c in job['cands']]})
            except AgentqError as e:
                return e

        if workers > 1 and len(jobs_) > 1:
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor(max_workers=min(workers, len(jobs_))) as pool:
                results = list(pool.map(run_one, jobs_))
        else:
            results = [run_one(j) for j in jobs_]
        for job, got in zip(jobs_, results):
            event_id, cands, items, packet, h = job['label'], job['cands'], job['items'], job['packet'], job['h']
            if isinstance(got, AgentqError):
                print(f'GATE_REVIEW {event_id} not_run {got.code}: {got.message}')
                failures += 1
                continue
            run_id, receipt = got
            if not (receipt.get('exit_code') == 0 and receipt.get('status') == 'provider_completed'):
                print(f'GATE_REVIEW {event_id} route_failed status={receipt.get("status")}')
                failures += 1
                continue
            raw = runner.agent_text(ctx.runs_dir, run_id, receipt.get('provider'))
            try:
                obj = linereview.validate_review(raw, packet, h, kind=linereview.GATE_KIND)
            except FormatError as e:
                print(f'GATE_REVIEW {event_id} format_failed {e.code}: {e.message} run={run_id}')
                failures += 1
                continue
            now = utc_now()
            with store.transaction(conn):
                for c, item in zip(cands, items):
                    v = next(x for x in obj['verdicts'] if x['lineID'] == item['lineID'])
                    flags = [f for f in obj['flags'] if f['lineID'] == item['lineID']]
                    auto = 'pass' if (v['verdict'] == 'pass' and _voice_effective(c) != 'fail'
                                      and c['tag_status'] == 'ok') else 'fail'
                    conn.execute(
                        'INSERT OR REPLACE INTO gate_review (candidate_id, lines_sha256, host, provider, model, effort, '
                        'run_id, input_hash, output_sha256, reported_model, verdict, auto_status, score, flags_json, '
                        'note, reviewed_at, prompt_id) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                        (c['candidate_id'], lines_sha(effective_lines(c)), execution['host'], execution['provider'],
                         execution['model'], execution['effort'], run_id, h, sha256_text(raw),
                         ','.join(receipt.get('reported_model_ids') or []) or None, v['verdict'], auto, v['score'],
                         canonical(flags), v['note'], now, PROMPT_ID))
                    state = review_state(conn, c)
                    print(f'GATE_REVIEW {c["candidate_id"]} model={v["verdict"]} auto={auto} score={v["score"]} '
                          f'flags={",".join(f["axis"] + ":" + f["fit"] for f in flags) or "-"} '
                          f'status={state["status"]} note={v["note"]}')
            print(f'GATE_RUN {event_id} run={run_id} hash={h[:16]} candidates={len(cands)} '
                  f'route={runner.route_label(execution)} elapsed={receipt.get("elapsed_seconds")}')
        print(f'GATE_REVIEW_DONE runs={len(by_event)}' + (f' failures={failures}' if failures else ''))
        return 1 if failures or v10_failures else 0
    finally:
        conn.close()


# ------------------------------------------------------------------ editor reading (Founder 2026-11-28)
READING_PROMPT_ID = 'editor_reading.v3'
READING_KIND = 'editor_reading'
READING_SCHEMA = 3
# editor_reading.v4 is v3 for a whole event in one call (readbatch.py): the same rules, the same parser core. It is an
# option the graph does not use: batching the reading dropped no quality that was measured, but the same revert that took
# generation back to one call per beat takes the reading back to one call per candidate.
BATCH_READING_PROMPT_ID = 'editor_reading.v4'
# editor_reading.v5 (line graph PR revision, 2026-11-29): one call per candidate, the pre-local-edit style of
# editor_reading.v1 for every tier: on `revise` the model writes the full revised line of EVERY tier. No pinned editing
# rules, no span checks (`localedit` stays for the old readings), no `revise_rejected_overedit`. The revision is
# voice-checked again like before.
READING_V5_ID = 'editor_reading.v5'
READING_SCHEMA_V5 = 5
# editor_reading.v6 (Founder 2026-11-29): v5 plus one rule, a revision never weakens the emotion direction of the draft
# (a -5 line keeps its hurt). Same reply (schema 5) and same parser; the current reading prompt.
READING_V6_ID = 'editor_reading.v6'
# editor_reading.v7 (Founder 2026-11-29, the default): the wording of editor_reading.v1 verbatim (the Korean prompt that
# revised 9 of the 15 lines of the v5-era chain, #7 #17 #19 ...), changed only in the lines that describe the reply, so
# that a candidate with two speech tiers gets a revision for each tier. No guidance sentence is added; v6's rule about the
# emotion direction is not in it. Same parser as v5 (reply schema 7).
READING_V7_ID = 'editor_reading.v7'
READING_SCHEMA_V7 = 7
READING_V5_FAMILY = (READING_V5_ID, READING_V6_ID, READING_V7_ID)
# editor_reading.v8 (generation frame PR 5): the wording of v7 on the line context of a heroine_reaction.v10 line (its
# generation's blocks 1-6 and relationRead; gatectx.py); the reply holds one reading per candidate of the call. It is
# the reading of the v10 lines; every other candidate keeps v7.
READING_V8_ID = 'editor_reading.v8'
DEFAULT_READING_PROMPT = READING_V7_ID
# prompt -> {'schema': reply version, 'rules': whether the prompt reads the pinned editing rules (its readings then
# carry the rules hash)}
READING_PROMPTS = {READING_PROMPT_ID: {'schema': READING_SCHEMA, 'rules': True},
                   BATCH_READING_PROMPT_ID: {'schema': 4, 'rules': True},
                   READING_V5_ID: {'schema': READING_SCHEMA_V5, 'rules': False},
                   READING_V6_ID: {'schema': READING_SCHEMA_V5, 'rules': False},
                   READING_V7_ID: {'schema': READING_SCHEMA_V7, 'rules': False},
                   READING_V8_ID: {'schema': 8, 'rules': False}}
# What the site and `gate export` accept: a reading made by a current prompt (and, for a prompt that reads the editing
# rules, under the current rules hash). Older readings stay stored.
REVIEW_EDIT_ID = CONTEXT_PROMPT_ID   # F176: the review writes the editor's revision as a reading row (read_unit event)
for _prompt in CONTEXT_REVIEW_PROMPTS:
    READING_PROMPTS[_prompt] = {'schema': 6, 'rules': False}
CURRENT_READING_PROMPTS = (READING_V7_ID, READING_V8_ID, *CONTEXT_REVIEW_PROMPTS)
# The pinned rules the readings that read rules (editor_reading.v3, v4) get: the editing rules and, since E6 points to
# it (2026-12-01), the word-choice rule.
READING_RULE_GROUPS = ('rules.editing', 'rules.wording')
READING_VERDICTS = ('pass', 'revise', 'reject')
OVEREDIT = 'revise_rejected_overedit'   # the model asked for a revision, the validator did not accept it: the draft stays


def reading_packet(ctx, conn, cand, docs, seed_lines, model_context=True):
    """Packet for one candidate: the whole event manuscript (every beat, other speakers, the wrap-up) with the
    candidate in its slot, the heroine's persona digest, the relation block, the rule delta and tag, and (for the
    prompts that read them) the pinned editing rules of the model-context pack (`modelContext`)."""
    from . import persona as personamod
    item = candidate_item(ctx, conn, cand, docs, seed_lines)
    _reactions, idx = manuscript_slot(docs[cand['event_id']], cand)
    mbti = contracts.tools_module('voice.relations').cast(cand['cast_id'])['mbti']
    packet = {'readingPacketVersion': 2 if model_context else 4, 'candidateID': cand['candidate_id'], 'lineID': f'cand.{cand["candidate_id"]}',
            'eventID': cand['event_id'], 'beatID': cand['beat_id'], 'optionID': cand['option_id'],
            'optionText': item['optionText'], 'scene': item['scene'], 'speaker': item['speaker'],
            'castID': cand['cast_id'], 'mbti': mbti, 'persona': personamod.build_digest(ctx.repo_root, mbti),
            'relation': item['relation'], 'baseTier': item['baseTier'], 'candidateLines': item['lines'],
            'ruleDelta': cand['rule_delta'], 'ruleTag': item['ruleTag'],
            'slot': {'manuscriptIndex': idx, 'replacesText': item['manuscriptText']},
            'manuscript': docs[cand['event_id']]}
    if model_context:
        packet['modelContext'] = contracts.tools_module('modelctx').block(READING_RULE_GROUPS)
    return packet


def current_rules_hash():
    """Hash of the pinned editing rules a reading is made under (the model-context pack, group rules.editing)."""
    return sha256_text(canonical(contracts.tools_module('modelctx').block(READING_RULE_GROUPS)['pinned']))


def validate_reading(text, packet, h):
    """The one parser for the editor reply (editor_reading v3), including the local-edit validator.

    Shape errors raise FormatError (E002-E009). A well-formed reply returns the reply fields plus
      status    pass | reject | revise | revise_rejected_overedit
      revision  {tier: text} for every tier of the candidate when status is revise, else None
      findings  why a revise was dropped (localedit codes), [] otherwise
    A revise reply carries `edits` = {tier: [{span, to, draftVerb, editedVerb, sameAction}]} for EVERY tier of the
    candidate; the revision of each tier is its draft with exactly those spans replaced. localedit decides whether that
    is a local edit and whether the stated action holds (sameAction true, the verbs anchored in the text). Anything
    unsure keeps the draft (status revise_rejected_overedit)."""
    obj = output.extract_json_object(text)
    keys = {'outputSchemaVersion', 'kind', 'packetHash', 'candidateID', 'reading', 'verdict', 'edits'}
    if set(obj) != keys:
        raise FormatError('E002', 'editor reading shape mismatch')
    if obj['outputSchemaVersion'] != READING_SCHEMA or obj['kind'] != READING_KIND:
        raise FormatError('E003', 'unsupported editor reading version or kind')
    if obj['packetHash'] != h:
        raise FormatError('E004', 'packetHash mismatch')
    if obj['candidateID'] != packet['candidateID']:
        raise FormatError('E005', 'candidateID mismatch')
    return reading_core(obj, packet)


def reading_core(obj, packet):
    """The part of the editor reply that is about one candidate (reading, verdict, edits) and the local-edit
    judgement. `validate_reading` (one candidate per reply) and `readbatch.validate_batch` (every candidate of an
    event in one reply) both end here, so a reading is judged the same way in either shape. `packet` needs
    `candidateLines` and `baseTier`."""
    if not isinstance(obj['reading'], str) or not obj['reading'].strip() or len(obj['reading']) > 600:
        raise FormatError('E006', 'reading must be 1-600 characters')
    if obj['verdict'] not in READING_VERDICTS:
        raise FormatError('E007', 'verdict must be pass, revise or reject')
    edits = obj['edits']
    out = dict(obj, status=obj['verdict'], revision=None, findings=[])
    if obj['verdict'] != 'revise':
        if edits is not None:
            raise FormatError('E008', 'edits must be null unless the verdict is revise')
        return out
    if not isinstance(edits, dict) or not edits:
        raise FormatError('E008', 'a revise verdict needs edits: {tier: [{span, to, draftVerb, editedVerb, sameAction}]}')
    for tier, entries in edits.items():
        if not isinstance(tier, str) or not isinstance(entries, list) \
                or not 1 <= len(entries) <= localedit.MAX_EDITS_PER_TIER:
            raise FormatError('E009', f'edits for {tier!r} must be a list of 1-{localedit.MAX_EDITS_PER_TIER} entries')
        for e in entries:
            if not isinstance(e, dict) or set(e) != {'span', 'to', *localedit.ACTION_FIELDS} \
                    or not isinstance(e['span'], str) or not isinstance(e['to'], str) or len(e['to']) > 200 \
                    or not all(e[k] is None or (isinstance(e[k], str) and e[k].strip()) for k in ('draftVerb', 'editedVerb')) \
                    or type(e['sameAction']) is not bool:
                raise FormatError('E009', 'each edit is {"span", "to", "draftVerb" (text or null), "editedVerb" '
                                          '(text or null), "sameAction" (true or false)}')
    drafts = packet.get('candidateLines') or {}
    revision, findings = localedit.judge(drafts, edits, reading=obj['reading'], base_tier=packet.get('baseTier'))
    if revision is None:
        return dict(out, status=OVEREDIT, findings=findings)
    return dict(out, status='revise', revision=revision)


def validate_reading_v5(text, packet, h, schema=READING_SCHEMA_V5):
    """The one parser for the editor reply of editor_reading.v5 (no spans, no local-edit judge).

    {outputSchemaVersion 5 (v5, v6) or 7 (v7), kind editor_reading, packetHash, candidateID, reading, verdict, revision}. `revision` is
    null unless the verdict is revise; then it holds the full revised line of EVERY tier of the candidate, none blank,
    at least one different from the draft. Returns the reply fields plus status (= verdict), revision, edits None,
    findings []. Shape errors raise FormatError (E002-E011)."""
    obj = output.extract_json_object(text)
    keys = {'outputSchemaVersion', 'kind', 'packetHash', 'candidateID', 'reading', 'verdict', 'revision'}
    if set(obj) != keys:
        raise FormatError('E002', 'editor reading shape mismatch')
    if obj['outputSchemaVersion'] != schema or obj['kind'] != READING_KIND:
        raise FormatError('E003', 'unsupported editor reading version or kind')
    if obj['packetHash'] != h:
        raise FormatError('E004', 'packetHash mismatch')
    if obj['candidateID'] != packet['candidateID']:
        raise FormatError('E005', 'candidateID mismatch')
    if not isinstance(obj['reading'], str) or not obj['reading'].strip() or len(obj['reading']) > 600:
        raise FormatError('E006', 'reading must be 1-600 characters')
    if obj['verdict'] not in READING_VERDICTS:
        raise FormatError('E007', 'verdict must be pass, revise or reject')
    out = dict(obj, status=obj['verdict'], revision=None, edits=None, findings=[])
    if obj['verdict'] != 'revise':
        if obj['revision'] is not None:
            raise FormatError('E008', 'revision must be null unless the verdict is revise')
        return out
    drafts = packet.get('candidateLines') or {}
    rev = obj['revision']
    if not isinstance(rev, dict) or set(rev) != set(drafts):
        raise FormatError('E009', f'a revise verdict needs a revision for every tier: {sorted(drafts)}')
    for tier, line in rev.items():
        if not isinstance(line, str) or not line.strip() or len(line) > 200:
            raise FormatError('E009', f'the revision of tier {tier} must be a nonblank line of at most 200 characters')
        if '{slot:' in line:
            raise FormatError('E011', f'slot token in the revision of tier {tier}')
    if all(rev[t].strip() == drafts[t].strip() for t in drafts):
        raise FormatError('E010', 'the revision equals the draft')
    return dict(out, revision={t: rev[t].strip() for t in drafts})


def _current_reading_clause():
    """SQL (and its arguments) that keeps the readings the site and the export accept."""
    parts, args = [], []
    for prompt in CURRENT_READING_PROMPTS:
        if READING_PROMPTS[prompt]['rules']:
            parts.append('(prompt_id=? AND rules_hash=?)')
            args += [prompt, current_rules_hash()]
        else:
            parts.append('prompt_id=?')
            args.append(prompt)
    return '(' + ' OR '.join(parts) + ')', args


def _latest_reading(conn, cand_id, sha, current=False):
    """The latest reading of the candidate's lines. With `current`, only a reading made by a current prompt (and, for
    a prompt that reads the editing rules, under the current rules hash) counts: the site and the export ask this way."""
    if not current:
        return conn.execute('SELECT * FROM gate_reading WHERE candidate_id=? AND lines_sha256=? '
                            'ORDER BY reading_id DESC LIMIT 1', (cand_id, sha)).fetchone()
    clause, args = _current_reading_clause()
    # F174: a line of the line context is read per heroine x event; a later single re-read (read_unit 'candidate')
    # replaces it. The latest reading of these lines counts, whichever unit made it.
    return conn.execute(f'SELECT * FROM gate_reading WHERE candidate_id=? AND lines_sha256=? AND {clause} '
                        'ORDER BY reading_id DESC LIMIT 1', (cand_id, sha, *args)).fetchone()


def reading_ok(reading):
    """Site gate (Founder 2026-11-28) on a `_reading_item` dict: pass, or a revision the validator dropped (the human
    sees the draft and the reading's note), or revise whose voice check is pass or warn."""
    return reading is not None and (reading['verdict'] in ('pass', OVEREDIT) or
                                    (reading['verdict'] == 'revise' and reading['revisionCheck'] in ('pass', 'warn')))


def _reading_item(row):
    return {'verdict': row['verdict'], 'reading': row['reading'],
            'revision': json.loads(row['revision_json']) if row['revision_json'] else None,
            'revisionCheck': row['revision_check'], 'reviewer': f'{row["provider"]}/{row["model"]}/{row["effort"]}',
            'runID': row['run_id']}


def read_candidates(ctx, ids=None, event=None, canned=None, record_dir=None, timeout=None,
                    prompt_id=DEFAULT_READING_PROMPT, workers=1, unit='event'):
    """Editor reading over pending or approved candidates without a current reading on this route: one run per
    candidate, `workers` of them side by side (the packets are built and the readings stored one by one).
    Lines of the line context (heroine_reaction.v10) are read by editor_reading.v8 on their own context
    (gatectx.read): one call per heroine x event by default (F174); `unit` 'candidate' re-reads single lines. `prompt_id`
    is for the others (one call per candidate, the v5-era reading v7).
    Returns {'runs', 'failures', 'cached': [ids], 'unread': [ids], 'verdicts': {id: status}}."""
    spec = READING_PROMPTS[prompt_id]
    validate = ((lambda text, packet, h: validate_reading_v5(text, packet, h, spec['schema']))
                if prompt_id in READING_V5_FAMILY else validate_reading)
    execution = _execution(ctx)
    prompt_bytes = pathlib.Path(ctx.prompt_path).with_name(prompt_id + '.md').read_bytes()
    out = {'runs': 0, 'failures': 0, 'cached': [], 'unread': [], 'verdicts': {}}
    conn = store.open_agent_db(ctx.agent_db)
    try:
        ensure_tables(conn)
        sql = "SELECT * FROM candidate WHERE review_status IN ('pending','approved')"
        args = []
        if ids:
            sql += f' AND candidate_id IN ({",".join("?" for _ in ids)})'
            args += list(ids)
        if event:
            sql += ' AND event_id=?'
            args.append(event)
        rows = [r for r in conn.execute(sql + ' ORDER BY candidate_id', args)
                if r['event_id'] in DESIGN_EVENT or r['unit_kind'] == 'aside']    # an aside has no event (PR 8)
        from . import gatectx
        v10, rows = gatectx.split_v10(conn, rows)
        if v10:
            got = gatectx.read(ctx, v10, unit, canned, record_dir, timeout, workers, execution)
            for k in ('runs', 'failures'):
                out[k] += got[k]
            out['cached'] += got['cached']
            out['unread'] += got['unread']
            out['verdicts'].update(got['verdicts'])
        todo = []
        rules_hash = current_rules_hash() if spec['rules'] else None
        for r in rows:
            have = conn.execute('SELECT 1 FROM gate_reading WHERE candidate_id=? AND lines_sha256=? AND provider=? '
                                'AND model=? AND effort=? AND prompt_id=? AND rules_hash IS ?',
                                (r['candidate_id'], lines_sha(effective_lines(r)), execution['provider'],
                                 execution['model'], execution['effort'], prompt_id, rules_hash)).fetchone()
            if have is None:
                todo.append(r)
            else:
                out['cached'].append(r['candidate_id'])
                print(f'READ_CACHED {r["candidate_id"]}')
        if not todo:
            print(f'READ_DONE runs={out["runs"]}')
            return out
        docs, seed_cache, jobs = {}, {}, []
        for r in todo:
            seed_lines = seed_cache.setdefault(r['event_id'], _seed_lines(ctx, r['event_id']))
            packet = reading_packet(ctx, conn, r, docs, seed_lines, model_context=spec['rules'])
            bundle = {'packet': packet, 'prompt': {'templateID': prompt_id, 'sha256': sha256_bytes(prompt_bytes)},
                      'outputSchemaVersion': spec['schema'], 'execution': execution}
            h = input_hash(bundle)
            prompt = (prompt_bytes.decode('utf-8')
                      .replace('{{packet}}', json.dumps(packet, ensure_ascii=False, sort_keys=True, separators=(',', ':')))
                      .replace('{{inputHash}}', h))
            jobs.append((r, packet, h, prompt))

        def call(job):
            r, _packet, h, prompt = job
            try:
                return runner.run(prompt, h, f'read.{r["candidate_id"]}', execution, ctx.repo_root, ctx.runs_dir,
                                  canned=canned, record_dir=record_dir, timeout=timeout,
                                  meta={'kind': READING_KIND, 'candidateID': r['candidate_id'],
                                        'eventID': r['event_id']})
            except AgentqError as e:
                return e
        if workers > 1 and len(jobs) > 1:
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor(max_workers=min(workers, len(jobs))) as pool:
                results = list(pool.map(call, jobs))
        else:
            results = [call(j) for j in jobs]
        for (r, packet, h, _prompt), got in zip(jobs, results):
            cid = r['candidate_id']
            if isinstance(got, AgentqError):
                print(f'READ {cid} not_run {got.code}: {got.message}')
                out['failures'] += 1
                out['unread'].append(cid)
                continue
            run_id, receipt = got
            if not (receipt.get('exit_code') == 0 and receipt.get('status') == 'provider_completed'):
                print(f'READ {cid} route_failed status={receipt.get("status")}')
                out['failures'] += 1
                out['unread'].append(cid)
                continue
            raw = runner.agent_text(ctx.runs_dir, run_id, receipt.get('provider'))
            try:
                obj = validate(raw, packet, h)
            except FormatError as e:
                print(f'READ {cid} format_failed {e.code}: {e.message} run={run_id}')
                out['failures'] += 1
                out['unread'].append(cid)
                continue
            revision, check = obj['revision'], None
            if obj['status'] == 'revise':
                check, _findings = _voice_check(ctx, conn, r, revision)
            proposal = canonical({'edits': obj['edits'], 'findings': obj['findings']}) if obj['edits'] else None
            with store.transaction(conn):
                conn.execute('INSERT OR REPLACE INTO gate_reading (candidate_id, lines_sha256, provider, model, effort, '
                             'prompt_id, run_id, input_hash, output_sha256, reported_model, verdict, reading, '
                             'revision_json, revision_check, proposal_json, read_at, rules_hash) '
                             'VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                             (cid, lines_sha(effective_lines(r)), execution['provider'], execution['model'],
                              execution['effort'], prompt_id, run_id, h, sha256_text(raw),
                              ','.join(receipt.get('reported_model_ids') or []) or None, obj['status'],
                              obj['reading'].strip(), canonical(revision) if revision is not None else None,
                              check, proposal, utc_now(), rules_hash))
            out['runs'] += 1
            out['verdicts'][cid] = obj['status']
            why = ' ' + ','.join(sorted({f['code'] for f in obj['findings']})) if obj['findings'] else ''
            print(f'READ {cid} verdict={obj["status"]} revision_check={check or "-"}{why} run={run_id}')
        print(f'READ_DONE runs={len(todo)}' + (f' failures={out["failures"]}' if out['failures'] else ''))
        return out
    finally:
        conn.close()


def cmd_read(ctx, ids=None, event=None, canned=None, record_dir=None, timeout=None,
             prompt_id=DEFAULT_READING_PROMPT, workers=1, unit='event'):
    """`gate read`: editor reading. The lines of the line context: editor_reading.v8, one run per heroine x event
    (F174; `unit` candidate re-reads single lines). Other candidates: one run per candidate (default editor_reading.v7).
    Exit 1 if any run failed."""
    return 1 if read_candidates(ctx, ids, event, canned, record_dir, timeout, prompt_id, workers, unit)['failures'] else 0


# ------------------------------------------------------------------ human decision

def record_decision(ctx, conn, cand_id, decision, edits=None, note=None, over_auto=False, source='cli',
                    source_ref=None, reviewer=None):
    """Insert one gate_decision (in the caller's transaction). Returns the decision ID. `reviewer` is who decided
    (a site decision: the reviewer's name from the change store); `actor` is the account that wrote the row."""
    ensure_tables(conn)
    if decision not in ('pass', 'reject', 'edit_pass'):
        raise AgentqError('G030', f'unknown decision: {decision}')
    cand = store.require_candidate(conn, cand_id)
    if cand['review_status'] not in ('pending', 'approved'):
        raise AgentqError('G031', f'decision refused for candidate {cand_id}: status is {cand["review_status"]}')
    review = _latest_review(conn, cand_id, prompt=current_review_prompt(conn, cand))
    if review is None:
        raise AgentqError('G032', f'decision refused for candidate {cand_id}: no automatic review yet (gate review)')
    lines_json = voice = None
    if decision == 'edit_pass':
        if not edits:
            raise AgentqError('G033', 'edit-pass needs --tier and --text')
        lines = dict(effective_lines(cand))
        for tier, text in edits.items():
            if tier not in lines or not isinstance(text, str) or not text.strip():
                raise AgentqError('G033', f'edit-pass: tier {tier} is not one of the candidate tiers {sorted(lines)}')
            lines[tier] = text.strip()
        voice, findings = _voice_check(ctx, conn, cand, lines)
        if voice == 'fail':
            codes = sorted({i.get('code') for v in (findings.values() if isinstance(findings, dict) else [])
                            for i in (v if isinstance(v, list) else []) if isinstance(i, dict)} - {None})
            raise AgentqError('G034', f'edit-pass refused for candidate {cand_id}: the edited lines fail the voice '
                                      f'check ({", ".join(codes) or "see voice check"})')
        lines_json = canonical(lines)
    elif review['lines_sha256'] != lines_sha(effective_lines(cand)):
        raise AgentqError('G035', f'decision refused for candidate {cand_id}: the review is for other lines; review again')
    if decision != 'reject' and not over_auto:
        state = review_state(conn, cand, sha=review['lines_sha256'], auto_of=_auto_of(cand, voice))
        if state is not None and state['status'] == NEEDS_SECOND:
            raise AgentqError('G036', _second_review_message(cand_id, state, 'decision'))
    cur = conn.execute(
        'INSERT INTO gate_decision (candidate_id, review_id, decision, lines_json, voice_status, over_auto, actor, '
        'source, source_ref, note, decided_at, reviewer) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)',
        (cand_id, review['review_id'], decision, lines_json, voice, 1 if over_auto else 0, ctx.actor, source,
         source_ref, note, utc_now(), reviewer or ctx.actor))
    if decision == 'reject' and cand['review_status'] == 'pending':
        conn.execute("UPDATE candidate SET review_status='rejected' WHERE candidate_id=?", (cand_id,))
        store.append_log(conn, cand_id, 'reject', ctx.actor, utc_now(), f'gate reject ({source}): {note or ""}'.strip())
    return cur.lastrowid


def _second_review_message(cand_id, state, what):
    return (f'{what} refused for candidate {cand_id}: needs_second_review (rule -5 needs a passing review from both '
            f'{" and ".join(REQUIRED_ROUTES)}; missing {",".join(state["missing"])}). Run '
            f'`agentq.py --route <provider>:<model>:<effort> gate review --needs-second`, or decide with --over-auto')


def _voice_check(ctx, conn, cand, lines):
    from . import gatectx
    if gatectx.is_v10(conn, cand):          # a line of the line context or an aside: its own context (PR 5, PR 8)
        return gatectx.voice_check(ctx, gatectx.Frames(ctx, conn).frame(cand['event_id']), cand, lines)
    run = conn.execute('SELECT * FROM agent_run WHERE run_id=?', (cand['run_id'],)).fetchone()
    pkt = packetmod.beat_packet(json.loads(run['packet_json']), cand['beat_id']) if run else {}
    voice_fn = contracts.resolve_voice(ctx.voice_fn, ctx.voice_stub)
    voice = packetmod.load_cast_assets(ctx, cand['cast_id'])['voice']   # current registry profile, with its text
    profile = {'id': voice['id'], 'version': voice['version'], 'text': voice['text']}
    content = packetmod.open_content(ctx.content_db)
    try:
        cast_row = content.execute('SELECT * FROM "cast" WHERE cast_id=?', (cand['cast_id'],)).fetchone()
    finally:
        content.close()
    line_id = contracts.response_line_id(cand['option_id'], cand['cast_id'], cand['stage'])
    status, findings, _ver = contracts.call_check_variants(
        voice_fn, lines, profile, contracts.speech_ctx(pkt, cast_row, {'emotionTag': cand['emotion_tag']}, line_id))
    return status, findings


def cmd_decide(ctx, cand_id, decision, tiers=None, texts=None, note=None, over_auto=False):
    edits = dict(zip(tiers or [], texts or []))
    conn = store.open_agent_db(ctx.agent_db)
    try:
        ensure_tables(conn)
        with store.transaction(conn):
            did = record_decision(ctx, conn, cand_id, decision, edits, note, over_auto)
        print(f'DECIDED {cand_id} {decision} decision={did}')
        return 0
    finally:
        conn.close()


# ------------------------------------------------------------------ promotion

def _promotable(ctx, conn, cand_id):
    """(candidate, decision, reviews, final lines, run) or AgentqError with the reason."""
    from .review import _approval_reason, _current_rule_result, _load_emotion_allowed, _rule_mismatch
    cand = store.require_candidate(conn, cand_id)
    dec = _latest_decision(conn, cand_id)
    if dec is None or dec['decision'] not in ('pass', 'edit_pass'):
        raise AgentqError('G040', f'promotion refused for candidate {cand_id}: no pass decision')
    if dec['promoted_job'] is not None and dec['reverted_job'] is None:
        raise AgentqError('G041', f'promotion refused for candidate {cand_id}: already promoted')
    review = conn.execute('SELECT * FROM gate_review WHERE review_id=?', (dec['review_id'],)).fetchone()
    if review is None:
        raise AgentqError('G032', f'promotion refused for candidate {cand_id}: no automatic review')
    # The human edit replaces the reviewed text: keep the model's judgement, re-take the voice part from the edit.
    state = review_state(conn, cand, sha=review['lines_sha256'], prompt=review_prompt(review),
                         auto_of=_auto_of(cand, dec['voice_status'] if dec['decision'] == 'edit_pass' else None))
    if state['status'] == 'fail' and not dec['over_auto']:
        raise AgentqError('G042', f'promotion refused for candidate {cand_id}: automatic review is fail; '
                                  'decide again with --over-auto to promote anyway')
    if state['status'] == NEEDS_SECOND and not dec['over_auto']:
        raise AgentqError('G046', _second_review_message(cand_id, state, 'promotion'))
    lines = final_lines(cand, dec)
    probe = dict(cand)
    if dec['decision'] == 'edit_pass':
        probe['edited_lines_json'] = dec['lines_json']
        probe['edited_voice_status'] = dec['voice_status']
    if cand['review_status'] == 'approved':
        probe['review_status'] = 'pending'   # an approved override line may be promoted
    reason = _approval_reason(probe)
    if reason:
        raise AgentqError('G043', f'promotion refused for candidate {cand_id}: {reason}')
    run = conn.execute('SELECT * FROM agent_run WHERE run_id=?', (cand['run_id'],)).fetchone()
    current = _current_rule_result(ctx, cand, run, _load_emotion_allowed(ctx))
    if _rule_mismatch((cand['rule_delta'], cand['rule_trap_id'], cand['tag_status']), current):
        raise AgentqError('R302', f'promotion refused for candidate {cand_id}: current rule or tag differs; re-ingest')
    return cand, dec, state['reviews'], lines, run


def _cell_item(cand, item, previous):
    """The manuscript item a promoted cell becomes: a reaction item keeps the variants already under it, a keyed
    line is {key, text, generated}, a beat line keeps its turn."""
    kind, key = _field(cand, 'unit_kind', 'reaction'), _field(cand, 'variant_key', '')
    if kind == 'beat_line':
        item['turn'] = cand['slot_id']
    elif key:
        item = {'key': key, 'text': item['text'], 'generated': item['generated']}
    elif previous is not None and previous.get('variants'):
        item['variants'] = previous['variants']
        item['generated']['replaced'] = {k: v for k, v in previous.items() if k != 'variants'}
    return item


def _place(container, idx, item, cand):
    if idx is not None:
        container[idx] = item
    elif _field(cand, 'unit_kind', 'reaction') == 'beat_line':
        order = _turn_order(item['turn'])
        container.insert(next((i for i, line in enumerate(container)
                               if line.get('turn') and _turn_order(line['turn']) > order), len(container)), item)
    else:
        container.append(item)


def _promoted_item(cand, dec, reviews, run, lines, register, previous, at):
    if register not in lines:
        raise AgentqError('G044', f'promotion refused for candidate {cand["candidate_id"]}: lines have no '
                                  f'{register} tier, the manuscript register for {cand["cast_id"]}')
    exe = runner.route_label({'provider': run['provider'], 'model': run['model'], 'effort': run['effort']})
    gen = {'tiers': {t: lines[t] for t in contracts.SPEECH_TIERS if t in lines and t != register},
           'emotionTag': cand['emotion_tag'], 'candidateID': cand['candidate_id'], 'runID': cand['run_id'],
           'inputHash': run['input_hash'], 'approvedAt': at, 'generatedBy': exe,
           'reviewedBy': '; '.join(f'{r["provider"]}/{r["model"]}/{r["effort"]} run {r["run_id"]}' for r in reviews),
           'reviewVerdict': 'pass' if all(r['verdict'] == 'pass' for r in reviews) else 'fail',
           'reviewScore': min(r['score'] for r in reviews),
           'decision': dec['decision'], 'decidedBy': dec['reviewer'] or dec['actor'], 'pulledBy': dec['actor'],
           'decisionSource': dec['source'], 'decidedAt': dec['decided_at'], 'replaced': previous}
    return {'speaker': _speaker(cand['cast_id']), 'text': lines[register], 'generated': gen}


def plan_promotion(ctx, conn, picked, at):
    """{path: bytes} for manuscript + override + seed; and the per-candidate summary."""
    lines_dir = ctx_lines_dir(ctx)
    docs, changed, summary = {}, set(), []
    slots = set()
    for cand, dec, reviews, lines, run in picked:
        doc = docs.setdefault(cand['event_id'], read_doc(lines_dir, cand['event_id']))
        container, idx = manuscript_slot(doc, cand, create=True)
        previous = container[idx] if idx is not None else None
        item = _promoted_item(cand, dec, reviews, run, lines, doc['registers'][cand['cast_id']], previous, at)
        item = _cell_item(cand, item, previous)
        _place(container, idx, item, cand)
        changed.add(cand['event_id'])
        slots.add(cell_key(cand))
        summary.append((cand['candidate_id'], 'replace' if previous else 'add',
                        previous.get('text') if previous else None, item['text']))
    # An override row is always a base reaction cell; a promotion of that cell takes its place.
    ov_rows = [r for r in linesonly.load_rows(ctx.overrides_path)
               if ('reaction', r['eventID'], r['beatID'], r['optionID'], r['castID'], '') not in slots]
    lines_changes = {f'{_design(eid)}.json': dump_doc(docs[eid]) for eid in sorted(changed)}
    after, _staged = linesonly.stage(ctx.seed_dir, ctx.overrides_path, ov_rows, lines_dir=lines_dir,
                                     lines_changes=lines_changes)
    return after, summary


def cmd_promote(ctx, ids, write_manuscript=False):
    from .review import process_lock, verify_seed, _recover
    if write_manuscript:
        print(SEED_WARNING, end='')
        refuse_repo_authority(ctx.seed_dir)
    with process_lock(ctx.agent_db):
        conn = store.open_agent_db(ctx.agent_db)
        try:
            ensure_tables(conn)
            if write_manuscript:
                _recover(conn)
                if verify_seed(conn, ctx.seed_dir, ctx.overrides_path, lines_dir_for(ctx)):
                    raise AgentqError('R003', 'provenance and queue disagree; run review verify')
            if not ids:
                ids = [r['candidate_id'] for r in conn.execute(
                    "SELECT d.candidate_id FROM gate_decision d WHERE d.decision_id IN (SELECT max(decision_id) FROM "
                    "gate_decision GROUP BY candidate_id) AND d.decision IN ('pass','edit_pass') AND "
                    "(d.promoted_job IS NULL OR d.reverted_job IS NOT NULL) ORDER BY d.candidate_id")]
            if not ids:
                print('PROMOTE nothing to promote')
                return 0
            picked = [_promotable(ctx, conn, int(i)) for i in sorted(set(ids))]
            slots = [cell_key(c) for c, *_ in picked]
            if len(slots) != len(set(slots)):
                raise AgentqError('G045', 'promotion refused: selected candidates share a slot')
            at = utc_now()
            after, summary = plan_promotion(ctx, conn, picked, at)
            for cid, how, old, new in summary:
                print(f'PROMOTE_PREVIEW {cid} {how} manuscript: {old!r} -> {new!r}')
            for path in sorted(after, key=str):
                print(f'FILE {path}')
            if not write_manuscript:
                return 0
            cand_ids = [c['candidate_id'] for c, *_ in picked]

            def commit(c):
                for cand, dec, *_rest in picked:
                    fresh = store.require_candidate(c, cand['candidate_id'])
                    if fresh['review_status'] not in ('pending', 'approved'):
                        raise AgentqError('G031', f'candidate {cand["candidate_id"]} changed status')
                    kind, ev, beat, slot, cast, key = cell_key(cand)
                    for occ in c.execute(
                            "SELECT candidate_id FROM candidate WHERE unit_kind=? AND event_id IS ? AND beat_id IS ? AND "
                            "coalesce(slot_id, option_id) IS ? AND cast_id IS ? AND variant_key=? AND "
                            "review_status='approved' AND candidate_id<>?",
                            (kind, ev, beat, slot, cast, key, cand['candidate_id'])):
                        c.execute("UPDATE candidate SET review_status='superseded' WHERE candidate_id=?",
                                  (occ['candidate_id'],))
                        store.append_log(c, occ['candidate_id'], 'supersede', ctx.actor, at, 'gate promote')
                    if dec['decision'] == 'edit_pass':
                        c.execute('UPDATE candidate SET edited_lines_json=?, edited_voice_status=? WHERE candidate_id=?',
                                  (dec['lines_json'], dec['voice_status'], cand['candidate_id']))
                    c.execute("UPDATE candidate SET review_status='approved', approved_delta=rule_delta "
                              "WHERE candidate_id=?", (cand['candidate_id'],))
                    store.append_log(c, cand['candidate_id'], 'approve', ctx.actor, at,
                                     f'gate promote into the manuscript (decision {dec["decision_id"]})')
                    c.execute('UPDATE gate_decision SET promoted_job=?, reverted_job=NULL WHERE decision_id=?',
                              (job['jobID'], dec['decision_id']))

            job = jobs.begin(conn, ctx.agent_db, 'manuscript_promote', cand_ids, after)
            jobs.apply(conn, job, inject_fail=ctx.inject_fail)
            if ctx.inject_fail == 'job_before_queue_commit':
                raise AgentqError('J900', 'injected crash before the queue commit')
            with store.transaction(conn):
                commit(conn)
                jobs.finish(conn, job['jobID'])
            for cid in cand_ids:
                print(f'PROMOTED {cid}')
            print(f'JOB {job["jobID"]} done files={len(after)}')
            return 0
        finally:
            conn.close()


def cmd_revert(ctx, cand_id, write_manuscript=False):
    """Put back the manuscript item a promotion replaced (or remove an added one); candidate -> superseded."""
    from .review import process_lock, verify_seed, _recover
    if write_manuscript:
        print(SEED_WARNING, end='')
        refuse_repo_authority(ctx.seed_dir)
    with process_lock(ctx.agent_db):
        conn = store.open_agent_db(ctx.agent_db)
        try:
            ensure_tables(conn)
            cand = store.require_candidate(conn, cand_id)
            dec = _latest_decision(conn, cand_id)
            if dec is None or dec['promoted_job'] is None or dec['reverted_job'] is not None:
                raise AgentqError('G050', f'revert refused: candidate {cand_id} is not promoted')
            lines_dir = ctx_lines_dir(ctx)
            doc = read_doc(lines_dir, cand['event_id'])
            reactions, idx = manuscript_slot(doc, cand)
            if idx is None or (reactions[idx].get('generated') or {}).get('candidateID') != cand_id:
                raise AgentqError('G051', f'revert refused: the manuscript slot does not hold candidate {cand_id}')
            previous = reactions[idx]['generated'].get('replaced')
            current_variants = reactions[idx].get('variants')
            if previous is None:
                if current_variants:
                    raise AgentqError('G051', f'revert refused: candidate {cand_id} was added and now holds variant '
                                              'lines; revert those first')
                reactions.pop(idx)
            else:
                reactions[idx] = dict(previous, **({'variants': current_variants} if current_variants else {}))
            restored = (previous or {}).get('generated', {}).get('candidateID')
            name = f'{_design(cand["event_id"])}.json'
            after, _staged = linesonly.stage(ctx.seed_dir, ctx.overrides_path, linesonly.load_rows(ctx.overrides_path),
                                             lines_dir=lines_dir, lines_changes={name: dump_doc(doc)})
            print(f'REVERT_PREVIEW {cand_id} -> {repr(previous.get("text")) if previous else "(removed)"}')
            if not write_manuscript:
                return 0
            _recover(conn)
            if verify_seed(conn, ctx.seed_dir, ctx.overrides_path, lines_dir):
                raise AgentqError('R003', 'provenance and queue disagree; run review verify')
            at = utc_now()
            job = jobs.begin(conn, ctx.agent_db, 'manuscript_promote', [cand_id] + ([restored] if restored else []), after)
            jobs.apply(conn, job, inject_fail=ctx.inject_fail)
            with store.transaction(conn):
                conn.execute("UPDATE candidate SET review_status='superseded' WHERE candidate_id=?", (cand_id,))
                store.append_log(conn, cand_id, 'revert', ctx.actor, at, 'gate revert: manuscript item put back')
                if restored:
                    conn.execute("UPDATE candidate SET review_status='approved' WHERE candidate_id=?", (restored,))
                conn.execute('UPDATE gate_decision SET reverted_job=? WHERE decision_id=?', (job['jobID'], dec['decision_id']))
                jobs.finish(conn, job['jobID'])
            print(f'REVERTED {cand_id} JOB {job["jobID"]} done files={len(after)}')
            return 0
        finally:
            conn.close()


def cmd_withdraw(ctx, ids=None, write_manuscript=False):
    """Make a human reject of an approved line take effect (Founder 2026-11-28, #1 and #8).

    A line approved before the gate existed stays live through `agent-approved.jsonl`, and `gate decide ID reject`
    leaves an approved candidate approved. Withdraw takes every approved candidate whose latest decision is reject:
    its override row (if it has one) is removed, the seed is rebuilt from the manuscript and the remaining overrides,
    and the candidate becomes rejected, in one DB-06 job (a crash rolls back). Nothing else changes."""
    from .review import process_lock, verify_seed, _recover
    if write_manuscript:
        print(SEED_WARNING, end='')
        refuse_repo_authority(ctx.seed_dir)
    with process_lock(ctx.agent_db):
        conn = store.open_agent_db(ctx.agent_db)
        try:
            ensure_tables(conn)
            picked = []
            for cand in conn.execute("SELECT * FROM candidate WHERE review_status='approved' ORDER BY candidate_id"):
                if ids and cand['candidate_id'] not in ids:
                    continue
                dec = _latest_decision(conn, cand['candidate_id'])
                if dec is not None and dec['decision'] == 'reject':
                    picked.append(cand)
            asked = set(ids or [])
            if asked - {c['candidate_id'] for c in picked}:
                raise AgentqError('G070', 'withdraw refused: candidate(s) '
                                          f'{sorted(asked - {c["candidate_id"] for c in picked})} are not approved with a reject decision')
            if not picked:
                print('WITHDRAW nothing to withdraw')
                return 0
            cand_ids = [c['candidate_id'] for c in picked]
            rows = linesonly.load_rows(ctx.overrides_path)
            kept = [r for r in rows if r['candidateID'] not in cand_ids]
            after = {}
            if len(kept) != len(rows):
                after, _staged = linesonly.stage(ctx.seed_dir, ctx.overrides_path, kept, lines_dir=lines_dir_for(ctx))
            for c in picked:
                held = any(r['candidateID'] == c['candidate_id'] for r in rows)
                print(f'WITHDRAW_PREVIEW {c["candidate_id"]} {"override row removed" if held else "no override row"}')
            for path in sorted(after, key=str):
                print(f'FILE {path}')
            if not write_manuscript:
                return 0
            _recover(conn)
            if verify_seed(conn, ctx.seed_dir, ctx.overrides_path, lines_dir_for(ctx)):
                raise AgentqError('R003', 'provenance and queue disagree; run review verify')
            at = utc_now()

            def commit(c):
                for cid in cand_ids:
                    c.execute("UPDATE candidate SET review_status='rejected' WHERE candidate_id=? AND review_status='approved'",
                              (cid,))
                    store.append_log(c, cid, 'reject', ctx.actor, at, 'gate withdraw: the human reject takes effect')

            if after:
                job = jobs.begin(conn, ctx.agent_db, 'manuscript_promote', cand_ids, after)
                jobs.apply(conn, job, inject_fail=ctx.inject_fail)
                with store.transaction(conn):
                    commit(conn)
                    jobs.finish(conn, job['jobID'])
                print(f'JOB {job["jobID"]} done files={len(after)}')
            else:
                with store.transaction(conn):
                    commit(conn)
            for cid in cand_ids:
                print(f'WITHDRAWN {cid}')
            return 0
        finally:
            conn.close()


# ------------------------------------------------------------------ verify (called by review verify)

def verify(conn, lines_dir):
    """MISMATCH lines for promoted manuscript items, and their override-shaped rows for the seed check."""
    out = []
    rows = promoted_rows(lines_dir)
    if not rows:
        return out, rows
    ensure_tables(conn)
    for cid, row in sorted(rows.items()):
        cand = store.get_candidate(conn, cid)
        if cand is None:
            out.append(f'MISMATCH promoted_unknown_candidate {cid}')
            continue
        if cand['review_status'] != 'approved':
            out.append(f'MISMATCH promoted_not_approved {cid}')
        run = conn.execute('SELECT input_hash FROM agent_run WHERE run_id=?', (cand['run_id'],)).fetchone()
        if run is None or row['runID'] != cand['run_id'] or run['input_hash'] != row['inputHash']:
            out.append(f'MISMATCH promoted_run {cid}')
        if row['lines'] != effective_lines(cand) or row['emotionTag'] != cand['emotion_tag']:
            out.append(f'MISMATCH promoted_bytes {cid}')
        if (row['eventID'], row['beatID'], row['optionID'], row['castID']) != \
                (cand['event_id'], cand['beat_id'], cand['option_id'], cand['cast_id']):
            out.append(f'MISMATCH promoted_slot {cid}')
        dec = _latest_decision(conn, cid)
        if dec is None or dec['decision'] not in ('pass', 'edit_pass') or dec['promoted_job'] is None \
                or dec['reverted_job'] is not None:
            out.append(f'MISMATCH promoted_without_decision {cid}')
        elif not dec['over_auto']:
            review = conn.execute('SELECT * FROM gate_review WHERE review_id=?', (dec['review_id'],)).fetchone()
            state = None if review is None else review_state(
                conn, cand, sha=review['lines_sha256'], prompt=review_prompt(review),
                auto_of=_auto_of(cand, dec['voice_status'] if dec['decision'] == 'edit_pass' else None))
            # `needs_human` was resolved by the human decision itself, like a pass
            if state is None or state['status'] not in ('pass', NEEDS_HUMAN):
                out.append(f'MISMATCH promoted_auto_not_pass {cid} {"no_review" if state is None else state["status"]}')
    return out, rows


# ------------------------------------------------------------------ listing and the collab queue

def queue(ctx):
    """Review queue items for the CLI and the collab site: every candidate with a review and no final decision."""
    conn = store.open_agent_db(ctx.agent_db)
    try:
        ensure_tables(conn)
        items = []
        docs = {}
        seed_cache = {}
        from . import gatectx
        frames = gatectx.Frames(ctx, conn)
        for cand in conn.execute("SELECT * FROM candidate WHERE review_status IN ('pending','approved') "
                                 "ORDER BY candidate_id"):
            if cand['event_id'] not in DESIGN_EVENT and cand['unit_kind'] != 'aside':
                continue
            state = review_state(conn, cand)
            if state is None:
                continue
            rd = _latest_reading(conn, cand['candidate_id'], lines_sha(effective_lines(cand)), current=True)
            review = state['latest']
            dec = _latest_decision(conn, cand['candidate_id'])
            if dec is not None and dec['review_id'] == review['review_id'] and dec['decision'] != 'reject' \
                    and dec['promoted_job'] is not None and dec['reverted_job'] is None:
                continue   # already promoted
            if dec is not None and dec['review_id'] == review['review_id'] and dec['decision'] == 'reject':
                continue
            if gatectx.is_v10(conn, cand):    # a line of the line context or an aside: its own context (PR 5, 8)
                items.append(gatectx.queue_item(conn, frames, cand, state, rd, dec))
                continue
            seed_lines = seed_cache.setdefault(cand['event_id'], _seed_lines(ctx, cand['event_id']))
            item = candidate_item(ctx, conn, cand, docs, seed_lines)
            items.append({
                'candidateID': cand['candidate_id'], 'status': cand['review_status'],
                'gateKey': gate_key(cand['candidate_id'], state),
                'chapter': _design(cand['event_id']), 'scene': item['scene'],
                'optionKey': _option_key(cand['option_id']), 'optionText': item['optionText'],
                'castID': cand['cast_id'], 'speaker': _speaker(cand['cast_id']), 'nameKo': item['speaker'],
                'manuscriptText': item['manuscriptText'], 'manuscriptTier': item['baseTier'],
                'lines': [{'tier': t, 'tierKo': TIER_KO[t], 'text': x} for t, x in item['lines'].items()],
                'ruleDelta': item['ruleDelta'], 'ruleTagKo': TAG_KO.get(item['ruleTag']) if item['ruleTag'] else None,
                'relationKo': item['relation']['relationKo'],
                'speechKo': (f'기본 {TIER_KO[item["baseTier"]]}' +
                             (' · 첫 만남 전(해요체만)' if item['relation']['beforeFirstMeeting'] else '') +
                             (' · 판: ' + ', '.join(TIER_KO[t] for t in item['lines']) if len(item['lines']) > 1 else '')),
                'auto': {'verdict': state['status'], 'model': review['verdict'],
                         'score': min(r['score'] for r in state['reviews']),
                         'note': review['note'] if len(state['reviews']) == 1 else
                                 ' | '.join(f'{r["provider"]}: {r["note"]}' for r in state['reviews']),
                         'voice': item['voice'],
                         'flags': [{'axis': f['axis'], 'fit': f['fit'], 'reason': f['reason']}
                                   for r in state['reviews'] for f in json.loads(r['flags_json'])],
                         'reviewer': ', '.join(f'{r["provider"]}/{r["model"]}/{r["effort"]}' for r in state['reviews']) +
                                     (f' (second review missing: {",".join(state["missing"])})' if state['missing'] else '')},
                # Generation frame PR 7 (design 9.1, 13.1): the cell and its variant key for the collab site, which
                # reads them as the F134 relationship name (collab/site.py cell_view). The script assembler (PR 4-5)
                # adds currentScriptHash beside scriptHash for the 「대본 바뀜」 mark.
                'unitKind': cand['unit_kind'], 'slot': cand['slot_id'], 'variantKey': cand['variant_key'],
                'stages': item['stages'], 'beforeFirstMeeting': bool(item['relation'].get('beforeFirstMeeting')),
                'relationRead': item['relationRead'], 'scriptHash': item['scriptHash'],
                'reading': _reading_item(rd) if rd is not None else None,
                'decision': ({'decision': dec['decision'], 'by': dec['actor'], 'source': dec['source']}
                             if dec is not None and dec['review_id'] == review['review_id'] else None)})
        return items
    finally:
        conn.close()


def gate_key(cand_id, state):
    """What a collab decision must quote: the candidate, its reviewed lines and the reviews it saw (one review ID
    for an ordinary candidate, the ID of each route's review for a -5 one: a new review makes it stale)."""
    ids = ','.join(str(r['review_id']) for r in state['reviews'])
    return sha256_text(f'{cand_id}:{state["latest"]["lines_sha256"]}:{ids}')[:16]


def cmd_list(ctx):
    for it in queue(ctx):
        lines = ' / '.join(f'{l["tierKo"]}: {l["text"]}' for l in it['lines'])
        print(f'{it["candidateID"]}\t{it["status"]}\t{it["scene"]}.{it["optionKey"]}\t{it["nameKo"]}\t'
              f'rule={it["ruleDelta"]:+d}\tauto={it["auto"]["verdict"]}({it["auto"]["score"]})\t{lines}\t'
              f'manuscript={it["manuscriptText"]!r}\tdecision={(it["decision"] or {}).get("decision", "-")}')
    return 0


def cmd_export(ctx, out):
    items = [i for i in queue(ctx) if reading_ok(i['reading'])]   # Founder 2026-11-28: the site gets only read candidates
    path = pathlib.Path(out)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({'schema': 'miyeonsi.review_queue.v1', 'items': items}, ensure_ascii=False, indent=1)
                    + '\n', encoding='utf-8')
    print(f'EXPORTED {len(items)} {path}')
    return 0


# ------------------------------------------------------------------ collab decisions (collab pull)

def apply_collab(ctx, rows, accept=False):
    """Collab `review.decision` rows -> gate_decision (source collab) -> promotion for passes.

    Returns [{'row': id, 'batch', 'ok': bool, 'message'}]. Without `accept` nothing is written (the developer
    reads the list first). A decision whose gateKey no longer matches the current review is stale and refused."""
    out = []
    conn = store.open_agent_db(ctx.agent_db)
    try:
        ensure_tables(conn)
        promote_ids = []
        lines = lines_dir_for(ctx)
        promoted = set(promoted_rows(lines)) if lines else set()   # candidates already in the manuscript
        for row in sorted(rows, key=lambda r: r['id']):
            op = row['new_value'] or {}
            ref = f'{row["batch_id"]}:{row["id"]}'
            try:
                cid = int(op.get('candidateID'))
                if cid in promoted:
                    # The site page can hold a decision made before the candidate was promoted (it keeps pending
                    # decisions across reloads): a second decision would leave the queue and the manuscript apart (R003).
                    raise AgentqError('G063', 'already promoted into the manuscript; the decision came from an older site list')
                cand = store.require_candidate(conn, cid)
                _design(cand['event_id'])      # G020: a candidate of an event the event table no longer lists
                state = review_state(conn, cand)
                if state is None or op.get('gateKey') != gate_key(cid, state):
                    raise AgentqError('G060', 'stale decision: the candidate or its review changed since the site build')
                decision = {'pass': 'pass', 'reject': 'reject', 'edit_pass': 'edit_pass'}.get(op.get('decision'))
                if decision is None:
                    raise AgentqError('G030', f'unknown decision {op.get("decision")!r}')
                edits = op.get('lines') if decision == 'edit_pass' else None
                desc = f'{cid} {decision} by {row["author"]}' + (f' lines={edits}' if edits else '') + \
                       (f' note={op.get("note")!r}' if op.get('note') else '')
                if not accept:
                    out.append({'row': row['id'], 'batch': row['batch_id'], 'ok': True, 'applied': False,
                                'message': 'PENDING_CONFIRM ' + desc})
                    continue
                with store.transaction(conn):
                    record_decision(ctx, conn, cid, decision, edits, (op.get('note') or '')[:500] or None,
                                    over_auto=False, source='collab', source_ref=ref,   # over-auto is CLI-only
                                    reviewer=row.get('author') or None)
                if decision != 'reject':
                    promote_ids.append(cid)
                out.append({'row': row['id'], 'batch': row['batch_id'], 'ok': True, 'applied': True,
                            'message': 'DECIDED ' + desc})
            except (AgentqError, ValueError, TypeError) as e:
                out.append({'row': row['id'], 'batch': row['batch_id'], 'ok': False, 'applied': False,
                            'message': f'{getattr(e, "code", "G061")}: {getattr(e, "message", str(e))}'})
    finally:
        conn.close()
    if accept and promote_ids:
        code = cmd_promote(ctx, promote_ids, write_manuscript=True)
        if code != 0:
            raise AgentqError('G062', 'promotion of collab decisions failed')
    return out

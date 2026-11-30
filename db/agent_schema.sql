-- Agent result queue (agent.db) · DRAFT 2026-11-25 for Founder review
--
-- Lives OUTSIDE git and is never rebuilt (Founder decision 2026-11-25):
--   /Users/yuminseog/loom_hq/.work/miyeonsi-agent/agent.db
-- content.db is rebuilt from db/seed on every build, so the queue cannot live there.
-- Only approved candidates leave this DB: review.py writes them to db/seed/*.jsonl
-- together with a provenance row. See db/INGEST_DESIGN.md.

PRAGMA foreign_keys = ON;

-- One agent execution (or one cache hit is NOT a new row; it reuses the row).
-- run_id is the bin/loom-agent run ID; receipt fields are copied from
-- .work/agent-runs/<run_id>/receipt.json so the queue survives log cleanup.
CREATE TABLE agent_run (
  run_id                  TEXT PRIMARY KEY,
  input_hash              TEXT NOT NULL,              -- sha256 of the canonical input bundle (see design §3)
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
  host                    TEXT NOT NULL,              -- e.g. native-grok
  provider                TEXT NOT NULL,
  model                   TEXT NOT NULL,
  effort                  TEXT NOT NULL,
  exact_model_match       INTEGER CHECK (exact_model_match IN (0,1)),
  native_session_id       TEXT,
  started_at              TEXT,
  ended_at                TEXT,
  exit_code               INTEGER,
  raw_output_json         TEXT,                       -- verbatim agent output; NULL if none was produced
  raw_output_sha256       TEXT,
  output_schema_version   INTEGER,
  format_status           TEXT NOT NULL CHECK (format_status IN ('ok','failed')),
  format_errors_json      TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(format_errors_json)),
  ingested_at             TEXT NOT NULL,
  -- Generation frame (PR 4, F151): the heroine x event call's one line on how she stands toward the player in this
  -- event. Generated per run, never a fixed table text, never exported; its candidates read it by run_id. Older queues
  -- get the column on open (store.ensure_relation_read).
  relation_read           TEXT CHECK (relation_read IS NULL OR (length(trim(relation_read)) > 0
                                      AND instr(relation_read, char(10)) = 0))
);
-- Cache key: same input + sample reuses the successful run. Failed runs never block a retry.
CREATE UNIQUE INDEX agent_run_cache_key ON agent_run(input_hash, sample_index) WHERE format_status = 'ok';

-- One unit of generated text: a heroine's reaction to one option in one beat (the unit of review, Founder
-- 2026-11-25), or another body unit of the generation frame (F155, F157). Schema v4 (generation-frame PR 2,
-- 2026-11-30): the cell key is (unit_kind, event, beat, slot, cast) + variant key
-- (docs/design/generation-frame/README.md 9.1). Existing v3 queues are rebuilt on open (store.upgrade_v4: every row
-- kept, slot_id = option_id, variant_key from stage, backup <agent.db>.v3.bak).
--   unit_kind   slot_id                                         cast_id   written by
--   reaction    the option ID                                   heroine   heroine x event call
--   beat_line   turn ID <beat>.t<key> / <beat>.talk<k>.<key>    heroine   heroine x event call
--   entry_line  'entry'                                         heroine   heroine x event call
--   conclusion  'good' / 'same' / 'bad'                         heroine   heroine x event call
--   narration   turn ID                                         NULL      event body plan
--   option_text the option ID                                   NULL      event body plan
--   aside       aside ID (emotion x stage, memory, stage tail)  heroine   one call per heroine (event optional)
-- The reaction-only columns (option_id, flow, reaction_class, agent_delta, score_status, tag_status) are required for a
-- reaction and may be NULL for the other kinds; the score approval rules apply to reactions only.
-- variant_key: axes `name=value` joined by `|` in registry order (stage, then given), '' = the default line (F157).
-- stage mirrors the key's stage axis (CHECK below). Speech tiers are not in the key: they are lines_json keys (F20).
-- BEGIN candidate v4
CREATE TABLE candidate (
  candidate_id          INTEGER PRIMARY KEY,
  run_id                TEXT NOT NULL REFERENCES agent_run(run_id),
  event_id              TEXT,                                          -- NULL only for an aside without an event
  beat_id               TEXT,                                          -- NULL for aside, entry_line, conclusion
  option_id             TEXT,                                          -- the option of a reaction; NULL otherwise
  cast_id               TEXT,                                          -- NULL for narration and option_text
  slot_id               TEXT,                                          -- see the table above; a reaction's is its option
  variant_key           TEXT NOT NULL DEFAULT '',
  stage                 INTEGER CHECK (stage IN (0,20,40,60,80)),
  flow                  TEXT CHECK (flow IN ('next_beat','end_event','next_if_positive')),
  reaction_class        TEXT CHECK (reaction_class IN ('match','opposite','neutral','sulk','unexpected')),
  agent_delta           INTEGER CHECK (agent_delta IN (-5,0,5)),
  rule_delta            INTEGER CHECK (rule_delta IN (-5,0,5)),       -- NULL = no rule row yet; final rule value including any type_trap table value and emotion shift
  rule_trap_id          TEXT,                                          -- type_trap.trap_id whose value set the result; NULL if none
  score_status          TEXT CHECK (score_status IN ('match','mismatch','no_rule')),
  other_heroine_json    TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(other_heroine_json)),  -- candidates only; shape from event-system
  emotion_tag           TEXT,
  tag_status            TEXT CHECK (tag_status IN ('ok','conflict','no_rule')),
  lines_json            TEXT NOT NULL CHECK (json_valid(lines_json) AND json_type(lines_json)='object'),
  rationale_json        TEXT NOT NULL CHECK (json_valid(rationale_json)),                   -- persona section IDs cited
  voice_status          TEXT NOT NULL CHECK (voice_status IN ('pass','warn','fail')),
  voice_findings_json   TEXT NOT NULL DEFAULT '{}' CHECK (json_valid(voice_findings_json)),
  voice_checker_version TEXT,
  review_status         TEXT NOT NULL DEFAULT 'pending'
                        CHECK (review_status IN ('pending','approved','rejected','superseded')),
  approved_delta        INTEGER CHECK (approved_delta IN (-5,0,5)),
  edited_lines_json     TEXT CHECK (edited_lines_json IS NULL OR (json_valid(edited_lines_json) AND json_type(edited_lines_json)='object')),
  edited_voice_status   TEXT CHECK (edited_voice_status IN ('pass','warn','fail')),
  unit_kind             TEXT NOT NULL DEFAULT 'reaction'
                        CHECK (unit_kind IN ('reaction','narration','option_text','conclusion','beat_line','entry_line','aside')),
  -- cell shape per unit kind
  CHECK (unit_kind <> 'reaction' OR (event_id IS NOT NULL AND beat_id IS NOT NULL AND option_id IS NOT NULL
         AND cast_id IS NOT NULL AND flow IS NOT NULL AND reaction_class IS NOT NULL AND agent_delta IS NOT NULL
         AND score_status IS NOT NULL AND tag_status IS NOT NULL)),
  CHECK (slot_id IS NULL OR unit_kind <> 'reaction' OR slot_id = option_id),   -- a reaction's NULL is filled on insert
  CHECK (unit_kind = 'reaction' OR slot_id IS NOT NULL),
  CHECK ((unit_kind IN ('narration','option_text')) = (cast_id IS NULL)),
  CHECK (unit_kind = 'aside' OR event_id IS NOT NULL),
  CHECK (unit_kind NOT IN ('reaction','beat_line','narration','option_text') OR beat_id IS NOT NULL),
  CHECK (unit_kind <> 'entry_line' OR slot_id = 'entry'),
  CHECK (unit_kind <> 'conclusion' OR slot_id IN ('good','same','bad')),
  -- stage is the mirror of the variant key's stage axis
  CHECK ((stage IS NULL) = (instr('|' || variant_key || '|', '|stage=') = 0)),
  CHECK (stage IS NULL OR instr('|' || variant_key || '|', '|stage=' || stage || '|') > 0),
  -- approval rules (design §5): the score is always the rule score (traps are part of the rule)
  -- IS / IS NOT and coalesce so that NULLs cannot slip through a CHECK (SQLite accepts NULL results).
  CHECK (unit_kind <> 'reaction' OR review_status IS NOT 'approved' OR
         (rule_delta IS NOT NULL AND approved_delta IS rule_delta)),
  CHECK (review_status IS NOT 'approved' OR
         coalesce(CASE WHEN edited_lines_json IS NULL THEN voice_status ELSE edited_voice_status END, 'fail') <> 'fail'),
  -- An edited line must carry its re-validation result; SQLite CHECK would otherwise accept NULL.
  CHECK (edited_lines_json IS NULL OR edited_voice_status IS NOT NULL),
  CHECK (unit_kind <> 'reaction' OR review_status IS NOT 'approved' OR tag_status = 'ok')
);
-- A writer that predates slot_id (an older checkout on the shared queue) inserts a reaction without it: fill it.
CREATE TRIGGER candidate_reaction_slot AFTER INSERT ON candidate
WHEN NEW.slot_id IS NULL AND NEW.unit_kind = 'reaction'
BEGIN UPDATE candidate SET slot_id = NEW.option_id WHERE candidate_id = NEW.candidate_id; END;
CREATE UNIQUE INDEX candidate_run_slot
  ON candidate(run_id, unit_kind, coalesce(event_id, ''), coalesce(beat_id, ''), coalesce(slot_id, option_id),
               coalesce(cast_id, ''), variant_key);
-- At most one approved unit per cell (unit kind, event, beat, slot, cast, variant key).
CREATE UNIQUE INDEX candidate_one_approved_per_slot
  ON candidate(unit_kind, coalesce(event_id, ''), coalesce(beat_id, ''), coalesce(slot_id, option_id),
               coalesce(cast_id, ''), variant_key) WHERE review_status = 'approved';
-- Generation frame PR 5: candidate.context_hash and candidate.script_hash (the contextHash and scriptHash a line of the
-- line context was written under; NULL for other candidates) are added on open by store.ensure_hashes, outside the
-- v4 table text, so the v4 rebuild and its copy of the old rows stay as they are.
-- END candidate v4

-- Append-only review history. 'propose_trap' records a reviewer's suggestion that an
-- unexpected agent reaction may be a new 교차 주의 trap; it never changes the score.
-- The predefined type_trap registry is owned by mbti-criteria; a proposal never changes a rule score.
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

-- DB-06 (generation pipeline, 2026-11-27): crash-safe approval jobs. Created on open for existing queues
-- (additive table; candidate/run/log shapes and user_version unchanged). See db/tools/agentq/jobs.py.
CREATE TABLE IF NOT EXISTS approval_job (
  job_id        TEXT PRIMARY KEY,
  kind          TEXT NOT NULL CHECK (kind IN ('scene_lines','scene_draft','manuscript_promote','card_promote')),
  candidate_ids TEXT NOT NULL CHECK (json_valid(candidate_ids)),
  state         TEXT NOT NULL CHECK (state IN ('started','files_written','done','rolled_back')),
  manifest_path TEXT NOT NULL,
  created_at    TEXT NOT NULL,
  updated_at    TEXT NOT NULL
);

-- Line graph (2026-11-29): graph_run / graph_step, one record per event run and per node. Created on open for every
-- queue (additive tables; no other table changes). The DDL lives with its writer: db/tools/agentq/graphdb.py.

-- Generation-frame cards (F152, PR 2, 2026-11-30): card drafts and their decisions, card_candidate. Created on open
-- for every queue (additive table). The DDL lives with its writer: db/tools/agentq/cards.py. Approved cards reach the
-- seed tables event_card / option_card only through the `card promote` job (approval_job kind card_promote).

PRAGMA user_version = 4;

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
  ingested_at             TEXT NOT NULL
);
-- Cache key: same input + sample reuses the successful run. Failed runs never block a retry.
CREATE UNIQUE INDEX agent_run_cache_key ON agent_run(input_hash, sample_index) WHERE format_status = 'ok';

-- One heroine's reaction to one option in one beat. Unit of review (Founder decision 2026-11-25).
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
  rule_delta            INTEGER CHECK (rule_delta IN (-5,0,5)),       -- NULL = no rule row yet; final rule value including any type_trap table value and emotion shift
  rule_trap_id          TEXT,                                          -- type_trap.trap_id whose value set the result; NULL if none
  score_status          TEXT NOT NULL CHECK (score_status IN ('match','mismatch','no_rule')),
  other_heroine_json    TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(other_heroine_json)),  -- candidates only; shape from event-system
  emotion_tag           TEXT,
  tag_status            TEXT NOT NULL CHECK (tag_status IN ('ok','conflict','no_rule')),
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
  -- Body unit (line graph PR, 2026-11-29): the kind of text this candidate is. Only `reaction` is generated today;
  -- the others are reserved so narration, option text and conclusions can join this queue later. Existing queues get
  -- the column on open (store.ensure_unit_kind, default 'reaction').
  unit_kind             TEXT NOT NULL DEFAULT 'reaction' CHECK (unit_kind IN ('reaction','narration','option_text','conclusion')),
  -- approval rules (design §5): the score is always the rule score (traps are part of the rule)
  -- IS / IS NOT and coalesce so that NULLs cannot slip through a CHECK (SQLite accepts NULL results).
  CHECK (review_status IS NOT 'approved' OR (rule_delta IS NOT NULL AND approved_delta IS rule_delta)),
  CHECK (review_status IS NOT 'approved' OR
         coalesce(CASE WHEN edited_lines_json IS NULL THEN voice_status ELSE edited_voice_status END, 'fail') <> 'fail'),
  -- An edited line must carry its re-validation result; SQLite CHECK would otherwise accept NULL.
  CHECK (edited_lines_json IS NULL OR edited_voice_status IS NOT NULL),
  CHECK (review_status IS NOT 'approved' OR tag_status = 'ok')
);
CREATE UNIQUE INDEX candidate_run_slot
  ON candidate(run_id, unit_kind, beat_id, option_id, cast_id, coalesce(stage, -1));
-- At most one approved reaction per (event, beat, option, cast, stage) slot.
CREATE UNIQUE INDEX candidate_one_approved_per_slot
  ON candidate(unit_kind, event_id, beat_id, option_id, cast_id, coalesce(stage, -1)) WHERE review_status = 'approved';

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
  kind          TEXT NOT NULL CHECK (kind IN ('scene_lines','scene_draft','manuscript_promote')),
  candidate_ids TEXT NOT NULL CHECK (json_valid(candidate_ids)),
  state         TEXT NOT NULL CHECK (state IN ('started','files_written','done','rolled_back')),
  manifest_path TEXT NOT NULL,
  created_at    TEXT NOT NULL,
  updated_at    TEXT NOT NULL
);

-- Line graph (2026-11-29): graph_run / graph_step, one record per event run and per node. Created on open for every
-- queue (additive tables; no other table changes). The DDL lives with its writer: db/tools/agentq/graphdb.py.

PRAGMA user_version = 3;

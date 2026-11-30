-- seed_format_version: 18
-- 두근두근 새내기 · authoring database schema (DRAFT for Founder review)
--
-- Status: design candidate, 2026-11-25. Seed format 12 (F16/F17/F23 + F20 speech-tier variants).
-- Authority (proposed, see db/README.md):
--   git text seed (db/seed/*.jsonl)  --load-->  content.db (this schema, rebuilt)
--   content.db  --export-->  renpy/phase3-year-runtime/game/data/year.json
-- The game never opens SQLite at runtime (Ren'Py 8.5.3 Python has no sqlite3).
-- Part B (play side) mirrors the RunState dict kept in the Ren'Py save. It is
-- used only for QA dumps and as the shape contract; it is not a runtime DB.
--
-- Column rule: anything the runtime evaluates gets a typed column with
-- constraints. Authoring contract notes the runtime never evaluates are kept
-- verbatim in an `extra_json` column so year.json round-trips.
-- Booleans are INTEGER 0/1. Dates are ISO 'YYYY-MM-DD' game dates, not PC time.
-- Each table comment says: what it is · where it comes from.

PRAGMA foreign_keys = ON;

-- Seed JSONL format version. One row, id=1. Independent of catalog_meta.schema_version
-- (game save schema 4). Missing seed_meta.jsonl means version 1.
CREATE TABLE seed_meta (
  id                   INTEGER PRIMARY KEY CHECK (id = 1),
  seed_format_version  INTEGER NOT NULL CHECK (seed_format_version >= 1)
);

-- ===========================================================================
-- PART A · CONTENT (authored; changed only by the production process)
-- ===========================================================================

-- ---------------------------------------------------------------- vocabulary

-- 16 MBTI codes · 기획서 p.5–6 (16 heroines = 16 types), year.json mbtiTypes
CREATE TABLE mbti_type (
  code        TEXT NOT NULL PRIMARY KEY CHECK (
                length(code) = 4
                AND substr(code,1,1) IN ('E','I') AND substr(code,2,1) IN ('S','N')
                AND substr(code,3,1) IN ('T','F') AND substr(code,4,1) IN ('J','P')),
  sort_order  INTEGER NOT NULL UNIQUE
);

-- 8 MBTI poles, the personality reaction rule vocabulary · mbti-criteria hand-over (2026-11-25)
CREATE TABLE personality_pole (
  pole          TEXT NOT NULL PRIMARY KEY CHECK (pole IN ('E','I','S','N','T','F','J','P')),
  axis          TEXT NOT NULL CHECK (axis IN ('EI','SN','TF','JP')),
  opposite_pole TEXT NOT NULL REFERENCES personality_pole(pole) DEFERRABLE INITIALLY DEFERRED,
  CHECK (pole <> opposite_pole)
);

-- Seven emotion tags · 04 §1.2 / F16. A shift maps a rule score by one step only.
-- This table never overrides the rule adapter's final delta.
CREATE TABLE emotion (
  emotion_id      TEXT PRIMARY KEY,
  read_shift      TEXT NOT NULL CHECK (read_shift IN ('capPositive','neutralToNegative','negativeToNeutral','none')),
  lifetime        TEXT NOT NULL CHECK (lifetime IN ('event','next_choice')),
  note            TEXT,
  source          TEXT,
  allowed_deltas  TEXT NOT NULL CHECK (json_valid(allowed_deltas) AND json_type(allowed_deltas) = 'array'),
  UNIQUE (emotion_id, read_shift)
);

-- Imported mbti-criteria registry snapshot identity · F23. One row per imported file.
CREATE TABLE registry_import (
  registry          TEXT PRIMARY KEY,
  source_repo_path  TEXT NOT NULL,
  source_commit     TEXT NOT NULL,
  file_sha256       TEXT NOT NULL CHECK (length(file_sha256) = 64),
  registry_version  INTEGER CHECK (registry_version >= 1),
  imported_on       TEXT NOT NULL
);

-- 상황 태그 목록 · mbti-criteria registry, F23
CREATE TABLE situation_tag (
  situation_tag_id  TEXT PRIMARY KEY,
  label_ko          TEXT NOT NULL,
  description_ko    TEXT NOT NULL,
  sort_order        INTEGER NOT NULL UNIQUE CHECK (sort_order >= 0)
);

-- 상황 태그마다 고를 수 있는 하는 일 · F23
CREATE TABLE option_intent (
  intent_id         TEXT PRIMARY KEY,
  situation_tag_id  TEXT NOT NULL REFERENCES situation_tag(situation_tag_id),
  label_ko          TEXT NOT NULL,
  sort_order        INTEGER NOT NULL CHECK (sort_order >= 0),
  UNIQUE (situation_tag_id, sort_order),
  UNIQUE (intent_id, situation_tag_id)
);

-- 함정: 유형 × 상황 태그 × 하는 일의 미리 정한 관계 품질 값. 표에서 찾으며 계산으로 맞바꾸지 않는다 · F23 J7
CREATE TABLE type_trap (
  trap_id             TEXT PRIMARY KEY,
  mbti                TEXT NOT NULL REFERENCES mbti_type(code),
  situation_tag_id    TEXT NOT NULL REFERENCES situation_tag(situation_tag_id),
  intent_id           TEXT NOT NULL,
  delta               INTEGER NOT NULL CHECK (delta IN (-5, 0, 5)),
  emotion_tag         TEXT REFERENCES emotion(emotion_id),
  type_doc_ref        TEXT NOT NULL CHECK (length(trim(type_doc_ref)) > 0),
  evidence            TEXT,
  hint_text_key       TEXT,
  journal_text_key    TEXT,
  hint_text_draft     TEXT,
  journal_text_draft  TEXT,
  UNIQUE (mbti, situation_tag_id, intent_id),
  FOREIGN KEY (intent_id, situation_tag_id) REFERENCES option_intent(intent_id, situation_tag_id)
);

-- Background images · year.json scenes. image_path is derived from asset_revision.path.
CREATE TABLE scene (
  scene_id    TEXT PRIMARY KEY,
  asset_id    TEXT NOT NULL REFERENCES asset(asset_id),
  sort_order  INTEGER NOT NULL UNIQUE
);

-- Dialogue speakers (narrator, player, heroines, 나인기, …) · year.json speakers
CREATE TABLE speaker (
  speaker_id  TEXT PRIMARY KEY,
  name        TEXT NOT NULL,              -- '' allowed for narrator
  actor_id    TEXT UNIQUE,                -- NULL = no portrait actor
  sort_order  INTEGER NOT NULL UNIQUE,
  name_color  TEXT CHECK (name_color IS NULL OR (length(name_color) = 7 AND name_color GLOB '#[0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f]')),  -- seed 13; NULL = the cast's member colour
  UNIQUE (speaker_id, actor_id)           -- target for cast composite FK
);

-- Registries: the only flag/clue IDs effects and conditions may name · year.json worldFlags / relationshipFlags / clues
CREATE TABLE world_flag (
  flag_id     TEXT PRIMARY KEY,
  sort_order  INTEGER NOT NULL UNIQUE
);
CREATE TABLE relationship_flag (
  flag_id        TEXT PRIMARY KEY,
  sort_order     INTEGER NOT NULL UNIQUE,
  runtime_ready  INTEGER NOT NULL DEFAULT 1 CHECK (runtime_ready IN (0, 1))
);
-- Mystery clues toward 김집착's identity · 기획서 p.8–9 (mystery), year.json clues
CREATE TABLE clue (
  clue_id     TEXT PRIMARY KEY,
  sort_order  INTEGER NOT NULL UNIQUE
);

-- ------------------------------------------------------ catalog meta & rules

-- One row: versions, scope and manifest switches · year.json versions + manifest
CREATE TABLE catalog_meta (
  id                          INTEGER PRIMARY KEY CHECK (id = 1),
  scope                       TEXT NOT NULL,
  schema_version              INTEGER NOT NULL,
  content_version             TEXT NOT NULL,
  ruleset_version             TEXT NOT NULL,
  cast_mapping_version        TEXT NOT NULL,
  build_id                    TEXT NOT NULL,
  initial_state_profile_id    TEXT NOT NULL REFERENCES initial_profile(profile_id) DEFERRABLE INITIALLY DEFERRED,
  content_status              TEXT NOT NULL,
  official_endings_complete   INTEGER NOT NULL CHECK (official_endings_complete >= 0),
  production_activated        INTEGER NOT NULL CHECK (production_activated IN (0,1)),
  development_runtime_enabled INTEGER NOT NULL CHECK (development_runtime_enabled IN (0,1)),
  source_sha256               TEXT,
  extra_json                  TEXT NOT NULL DEFAULT '{}' CHECK (json_valid(extra_json))
                              -- productionRuleApproval, independentNarrativeQA, …
);

-- One row: progression rules · 기획서 p.14 (후보 80, 하루 활동) + year.json rules
-- Delta sets are NOT stored here: they are fixed by CHECKs on `effect`
-- (Founder decision 2026-11-25: 스키마 CHECK로 고정). Export emits them as constants.
CREATE TABLE ruleset (
  id                      INTEGER PRIMARY KEY CHECK (id = 1),
  candidate_threshold     INTEGER NOT NULL CHECK (candidate_threshold BETWEEN 0 AND 100),
  candidate_comparison    TEXT NOT NULL CHECK (candidate_comparison IN ('gt','gte')),
  activity_budget         INTEGER NOT NULL CHECK (activity_budget > 0),
  approval_status         TEXT NOT NULL,
  ending_policy           TEXT NOT NULL,
  common_close_ending_id  TEXT NOT NULL REFERENCES ending(ending_id) DEFERRABLE INITIALLY DEFERRED,
  extra_json              TEXT NOT NULL DEFAULT '{}' CHECK (json_valid(extra_json))
                          -- candidateComparisonsUnderReview, …
);
-- Clues and world flags required before 김집착's identity can be revealed · 기획서 p.14 해피 조건, year.json rules
CREATE TABLE ruleset_identity_clue (
  clue_id     TEXT PRIMARY KEY REFERENCES clue(clue_id),
  seq         INTEGER NOT NULL UNIQUE
);
CREATE TABLE ruleset_identity_flag (
  flag_id     TEXT PRIMARY KEY REFERENCES world_flag(flag_id),
  seq         INTEGER NOT NULL UNIQUE
);

-- One row: personality reaction amounts · mbti-criteria hand-over; must stay inside affection deltas
CREATE TABLE rule_pole_affection (
  id               INTEGER PRIMARY KEY CHECK (id = 1),
  match_amount     INTEGER NOT NULL CHECK (match_amount    IN (-5,0,5)),
  mismatch_amount  INTEGER NOT NULL CHECK (mismatch_amount IN (-5,0,5)),
  neutral_amount   INTEGER NOT NULL CHECK (neutral_amount  IN (-5,0,5))
);

-- One row: end-of-event outcome thresholds · F16 J2. Scores are never stored in seed (R4).
CREATE TABLE rule_event_outcome (
  id            INTEGER PRIMARY KEY CHECK (id = 1),
  good_min_sum  INTEGER NOT NULL,
  bad_max_sum   INTEGER NOT NULL,
  CHECK (bad_max_sum < good_min_sum)
);

-- One row: dropout rule · F16 J2. Results are computed, not stored (R4).
CREATE TABLE rule_dropout (
  id                    INTEGER PRIMARY KEY CHECK (id = 1),
  consecutive_bad       INTEGER NOT NULL CHECK (consecutive_bad >= 1),
  floor_after_reached   INTEGER NOT NULL CHECK (floor_after_reached BETWEEN 0 AND 100),
  reversible            INTEGER NOT NULL CHECK (reversible IN (0, 1))
);

CREATE TABLE rule_quick_ending (
  id INTEGER PRIMARY KEY CHECK (id = 1),
  min_affection INTEGER NOT NULL CHECK (min_affection BETWEEN 0 AND 100),
  note TEXT,
  source TEXT
);

-- One row: how many heroines answer a choice out loud (EV35, Founder 2026-11-25 RC13-RC15; seed 18).
-- Exported as rules.reactionSpeakers only when the content has reaction lines (event_line.reaction_cast_id).
CREATE TABLE rule_reaction_speaker (
  id           INTEGER PRIMARY KEY CHECK (id = 1),
  max_speakers INTEGER NOT NULL CHECK (max_speakers BETWEEN 1 AND 5),
  note         TEXT,
  source       TEXT
);

-- Starting affection by player MBTI × heroine MBTI (16×16 = 256 rows) · 기획서 p.14 colour chart
-- blue 40 / dark green 30 / light green 20 / yellow 10 / red 0. Not yet transcribed.
CREATE TABLE mbti_affinity (
  player_mbti       TEXT NOT NULL REFERENCES mbti_type(code),
  heroine_mbti      TEXT NOT NULL REFERENCES mbti_type(code),
  initial_affection INTEGER NOT NULL CHECK (initial_affection IN (0,10,20,30,40)),
  PRIMARY KEY (player_mbti, heroine_mbti)
);

-- Named QA starting profiles (development only, until mbti_affinity is approved) · year.json initialProfiles
CREATE TABLE initial_profile (
  profile_id       TEXT PRIMARY KEY,
  bond             INTEGER NOT NULL CHECK (bond BETWEEN 0 AND 100),
  development_only INTEGER NOT NULL CHECK (development_only IN (0,1)),
  source_meaning   TEXT,
  sort_order       INTEGER NOT NULL UNIQUE
);
CREATE TABLE initial_profile_affection (
  profile_id  TEXT NOT NULL REFERENCES initial_profile(profile_id) ON DELETE CASCADE,
  cast_id     TEXT NOT NULL REFERENCES cast(cast_id),
  affection   INTEGER NOT NULL CHECK (affection BETWEEN 0 AND 100),
  PRIMARY KEY (profile_id, cast_id)
);

-- ------------------------------------------------------- people & casting

-- Original creative members (M01–M16) · 기획서 p.5 + identity portraits H5. Tombstones N01–N03 live in retired_id.
CREATE TABLE member (
  member_id         TEXT NOT NULL PRIMARY KEY CHECK (member_id GLOB '[A-Z][0-9][0-9]'),
  source_version    TEXT,
  canonical_mbti    TEXT REFERENCES mbti_type(code),   -- original setting; NOT the game role MBTI
  sort_order        INTEGER NOT NULL UNIQUE,
  identity_ref      TEXT UNIQUE,                       -- identity.Mxx; NULL until portraits land
  idol_member_ref   TEXT,                              -- M01–M13; NULL for M14–M16
  name_color        TEXT CHECK (name_color IS NULL OR (length(name_color) = 7 AND name_color GLOB '#[0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f]'))  -- seed 13: nameplate colour token
);

-- Member display names (H1). kind full is required for an exported cast's current member.
CREATE TABLE member_name (
  member_id  TEXT NOT NULL REFERENCES member(member_id),
  kind       TEXT NOT NULL CHECK (kind IN ('full','short','nick')),
  locale     TEXT NOT NULL,
  text       TEXT NOT NULL CHECK (length(text) > 0),
  PRIMARY KEY (member_id, kind, locale)
);

-- Game heroine roles. Name and current member are derived (C2, C3). role_mbti is the single heroine-MBTI source.
CREATE TABLE cast (
  cast_id            TEXT PRIMARY KEY,
  role_mbti          TEXT UNIQUE REFERENCES mbti_type(code),      -- NULL allowed while undecided
  relation           TEXT CHECK (relation IN ('peer','senior','ta')),
  speaker_id         TEXT NOT NULL UNIQUE,
  actor_id           TEXT NOT NULL UNIQUE,
  assignment_kind    TEXT CHECK (assignment_kind IN ('base','temporary_duplicate','unassigned')),
  assignment_status  TEXT NOT NULL CHECK (assignment_status IN ('pilot_provisional','proposed','approved','unassigned')),
  display_order      INTEGER NOT NULL UNIQUE,
  FOREIGN KEY (speaker_id, actor_id) REFERENCES speaker(speaker_id, actor_id)
);

-- Current member = approved row with unique max seq (C3).
CREATE TABLE cast_member_assignment (
  cast_id     TEXT NOT NULL REFERENCES cast(cast_id),
  seq         INTEGER NOT NULL CHECK (seq >= 0),
  member_id   TEXT NOT NULL REFERENCES member(member_id),
  status      TEXT NOT NULL CHECK (status IN ('proposed','approved','retired')),
  reason      TEXT NOT NULL,
  decided_on  TEXT NOT NULL,                 -- ISO date
  PRIMARY KEY (cast_id, seq)
);

-- Optional per-cast name override; beats the current member's name (H1).
CREATE TABLE cast_name_override (
  cast_id  TEXT NOT NULL REFERENCES cast(cast_id),
  kind     TEXT NOT NULL CHECK (kind IN ('full','short','nick')),
  locale   TEXT NOT NULL,
  text     TEXT NOT NULL CHECK (length(text) > 0),
  PRIMARY KEY (cast_id, kind, locale)
);

-- Face per 20-point affection band · 기획서 p.14. image_key is derived from asset_id (H8 fallback if missing).
CREATE TABLE expression_stage (
  cast_id         TEXT NOT NULL REFERENCES cast(cast_id) ON DELETE CASCADE,
  min_affection   INTEGER NOT NULL CHECK (min_affection IN (0,20,40,60,80)),
  label           TEXT,
  asset_id        TEXT REFERENCES asset(asset_id),
  voice_on_click  INTEGER NOT NULL DEFAULT 0 CHECK (voice_on_click IN (0,1)),
  PRIMARY KEY (cast_id, min_affection)
);

-- C1 assets. member_id required for member art, NULL for shared scene/audio/UI.
CREATE TABLE asset (
  asset_id          TEXT PRIMARY KEY,
  kind              TEXT NOT NULL CHECK (kind IN ('standing','expression','background','voice','audio','ui')),
  member_id         TEXT REFERENCES member(member_id),
  current_revision  INTEGER NOT NULL CHECK (current_revision >= 1),
  contains_text     INTEGER NOT NULL CHECK (contains_text IN (0,1))
);

CREATE TABLE asset_revision (
  asset_id         TEXT NOT NULL REFERENCES asset(asset_id),
  revision         INTEGER NOT NULL CHECK (revision >= 1),
  path             TEXT NOT NULL,
  path_root        TEXT NOT NULL CHECK (path_root IN ('game','highlight_storage')),
  sha256           TEXT NOT NULL,
  bytes            INTEGER NOT NULL CHECK (bytes >= 0),
  width            INTEGER,
  height           INTEGER,
  source_kind      TEXT NOT NULL CHECK (source_kind IN ('generated','member_reference','commissioned','procedural','third_party')),
  source_ref       TEXT,
  creator          TEXT,
  generator_json   TEXT NOT NULL DEFAULT '{}' CHECK (json_valid(generator_json)),
  license_terms    TEXT,
  rights_status    TEXT NOT NULL CHECK (rights_status IN ('private_only','cleared_for_release','blocked','unknown')),
  derived_from     TEXT REFERENCES asset(asset_id),
  replaced_reason  TEXT,
  created_at       TEXT,
  PRIMARY KEY (asset_id, revision),
  CHECK (path NOT GLOB '/*' AND instr(path, '..') = 0),
  CHECK (width IS NULL OR width > 0),
  CHECK (height IS NULL OR height > 0)
);

-- affection_stage -1 and emotion_id '' are sentinels for NULL so the PK can reject duplicate slots.
CREATE TABLE cast_asset (
  cast_id          TEXT NOT NULL REFERENCES cast(cast_id),
  use              TEXT NOT NULL CHECK (use IN ('base','blink','talk','smile','expression_stage','emotion')),
  affection_stage  INTEGER NOT NULL DEFAULT -1 CHECK (affection_stage IN (-1, 0, 20, 40, 60, 80)),
  emotion_id       TEXT NOT NULL DEFAULT '',
  emotion_ref      TEXT GENERATED ALWAYS AS (NULLIF(emotion_id,'')) VIRTUAL REFERENCES emotion(emotion_id),
  asset_id         TEXT NOT NULL REFERENCES asset(asset_id),
  PRIMARY KEY (cast_id, use, affection_stage, emotion_id),
  CHECK ((use = 'emotion') = (emotion_id <> ''))
);

-- Actor JSON is generated from this table (K1). Unbound actors keep legacy_cast_id and stored identities.
CREATE TABLE actor_layout (
  actor_id            TEXT PRIMARY KEY,
  cast_id             TEXT UNIQUE REFERENCES cast(cast_id),
  legacy_cast_id      TEXT NOT NULL,
  member_id           TEXT NOT NULL REFERENCES member(member_id),
  speaker_id          TEXT NOT NULL,
  base_asset_id       TEXT NOT NULL REFERENCES asset(asset_id),
  base_revision       INTEGER NOT NULL,
  canvas_json         TEXT NOT NULL CHECK (json_valid(canvas_json)),
  display_size_json   TEXT NOT NULL CHECK (json_valid(display_size_json)),
  anchor_json         TEXT NOT NULL CHECK (json_valid(anchor_json)),
  patches_json        TEXT NOT NULL CHECK (json_valid(patches_json)),
  animation_json      TEXT CHECK (animation_json IS NULL OR json_valid(animation_json)),
  geometry_notes      TEXT,
  frame_order_json    TEXT NOT NULL CHECK (json_valid(frame_order_json)),
  frame_assets_json   TEXT NOT NULL CHECK (json_valid(frame_assets_json)),
  key_order_json      TEXT NOT NULL CHECK (json_valid(key_order_json)),
  optional_json       TEXT NOT NULL CHECK (json_valid(optional_json))
);

-- More heroine info unlocks as affection rises (room hub) · 기획서 p.16–17 item 5. Placeholder, not exported yet.
CREATE TABLE cast_info_reveal (
  cast_id        TEXT NOT NULL REFERENCES cast(cast_id) ON DELETE CASCADE,
  min_affection  INTEGER NOT NULL CHECK (min_affection BETWEEN 0 AND 100),
  info_key       TEXT NOT NULL,
  text           TEXT,
  PRIMARY KEY (cast_id, min_affection, info_key)
);

-- ------------------------------------------------------------ routes

-- One love route per heroine role · 기획서 p.14 (80+ 후보, 한 명만), year.json routes
CREATE TABLE route (
  route_id         TEXT PRIMARY KEY,
  cast_id          TEXT NOT NULL REFERENCES cast(cast_id),
  entry_event_id   TEXT NOT NULL REFERENCES event(event_id) DEFERRABLE INITIALLY DEFERRED,
  finale_event_id  TEXT NOT NULL REFERENCES event(event_id) DEFERRABLE INITIALLY DEFERRED,
  runtime_enabled  INTEGER NOT NULL CHECK (runtime_enabled IN (0,1)),
  content_status   TEXT NOT NULL,
  display_order    INTEGER NOT NULL UNIQUE,
  CHECK (entry_event_id <> finale_event_id),
  UNIQUE (route_id, cast_id)                -- target for run composite FK
);

-- Ordered route beats (entry → aftermath → repair → future → finale) · year.json routes[].milestones
CREATE TABLE route_milestone (
  route_id       TEXT NOT NULL REFERENCES route(route_id) ON DELETE CASCADE,
  milestone_key  TEXT NOT NULL,
  seq            INTEGER NOT NULL,
  event_id       TEXT NOT NULL UNIQUE REFERENCES event(event_id) DEFERRABLE INITIALLY DEFERRED,
  PRIMARY KEY (route_id, milestone_key),
  UNIQUE (route_id, seq)
);

-- ------------------------------------------------------------ calendar

-- Played days of the one-year calendar · 기획서 p.8 (1년, 10월 2학기 중간고사), year.json calendarEntries
-- gapFromPrevious.from/to/omittedCalendarDays are derived from neighbouring dates on export.
CREATE TABLE calendar_entry (
  entry_id           TEXT PRIMARY KEY,
  date               TEXT NOT NULL UNIQUE CHECK (date = date(date)),
  title              TEXT NOT NULL,
  scene_id           TEXT NOT NULL REFERENCES scene(scene_id),
  allow_activities   INTEGER NOT NULL CHECK (allow_activities IN (0,1)),
  activity_budget    INTEGER NOT NULL CHECK (activity_budget >= 0),
  time_meaning       TEXT,
  gap_text_draft     TEXT,       -- NULL on the first day
  gap_must_not_imply TEXT
);

-- Mandatory events of a day, in order; either a fixed event or '@selected.<milestone>' · year.json mandatoryEvents
CREATE TABLE calendar_slot (
  entry_id       TEXT NOT NULL REFERENCES calendar_entry(entry_id) ON DELETE CASCADE,
  seq            INTEGER NOT NULL,
  event_id       TEXT REFERENCES event(event_id) DEFERRABLE INITIALLY DEFERRED,
  milestone_key  TEXT,
  PRIMARY KEY (entry_id, seq),
  CHECK ((event_id IS NULL) <> (milestone_key IS NULL))
);
CREATE UNIQUE INDEX calendar_slot_event_once     ON calendar_slot(event_id)      WHERE event_id IS NOT NULL;
CREATE UNIQUE INDEX calendar_slot_milestone_once ON calendar_slot(milestone_key) WHERE milestone_key IS NOT NULL;

-- ------------------------------------------------------------ events

-- A scene unit: common mandatory, optional activity, or ending · 기획서 p.8–9, p.15 (방과후 데이트), year.json events
CREATE TABLE event (
  event_id                   TEXT PRIMARY KEY,
  title                      TEXT NOT NULL,
  type                       TEXT NOT NULL CHECK (type IN ('mandatory','activity','ending')),
  cast_id                    TEXT REFERENCES cast(cast_id),       -- NULL = common event
  repeat_policy              TEXT NOT NULL CHECK (repeat_policy IN ('mandatory-once','once-per-run')),
  scene_id                   TEXT NOT NULL REFERENCES scene(scene_id),
  purpose                    TEXT,
  display_order              INTEGER NOT NULL UNIQUE,
  -- availability (non-ending events)
  not_before                 TEXT REFERENCES calendar_entry(date),
  not_after                  TEXT REFERENCES calendar_entry(date),
  requires_introduction      INTEGER CHECK (requires_introduction IN (0,1)),
  requires_world_flag_id     TEXT REFERENCES world_flag(flag_id),
  requires_selected_route_id TEXT REFERENCES route(route_id) DEFERRABLE INITIALLY DEFERRED,
  open_condition_id          INTEGER UNIQUE REFERENCES condition(condition_id),
  -- availability (ending events)
  resolved_ending_id         TEXT REFERENCES ending(ending_id) DEFERRABLE INITIALLY DEFERRED,
  -- activity cost (activity events only; must also be <= ruleset.activity_budget, checked on export)
  activity_cost              INTEGER CHECK (activity_cost BETWEEN 1 AND 2),
  extra_json                 TEXT NOT NULL DEFAULT '{}' CHECK (json_valid(extra_json)),
                             -- beatContract, presentationContract, status, sourceIDs, saveBoundary, …
  CHECK ((type = 'activity') = (activity_cost IS NOT NULL)),
  CHECK ((type = 'ending') = (resolved_ending_id IS NOT NULL)),
  CHECK (type = 'ending' OR (not_before IS NOT NULL AND not_after IS NOT NULL
                             AND not_before <= not_after AND requires_introduction IS NOT NULL)),
  CHECK (requires_introduction IS NOT 1 OR cast_id IS NOT NULL)
);

-- Events that must be completed first · year.json availability.prerequisiteEventIDs
CREATE TABLE event_prerequisite (
  event_id           TEXT NOT NULL REFERENCES event(event_id) ON DELETE CASCADE,
  required_event_id  TEXT NOT NULL REFERENCES event(event_id),
  seq                INTEGER NOT NULL,
  PRIMARY KEY (event_id, required_event_id),
  UNIQUE (event_id, seq),
  CHECK (event_id <> required_event_id)
);

-- Which heroines an event may change (effect_target) and shows on stage (active) · year.json effectTargets / activeCastIDs
CREATE TABLE event_cast_binding (
  event_id  TEXT NOT NULL REFERENCES event(event_id) ON DELETE CASCADE,
  cast_id   TEXT NOT NULL REFERENCES cast(cast_id),
  role      TEXT NOT NULL CHECK (role IN ('effect_target','active')),
  seq       INTEGER NOT NULL,
  PRIMARY KEY (event_id, role, cast_id),
  UNIQUE (event_id, role, seq)
);

-- One beat of an event. Legacy events get <event_id>.b0 (order_key 0) · F16 M1
CREATE TABLE template_beat (
  beat_id           TEXT PRIMARY KEY,
  event_id          TEXT NOT NULL REFERENCES event(event_id) ON DELETE CASCADE,
  order_key         INTEGER NOT NULL CHECK (order_key >= 0 AND order_key % 100 = 0),
  title             TEXT,
  scene_id          TEXT REFERENCES scene(scene_id),
  extra_json        TEXT CHECK (extra_json IS NULL OR json_valid(extra_json)),  -- F16 beat presentation (sceneInfo, audio, video, activeCastIDs); NULL = none
  stage_split       INTEGER NOT NULL DEFAULT 0 CHECK (stage_split IN (0, 1)),
  location_id       TEXT REFERENCES location(location_id) DEFERRABLE INITIALLY DEFERRED,
  season            TEXT,
  weather           TEXT,
  time_of_day       TEXT,
  situation_tag_id  TEXT REFERENCES situation_tag(situation_tag_id),
  focus_from_beat_id TEXT REFERENCES template_beat(beat_id) DEFERRABLE INITIALLY DEFERRED,  -- NULL = previous beat by order_key (event-system ee75af2)
  note              TEXT,
  source            TEXT,
  UNIQUE (event_id, order_key),
  UNIQUE (event_id, beat_id)
);

-- One choice point of a beat (0 or 1 per beat) · 기획서 p.14, year.json events[].choice
-- choice_family: 'personality' follows the pole rule; 'authored' are story choices; 'memory' reads/writes flags.
CREATE TABLE choice (
  event_id       TEXT NOT NULL REFERENCES event(event_id) ON DELETE CASCADE,
  beat_id        TEXT NOT NULL,
  choice_id      TEXT NOT NULL UNIQUE,
  prompt         TEXT NOT NULL,
  choice_family  TEXT NOT NULL DEFAULT 'authored' CHECK (choice_family IN ('personality','authored','memory')),
  PRIMARY KEY (event_id, beat_id),
  FOREIGN KEY (event_id, beat_id) REFERENCES template_beat(event_id, beat_id)
);

-- One selectable answer · year.json choice.options[]
CREATE TABLE choice_option (
  option_id                  TEXT PRIMARY KEY,
  event_id                   TEXT NOT NULL,
  beat_id                    TEXT NOT NULL,
  display_order              INTEGER NOT NULL,
  appeal                     TEXT REFERENCES personality_pole(pole),
  intent_id                  TEXT REFERENCES option_intent(intent_id),
  favors_slot                TEXT,
  soothe_for_emotion         TEXT REFERENCES emotion(emotion_id),
  flow                       TEXT NOT NULL DEFAULT 'end_event'
                             CHECK (flow IN ('next_beat','end_event','next_if_positive')),
  text                       TEXT NOT NULL,
  text_key                   TEXT,
  requires_condition_id      INTEGER UNIQUE REFERENCES condition(condition_id),
  visible_when_condition_id  INTEGER UNIQUE REFERENCES condition(condition_id),
  enabled_when_condition_id  INTEGER UNIQUE REFERENCES condition(condition_id),
  response_contract          TEXT,
  extra_json                 TEXT NOT NULL DEFAULT '{}' CHECK (json_valid(extra_json)),
                             -- nextContract, effectApplication, authoredDialogueStatus
  UNIQUE (event_id, beat_id, display_order),
  UNIQUE (option_id, event_id),
  FOREIGN KEY (event_id, beat_id) REFERENCES choice(event_id, beat_id) ON DELETE CASCADE
);

-- Authored per-slot affection amounts for a beat option · F16. Empty until authored.
CREATE TABLE beat_option_authored (
  option_id  TEXT NOT NULL REFERENCES choice_option(option_id) ON DELETE CASCADE,
  slot       TEXT NOT NULL CHECK (length(trim(slot)) > 0),
  amount     INTEGER NOT NULL CHECK (amount IN (-5, 0, 5)),
  PRIMARY KEY (option_id, slot)
);

-- Memory read/write on a beat option. Only mem.* flags are valid (export check F167).
CREATE TABLE beat_option_memory (
  option_id             TEXT NOT NULL REFERENCES choice_option(option_id) ON DELETE CASCADE,
  relationship_flag_id  TEXT NOT NULL REFERENCES relationship_flag(flag_id),
  mode                  TEXT NOT NULL CHECK (mode IN ('write','read')),
  PRIMARY KEY (option_id, relationship_flag_id, mode)
);

-- Every displayed line: body, after-choice, per-option response, ending reason variant · year.json lines / after / response / reasonVariantLines
CREATE TABLE event_line (
  line_id        TEXT PRIMARY KEY,
  event_id       TEXT NOT NULL REFERENCES event(event_id) ON DELETE CASCADE,
  beat_id        TEXT REFERENCES template_beat(beat_id),
  section        TEXT NOT NULL CHECK (section IN ('body','after','response','reason_variant')),
  option_id      TEXT,
  reason_variant TEXT CHECK (reason_variant IN ('no_eligible_routes','explicit_decline')),
  seq            INTEGER NOT NULL,
  speaker_id     TEXT NOT NULL REFERENCES speaker(speaker_id),
  text           TEXT NOT NULL,
  base_tier      TEXT CHECK (base_tier IN ('polite','casual')),
  emotion_tag    TEXT REFERENCES emotion(emotion_id),
  stage          INTEGER CHECK (stage IN (0, 20, 40, 60, 80)),   -- mirror of the variant key's stage axis
  text_key       TEXT,
  condition_id   INTEGER UNIQUE REFERENCES condition(condition_id),
  -- Generation frame PR 6 (seed 18, F157): the variant key `axis=value|axis=value` (registry order,
  -- db/tools/agentq/variants.py); '' = the base line. A keyed line is folded into its base reaction line.
  variant_key    TEXT NOT NULL DEFAULT '',
  -- The heroine whose EV35 reaction to the option this line is (exported as reactionOf); NULL = ordinary line.
  reaction_cast_id TEXT REFERENCES "cast"(cast_id),
  CHECK ((section = 'response') = (option_id IS NOT NULL)),
  CHECK ((section = 'reason_variant') = (reason_variant IS NOT NULL)),
  CHECK (reaction_cast_id IS NULL OR section = 'response'),
  CHECK (variant_key = '' OR reaction_cast_id IS NOT NULL),
  CHECK ((stage IS NULL) = (instr('|' || variant_key || '|', '|stage=') = 0)),
  CHECK (stage IS NULL OR instr('|' || variant_key || '|', '|stage=' || stage || '|') > 0),
  FOREIGN KEY (option_id, event_id) REFERENCES choice_option(option_id, event_id)
);
CREATE UNIQUE INDEX event_line_order ON event_line(
  event_id, coalesce(beat_id,''), section, coalesce(option_id,''), coalesce(reason_variant,''), variant_key, seq);
-- One reaction line per option, heroine and variant key (the runtime's `One reaction line per option and heroine`).
CREATE UNIQUE INDEX event_line_reaction ON event_line(option_id, reaction_cast_id, variant_key)
  WHERE reaction_cast_id IS NOT NULL;

-- Speech-tier wording variants. Never exported to year.json (F20 / K1).
CREATE TABLE line_variant (
  line_id      TEXT NOT NULL,
  speech_tier  TEXT NOT NULL CHECK (speech_tier IN ('polite','casual')),
  text         TEXT NOT NULL CHECK (length(trim(text)) > 0),
  text_key     TEXT,
  PRIMARY KEY (line_id, speech_tier)
);

-- Conditional callback lines that recall earlier choices · year.json events[].callbacks
CREATE TABLE event_callback (
  callback_id   TEXT PRIMARY KEY,
  event_id      TEXT NOT NULL REFERENCES event(event_id) ON DELETE CASCADE,
  seq           INTEGER NOT NULL,
  condition_id  INTEGER NOT NULL UNIQUE REFERENCES condition(condition_id),
  when_true     TEXT,
  when_false    TEXT,
  runtime_form  TEXT,
  UNIQUE (event_id, seq)
);

-- --------------------------------------------------- effects & conditions

-- A state change. Owner is exactly one of: a choice option (on choose) or an event (on complete).
-- 기획서 p.14: 호감 +5/0/−5 (Founder decision: fixed by CHECK). 유대 set from year.json rules.bondDeltas.
-- Target cast must be in the event's effect_target bindings (checked on export, as p2_core does).
CREATE TABLE effect (
  effect_id             INTEGER PRIMARY KEY,
  option_id             TEXT REFERENCES choice_option(option_id) ON DELETE CASCADE,
  on_complete_event_id  TEXT REFERENCES event(event_id) ON DELETE CASCADE,
  seq                   INTEGER NOT NULL,
  kind                  TEXT NOT NULL CHECK (kind IN ('affection','bond','flag','clue')),
  scope                 TEXT CHECK (scope IN ('world','relationship')),
  cast_id               TEXT REFERENCES cast(cast_id),
  amount                INTEGER,
  world_flag_id         TEXT REFERENCES world_flag(flag_id),
  relationship_flag_id  TEXT REFERENCES relationship_flag(flag_id),
  clue_id               TEXT REFERENCES clue(clue_id),
  value                 INTEGER CHECK (value IN (0,1)),
  when_condition_id     INTEGER REFERENCES condition(condition_id) DEFERRABLE INITIALLY DEFERRED,  -- seed 13: effect applies only when true (pre-choice snapshot)
  CHECK ((option_id IS NULL) <> (on_complete_event_id IS NULL)),
  CHECK (kind <> 'affection' OR (cast_id IS NOT NULL AND amount IS NOT NULL AND amount IN (-5,0,5)
         AND scope IS NULL AND value IS NULL AND world_flag_id IS NULL AND relationship_flag_id IS NULL AND clue_id IS NULL)),
  CHECK (kind <> 'bond' OR (amount IS NOT NULL AND amount IN (-10,-5,0,5,10) AND cast_id IS NULL
         AND scope IS NULL AND value IS NULL AND world_flag_id IS NULL AND relationship_flag_id IS NULL AND clue_id IS NULL)),
  CHECK (kind <> 'flag' OR (value IS NOT NULL AND amount IS NULL AND clue_id IS NULL AND scope IS NOT NULL AND (
           (scope = 'world'        AND world_flag_id IS NOT NULL AND relationship_flag_id IS NULL AND cast_id IS NULL) OR
           (scope = 'relationship' AND relationship_flag_id IS NOT NULL AND world_flag_id IS NULL AND cast_id IS NOT NULL)))),
  CHECK (kind <> 'clue' OR (clue_id IS NOT NULL AND amount IS NULL AND scope IS NULL AND cast_id IS NULL
         AND world_flag_id IS NULL AND relationship_flag_id IS NULL))
);
CREATE UNIQUE INDEX effect_order ON effect(coalesce(option_id,''), coalesce(on_complete_event_id,''), seq);

-- Read-only predicate tree (all/any/not + leaves). Owners point at the root; children point at parent.
-- Evaluation never mutates state · AGENTS.md 조건은 읽기, year.json condition objects
-- bool_value NULL = 'value' key omitted in JSON (runtime default true).
CREATE TABLE condition (
  condition_id          INTEGER PRIMARY KEY,
  parent_id             INTEGER REFERENCES condition(condition_id) ON DELETE CASCADE,
  seq                   INTEGER NOT NULL DEFAULT 0,
  kind                  TEXT NOT NULL CHECK (kind IN (
                          'all','any','not','flag','clue','affectionAtLeast','bondAtLeast',
                          'completedEvent','choiceMade','endingReason','personality','routeLocked',
                          'eventOutcome')),
  scope                 TEXT CHECK (scope IN ('world','relationship')),
  cast_id               TEXT REFERENCES cast(cast_id),
  world_flag_id         TEXT REFERENCES world_flag(flag_id),
  relationship_flag_id  TEXT REFERENCES relationship_flag(flag_id),
  clue_id               TEXT REFERENCES clue(clue_id),
  event_id              TEXT REFERENCES event(event_id),
  option_id             TEXT REFERENCES choice_option(option_id),
  int_value             INTEGER,
  bool_value            INTEGER CHECK (bool_value IN (0,1)),
  text_value            TEXT,      -- endingReason value / personality value
  config_id             TEXT,      -- personality.characterConfigID
  parameter             TEXT,      -- personality.parameter
  CHECK (kind <> 'flag' OR (scope IS NOT NULL AND (
           (scope = 'world'        AND world_flag_id IS NOT NULL AND cast_id IS NULL) OR
           (scope = 'relationship' AND relationship_flag_id IS NOT NULL AND cast_id IS NOT NULL)))),
  CHECK (kind <> 'clue'             OR clue_id   IS NOT NULL),
  CHECK (kind <> 'completedEvent'   OR event_id  IS NOT NULL),
  CHECK (kind <> 'choiceMade'       OR option_id IS NOT NULL),
  CHECK (kind <> 'affectionAtLeast' OR (cast_id IS NOT NULL AND int_value IS NOT NULL AND int_value BETWEEN 0 AND 100)),
  CHECK (kind <> 'bondAtLeast'      OR (int_value IS NOT NULL AND int_value BETWEEN 0 AND 100)),
  CHECK (kind <> 'endingReason'     OR (text_value IS NOT NULL AND text_value IN ('no_eligible_routes','explicit_decline'))),
  CHECK (kind <> 'personality'      OR (config_id IS NOT NULL AND parameter IS NOT NULL AND text_value IS NOT NULL)),
  CHECK (kind <> 'eventOutcome'     OR (cast_id IS NOT NULL AND text_value IN ('good','same','bad')))
);
CREATE UNIQUE INDEX condition_child_order ON condition(parent_id, seq) WHERE parent_id IS NOT NULL;

-- Alternate open conditions, OR'd with event.open_condition_id · F16. Not emitted in phase-1 JSON.
CREATE TABLE event_open_alt (
  event_id      TEXT NOT NULL REFERENCES event(event_id) ON DELETE CASCADE,
  seq           INTEGER NOT NULL CHECK (seq >= 0),
  condition_id  INTEGER NOT NULL UNIQUE REFERENCES condition(condition_id),
  PRIMARY KEY (event_id, seq)
);

-- Who may appear, and how they are ranked · F16. Empty until authored.
CREATE TABLE event_presence_rule (
  event_id       TEXT PRIMARY KEY REFERENCES event(event_id) ON DELETE CASCADE,
  min_affection  INTEGER CHECK (min_affection BETWEEN 0 AND 100),
  max_present    INTEGER NOT NULL DEFAULT 5 CHECK (max_present BETWEEN 1 AND 5),
  rank_by        TEXT NOT NULL CHECK (rank_by IN ('ladder_done','affection','fixed')),
  note           TEXT,
  source         TEXT
);

-- Slot candidates for presence ranking · F16. Empty until authored.
CREATE TABLE event_slot_candidate (
  event_id      TEXT NOT NULL REFERENCES event(event_id) ON DELETE CASCADE,
  slot          TEXT NOT NULL CHECK (length(trim(slot)) > 0),
  priority      INTEGER NOT NULL CHECK (priority >= 0),
  cast_id       TEXT NOT NULL REFERENCES cast(cast_id),
  condition_id  INTEGER UNIQUE REFERENCES condition(condition_id),
  PRIMARY KEY (event_id, slot, priority),
  UNIQUE (event_id, slot, cast_id)
);

-- May/July keep/contender floors · F16 J3. Empty until those events exist.
CREATE TABLE relationship_checkpoint (
  event_id       TEXT PRIMARY KEY REFERENCES event(event_id) ON DELETE CASCADE,
  keep_min       INTEGER CHECK (keep_min BETWEEN 0 AND 100),
  contender_min  INTEGER CHECK (contender_min BETWEEN 0 AND 100),
  note           TEXT,
  source         TEXT,
  CHECK (keep_min IS NOT NULL OR contender_min IS NOT NULL),
  CHECK (keep_min IS NULL OR contender_min IS NULL OR keep_min < contender_min)
);

-- Authored end-of-event lines per outcome. Outcome itself is computed (R4).
CREATE TABLE event_outcome_line (
  event_id  TEXT NOT NULL REFERENCES event(event_id) ON DELETE CASCADE,
  cast_id   TEXT NOT NULL REFERENCES cast(cast_id),
  outcome   TEXT NOT NULL CHECK (outcome IN ('good','same','bad')),
  line_id   TEXT NOT NULL UNIQUE REFERENCES event_line(line_id),
  PRIMARY KEY (event_id, cast_id, outcome)
);

-- Memory flags an event may write. Export validates mem.* and writes ≤ 3.
CREATE TABLE event_memory_flag (
  event_id              TEXT NOT NULL REFERENCES event(event_id) ON DELETE CASCADE,
  relationship_flag_id  TEXT NOT NULL REFERENCES relationship_flag(flag_id),
  PRIMARY KEY (event_id, relationship_flag_id)
);

-- Stage-ladder template. Starts empty until EV26 thresholds are confirmed · F16 §9/§10.
CREATE TABLE ladder_template (
  ladder_template_id  TEXT NOT NULL,
  rung                INTEGER NOT NULL CHECK (rung BETWEEN 0 AND 4),
  order_key           INTEGER NOT NULL CHECK (order_key >= 0 AND order_key % 100 = 0),
  min_affection       INTEGER NOT NULL CHECK (min_affection IN (0, 20, 40, 60, 80)),
  beat_count          INTEGER NOT NULL CHECK (beat_count BETWEEN 0 AND 3),
  kind                TEXT NOT NULL CHECK (kind IN ('meet','stage','special')),
  PRIMARY KEY (ladder_template_id, rung),
  UNIQUE (ladder_template_id, order_key)
);

CREATE TABLE ladder_rung (
  cast_id             TEXT NOT NULL REFERENCES cast(cast_id),
  rung                INTEGER NOT NULL,
  event_id            TEXT NOT NULL UNIQUE REFERENCES event(event_id),
  ladder_template_id  TEXT NOT NULL,
  PRIMARY KEY (cast_id, rung),
  FOREIGN KEY (ladder_template_id, rung) REFERENCES ladder_template(ladder_template_id, rung)
);

-- Per-stage emotion lines. A common line is not inferred; each usable stage is authored.
CREATE TABLE emotion_line (
  cast_id     TEXT NOT NULL REFERENCES cast(cast_id),
  emotion_id  TEXT NOT NULL REFERENCES emotion(emotion_id),
  stage       INTEGER NOT NULL CHECK (stage IN (0, 20, 40, 60, 80)),
  line_id     TEXT NOT NULL UNIQUE REFERENCES event_line(line_id),
  PRIMARY KEY (cast_id, emotion_id, stage)
);

CREATE TABLE memory_line (
  cast_id               TEXT NOT NULL REFERENCES cast(cast_id),
  relationship_flag_id  TEXT NOT NULL REFERENCES relationship_flag(flag_id),
  line_id               TEXT NOT NULL UNIQUE REFERENCES event_line(line_id),
  PRIMARY KEY (cast_id, relationship_flag_id)
);

CREATE TABLE emotion_shift_line (
  line_id     TEXT NOT NULL UNIQUE,
  cast_id     TEXT NOT NULL REFERENCES cast(cast_id),
  emotion_id  TEXT NOT NULL,
  shift_kind  TEXT NOT NULL CHECK (shift_kind IN ('capPositive','neutralToNegative','negativeToNeutral')),
  text        TEXT NOT NULL CHECK (length(trim(text)) > 0),
  base_tier   TEXT CHECK (base_tier IN ('polite','casual')),
  text_key    TEXT,
  PRIMARY KEY (cast_id, emotion_id, shift_kind),
  FOREIGN KEY (emotion_id, shift_kind) REFERENCES emotion(emotion_id, read_shift)
);

CREATE TABLE stage_tail_line (
  line_id   TEXT NOT NULL UNIQUE,
  cast_id   TEXT NOT NULL REFERENCES cast(cast_id),
  stage     INTEGER NOT NULL CHECK (stage IN (0, 20, 40, 60, 80)),
  result    INTEGER NOT NULL CHECK (result IN (-5, 0, 5)),
  text      TEXT NOT NULL CHECK (length(trim(text)) > 0),
  base_tier TEXT CHECK (base_tier IN ('polite','casual')),
  text_key  TEXT,
  PRIMARY KEY (cast_id, stage, result)
);

-- Per-stage meaning: design notes for CSV 단계.csv (empty until authored) and the F134 relationship name
-- (migration 015, the same five rows for every heroine). Production-only: not exported; served by
-- db/tools/voice/relations.py spec() as relationStages. Speech level is not here (F33-F43).
CREATE TABLE stage_meaning (
  stage          INTEGER PRIMARY KEY CHECK (stage IN (0, 20, 40, 60, 80)),
  face_note      TEXT,
  dialogue_note  TEXT,
  source         TEXT,
  note           TEXT,
  relation_ko    TEXT NOT NULL CHECK (length(trim(relation_ko)) > 0)
);

-- ------------------------------------------------------ boundaries & endings

-- Decision points after an event: the route pick after the exam, and each route's finale · 기획서 p.14, year.json boundaries
CREATE TABLE boundary (
  boundary_id               TEXT PRIMARY KEY,
  kind                      TEXT NOT NULL CHECK (kind IN ('route','ending')),
  after_event_id            TEXT NOT NULL UNIQUE REFERENCES event(event_id),
  route_id                  TEXT REFERENCES route(route_id),        -- ending boundaries only
  zero_candidate_ending_id  TEXT REFERENCES ending(ending_id) DEFERRABLE INITIALLY DEFERRED,
  decline_reason            TEXT,
  one_candidate             TEXT,
  priority                  TEXT,
  resolution                TEXT,
  sort_order                INTEGER NOT NULL UNIQUE,
  CHECK ((kind = 'ending') = (route_id IS NOT NULL))
);
CREATE UNIQUE INDEX boundary_single_route_pick ON boundary(kind) WHERE kind = 'route';
CREATE UNIQUE INDEX boundary_one_finale_per_route ON boundary(route_id) WHERE route_id IS NOT NULL;

-- Routes offered at a route boundary · year.json boundaries[].eligibleRouteIDs
CREATE TABLE boundary_route (
  boundary_id  TEXT NOT NULL REFERENCES boundary(boundary_id) ON DELETE CASCADE,
  route_id     TEXT NOT NULL REFERENCES route(route_id),
  seq          INTEGER NOT NULL,
  PRIMARY KEY (boundary_id, route_id),
  UNIQUE (boundary_id, seq)
);

-- Endings: happy / hidden / bad per route + one common early close · 기획서 p.14, year.json endings
CREATE TABLE ending (
  ending_id      TEXT PRIMARY KEY,
  route_id       TEXT REFERENCES route(route_id),     -- NULL = common ending
  cast_id        TEXT REFERENCES cast(cast_id),
  kind           TEXT NOT NULL CHECK (kind IN ('happy','hidden','bad','early_close','bad_early','quick')),
  event_id       TEXT NOT NULL UNIQUE REFERENCES event(event_id) DEFERRABLE INITIALLY DEFERRED,
  content_scope  TEXT NOT NULL,
  official       INTEGER NOT NULL CHECK (official IN (0,1)),
  sort_order     INTEGER NOT NULL UNIQUE,
  CHECK ((route_id IS NULL) = (kind IN ('early_close','quick'))),
  CHECK ((cast_id IS NULL) = (kind = 'early_close')),
  UNIQUE (route_id, kind),
  UNIQUE (cast_id, kind)
);

-- Seed row → approved agent candidate. Not exported to year.json (agent ingest).
CREATE TABLE content_provenance (
  seed_table    TEXT NOT NULL,
  seed_row_key  TEXT NOT NULL,          -- canonical JSON of the PK values
  candidate_id  INTEGER NOT NULL,        -- agent.db candidate (no cross-DB FK)
  run_id        TEXT NOT NULL,
  input_hash    TEXT NOT NULL,
  approved_at   TEXT NOT NULL,
  PRIMARY KEY (seed_table, seed_row_key)
);

-- Generation-frame cards (F152, migration 016; docs/design/generation-frame/README.md 5.1, 5.2, 11). Approved cards
-- only: drafts live in the agent queue (agent.db card_candidate) and the `card promote` job is the one writer of these
-- rows. Production-only: yeardb export never reads them, so year.json, the format-5 files, the save contract and the
-- export bytes do not change with them; DB-10 impact classifies them production-only. A card never sets a score:
-- ruleDelta in an option card is a read-only copy of the score rule. `yeardb check` runs db/tools/yeardb/cards.py.
-- One event card per event: carryIn, progression (happens / handsOff), purpose, senses, heroine state and wants,
-- speechPlan (body_json); the skeleton, scene and manuscript hashes it was made from (columns).
CREATE TABLE event_card (
  event_id         TEXT PRIMARY KEY REFERENCES event(event_id) ON DELETE CASCADE,
  contract         TEXT NOT NULL CHECK (contract = 'event_card.v1'),
  body_json        TEXT NOT NULL CHECK (json_valid(body_json) AND json_type(body_json) = 'object'),
  skeleton_hash    TEXT NOT NULL CHECK (skeleton_hash LIKE 'sha256:%'),
  scenes_hash      TEXT NOT NULL CHECK (scenes_hash LIKE 'sha256:%'),
  manuscript_hash  TEXT NOT NULL CHECK (manuscript_hash LIKE 'sha256:%'),
  provenance_json  TEXT NOT NULL CHECK (json_valid(provenance_json) AND json_type(provenance_json) = 'object')
);

-- One option card per decision beat, every present heroine: leadIn (copied from the event card's speech plan),
-- per option the player's act, fit, and per heroine what it asks, feel and why (body_json). Bound to the event card
-- by event_card_hash (cards.card_hash of the event card); a different hash means the option card is stale.
CREATE TABLE option_card (
  event_id         TEXT NOT NULL REFERENCES event_card(event_id) ON DELETE CASCADE,
  beat_id          TEXT NOT NULL,
  contract         TEXT NOT NULL CHECK (contract = 'option_card.v1'),
  body_json        TEXT NOT NULL CHECK (json_valid(body_json) AND json_type(body_json) = 'object'),
  event_card_hash  TEXT NOT NULL CHECK (event_card_hash LIKE 'sha256:%'),
  provenance_json  TEXT NOT NULL CHECK (json_valid(provenance_json) AND json_type(provenance_json) = 'object'),
  PRIMARY KEY (event_id, beat_id),
  FOREIGN KEY (event_id, beat_id) REFERENCES choice(event_id, beat_id) ON DELETE CASCADE
);

-- C4 tombstones. Live PKs of these kinds must not reuse a retired id. Ending event IDs may not be retired.
CREATE TABLE retired_id (
  id           TEXT NOT NULL,
  id_kind      TEXT NOT NULL CHECK (id_kind IN ('event','beat','option','line','cast','member','asset')),
  retired_on   TEXT NOT NULL,
  reason       TEXT NOT NULL CHECK (length(trim(reason)) > 0),
  replaced_by  TEXT,
  PRIMARY KEY (id_kind, id)
);

-- ------------------------------------------------ room hub (placeholders)

-- Places to go from the room hub · 기획서 p.16–17 item 8 (도서관, 운동장). Not exported yet.
CREATE TABLE location (
  location_id  TEXT PRIMARY KEY,
  name         TEXT NOT NULL,
  scene_id     TEXT REFERENCES scene(scene_id)
);
-- Daily and required quests · 기획서 p.16–17 item 2. Not exported yet.
CREATE TABLE quest (
  quest_id  TEXT PRIMARY KEY,
  kind      TEXT NOT NULL CHECK (kind IN ('daily','required')),
  title     TEXT NOT NULL
);
-- Inventory items · 기획서 p.16–17 item 7 (퀘스트 아이템, 매력 아이템). Not exported yet.
CREATE TABLE item (
  item_id  TEXT PRIMARY KEY,
  kind     TEXT NOT NULL CHECK (kind IN ('quest','charm')),
  name     TEXT NOT NULL
);
-- 나인기 memory recovery pieces · 기획서 p.16–17 item 6, DEMO doc buddy.memoryFragmentIDs. Not exported yet.
CREATE TABLE memory_fragment (
  fragment_id  TEXT PRIMARY KEY,
  sort_order   INTEGER NOT NULL UNIQUE,
  title        TEXT
);

-- ===========================================================================
-- PART B · PLAY SIDE (shape contract of RunState / ProfileState)
-- Lives in the Ren'Py save as a dict of the same shape; loaded into SQLite
-- only for QA inspection. Nothing here is written by the game at runtime.
-- ===========================================================================

-- Local player profile (not an internet account) · DEMO doc §4 LocalProfile
CREATE TABLE profile (
  profile_id              TEXT PRIMARY KEY,
  profile_schema_version  INTEGER NOT NULL
);

-- One playthrough · p2_core.new_run / validate_state
CREATE TABLE run (
  run_id                  TEXT NOT NULL PRIMARY KEY CHECK (length(run_id) > 0 AND instr(run_id,'|') = 0),
  profile_id              TEXT REFERENCES profile(profile_id),
  schema_version          INTEGER NOT NULL,
  content_version         TEXT NOT NULL,
  ruleset_version         TEXT NOT NULL,
  cast_mapping_version    TEXT NOT NULL,
  build_id                TEXT NOT NULL,
  content_scope           TEXT NOT NULL,
  contract_fingerprint    TEXT NOT NULL,
  revision                INTEGER NOT NULL CHECK (revision >= 0),
  player_name             TEXT NOT NULL CHECK (length(trim(player_name)) BETWEEN 1 AND 12
                            AND instr(player_name,'{') = 0 AND instr(player_name,'}') = 0
                            AND instr(player_name,'[') = 0 AND instr(player_name,']') = 0
                            AND instr(player_name,char(10)) = 0 AND instr(player_name,char(13)) = 0),
  player_mbti             TEXT NOT NULL REFERENCES mbti_type(code),
  candidate_comparison    TEXT NOT NULL CHECK (candidate_comparison IN ('gt','gte')),
  initial_profile_id      TEXT NOT NULL REFERENCES initial_profile(profile_id),
  mode                    TEXT NOT NULL CHECK (mode IN ('calendar','story','agenda','night','boundary','ending','slice_complete')),
  calendar_entry_id       TEXT NOT NULL REFERENCES calendar_entry(entry_id),
  activity_spent          INTEGER NOT NULL CHECK (activity_spent >= 0),
  mandatory_index         INTEGER NOT NULL CHECK (mandatory_index >= 0),
  cursor_event_id         TEXT REFERENCES event(event_id),
  cursor_node_id          TEXT,
  cursor_occurrence_id    TEXT,
  cursor_cast_id          TEXT REFERENCES cast(cast_id),
  cursor_return_json      TEXT CHECK (cursor_return_json IS NULL OR json_valid(cursor_return_json)),
  bond                    INTEGER NOT NULL CHECK (bond BETWEEN 0 AND 100),     -- 나인기 유대 · 기획서 p.14
  chosen_route_id         TEXT,
  chosen_cast_id          TEXT,
  lock_boundary_id        TEXT REFERENCES boundary(boundary_id),
  locked_at_revision      INTEGER,
  pending_boundary_id     TEXT REFERENCES boundary(boundary_id),
  ending_id               TEXT REFERENCES ending(ending_id),
  ending_reason           TEXT CHECK (ending_reason IN ('no_eligible_routes','explicit_decline')),
  ending_resolved_revision INTEGER,
  ending_seen             INTEGER NOT NULL CHECK (ending_seen IN (0,1)),
  history_digest          TEXT NOT NULL,
  token                   TEXT NOT NULL,
  last_changes_json       TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(last_changes_json)),
  CHECK ((chosen_route_id IS NULL) = (chosen_cast_id IS NULL)),
  CHECK (ending_seen = 0 OR ending_id IS NOT NULL),
  FOREIGN KEY (chosen_route_id, chosen_cast_id) REFERENCES route(route_id, cast_id)
);

-- Affection per heroine in one run (one row per cast; same member in two roles never merges) · 기획서 p.14, DEMO doc §4
CREATE TABLE relationship (
  run_id     TEXT NOT NULL REFERENCES run(run_id) ON DELETE CASCADE,
  cast_id    TEXT NOT NULL REFERENCES cast(cast_id),
  affection  INTEGER NOT NULL CHECK (affection BETWEEN 0 AND 100),
  PRIMARY KEY (run_id, cast_id)
);
CREATE TABLE run_relationship_flag (
  run_id   TEXT NOT NULL,
  cast_id  TEXT NOT NULL,
  flag_id  TEXT NOT NULL REFERENCES relationship_flag(flag_id),
  value    INTEGER NOT NULL CHECK (value IN (0,1)),
  PRIMARY KEY (run_id, cast_id, flag_id),
  FOREIGN KEY (run_id, cast_id) REFERENCES relationship(run_id, cast_id) ON DELETE CASCADE
);
CREATE TABLE run_world_flag (
  run_id   TEXT NOT NULL REFERENCES run(run_id) ON DELETE CASCADE,
  flag_id  TEXT NOT NULL REFERENCES world_flag(flag_id),
  value    INTEGER NOT NULL CHECK (value IN (0,1)),
  PRIMARY KEY (run_id, flag_id)
);
CREATE TABLE run_clue (
  run_id   TEXT NOT NULL REFERENCES run(run_id) ON DELETE CASCADE,
  clue_id  TEXT NOT NULL REFERENCES clue(clue_id),
  seq      INTEGER NOT NULL,
  PRIMARY KEY (run_id, clue_id),
  UNIQUE (run_id, seq)
);

-- Each time an event (or a rest) happens; completedEvents/-Occurrences derive from completed_seq · p2_core _enter / rest
CREATE TABLE event_occurrence (
  run_id         TEXT NOT NULL REFERENCES run(run_id) ON DELETE CASCADE,
  occurrence_id  TEXT NOT NULL,
  event_id       TEXT REFERENCES event(event_id),       -- NULL = rest
  entry_id       TEXT NOT NULL REFERENCES calendar_entry(entry_id),
  cast_id        TEXT REFERENCES cast(cast_id),
  cost           INTEGER NOT NULL CHECK (cost >= 0),
  started_seq    INTEGER NOT NULL,
  completed_seq  INTEGER,                                -- NULL = not completed
  PRIMARY KEY (run_id, occurrence_id),
  UNIQUE (run_id, started_seq)
);
CREATE UNIQUE INDEX occurrence_completion_order ON event_occurrence(run_id, completed_seq) WHERE completed_seq IS NOT NULL;
CREATE UNIQUE INDEX occurrence_event_once ON event_occurrence(run_id, event_id) WHERE event_id IS NOT NULL;

-- One receipt per applied command token; re-sending the same token never re-applies · AGENTS.md 한 선택은 한 묶음, p2_core.execute
CREATE TABLE decision_receipt (
  run_id       TEXT NOT NULL REFERENCES run(run_id) ON DELETE CASCADE,
  token        TEXT NOT NULL,
  fingerprint  TEXT NOT NULL,
  revision     INTEGER NOT NULL,
  PRIMARY KEY (run_id, token),
  UNIQUE (run_id, revision)
);

-- Lines read and choices taken (choiceMade conditions read this) · p2_core transcript
CREATE TABLE run_transcript (
  run_id      TEXT NOT NULL REFERENCES run(run_id) ON DELETE CASCADE,
  seq         INTEGER NOT NULL,
  node_id     TEXT NOT NULL,
  speaker_id  TEXT NOT NULL REFERENCES speaker(speaker_id),
  text        TEXT NOT NULL,
  PRIMARY KEY (run_id, seq)
);

-- Boundaries already processed in this run · p2_core processedBoundaryIDs
CREATE TABLE run_boundary_done (
  run_id       TEXT NOT NULL REFERENCES run(run_id) ON DELETE CASCADE,
  boundary_id  TEXT NOT NULL REFERENCES boundary(boundary_id),
  seq          INTEGER NOT NULL,
  PRIMARY KEY (run_id, boundary_id),
  UNIQUE (run_id, seq)
);

-- Room hub run state (placeholders, not in RunState yet) · 기획서 p.16–17
CREATE TABLE run_item (
  run_id    TEXT NOT NULL REFERENCES run(run_id) ON DELETE CASCADE,
  item_id   TEXT NOT NULL REFERENCES item(item_id),
  quantity  INTEGER NOT NULL CHECK (quantity >= 0),
  PRIMARY KEY (run_id, item_id)
);
CREATE TABLE run_quest (
  run_id    TEXT NOT NULL REFERENCES run(run_id) ON DELETE CASCADE,
  quest_id  TEXT NOT NULL REFERENCES quest(quest_id),
  status    TEXT NOT NULL CHECK (status IN ('open','done')),
  PRIMARY KEY (run_id, quest_id)
);
CREATE TABLE run_memory_fragment (
  run_id       TEXT NOT NULL REFERENCES run(run_id) ON DELETE CASCADE,
  fragment_id  TEXT NOT NULL REFERENCES memory_fragment(fragment_id),
  seq          INTEGER NOT NULL,
  PRIMARY KEY (run_id, fragment_id)
);

-- Endings seen across runs; loading an old save never removes these · p2_core.profile_unlock, DEMO doc §9
CREATE TABLE profile_unlock (
  profile_id     TEXT NOT NULL REFERENCES profile(profile_id) ON DELETE CASCADE,
  ending_id      TEXT NOT NULL REFERENCES ending(ending_id),
  route_id       TEXT REFERENCES route(route_id),
  cast_id        TEXT REFERENCES cast(cast_id),
  content_scope  TEXT NOT NULL,
  versions_json  TEXT NOT NULL CHECK (json_valid(versions_json)),
  snapshot_json  TEXT NOT NULL CHECK (json_valid(snapshot_json)),   -- full RunState at the ending
  PRIMARY KEY (profile_id, ending_id)
);
-- Old-contract records kept instead of deleted · p2_core archivedRecords
CREATE TABLE profile_unlock_archive (
  profile_id   TEXT NOT NULL REFERENCES profile(profile_id) ON DELETE CASCADE,
  archive_id   TEXT NOT NULL,                                       -- sha256 of the record
  record_json  TEXT NOT NULL CHECK (json_valid(record_json)),
  PRIMARY KEY (profile_id, archive_id)
);

-- Save slots. Ren'Py owns these; listed only so QA dumps can say which slot held which run · DEMO doc §4 SaveSnapshot
CREATE TABLE save_slot (
  profile_id     TEXT NOT NULL REFERENCES profile(profile_id) ON DELETE CASCADE,
  slot_id        TEXT NOT NULL,
  run_id         TEXT NOT NULL REFERENCES run(run_id),
  revision       INTEGER NOT NULL,
  saved_at_utc   TEXT,
  PRIMARY KEY (profile_id, slot_id)
);

-- ------------------------------------------------------------------ views

-- Casanova's Eye: nothing stored; derived from run state + cast.role_mbti · casanova-eye hand-over (2026-11-25)
CREATE VIEW v_casanova_eye AS
SELECT
  rel.run_id,
  rel.cast_id,
  CASE WHEN coalesce(wf.value,0) = 1 AND coalesce(rf.value,0) = 1 THEN 1 ELSE 0 END AS visible,
  CASE WHEN coalesce(wf.value,0) <> 1 THEN 'eye_not_granted'
       WHEN coalesce(rf.value,0) <> 1 THEN 'not_introduced'
       ELSE NULL END AS lock_reason,
  rel.affection,
  (rel.affection / 20) * 20 AS stage_floor,
  min((rel.affection / 20) * 20, 80) AS expression_min_affection,
  c.role_mbti AS mbti
FROM relationship rel
JOIN cast c ON c.cast_id = rel.cast_id
LEFT JOIN run_world_flag wf
  ON wf.run_id = rel.run_id AND wf.flag_id = 'naingi_introduced'
LEFT JOIN run_relationship_flag rf
  ON rf.run_id = rel.run_id AND rf.cast_id = rel.cast_id AND rf.flag_id = 'introduced';

-- Export check: affection choices must have exactly 3 options (Founder decision 2026-11-25). Rows = violations.
-- Report the owning event ID so pending exceptions retain their existing keys.
CREATE VIEW v_check_affection_choice_three AS
SELECT ch.event_id, count(DISTINCT o.option_id) AS option_count
FROM choice ch
JOIN choice_option o ON o.event_id = ch.event_id AND o.beat_id = ch.beat_id
WHERE EXISTS (SELECT 1 FROM choice_option o2 JOIN effect f ON f.option_id = o2.option_id
              WHERE o2.event_id = ch.event_id AND o2.beat_id = ch.beat_id AND f.kind = 'affection')
GROUP BY ch.event_id, ch.beat_id
HAVING count(DISTINCT o.option_id) <> 3;

-- Export check: personality choices = 2 opposite poles of one axis + 1 neutral (mbti-criteria). Rows = violations.
CREATE VIEW v_check_personality_choice_shape AS
SELECT ch.event_id
FROM choice ch
WHERE ch.choice_family = 'personality'
  AND NOT (
    (SELECT count(*) FROM choice_option o WHERE o.event_id = ch.event_id AND o.beat_id = ch.beat_id) = 3
    AND (SELECT count(*) FROM choice_option o
         WHERE o.event_id = ch.event_id AND o.beat_id = ch.beat_id AND o.appeal IS NOT NULL) = 2
    AND (SELECT count(DISTINCT p.axis) FROM choice_option o
         JOIN personality_pole p ON p.pole = o.appeal
         WHERE o.event_id = ch.event_id AND o.beat_id = ch.beat_id) = 1
    AND (SELECT count(DISTINCT o.appeal) FROM choice_option o
         WHERE o.event_id = ch.event_id AND o.beat_id = ch.beat_id AND o.appeal IS NOT NULL) = 2);

CREATE VIEW v_f160_not_ready_ref AS
  SELECT 'effect' AS source, CAST(effect_id AS TEXT) AS row_id, relationship_flag_id AS flag_id
    FROM effect JOIN relationship_flag ON relationship_flag.flag_id=effect.relationship_flag_id
   WHERE relationship_flag.runtime_ready=0
  UNION ALL
  SELECT 'condition', CAST(condition_id AS TEXT), relationship_flag_id
    FROM condition JOIN relationship_flag ON relationship_flag.flag_id=condition.relationship_flag_id
   WHERE relationship_flag.runtime_ready=0;
CREATE VIEW v_f161_beat_option_count AS
  SELECT b.event_id,b.beat_id,COUNT(o.option_id) AS n
    FROM template_beat b LEFT JOIN choice_option o ON o.event_id=b.event_id AND o.beat_id=b.beat_id
   WHERE EXISTS(SELECT 1 FROM choice c WHERE c.event_id=b.event_id AND c.beat_id=b.beat_id)
   GROUP BY b.event_id,b.beat_id HAVING COUNT(o.option_id)<>3;
CREATE VIEW v_f162_memory_reads AS
  SELECT o.event_id,o.beat_id,COUNT(DISTINCT m.relationship_flag_id) AS n
    FROM choice_option o JOIN beat_option_memory m ON m.option_id=o.option_id AND m.mode='read'
   GROUP BY o.event_id,o.beat_id HAVING COUNT(DISTINCT m.relationship_flag_id)>2;
CREATE VIEW v_f163_memory_writes AS
  SELECT o.event_id,COUNT(DISTINCT m.relationship_flag_id) AS n
    FROM choice_option o JOIN beat_option_memory m ON m.option_id=o.option_id AND m.mode='write'
   GROUP BY o.event_id HAVING COUNT(DISTINCT m.relationship_flag_id)>3;
CREATE VIEW v_f164_positive_without_focus AS
  SELECT o.event_id,o.beat_id,o.option_id
    FROM choice_option o
   WHERE o.flow='next_if_positive'
     AND (SELECT COUNT(DISTINCT c.cast_id) FROM event_slot_candidate c
           WHERE c.event_id=o.event_id AND c.slot='@focus')<>1;
CREATE VIEW v_f165_irreversible_flag_write AS
  SELECT effect_id,relationship_flag_id FROM effect
   WHERE kind='flag' AND scope='relationship' AND value=0
     AND relationship_flag_id IN ('dropped','cut');

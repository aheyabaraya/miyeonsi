# F16/F17 content tables + ingest F15/F16 amendments — implementation specification (skeleton)

Status: SKELETON by the db-schema session, 2026-11-25. `TODO(codex)` sections are filled by Codex (Sol, `gpt-6-sol`,
medium); the db-schema session reviews; Grok 4.6 (xhigh) implements; the db-schema session runs and reviews.
Decisions: [F16_SCHEMA_DESIGN.md](F16_SCHEMA_DESIGN.md) J1–J3 (Korean). Table shapes: event-system
`docs/design/event-system/db-shapes.md` (branch `claude/event-system-design-b31e13`, commits ca9316c, 325dfeb,
5e70c2e, 1d6fc09). Ingest parts: [INGEST_SPEC.md](INGEST_SPEC.md) §12 as amended by §13.

Read first: this file, F16_SCHEMA_DESIGN.md, db-shapes.md (path above, read-only), INGEST_SPEC.md §12–13,
CHANGE_MGMT_SPEC.md (§0 K1, §2 migration contract, §12 review notes), db/schema.sql, db/agent_schema.sql,
db/tools/yeardb/*, db/tools/migrate.py, db/migrations/*, db/tools/agentq/*, db/tests/*,
`/Users/yuminseog/loom_hq/miyeonsi/docs/plans/2026-11-25-event-system-master-plan.md` (F15–F17),
`/Users/yuminseog/loom_hq/miyeonsi/docs/plans/2026-11-25-commander-context.md`.

## 0 Rules

- K1 still holds after every migration: `yeardb.py check` reproduces year.json and the three actor JSON files
  byte-for-byte. New tables start empty or hold global rule rows that are not exported.
- R4: no score, outcome, dropout, cut or contender result is ever stored in the seed; they are computed by the
  exporter/runtime from rule rows.
- No new condition kinds (db-shapes §0). Conditions use the existing tree.
- New relationship flags must not change year.json until runtime-contract is ready (see §4).
- Migration tests start from the frozen v1 fixture `db/tests/fixtures/seed_v1/` and run the whole chain.
- Do not fix the 9 three-option exceptions; do not edit `docs/DECISIONS.md`; no runtime (`renpy/**`) changes.

## 1 Migration chain (after 004, seed format 5)

| No. | From→To | Content |
|---|---|---|
| 005 | 5→6 | `event_line.emotion_tag` (INGEST §12 E-6; no provenance `branch_key`, §13) |
| 006 | 6→7 | M1: `template_beat`; every legacy event gets beat `<event_id>.b0` (order_key 0); `choice` PK becomes (`event_id`,`beat_id`); `choice_option` gains `beat_id` |
| 007 | 7→8 | `choice_option.flow` (legacy → `end_event`), `appeal` (moved from `choice_option_appeal`, which is dropped), `favors_slot`, `soothe_for_emotion`; `beat_option_authored`; `beat_option_memory`; `choice.choice_family` adds `memory` |
| 008 | 8→9 | rule and progression tables: `rule_event_outcome` (1 row: 5, −5), `rule_dropout` (1 row: 2, 20, 0), `emotion` (7 rows, §3), `relationship_checkpoint` (empty; J3 values recorded in §3 for when the May/July events exist), `event_outcome_line`, `event_memory_flag`, `event.open_condition_id`, `event_open_alt`, `ladder_template` (5 prototype rungs), `ladder_rung` (empty), `event_presence_rule`, `event_slot_candidate`, `emotion_line`, `memory_line`; `ending.kind` adds `bad_early` |
| 009 | 9→10 | `relationship_flag.runtime_ready` (existing rows 1) and static progression flags with 0: `met`, `present`, `dropped`, `trend.down1`, `reached20`, `cut`, `contender`, `emo.<id>` ×7 |

TODO(codex): exact DDL for every table/column (types, PK/FK/UNIQUE, CHECKs incl. `order_key` spacing, `min_affection`
∈ {0,20,40,60,80}, `max_present` 1–5, `keep_min < contender_min` when both set, outcome ∈ good|same|bad, flow ∈
next_beat|end_event|next_if_positive, `lifetime` ∈ event|next_choice); column positions; how 006 rewrites choice/option
PKs and every FK that points at `choice(event_id)`; seed ordering; yeardb export changes needed so year.json bytes stay
equal after 006 (choices exported per event from the single b0 beat).

## 2 Ingest (INGEST §12 kept parts + §13)

Implement in the same change: `emotionTag` / `tag_status` / `review edit-tag`, `outputSchemaVersion=2`, `agent.db`
`user_version` 1→2 upgrade (no `branch_key`), packet option `flow` (three values), `candidate.flow`, and packet
`beatID` = the real `template_beat.beat_id` (legacy `<event_id>.b0`) instead of `eventID + '.choice'`.
TODO(codex): the exact list of INGEST §12 filled paragraphs that apply after §13's removals; prompt template v2 bytes.

## 3 Rule rows (seeded by 008)

- `rule_event_outcome`: good_min_sum 5, bad_max_sum −5 (J2). Absent heroine → same.
- `rule_dropout`: consecutive_bad 2, floor_after_reached 20, reversible 0 (J2).
- `emotion` (04 §1.2 + J3): sulk capPositive event; jealousy neutralToNegative event; hurt capPositive next_choice;
  disappointment capPositive event; wariness none event; flutter negativeToNeutral event; moved negativeToNeutral event.
- `ladder_template` prototype: rung 0 meet 0, 1 stage 20, 2 stage 40, 3 stage 60, 4 special 80; order_key 100 steps;
  `beat_count` from db-shapes §3.
- `relationship_checkpoint` values for later rows: May common event (keep 20, contender NULL), July (keep 40,
  contender 60). Rows are added with those events (event-system data step), not invented here.

## 4 Flags and export

- `relationship_flag.runtime_ready` 0 rows are excluded from year.json `relationshipFlags` and from export validation of
  live effects; any effect/condition in exported content that names a not-ready flag fails export (`ERROR F160`).
- Per-event conclusion flags `concl.<event>.good|bad` and memory flags `mem.*` are generated at export from
  `event_outcome_line` / `event_memory_flag` when present, also not-ready until runtime-contract.
- Export checks (fail): any effect writing `dropped=false` or `cut=false`; a beat with ≠ 3 options outside the pending
  exception list; memory reads > 2 per beat or memory writes > 3 per event; `next_if_positive` on a beat without a single
  focused heroine. TODO(codex): codes, messages, exact SQL views.

## 5 Tests (minimum)

1. Chain v1 → 10 from the frozen fixture: K1 byte identity after every step, NOOP rerun, `--check`.
2. 006: every legacy choice moves to `<event>.b0`; option/choice/condition FK integrity; export unchanged.
3. 007: legacy flow `end_event`; `choice_option_appeal` rows (synthetic) move to `appeal`.
4. 008 rule rows exact; CHECK rejects: min_affection 50, max_present 6, keep_min ≥ contender_min, lifetime unknown.
5. 009: not-ready flags absent from export; an effect naming one fails F160.
6. Export checks of §4 on crafted fixtures.
7. Ingest: §12 kept tests (tag enum, tag × rule score, edit-tag, queue upgrade) and §13 flow display; packet beatID b0.
TODO(codex): concrete fixtures, expected outputs, file names.

## 6 Out of scope

Runtime reading of any new table (runtime-contract: P1, P2, P5, P6, presence ranking, checkpoint/dropout application),
authoring new events/ladder rows/checkpoint rows (event-system data step), voice validator, real personas.

## 7 Slot tokens from event templates (event-system commit 0256159; db-schema decision 2026-11-25)

- Order: the event compiler expands a template and rewrites `{slot:@a|은}` to `{cast:<cast_id>|은}` (written particle
  kept verbatim); yeardb then resolves `{cast:…}` to names at export (CHANGE_MGMT §4). `slot:` is not part of the yeardb
  token grammar.
- Check T002 (build fails): any `{slot:` in a tokenised display field of an expanded content table (CHANGE_MGMT §4
  field list: event_line.text, choice_option.text, choice.prompt, event.title, event.purpose, event_callback
  when_true/when_false). Template tables (event-system's, once added) are exempt.
  Message: `ERROR T002: unexpanded slot token at <table>:<pk>:<field>:<offset>: <token>`.
- Check T003 (export fails): the rendered year.json or any generated actor JSON contains `{slot:` or `{cast:`
  (phase 1 resolves every cast token). Message: `ERROR T003: token left in exported file <path>: <token>`.
  This is the last line of defence regardless of how the compiler stage changes.
- Tests: a synthetic event_line with `{slot:@a|은}` → T002; a stubbed exporter output containing `{cast:x}` → T003;
  the real seed passes both.
TODO(codex): where in yeardb/core and yeardb/tokens these checks live; scanner reuse; offsets.

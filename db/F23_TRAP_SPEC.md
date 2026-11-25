# F23 traps (type_trap) — implementation specification (skeleton)

Status: SKELETON by the db-schema session, 2026-11-25. `TODO(codex)` sections are filled by Codex (Sol, `gpt-6-sol`,
medium); the db-schema session reviews; Grok 4.6 (xhigh) implements; the db-schema session runs and reviews.
Decisions: [F16_SCHEMA_DESIGN.md](F16_SCHEMA_DESIGN.md) J7, J7a, J7b (Korean). Source design: event-system
`docs/design/event-system/traps.md` (branch `claude/event-system-design-b31e13`, commit 5d3afaf). Registry snapshot:
`db/imports/mbti-registry/` (mbti-criteria commit 3bb1736; situation_tags.json sha256 a06cc3d4…, type_traps.json
sha256 6e1eafaa…). Ingest wording: [INGEST_SPEC.md](INGEST_SPEC.md) §14.

Read first: this file, F16_SCHEMA_DESIGN.md (J7–J7b), traps.md (path above), INGEST_SPEC.md §0/§6/§8/§14,
F16_SCHEMA_SPEC.md (§0 rules, migration conventions, §11 review), CHANGE_MGMT_SPEC.md §2 (migration contract),
db/schema.sql, db/agent_schema.sql, db/tools/yeardb/*, db/tools/migrate.py, db/migrations/*, db/tools/agentq/*,
db/tests/*, the term dictionary `/Users/yuminseog/loom_hq/miyeonsi/docs/plans/2026-11-25-term-dictionary-draft.md` §2.

## 0 Rules

- K1: `yeardb.py check` stays byte-identical for year.json and the three actor JSON files. Trap tables are content
  rules not exported to year.json yet (runtime-contract reads them later).
- The trap value is a table lookup, never a computed swap. The final affection delta is the rule-table value.
- The registry files in `db/imports/mbti-registry/` are read-only inputs owned by mbti-criteria; tools never edit them.
- Hint/journal draft texts are memo columns only and never exported or shown in game.
- Use the term dictionary §2 words in new comments, CLI messages and CSV labels (함정, 상황 태그, 하는 일, 관계 품질).
- No changes under `renpy/**`; do not edit `docs/DECISIONS.md`; migration tests start from `db/tests/fixtures/seed_v1`.

## 1 Migration 010 (seed format 10 → 11)

Tables (Part A content):
- `registry_import(registry TEXT PRIMARY KEY, source_repo_path TEXT, source_commit TEXT, file_sha256 TEXT,
  registry_version INTEGER NULL, imported_on TEXT)` — one row per imported registry file.
- `situation_tag(situation_tag_id PK, label_ko, description_ko, sort_order)`.
- `option_intent(intent_id PK, situation_tag_id FK situation_tag, label_ko, sort_order)`.
- `type_trap(trap_id PK, mbti FK mbti_type, situation_tag_id FK, intent_id FK option_intent, delta CHECK IN (-5,0,5),
  emotion_tag FK emotion NULL, type_doc_ref NOT NULL, evidence, hint_text_key, journal_text_key, hint_text_draft,
  journal_text_draft)`, UNIQUE(mbti, situation_tag_id, intent_id); the intent must belong to the same situation tag.
- `choice_option.intent_id` NULL FK option_intent; `template_beat.situation_tag_id` becomes FK situation_tag.
Data: 010 reads the two snapshot files, verifies their sha256 against the values above, and seeds the three tables plus
two `registry_import` rows.
TODO(codex): exact DDL and positions, table rebuild for the FK changes, row ordering, sha256 mismatch error code,
behaviour when a registry row references an unknown emotion or MBTI.

## 2 Registry sync for later registry versions

`yeardb.py sync-registry --dir PATH [--check]` re-imports newer snapshot files (same shapes): replaces the
situation_tag / option_intent / type_trap rows and the registry_import rows, refuses when a removed `intent_id` or
`situation_tag_id` is still referenced by `choice_option` / `template_beat`, and prints a short diff (added / removed /
changed IDs). Shape changes still need a migration.
TODO(codex): CLI output, error codes, atomic write and rollback (reuse seedwrite/migrate patterns).

## 3 Export checks

- F169 이길 길 (fail): in a beat with a situation tag, for every cast that can be present (event cast bindings +
  `event_slot_candidate`), at least one option yields +5 after applying `type_trap` (authored default from
  `beat_option_authored`, replaced by the trap row for that cast's role MBTI × beat situation tag × option intent).
- F170 예상과 반대 (warn): a trap row value equals the option's authored default for that slot.
- F171 개수 상한 (fail): ≤ 1 trap per beat, ≤ 1 per event per cast, ≤ 2 per cast before the October boundary (04 T2).
- F172 근거 (fail, also CHECK): every type_trap row has `type_doc_ref`.
TODO(codex): exact algorithms, how slot → cast mapping is read for authored defaults, messages, and which beats are
"before the October boundary".

## 4 Rule helper and ingest wording

- `db/tools/yeardb/rules.py`: `trap_value(conn, mbti, situation_tag_id, intent_id) -> (delta, trap_id) | None` — the only
  lookup; the full `rule_delta` adapter (pole rules, authored defaults, emotion shift) stays with event-system.
- Rewrite INGEST_SPEC §0 R2, §6 and §8 test 7 and the `agent_schema.sql` comments for `rule_delta` / `rule_trap_id`
  per INGEST_SPEC §14 (table lookup, `type_trap` row id).
TODO(codex): exact replacement text.

## 5 Design CSV

`export-csv` adds 함정.csv (Founder-readable, J5 rules): 유형, 상황 태그(한국어), 하는 일(한국어), 값, 감정 꼬리표(한국어),
근거, 힌트 초안, 수첩 초안, ID. Sorted by MBTI, situation tag, intent.
TODO(codex): exact headers and label mapping (emotion labels from the existing map, 경계심 for wariness).

## 6 Tests (minimum)

1. Chain v1 → 11 from the frozen fixture: K1 byte identity, NOOP rerun; 21 tags, 63 intents, 44 traps, 2 registry rows.
2. sha256 mismatch in a copied snapshot → migration fails, seed unchanged.
3. CHECK/FK: delta 3, unknown MBTI, intent of another tag, missing type_doc_ref → rejected.
4. F169 fail / pass, F170 warn, F171 each limit, on synthetic beats.
5. sync-registry: added/removed rows, refusal when a removed intent is referenced, `--check`.
6. trap_value lookup hit/miss.
7. 함정.csv bytes.
TODO(codex): concrete fixtures and expected outputs.

## 7 Out of scope

Runtime use of trap rows (runtime-contract), Naingi hint and journal display, authoring real hint/journal lines,
filling `choice_option.intent_id` for real beats (event-system data step), `docs/DECISIONS.md`.

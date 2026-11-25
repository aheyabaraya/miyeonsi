# F23 traps (type_trap) — implementation specification (skeleton)

Status: REVIEWED (2026-11-25). Skeleton by the db-schema session; filled by Codex (Sol, `gpt-6-sol`, medium,
`.work/miyeonsi-command-chat/db-f23/codex-ws`); reviewed by the db-schema session (§8 wins over earlier sections).
Grok 4.6 (xhigh) implements; the db-schema session runs and reviews.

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

Implementation contract (the preceding TODO is resolved by this paragraph and the contracts below):

1. Set the first `db/schema.sql` line to `-- seed_format_version: 11`, `yeardb/paths.py:SEED_FORMAT_CURRENT` to 11, and add `db/migrations/010_type_trap.py` with `FROM_VERSION=10`, `TO_VERSION=11`. Add `registry_import`, `situation_tag`, `option_intent`, and `type_trap` to `CONTENT_TABLES` in that order after `emotion`; write four new JSONL files. Add `registry_import` before its data tables so imported source identity is visible in the seed diff. No new field is projected into phase-1 export.
2. Exact ordered SQLite columns (unqualified FK references use the existing PK):

   ```sql
   CREATE TABLE registry_import (registry TEXT PRIMARY KEY, source_repo_path TEXT NOT NULL,
     source_commit TEXT NOT NULL, file_sha256 TEXT NOT NULL CHECK(length(file_sha256)=64),
     registry_version INTEGER CHECK(registry_version>=1), imported_on TEXT NOT NULL);
   CREATE TABLE situation_tag (situation_tag_id TEXT PRIMARY KEY, label_ko TEXT NOT NULL,
     description_ko TEXT NOT NULL, sort_order INTEGER NOT NULL UNIQUE CHECK(sort_order>=0));
   CREATE TABLE option_intent (intent_id TEXT PRIMARY KEY,
     situation_tag_id TEXT NOT NULL REFERENCES situation_tag(situation_tag_id),
     label_ko TEXT NOT NULL, sort_order INTEGER NOT NULL CHECK(sort_order>=0),
     UNIQUE(situation_tag_id,sort_order), UNIQUE(intent_id,situation_tag_id));
   CREATE TABLE type_trap (trap_id TEXT PRIMARY KEY,
     mbti TEXT NOT NULL REFERENCES mbti_type(code),
     situation_tag_id TEXT NOT NULL REFERENCES situation_tag(situation_tag_id),
     intent_id TEXT NOT NULL,
     delta INTEGER NOT NULL CHECK(delta IN (-5,0,5)),
     emotion_tag TEXT REFERENCES emotion(emotion_id),
     type_doc_ref TEXT NOT NULL CHECK(length(trim(type_doc_ref))>0),
     evidence TEXT, hint_text_key TEXT, journal_text_key TEXT,
     hint_text_draft TEXT, journal_text_draft TEXT,
     UNIQUE(mbti,situation_tag_id,intent_id),
     FOREIGN KEY(intent_id,situation_tag_id) REFERENCES option_intent(intent_id,situation_tag_id));
   ```

   Rebuild `template_beat` in its current column order, replacing only `situation_tag_id TEXT` with `situation_tag_id TEXT REFERENCES situation_tag(situation_tag_id)`. Rebuild `choice_option` in its current column order, inserting `intent_id TEXT REFERENCES option_intent(intent_id)` immediately after `appeal`. Preserve all other columns, indexes, constraints, and row values. The existing nullable columns get SQL NULL in every migrated row. An export check rejects a non-NULL `intent_id` unless its beat has a situation tag and its `choice.choice_family='authored'`, and rejects tagged authored beats whose three options lack valid intents; this keeps the FK's meaning narrower than its SQL type. A `type_trap` row's composite FK enforces intent/tag agreement.
3. Read exactly `db/imports/mbti-registry/situation_tags.json` and `type_traps.json` as bytes. Require SHA-256 `a06cc3d4d752438755644634fbb1b2a6e1ec5f6cc58b80fadea12ebee46d7f12` and `6e1eafaaa747cc4d37be45fdb5d93ca3dd22975001421fe813eec7b0690f4d3a`; any difference raises `ERROR M005: registry sha256 mismatch: <filename> expected=<64 lowercase hex> actual=<64 lowercase hex>\n` on stderr, exit 1, before staging seed files. Parse UTF-8 JSON with duplicate-key rejection; require exactly the root arrays `situation_tags`, `option_intents`, and `type_traps` and their listed row fields (extra documentary root keys are ignored). Missing, duplicate, wrong-typed, or unknown FK values raise `ERROR M006: invalid registry row: <filename>:<array>[<zero-based-index>]: <reason>\n` before writing. The `registryVersion` of situation_tags is integer 1; type_traps has no version, so store SQL NULL. Unknown MBTI or emotion is an M006 error, never a skipped row. Validate both file hashes before parsing, then all rows before changing the seed.
4. Keep array order as `sort_order`: zero-based index for situation tags; zero-based within each tag for its intents, while JSONL rows sort by PK as usual. Sort `type_trap` JSONL by `trap_id`. Set `registry_import.registry` to `situation_tags` and `type_traps`, `source_repo_path` to `docs/research/mbti/registry/<filename>`, `source_commit` to `3bb1736`, `imported_on` to fixed `2026-11-25`, and `file_sha256` to the exact hash above. This records the snapshot's actual source revision without inventing a version for type_traps. Migration 010 uses the existing staged migration transaction, rollback, report, and four-file K1 gate; a repeated migrate prints `NOOP seed_format_version=11\n`.

## 2 Registry sync for later registry versions

`yeardb.py sync-registry --dir PATH [--check]` re-imports newer snapshot files (same shapes): replaces the
situation_tag / option_intent / type_trap rows and the registry_import rows, refuses when a removed `intent_id` or
`situation_tag_id` is still referenced by `choice_option` / `template_beat`, and prints a short diff (added / removed /
changed IDs). Shape changes still need a migration.

Use `--dir` only with `sync-registry`; reject missing files, unsafe paths outside that directory, malformed JSON, duplicate IDs, invalid field types, unknown MBTI/emotion, and FK mismatches before any write. The two file names and row shapes are fixed. `--check` is read-only: if imported hashes and canonical row bytes match, stdout is `OK registry: situation_tags=<N> option_intents=<N> type_traps=<N>\n`, exit 0; otherwise stdout is empty and stderr is `ERROR G001: registry sync pending\n`, exit 1. A normal successful sync prints three lines in this exact order: `SYNC situation_tag added=<comma-separated IDs or -> removed=<...> changed=<...>\n`, `SYNC option_intent ...\n`, `SYNC type_trap ...\n`, followed by `SYNCED registry_import=2\n`. Sort IDs lexicographically. An exact repeat prints `NOOP registry: situation_tags=<N> option_intents=<N> type_traps=<N>\n` and changes no bytes. For example, a single synthetic added intent prints `SYNC option_intent added=synthetic.arrival.wait removed=- changed=-\n`.

Validate candidate snapshots as in migration 010, but accept new exact hashes and integer `registryVersion>=1`; require the incoming situation-tag version to exceed the stored version whenever its bytes change. `type_traps` has no version, so a changed hash is a new snapshot. Require the operator to pass a directory containing a trusted replacement snapshot; record the new exact SHA-256 and retain the source path and commit only when that source revision is supplied by the snapshot provenance. If source commit cannot be determined from the supplied files, fail `ERROR G002: source commit unavailable for registry snapshot\n` rather than inventing it; see NOTES. Refuse deletion of an ID referenced by `choice_option.intent_id` or `template_beat.situation_tag_id` with `ERROR G003: referenced registry ID: <table>:<id>\n` (first table in `choice_option`, `template_beat` order, then lexical ID). Also refuse deletion while a surviving trap references the ID. Invalid snapshot rows use `ERROR G004: invalid registry row: <filename>:<array>[<index>]: <reason>\n`; changed same-version situation tags use `ERROR G005: registryVersion must increase: situation_tags\n`.

Stage the complete new four-table row sets in memory, validate all FKs and the K1 export against the existing four files, then use the migration lock and backup/replace/restore pattern for every touched JSONL plus `seed_meta` if needed. Keep the old seed and registry metadata byte-identical on any error or interruption. `--check` takes no lock that mutates state. Sync never edits the registry input directory. Return exit 1 for every G-code error; send errors only to stderr.

## 3 Export checks

- F169 이길 길 (fail): in a beat with a situation tag, for every cast that can be present (event cast bindings +
  `event_slot_candidate`), at least one option yields +5 after applying `type_trap` (authored default from
  `beat_option_authored`, replaced by the trap row for that cast's role MBTI × beat situation tag × option intent).
- F170 예상과 반대 (warn): a trap row value equals the option's authored default for that slot.
- F171 개수 상한 (fail): ≤ 1 trap per beat, ≤ 1 per event per cast, ≤ 2 per cast before the October boundary (04 T2).
- F172 근거 (fail, also CHECK): every type_trap row has `type_doc_ref`.

Run after F160–F168 in `check_rules`, before export writes. Inspect tagged beats in `(event.display_order,template_beat.order_key,beat_id)` order and casts in `cast_id` order. A tagged beat must have `choice_family='authored'`, exactly three options with non-NULL intents belonging to the tag, and each candidate cast must have a non-NULL `cast.role_mbti`; failure is `ERROR F169: 함정 비트 자료 부족: <beat_id>/<cast_id-or->\n`. Candidate casts are the union of `event.cast_id`, `event_cast_binding.cast_id` for roles `active` and `effect_target`, and `event_slot_candidate.cast_id`, with duplicates removed. A role slot from `event_slot_candidate.slot` maps directly to `beat_option_authored.slot`; for fixed casts use the cast ID as slot. If both names are present and differ, require one unambiguous authored amount; missing or conflicting amounts fail F169 rather than assuming zero. This mapping needs an event-system owned slot resolution contract; see NOTES.

1. For every candidate cast and every option, read exactly one `beat_option_authored.amount` for that cast's resolved slot. Look up `type_trap(mbti, beat.situation_tag_id, option.intent_id)`; substitute its `delta` if found, otherwise retain the authored amount. F169 compares these pre-emotion, pre-favor values, because emotion and presence vary by runtime state. If no option is +5, raise `ERROR F169: 이길 길 없음: <beat_id>/<cast_id>\n`. Check F170 for each applied trap and authored amount: equality emits `WARN F170: 예상과 반대 아님: <beat_id>/<cast_id>/<option_id>/<trap_id>\n` on stderr, without failing. Sort warnings by beat, cast, option, trap ID.
2. A distinct `(beat_id,cast_id,situation_tag_id)` is one trap encounter when at least one option has a matching `type_trap` row. Reject a beat with more than one distinct situation tag (the schema currently permits one, so this is a future-proof assertion), an event/cast with more than one encounter beat, or a cast with more than two encounter beats strictly before the October route boundary. Resolve that date from the unique `boundary.kind='route'` row, through `boundary.after_event_id` to `event.not_before`; require the boundary event's `not_before=not_after` and a valid ISO date in October. Count a trap event before the boundary if its `not_before` is earlier; count a date interval spanning the boundary conservatively. If the boundary or event date is missing/ambiguous, fail F171 rather than guess. The first violation in beat, event/cast, cast order raises respectively `ERROR F171: 함정 개수 상한: beat <beat_id> count=<N> max=1\n`, `ERROR F171: 함정 개수 상한: event <event_id> cast <cast_id> count=<N> max=1\n`, or `ERROR F171: 함정 개수 상한: before October cast <cast_id> count=<N> max=2\n`.
3. Before beat checks, scan traps by `trap_id`; trim whitespace and require nonempty `type_doc_ref`, else `ERROR F172: 함정 근거 없음: <trap_id>\n`. SQL `NOT NULL` plus `CHECK(length(trim(type_doc_ref))>0)` catches writes; F172 catches corrupted or older content. A trap not used by a beat is allowed. The checks do not approve lines, scores, or agent opinions.

## 4 Rule helper and ingest wording

- `db/tools/yeardb/rules.py`: `trap_value(conn, mbti, situation_tag_id, intent_id) -> (delta, trap_id) | None` — the only
  lookup; the full `rule_delta` adapter (pole rules, authored defaults, emotion shift) stays with event-system.
- Rewrite INGEST_SPEC §0 R2, §6 and §8 test 7 and the `agent_schema.sql` comments for `rule_delta` / `rule_trap_id`
  per INGEST_SPEC §14 (table lookup, `type_trap` row id).

Apply these exact textual substitutions in the scoped files when implementing F23: INGEST §0 R2 becomes `- R2 The final affection delta is always the rule-table value (\`rule_delta\`), including any predefined \`type_trap\` table value for the heroine role MBTI, beat situation tag, and option intent. A trap is a predefined 교차 주의 entry, never an agent opinion. An agent score that differs is only flagged (\`score_status = 'mismatch'\`).` INGEST §6 adapter comment becomes `# (final delta after authored default, optional type_trap table value, and emotion shift; type_trap.trap_id that supplied a value, or None) — event-system`; keep the function signature unchanged. INGEST §8 test 7 becomes `7. predefined type_trap table value returned by the rule stub → rule_trap_id stores type_trap.trap_id and approved_delta equals the returned rule_delta, even when agent_delta differs.` In `agent_schema.sql`, change the `candidate.rule_delta` inline comment to `-- NULL = no rule row yet; final rule value including any type_trap table value and emotion shift`, the `candidate.rule_trap_id` comment to `-- type_trap.trap_id whose value set the result; NULL if none`, and the `review_log` trap-proposal ownership comment to `-- The predefined type_trap registry is owned by mbti-criteria; a proposal never changes a rule score.` Existing `approved_delta IS rule_delta` constraints remain exactly as they are. The helper performs only the SQL lookup and returns `(int(delta),str(trap_id))` or `None`; it does not apply emotion shift, infer intent, or consult agent output.

## 5 Design CSV

`export-csv` adds 함정.csv (Founder-readable, J5 rules): 유형, 상황 태그(한국어), 하는 일(한국어), 값, 감정 꼬리표(한국어),
근거, 힌트 초안, 수첩 초안, ID. Sorted by MBTI, situation tag, intent.

Add `함정.csv` after `감정.csv` in `CSV_FILES`; preserve J5 UTF-8 BOM, LF, `csv.writer` minimal quoting and `_free` formula guard. Exact header bytes after BOM: `유형,상황 태그,하는 일,값,감정 꼬리표,근거,힌트 초안,수첩 초안,ID\n`. For each `type_trap` row, join `situation_tag.label_ko` and `option_intent.label_ko`; output `mbti`, both Korean labels, signed decimal string (`+5`, `0`, `−5` with U+2212), emotion label from existing `LABELS[('emotion','emotion_id')]` or empty for NULL, `type_doc_ref`, `hint_text_draft`, `journal_text_draft`, `trap_id`. `evidence` remains a memo column and is omitted because the fixed J5 header has only one 근거 field; see NOTES. Sort by `mbti`, `situation_tag_id`, `intent_id`, then `trap_id`, using binary SQLite order. Reject missing join rows with the existing FK check. The emotion map is 삐짐, 질투, 서운함, 실망, 경계심, 설렘, 감동; never translate an unknown code silently. Update the CSV README sentence to mention `함정.csv` as a seed-derived file, without changing its source-of-truth instruction.

## 6 Tests (minimum)

1. Chain v1 → 11 from the frozen fixture: K1 byte identity, NOOP rerun; 21 tags, 63 intents, 44 traps, 2 registry rows.
2. sha256 mismatch in a copied snapshot → migration fails, seed unchanged.
3. CHECK/FK: delta 3, unknown MBTI, intent of another tag, missing type_doc_ref → rejected.
4. F169 fail / pass, F170 warn, F171 each limit, on synthetic beats.
5. sync-registry: added/removed rows, refusal when a removed intent is referenced, `--check`.
6. trap_value lookup hit/miss.
7. 함정.csv bytes.

Use temporary copies of `seed_v1`, the runtime reference files, and registry snapshots; never change the real seed. Migration fixture asserts `MIGRATED 1 -> 11 steps=001,002,003,004,005,006,007,008,009,010\n`, `NOOP seed_format_version=11\n`, `OK migration: seed_format_version=11 pending=0\n`, four exact export byte comparisons after each step, and counts `(21,63,44,2)`. Use a copied `type_traps.json` with one byte changed: require M005 and identical SHA-256 for all prior seed files. Use fresh in-memory SQLite for each invalid insert: `trap.synthetic.bad` with `delta=3`; `mbti='XXXX'`; `intent_id='after_crowd_peak.join_crowd'` with `situation_tag_id='own_topic'`; `type_doc_ref=''`; each raises `sqlite3.IntegrityError` and leaves `type_trap` count unchanged.

For export checks, create only synthetic event `ev.synthetic`, beat `ev.synthetic.b100`, three options `ev.synthetic.a|b|c` with intents `after_crowd_peak.join_crowd|quiet_company|keep_distance`, cast `cast.synthetic` with `role_mbti='ENFP'`, slot `cast.synthetic`, and authored amounts `5,0,0`. Use the imported rows `trap.ENFP.after_crowd_peak.quiet_company` (+5) and `trap.ENFP.after_crowd_peak.join_crowd` (-5); F169 passes. In a separate temporary database change quiet to 0 and leave crowd -5: F169 fails with `ERROR F169: 이길 길 없음: ev.synthetic.b100/cast.synthetic\n`. Set quiet's authored amount to +5: F170 warns for equal +5. A second tagged beat in the same event yields F171 event count 2 when invoking the F171 checker directly (the existing F166 gate rejects multiple beats first); three separate pre-October events for the same cast yield before-October count 3. The beat count guard is asserted as invariant 1 under the current schema. Test empty `type_doc_ref` by SQL CHECK and use a mocked row iterator for F172's corruption guard.

For sync, derive a copied snapshot that adds `synthetic.arrival` and its `synthetic.arrival.wait` intent with label `Synthetic intent`, and one trap referencing an existing type and valid emotion. Assert G002 while the new snapshot has no verifiable source commit; after the owner supplies one through the agreed input contract, assert exact sorted diff lines, `--check` pending G001 before write and OK afterward, byte-identical NOOP, and rollback on a referenced intent removal G003. Hit `trap_value(conn,'ENFP','after_crowd_peak','after_crowd_peak.quiet_company')` against imported rows to get `(5,'trap.ENFP.after_crowd_peak.quiet_company')`; a nonexistent intent returns `None`. For CSV, use a one-row temporary database and assert exact UTF-8 bytes `\ufeff유형,상황 태그,하는 일,값,감정 꼬리표,근거,힌트 초안,수첩 초안,ID\nENFP,Synthetic situation,Synthetic intent,+5,경계심,synthetic-ref,Synthetic hint,Synthetic journal,trap.synthetic.quiet\n` after replacing the joined labels in that fixture; verify a leading `=` in the draft raises X003. Use standard-library `unittest` and no real dialogue text.

## 7 Out of scope

Runtime use of trap rows (runtime-contract), Naingi hint and journal display, authoring real hint/journal lines,
filling `choice_option.intent_id` for real beats (event-system data step), `docs/DECISIONS.md`.

## 8 Review decisions (db-schema session, 2026-11-25) — win over earlier sections

- `sync-registry` gains `--source-commit COMMIT` (40 or 7–12 hex). It is required whenever either snapshot's sha256 differs
  from the current `registry_import` row; the value is stored in `registry_import.source_commit`. Without it a changed
  snapshot fails with G002 as specified.
- Slot → cast mapping for authored defaults: F169 fails when the mapping cannot be resolved unambiguously (Codex NOTES 2).
  The authoritative mapping is event-system's to confirm before real trap beats are authored.
- "Before the October boundary" = events dated on or before the date of the unique route boundary's `after_event_id`.
- `type_trap.delta` is the value before any emotion shift; the approved delta is the rule adapter's final value (INGEST
  contract unchanged). F171 counts trap encounters per beat × cast (one situation tag per beat by schema).
- 함정.csv 「근거」 = `type_doc_ref`; `evidence` stays a seed memo column.
- F171 multi-beat fixtures may call the checker directly while F166 blocks multi-beat export (Codex NOTES 4).

## 9 Implementation review (db-schema session, 2026-11-25)

Implemented by Grok 4.6 xhigh (loom-agent run 0f180ed4, 36 min, no shell). Reviewer ran everything and fixed:
- F171 returned a violation whenever no route boundary existed or an event date could not be placed, even for a single
  trap. Now such encounters count as "before the October boundary" (conservative) and the normal limits apply.
- F169 checked one merged slot list per cast and failed when a cast's slots had different authored defaults. Replaced by
  event-system's rule (traps.md §3, commit 2ba2cab): every (slot, cast) pair is checked on its own — fixed casts in the
  slot named by their cast ID, every `event_slot_candidate`, and `@focus` = candidates of the slots favoured by the previous
  beat of the same event (by `order_key`; the schema has no `focus_from` column). Messages now name beat/slot/cast.
  Reviewer-added test `F169SlotPairTests`.
- Test helper `_prepare_f169` compared dict values as dict keys (TypeError); the F171 fixture used dates missing from the
  calendar (FK).
Results: all tests pass; real seed `migrate.py` 10→11 then NOOP; `yeardb.py check` byte-identical for year.json and the three
actor JSON files; 21 situation tags, 63 intents, 44 traps, 2 `registry_import` rows (commit 3bb1736, both sha256);
함정.csv generated; `local_verify.sh` passes.

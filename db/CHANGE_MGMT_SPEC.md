# Change management — implementation specification (skeleton)

Status: SKELETON by the db-schema session, 2026-11-25. `TODO(codex)` sections are filled in by Codex
(Sol, `gpt-6-sol`, effort medium); the db-schema session reviews; Grok 4.6 (effort xhigh) implements;
the db-schema session reviews code and runs tests. Design and Founder decisions H1–H4:
[CHANGE_MGMT_DESIGN.md](CHANGE_MGMT_DESIGN.md) (Korean).

Read first: `db/CHANGE_MGMT_DESIGN.md`, `db/INGEST_SPEC.md` (sibling spec, same conventions), `db/schema.sql`,
`db/agent_schema.sql`, `db/README.md`, `db/tools/yeardb.py`, `db/seed/*.jsonl`,
`/Users/yuminseog/loom_hq/miyeonsi/docs/plans/2026-11-25-change-management.md`,
`/Users/yuminseog/loom_hq/miyeonsi/docs/plans/2026-11-25-maintainability-review.md` (M1 and M5 NOT applied),
`/Users/yuminseog/loom_hq/miyeonsi/docs/plans/2026-11-25-commander-context.md`,
runtime files read-only for current shapes: `renpy/phase3-year-runtime/game/data/{saeyan_actor,lua_actor,actors}.json`,
`renpy/phase3-year-runtime/docs/{SAEYAN_ASSET_PROVENANCE,MVP_BACKGROUND_PROVENANCE,AUDIO_PROVENANCE}.json`.

## 0 Rules

- K1 Phase 1 export is byte-identical: `yeardb.py check` must still reproduce `game/data/year.json`, and a new
  `yeardb.py check` step must reproduce every generated actor JSON (`game/data/*_actor.json`, `actors.json`)
  byte-for-byte. Tokens are resolved to text at export in phase 1 (design §6).
- K2 No runtime change: nothing under `renpy/phase3-year-runtime/game/**` is edited by hand; generated files are
  only rewritten by `yeardb.py export` and must be byte-identical in this change.
- K3 Seed migrations are the only way seed shape changes. Every migration is deterministic, idempotent-guarded by
  version, and leaves a report.
- K4 Stable IDs never change meaning; removed IDs become tombstones (C4).
- K5 Host Python 3 stdlib only; no network; same style as `yeardb.py`. If `yeardb.py` grows past readability,
  split into `db/tools/yeardb/` modules (maintainability review §4) — list the split in the report.
- K6 Do not change the 9 three-option violations or `pending_rule_exceptions.json` content.

## 1 Files

```
db/schema.sql                 seed_meta, retired_id, member_name, cast_name_override, cast_member_assignment,
                              asset, asset_revision, cast_asset, actor_layout; scene/expression_stage use asset_id;
                              cast.member_id removed (via migration)
db/tools/yeardb.py            (or db/tools/yeardb/ package) build version gate, token resolver, actor export,
                              impact command, new export checks, tool version check
db/tools/migrate.py           apply db/migrations in order
db/migrations/001_seed_meta.py            introduce seed_meta (version 1 -> 2)
db/migrations/002_cast_member_names.py    C3 + C2 tables from current cast/speaker rows
db/migrations/003_name_tokens.py          C2 text -> tokens; writes db/migrations/003_review.jsonl
db/migrations/004_assets.py               C1 from actor JSONs, scenes, provenance docs
db/tools/agentq/review.py     R1 `review stale`, R2 `review revert` (after the ingest implementation lands)
db/tests/test_change_*.py
db/README.md                  tool versions (C7), "where to change a rule" list, new commands
```
TODO(codex): exact migration numbering/version numbers; whether 001–004 can be one seed version step each.

## 2 M3 Seed version

- `seed_meta(id=1, seed_format_version INTEGER)`; schema.sql starts with the line `-- seed_format_version: N`.
- `build`: missing `seed_meta.jsonl` means version 1 (today's seed). If seed version ≠ schema version → fail
  `ERROR S001: seed format N, schema expects M; run db/tools/migrate.py`.
- Migration module contract: `FROM_VERSION: int`, `TO_VERSION = FROM_VERSION + 1`,
  `def migrate(tables: dict[str, list[dict]], ctx: MigrationContext) -> dict[str, list[dict]]` (pure; no I/O
  except through `ctx` for reading listed runtime files and writing its review report).
- `migrate.py [--check]`: loads seed, applies pending migrations in order, writes seed via `yeardb.write_seed`
  ordering, runs `yeardb check`. `--check` = dry run that fails if migrations are pending.
TODO(codex): MigrationContext fields; rollback on failure; test fixture for a fake migration.

## 3 C3 cast ↔ member, C2 names (H1)

- `cast_member_assignment(cast_id, seq, member_id, status CHECK proposed|approved|retired, reason, decided_on)`;
  current member = approved row with max seq; exactly one current per cast at build.
- `member_name(member_id, kind CHECK full|short|nick, locale, text)`; `cast_name_override(cast_id, kind, locale, text)`.
- Resolved name(cast, kind, locale) = override if present else current member's name; missing `full` → build fails.
- Export derives: `casts[].name`, `casts[].canonicalMemberID`, `speakers.<speakerID>.name` for cast speakers,
  actor JSON `displayNameKo`, `canonicalMemberID`.
- Migration 002: one approved assignment per cast from `cast.member_id` (reason `"initial import"`), `member_name`
  full from the cast name. No short/nick rows are invented.
TODO(codex): castIdentity implications are runtime-contract's; only note them.

## 4 C2 tokens (H2, H3)

Grammar: `{cast:<cast_id>[.<kind>][|<particle>]}`; kind ∈ full (default) | short | nick; particle written in either
form and normalised by final consonant of the resolved name:
은/는, 이/가, 을/를, 과/와, 아/야, 이야/야, 이랑/랑, 으로/로 (ㄹ final → 로), plus particles without alternation
(의, 에게, 도, 만, …) which are simply appended. Hangul final consonant from `(ord(ch) - 0xAC00) % 28`;
non-Hangul last character → treat as vowel-final (TODO(codex): confirm rule and list).
- Fields tokenised: `event_line.text`, `choice_option.text`, `choice.prompt`, `event.title`, `event.purpose`,
  `event_callback.when_true/when_false`, and string values in `event.extra_json` only for keys listed by TODO(codex)
  (default: none).
- Export phase 1 resolves every token; an unresolvable token fails export `ERROR T001`.
- Migration 003: replace the literal full name of each cast (from `member_name`) followed by an optional particle
  with a token, longest particle first. Every replacement where the particle is `이` (subject vs hypocoristic suffix
  ambiguity) or `이야`/`이랑` is written to `db/migrations/003_review.jsonl` for human review.
  Acceptance: after migration, phase-1 export is byte-identical (K1).
TODO(codex): exact regex, word-boundary rules (name inside another word), counts expected from the current seed
(162 lines / 31 options / 8 events contain 새얀 — verify), report format.

## 5 C1 assets (H4)

- Tables per design §3. `asset_revision.rights_status` CHECK private_only|cleared_for_release|blocked|unknown;
  `source_kind` CHECK generated|member_reference|commissioned|procedural|third_party.
- `cast_asset.use` CHECK base|blink|talk|smile|expression_stage|emotion; `affection_stage` CHECK 0,20,40,60,80 or NULL.
- `actor_layout` holds canvas/displaySize/anchor/patches/animation/geometryNotes and `base_asset_id`+`base_revision`.
- Export generates `game/data/<actor>.json` and `game/data/actors.json` from these tables (byte-identical, K1).
- Migration 004 also imports `db/imports/identity-portraits-2026-11-25.json` (16 verified portraits; design H5–H8):
  member rows M01–M16 with identity_ref/idol_member_ref, member_name full for all 16 (미루/단아/모아 for M14–M16),
  retired_id N01–N03 → M14–M16, one standing asset per member (rights cleared_for_release), expression-stage fallback
  to the portrait with an export warning. Re-hash every file at import and fail on mismatch.
- Migration 004 imports: frames from both actor JSONs, scene images, background/audio/Saeyan provenance docs
  (rights_status from `publicReleaseCleared`: false → private_only); sha256/bytes/width/height computed from files.
TODO(codex): asset_id naming scheme; `member_asset` table yes/no (design §7) with reasoning; PNG/JPEG size reading
with stdlib only; how actor JSON key order and Lua's differing key set (`status`, `motionMode`, no `schema`) round-trip.

## 6 C4 tombstones

`retired_id(id, id_kind, retired_on, reason, replaced_by)`; build fails if any live PK of the listed kinds equals a
retired id. Ending event IDs may not be retired (CHECK via id_kind list + export check).
TODO(codex): id_kind → (table, column) map.

## 7 C5 impact, C6 checks, C7 versions

- `yeardb.py impact <ID>`: rows referencing the ID (FK graph from `PRAGMA foreign_key_list`, tokens, provenance,
  agent.db candidates if present); output grouped by category text|asset|structure|rule. Table → category map lives
  in one Python dict; `structure` membership follows runtime-contract's structure-fingerprint list (placeholder until
  received; mark rows `unclassified`).
- New export checks: unused asset (warn), missing file / sha256 mismatch (fail), unresolved token (fail), empty
  expression stage for a cast with any stage (warn), `actor_layout.base_revision` ≠ current revision (warn),
  `--channel release` with any used asset not `cleared_for_release` (fail, H4).
- C7: build checks Python ≥ 3.12 and SQLite ≥ 3.45 (json functions, partial indexes); values stated in db/README.md.
TODO(codex): CLI shapes and output formats; warning vs failure exit codes; where `--channel` comes from.

## 8 R1, R2, R4 (after ingest lands)

- R1 `agentq.py review stale [--packets DIR]`: approved candidates whose run's persona/voice/prompt/model/effort
  differ from the current registry; optionally write fresh packets.
- R2 `agentq.py review revert ID`: restore the previous approved (now superseded) candidate of the slot; seed rows
  replaced via provenance only; `review_log` action `revert` (schema change).
- R4: for template events (when they exist) approval writes the line only; score comes from the rule table at
  export. Legacy events unchanged.
TODO(codex): exact behaviour and tests; R4 stays a documented contract until event-system's template tables exist.

## 9 Tests (minimum)

1. seed version mismatch → S001; migrate.py brings it to current; second run no-op.
2. migrations 001–004 on the real seed copy → phase-1 export byte-identical for year.json and all actor JSON.
3. token resolver: each particle pair for a consonant-final, vowel-final and ㄹ-final synthetic name; kinds; T001.
4. member swap on a synthetic fixture changes casts name, speaker name, actor displayNameKo, all resolved lines.
5. override beats member name.
6. 003_review.jsonl lists every `이`/`이야`/`이랑` replacement.
7. tombstone reuse fails build.
8. impact lists rows for a cast ID, an asset ID, an event ID.
9. each C6 check fires on a crafted fixture; release channel blocks private_only.
10. layout base revision mismatch warns.
11. R1/R2 cases (after ingest).
TODO(codex): concrete fixtures and expected outputs.

## 10 Out of scope

Runtime token rendering, save fingerprint split, castIdentity change (runtime-contract); choice per beat (M1, event-system
designs, applied later); RunState round trip (M5); voice staleness (voice-rules); `docs/DECISIONS.md`.

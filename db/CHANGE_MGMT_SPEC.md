# Change management — implementation specification

Status: REVIEWED, ready for implementation (2026-11-25). Skeleton by the db-schema session; details filled in by
Codex (Sol, `gpt-6-sol`, effort medium, run in `.work/miyeonsi-command-chat/db-change/codex-ws`); reviewed and
amended by the db-schema session (§11). Grok 4.6 (effort xhigh) implements; the db-schema session reviews code and
runs tests. Design and Founder decisions H1–H8:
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
db/migrations/004_assets.py               C1 from actor JSONs, scenes, provenance docs, and db/imports/identity-portraits-2026-11-25.json
db/imports/identity-portraits-2026-11-25.json  input (exists; read-only): 16 verified portraits, names, rights (H5–H8)
db/tools/agentq/review.py     R1 `review stale`, R2 `review revert` (after the ingest implementation lands)
db/tests/test_change_*.py
db/README.md                  tool versions (C7), "where to change a rule" list, new commands
```
Version 1 is the present seed (no `seed_meta.jsonl`); migrations 001, 002, 003, and 004 are four separate, consecutive transitions 1→2, 2→3, 3→4, and 4→5. The final schema header is `-- seed_format_version: 5`; the final seed has exactly `{"id":1,"seed_format_version":5}` in `seed_meta.jsonl` (serialize in schema column order). Add all new Part A tables to `CONTENT_TABLES` in dependency order. An intermediate version is an in-memory migration state, never a partially rewritten seed directory. The modules' `FROM_VERSION`/`TO_VERSION` constants must match their numeric filename and form an unbroken chain; duplicates/gaps fail `ERROR M002: invalid migration chain at version <N>`. Each step may only run when its `FROM_VERSION` equals the current version; an already reached version is skipped. Do not use `catalog_meta.schema_version` (game save schema 4) as this counter.

## 2 M3 Seed version

- `seed_meta(id=1, seed_format_version INTEGER)`; schema.sql starts with the line `-- seed_format_version: N`.
- `build`: missing `seed_meta.jsonl` means version 1 (today's seed). If seed version ≠ schema version → fail
  `ERROR S001: seed format N, schema expects M; run db/tools/migrate.py`.
- Migration module contract: `FROM_VERSION: int`, `TO_VERSION = FROM_VERSION + 1`,
  `def migrate(tables: dict[str, list[dict]], ctx: MigrationContext) -> dict[str, list[dict]]` (pure; no I/O
  except through `ctx` for reading listed runtime files and writing its review report).
- `migrate.py [--check]`: loads seed, applies pending migrations in order, writes seed via `yeardb.write_seed`
  ordering, runs `yeardb check`. `--check` = dry run that fails if migrations are pending.
`MigrationContext` has immutable `repo_root: Path`, `runtime_root: Path`, `seed_dir: Path`, `from_version: int`, `to_version: int`, `read_runtime(relative_path: str) -> bytes`, and `emit_review(name: str, rows: list[dict]) -> None`. `read_runtime` permits regular files only beneath `runtime_root` and only the actor JSON, actors.json, provenance JSON, and referenced game assets specified in §5; it rejects absolute paths, `..`, and symlinks escaping the root. `emit_review` permits only `003_review.jsonl` or a migration report in `db/migrations/`; it buffers bytes until commit. Timestamps in migrated rows are fixed `2026-11-25` for imported historical records, never wall-clock dependent. The final report `db/migrations/003_review.jsonl` is sorted by table, PK, field and offset; no source text is altered in the report.

Algorithm:
1. Acquire an exclusive same-directory lock; read all seed JSONL bytes and parse with strict duplicate-key detection. Check schema header, chain, runtime input hashes, and tool versions before writing. Reject unknown seed version with `ERROR S001: seed format <N>, schema expects 5; run db/tools/migrate.py`.
2. Deep-copy the in-memory tables for each step, call `migrate`, validate returned table/column sets for that step, and set `seed_meta.seed_format_version` to its `TO_VERSION`. The function must never mutate its input. Buffer report files and record per-step input/output SHA-256 in the final report.
3. Write the complete version-5 seed to a sibling temporary directory using `yeardb.write_seed` ordering (PK sort, schema column order, compact UTF-8 JSON, LF); build and check against that directory. Check the exported year bytes and every actor JSON byte against existing runtime files. A mismatch is `ERROR M004: phase-1 export differs: <relative path>`.
4. Stage old seed bytes and report bytes as backups, replace touched files in deterministic path order, then rerun `yeardb check`. On any failure restore every original file byte or prior absence and leave the version unchanged; report `ERROR M003: migration rolled back: <cause>`. Keep the lock through validation and restoration. Use a temporary sibling backup directory with a fixed `.migrate-backup` name; on the next invocation, detect it before loading seed, restore the old directory if the new one is incomplete or fails validation, and remove the backup only after all checks pass. Never accept a mixed-version seed; no permanent extra file is introduced.
5. `--check` only reads and exits 0 with `OK migration: seed_format_version=5 pending=0\n`, or 1 with `ERROR M001: pending seed migrations: 001,002,003,004\n` on stderr; no writes. Normal success prints `MIGRATED 1 -> 5 steps=001,002,003,004\n`; a repeat prints `NOOP seed_format_version=5\n`. The report records `fromVersion`, `toVersion`, `step`, `inputSHA256`, `outputSHA256`, `yearSHA256`, actor-file hashes, review count, and `check=passed` as canonical JSON lines. Exit 1 for all errors.

Fake fixture: copy the complete version-1 seed into a temporary directory and replace migration 003 in the test harness with a module declaring `FROM_VERSION=3`, `TO_VERSION=4` that changes one copied `event_line.text` to `Synthetic migration failure` and then raises. Expect `M003`, identical SHA-256 for every original seed file and report, no temporary files, and seed still at version 1. A second fake 003 module returns a changed synthetic line without raising; the phase-1 byte gate must fail `M004` and restore bytes. Inject a failure after the first replacement to verify multi-file rollback.

## 3 C3 cast ↔ member, C2 names (H1)

- `cast_member_assignment(cast_id, seq, member_id, status CHECK proposed|approved|retired, reason, decided_on)`;
  current member = approved row with max seq; exactly one current per cast at build.
- `member_name(member_id, kind CHECK full|short|nick, locale, text)`; `cast_name_override(cast_id, kind, locale, text)`.
- Resolved name(cast, kind, locale) = override if present else current member's name; missing `full` → build fails.
- Export derives: `casts[].name`, `casts[].canonicalMemberID`, `speakers.<speakerID>.name` for cast speakers,
  actor JSON `displayNameKo`, `canonicalMemberID`.
- Migration 002: one approved assignment per cast from `cast.member_id` (reason `"initial import"`), `member_name`
  full from the cast name. No short/nick rows are invented.
Exact new name/assignment columns: `cast_member_assignment(cast_id TEXT NOT NULL REFERENCES cast, seq INTEGER NOT NULL CHECK(seq>=0), member_id TEXT NOT NULL REFERENCES member, status TEXT NOT NULL CHECK(status IN ('proposed','approved','retired')), reason TEXT NOT NULL, decided_on TEXT NOT NULL, PRIMARY KEY(cast_id,seq))`; `member_name(member_id TEXT NOT NULL REFERENCES member, kind TEXT NOT NULL CHECK(kind IN ('full','short','nick')), locale TEXT NOT NULL, text TEXT NOT NULL CHECK(length(text)>0), PRIMARY KEY(member_id,kind,locale))`; `cast_name_override(cast_id TEXT NOT NULL REFERENCES cast, kind TEXT NOT NULL CHECK(kind IN ('full','short','nick')), locale TEXT NOT NULL, text TEXT NOT NULL CHECK(length(text)>0), PRIMARY KEY(cast_id,kind,locale))`. `decided_on` is an ISO date. Existing `cast.name` is removed after migration 002, along with `cast.member_id`; both exported values are computed. Migration 002 maps existing `speaker.name` only for cast-linked speakers and checks it equals the migrated full name before dropping it as authority. The `speaker.name` column remains for non-cast speakers and legacy seed shape, but export ignores it for cast speakers.

`cast_id`, `role_mbti`, speaker/actor IDs, and relationship keys remain role identity. A member swap changes resolved names and member-owned art, but the phase-1 `year.json` `casts[].canonicalMemberID` changes, which may change today's whole-catalog save fingerprint. The future `castIdentity`/save-fingerprint adjustment belongs to runtime-contract; this migration does not change runtime code or save structures. Build validation rejects zero or multiple approved assignment rows only if there is no unique highest approved `seq`; historical approved rows are retained. An unassigned role is allowed only if it is not exported or referenced; an exported cast needs one approved assignment and a `full` `ko` name. Cast speaker names are derived by `cast.speaker_id`; non-cast speakers preserve their authored names.

## 4 C2 tokens (H2, H3)

Grammar: `{cast:<cast_id>[.<kind>][|<particle>]}`; kind ∈ full (default) | short | nick; particle written in either
form and normalised by final consonant of the resolved name:
은/는, 이/가, 을/를, 과/와, 아/야, 이야/야, 이랑/랑, 으로/로 (ㄹ final → 로), plus particles without alternation
(의, 에게, 도, 만, …) which are simply appended. Hangul final consonant from `(ord(ch) - 0xAC00) % 28`;
non-Hangul last character → treat as vowel-final (confirmed for ASCII letters, digits, punctuation, standalone Jamo, and other non-syllable code points; the complete supported suffix list is 은/는, 이/가, 을/를, 과/와, 아/야, 이야/야, 이랑/랑, 으로/로, 의, 에게, 도, 만).
- Fields tokenised: `event_line.text`, `choice_option.text`, `choice.prompt`, `event.title`, `event.purpose`,
  `event_callback.when_true/when_false`, and string values in `event.extra_json` only for keys listed by the empty allowlist
  (default: none).
- Export phase 1 resolves every token; an unresolvable token fails export `ERROR T001`.
- Migration 003: replace the literal full name of each cast (from `member_name`) followed by an optional particle
  with a token, longest particle first. Every replacement where the particle is `이` (subject vs hypocoristic suffix
  ambiguity) or `이야`/`이랑` is written to `db/migrations/003_review.jsonl` for human review.
  Acceptance: after migration, phase-1 export is byte-identical (K1).
Token parser: scan left to right for `{cast:` and require `^\{cast:(?P<id>[A-Za-z0-9_.-]+)(?:\.(?P<kind>full|short|nick))?(?:\|(?P<particle>이야|이랑|으로|에게|은|는|이|가|을|를|과|와|아|야|랑|로|의|도|만))?\}$` on the complete token. Prefer the longest known cast ID before a `.kind` suffix, so `cast.01` is not split. Unknown cast/kind/locale, missing name, malformed braces, or unsupported particle is `ERROR T001: unresolved token at <table>:<pk>:<field>:<offset>: <token>`; offsets are zero-based Unicode code points. A literal `{{` or `}}` escapes one brace and is left literal. For Hangul names, inspect the final Hangul syllable: final index 0 selects vowel form; nonzero selects consonant form, except index 8 (ㄹ) selects `로` for `으로/로`. A last character outside U+AC00–U+D7A3 uses the vowel form. Normalize either input side of each pair; `의`, `에게`, `도`, `만` append unchanged. Fixture: `{cast:cast.synthetic|은}` resolves to `민은` or `나나는`; `{cast:cast.synthetic|으로}` with `별` resolves to `별로`. No token remains in exported text.

Migration regex is compiled per full name in descending name length and cast ID order. It scans `re.escape(name)` at every occurrence, selects the longest suffix from `이야|이랑|에게|으로|은|는|이|가|을|를|과|와|아|야|로|랑|의|도|만`, and otherwise uses a bare token only when the next code point is end-of-field or a non-Hangul/non-ASCII-letter/digit/underscore delimiter. A name embedded on the left in a longer Hangul word is still replaced only when it is an exact registered full name; record `boundaryReview=true` because Korean spacing is not a reliable word boundary. Reject an occurrence followed by unrecognized Hangul suffix and list it for manual review; never silently leave a targeted name. Preserve the original particle spelling in the token, then render it and compare with the original field bytes; if normalization changes the existing spelling, stop with `M004` and require human resolution. Do not tokenize `extra_json` keys or values in phase 1 (empty allowlist). Do not tokenize `choice_option.response_contract`: it is an authoring note, not one of the listed display fields.

Read-only count on this checkout: `event_line.text` has 162 rows containing the name (173 convertible occurrences: 은 82, 이 64, 에게 10, 의 8, 과 4, 이야 2, 을 1, bare 2); `choice_option.text` has 17 rows (18 occurrences: 이 8, 의 5, 에게 4, 은 1); `event.title/purpose` has 3 distinct rows and 4 occurrences (title 1, purpose 3). `choice.prompt` and `event_callback.when_true/when_false` have zero. The design's 31 option rows count the union of 17 display-text rows and 19 `response_contract` rows (5 overlap); its 8 event rows count 3 title/purpose rows and 5 `extra_json` rows. These authoring fields are outside phase-1 tokenization and retain literal names.

Each review JSONL row uses exactly `{"table":"event_line","pk":"p3.synthetic.line.001","field":"text","offset":0,"name":"새얀","particle":"이","token":"{cast:cast.01|이}","boundaryReview":false,"ambiguity":"subject_or_suffix","original":"새얀이","rendered":"새얀이"}`. Include every `이`, `이야`, and `이랑` occurrence, plus embedded-left-boundary or unrecognized-suffix cases; sort as above. For this seed expect at least 73 ambiguous `이` entries (64 lines, 8 options, 1 title) and 2 `이야` entries; zero `이랑` in listed fields. Human review can classify them without rewriting the source automatically.

## 5 C1 assets (H4)

- Tables per design §3. `asset_revision.rights_status` CHECK private_only|cleared_for_release|blocked|unknown;
  `source_kind` CHECK generated|member_reference|commissioned|procedural|third_party.
- `cast_asset.use` CHECK base|blink|talk|smile|expression_stage|emotion; `affection_stage` CHECK 0,20,40,60,80 or NULL.
- `actor_layout` holds canvas/displaySize/anchor/patches/animation/geometryNotes and `base_asset_id`+`base_revision`.
- Export generates `game/data/<actor>.json` and `game/data/actors.json` from these tables (byte-identical, K1).
- Migration 004 imports: frames from both actor JSONs, scene images, background/audio/Saeyan provenance docs
  (rights_status from `publicReleaseCleared`: false → private_only); sha256/bytes/width/height computed from files.
Exact asset columns: `asset(asset_id TEXT PRIMARY KEY, kind TEXT NOT NULL CHECK(kind IN ('standing','expression','background','voice','audio','ui')), member_id TEXT NULL REFERENCES member, current_revision INTEGER NOT NULL CHECK(current_revision>=1), contains_text INTEGER NOT NULL CHECK(contains_text IN (0,1)))`; `asset_revision(asset_id TEXT NOT NULL REFERENCES asset, revision INTEGER NOT NULL CHECK(revision>=1), path TEXT NOT NULL, sha256 TEXT NOT NULL, bytes INTEGER NOT NULL CHECK(bytes>=0), width INTEGER NULL, height INTEGER NULL, source_kind TEXT NOT NULL CHECK(source_kind IN ('generated','member_reference','commissioned','procedural','third_party')), source_ref TEXT NULL, creator TEXT NULL, generator_json TEXT NOT NULL DEFAULT '{}', license_terms TEXT NULL, rights_status TEXT NOT NULL CHECK(rights_status IN ('private_only','cleared_for_release','blocked','unknown')), derived_from TEXT NULL REFERENCES asset(asset_id), replaced_reason TEXT NULL, created_at TEXT NULL, PRIMARY KEY(asset_id,revision))`. `cast_asset(cast_id TEXT NOT NULL REFERENCES cast, use TEXT NOT NULL CHECK(use IN ('base','blink','talk','smile','expression_stage','emotion')), affection_stage INTEGER NULL CHECK(affection_stage IN (0,20,40,60,80)), emotion_id TEXT NULL, asset_id TEXT NOT NULL REFERENCES asset)` has the slot uniqueness described below. `actor_layout(actor_id TEXT PRIMARY KEY, cast_id TEXT NULL UNIQUE REFERENCES cast, legacy_cast_id TEXT NOT NULL, member_id TEXT NOT NULL REFERENCES member, speaker_id TEXT NOT NULL, base_asset_id TEXT NOT NULL REFERENCES asset, base_revision INTEGER NOT NULL, canvas_json TEXT NOT NULL, display_size_json TEXT NOT NULL, anchor_json TEXT NOT NULL, patches_json TEXT NOT NULL, animation_json TEXT NULL, geometry_notes TEXT NULL, frame_order_json TEXT NOT NULL, frame_assets_json TEXT NOT NULL, key_order_json TEXT NOT NULL, optional_json TEXT NOT NULL)`. JSON columns require `json_valid`; no JSON path may escape `game/`.

Use stable opaque IDs independent of paths: `asset.member.M01.actor.neutral`, `asset.member.M01.actor.blink`, `asset.scene.campus_day`, `asset.audio.quiet_pages`; validate `^asset\\.(member\\.M[0-9]{2}|scene|audio|ui)\\.[a-z0-9_.-]+$` and never rename an ID when a revision changes path. `asset.kind` is `standing|expression|background|voice|audio|ui`; `asset.member_id TEXT NULL REFERENCES member(member_id)` is required for member art and NULL for shared scene/audio/UI. No `member_asset` join table in this phase: the owner is the single `asset.member_id`; a second member using the same file registers a separate asset ID or explicit derived revision. This keeps ownership in one row. Build checks every `cast_asset.asset_id` belongs to the cast's current approved member, except shared UI assets. Migration 004 imports member `M04` for Lua's asset ownership, but `year.json.members` emits only members referenced by exported casts; with only `cast.01` active this preserves current bytes. A swap without a complete new mapping fails instead of silently retaining the old face. `cast_asset` PK is `(cast_id,use,affection_stage,emotion_id)` with normalized sentinel values or a unique expression index so NULLs cannot permit duplicate slots; `asset_revision` PK is `(asset_id,revision)`. The current revision is a positive integer and has a matching revision row. `actor_layout` PK is `actor_id`; its nullable `cast_id` links actors already in the content seed, while `legacy_cast_id` preserves the manifest's `gameCastID` for unbound actors. Its base revision is an integer that references `(base_asset_id,revision)`. Paths are relative to the revision's `path_root`, never absolute or escaping: add column `asset_revision.path_root TEXT NOT NULL CHECK(path_root IN ('game','highlight_storage'))`. `game` resolves to `renpy/phase3-year-runtime/game/`; `highlight_storage` resolves to env `MIYEONSI_HIGHLIGHT_STORAGE`, default `/Users/yuminseog/loom_hq/storage/highlight`. Any asset used by an exported cast/scene/actor must have `path_root='game'` (`ERROR A004: used asset outside game root <asset_id>`). If the highlight storage root does not exist on this machine, skip byte verification for those revisions with `WARN A104: highlight storage unavailable; <n> revisions not verified` (hashes stay pinned); if it exists, A001/A002 apply; a revision's `sha256` is 64 lowercase hex, `bytes` nonnegative integer, dimensions positive integers for PNG/JPEG and NULL for audio/SVG.

Migration 004 reads actor manifests and actors.json as data, preserving each actor's original top-level key order and optional-key presence in `actor_layout.key_order_json` and `actor_layout.optional_json` (both schema columns in §1's table). Store exact ordered frame-key mapping in `actor_layout.frame_order_json`; `patches_json`, `animation_json`, `geometry_notes`, `canvas_json`, `display_size_json`, and `anchor_json` retain JSON values without numeric normalization (Lua's `1.0` stays a float). The exporter constructs ordered dicts in stored key order, substitutes current frame paths and derived identities for bound casts (or stored manifest identities for unbound actors), then writes `json.dumps(..., ensure_ascii=False, indent=2) + '\\n'`. Saeyan keeps `schema`, `version`, `adaptation`, `sourceCommit`, `sourcePortraitSHA256`; Lua keeps `status` and `motionMode` and has no `schema`, `version`, `animation`, or `displayNameKo` in the current file. `actors.json` key order is preserved from its imported order; it is not sorted. Existing actor filenames come from `actors.json` values, not an invented actor-ID conversion.

For each runtime-referenced PNG: read the first 24 bytes, require the 8-byte PNG signature and IHDR at byte 12, unpack width/height as big-endian unsigned 32-bit at bytes 16–23, and reject zero/truncated values. For JPEG: check SOI, iterate markers with their big-endian segment lengths, skip entropy data safely, and take dimensions from a recognized SOF marker (C0–C3, C5–C7, C9–CB, CD–CF); reject malformed/truncated files. For audio or SVG, dimensions are NULL. Stream SHA-256 and byte count over the exact file. Provenance fields map to `source_ref`, `creator`, `generator_json`, `license_terms`; only explicit `publicReleaseCleared: true` yields `cleared_for_release`, false yields `private_only`, absent yields `unknown`, explicit blocks yield `blocked`. The Saeyan manifest's false therefore blocks release. Missing imported files fail migration; do not invent hashes or rights. An asset already named by a path in both actor and provenance sources is one asset with one revision; conflicting hashes fail.

**Identity portraits (H5–H8).** Migration 004 also reads `db/imports/identity-portraits-2026-11-25.json` (repository file, not runtime): add columns `member.identity_ref TEXT NULL UNIQUE` and `member.idol_member_ref TEXT NULL`; insert/complete member rows M01–M16 (`canonical_mbti` = the file's `mbti`, `sort_order` = numeric code − 1, keeping M01's existing row values); `member_name(Mxx,'full','ko',nameKo)` for all 16 (M01's must equal the migrated cast name); `retired_id(member, N01|N02|N03, '2026-11-25', 'loom PR #29 renumbered N01-N03 to M14-M16', M14|M15|M16)`; one `asset` per portrait (`asset_id` from the file, `kind='standing'`, `member_id`, `contains_text=0`, `current_revision=1`) and its `asset_revision` (`path_root='highlight_storage'`, values from `revision`, `generator_json` = canonical `generator`, rights from the file). Re-hash each file when the storage root exists and fail `M004` on mismatch. Do NOT add `cast_asset` rows or change actor layouts for these portraits: the in-game swap belongs to ref-cast, and K1 must hold. `lookMemo` is not imported into any column the runtime or rules read; store it only inside `generator_json` under key `lookMemo` (F14). Cast rows for cast.02–16 are not created by this migration.

**Expression fallback (H8).** Contract for the exporter that will emit expression stages (not exported today): a stage with no `cast_asset(use='expression_stage')` row resolves to the cast's current standing portrait/base frame. Check: for every exported cast, each of stages 0/20/40/60/80 without its own asset emits `WARN A102: expression stage <stage> falls back to base for <cast_id>` (replaces the narrower §7 wording).

Every path in `frames` and `patches.*.mask` and `patches.*.sourceVector` is registered; the unbound Lua frame mapping resides in `actor_layout.frame_assets_json` until `cast.04` is added to content seed, while Saeyan also gets `cast_asset` rows; `scene.image_path` becomes `scene.asset_id`, and `expression_stage.image_key` becomes `expression_stage.asset_id` with the old value mapped to an asset where possible. `actor_layout.base_asset_id` resolves the neutral frame; `cast_asset` holds the frame uses. Preserve `scene.sort_order`, all actor fields, and path spellings. The existing Lua actor lacks `displayNameKo`; K1 requires omitting it until an authorized runtime contract changes the expected file. Record that conflict in NOTES.

## 6 C4 tombstones

`retired_id(id, id_kind, retired_on, reason, replaced_by)`; build fails if any live PK of the listed kinds equals a
retired id. Ending event IDs may not be retired (CHECK via id_kind list + export check).
`retired_id(id TEXT NOT NULL, id_kind TEXT NOT NULL, retired_on TEXT NOT NULL, reason TEXT NOT NULL, replaced_by TEXT NULL, PRIMARY KEY(id_kind,id))` is a Part A seed table; `id_kind` is exactly `event|beat|option|line|cast|member|asset`. Map `member→member.member_id`, `event→event.event_id`, `option→choice_option.option_id`, `line→event_line.line_id`, `cast→cast.cast_id`, `asset→asset.asset_id`; `beat→beat.beat_id` is deferred until event-system adds that table and is checked only then. `retired_id` has PK `(id_kind,id)`, required ISO date `retired_on`, nonblank `reason`, nullable `replaced_by` of the same kind. Reject a live collision with `ERROR C401: retired <kind> ID reused: <id>`. Reject retiring any `event.event_id` referenced by `ending.event_id` or `ruleset.common_close_ending_id` with `ERROR C402: ending event ID cannot be retired: <id>`, even if a replacement is given. Ensure `replaced_by` is live or NULL and does not itself point to a tombstone; reject cycles. A deleted ID that has no tombstone is a migration review failure; compare old and new PK sets during migrations.

## 7 C5 impact, C6 checks, C7 versions

- `yeardb.py impact <ID>`: rows referencing the ID (FK graph from `PRAGMA foreign_key_list`, tokens, provenance,
  agent.db candidates if present); output grouped by category text|asset|structure|rule. Table → category map lives
  in one Python dict; `structure` membership follows runtime-contract's structure-fingerprint list (placeholder until
  received; mark rows `unclassified`).
- New export checks: unused asset (warn), missing file / sha256 mismatch (fail), unresolved token (fail), empty
  expression stage for a cast with any stage (warn), `actor_layout.base_revision` ≠ current revision (warn),
  `--channel release` with any used asset not `cleared_for_release` (fail, H4).
- C7: build checks Python ≥ 3.12 and SQLite ≥ 3.45 (json functions, partial indexes); values stated in db/README.md.
CLI grammar: `yeardb.py impact ID [--agent-db PATH] [--json]`; `yeardb.py export [--year PATH] [--channel development|test|release]`; `yeardb.py check [--year PATH] [--channel development|test|release]`; `build` also accepts `--seed-dir PATH`. `--channel` is an explicit CLI argument, default `development`, never inferred from an environment variable or game state. `export` writes year and actor files only after every gate passes; `check` compares their bytes without writing. Both print warnings to stderr as `WARN <code>: <message>\\n` sorted by code and ID, then the existing year success line and one `OK: seed export is byte-identical to <actor-path>\\n` per actor file and actors.json in lexical path order. Warnings exit 0; any failure prints exactly `ERROR <code>: <message>\\n` to stderr and exits 1; no success lines on failure. Existing `FAIL:` output on legacy drift is retained until this command's implementation deliberately changes that branch; record this conflict in NOTES.

Codes: `S001` version mismatch (exact text §2); `T001` unresolved token (§4); `A001` missing asset file `<asset_id>: <path>`; `A002` SHA-256 mismatch `<asset_id>: expected <hex>, got <hex>`; `A003` used asset rights not cleared for release `<asset_id>: <rights_status>`; `A101` unused asset `<asset_id>`; `A102` empty expression stage `<cast_id> at <stage>`; `A103` layout base revision stale `<cast_id>: layout <base_revision>, current <current_revision>`; `V001` Python <3.12 `Python 3.12+ required; found <major.minor.micro>`; `V002` SQLite <3.45 `SQLite 3.45+ required; found <major.minor.patch>`; `I001` unknown ID `<ID>`. Reuse `ERROR C401/C402` from §6. Version checks run before opening seed; use `sys.version_info` and `sqlite3.sqlite_version_info`, not Ren'Py's Python.

Impact algorithm: (1) build the content DB and locate the ID in all PK and known token positions; reject zero matches with I001; (2) breadth-first traverse reverse foreign keys obtained from `PRAGMA foreign_key_list` for every Part A table, with composite keys respected and a visited `(table,PK)` set; (3) add token uses by parsing only §4 fields and assets by `asset_id`, `derived_from`, scene, layout, cast mappings, and provenance; (4) open the ingest default agent.db read-only if it exists, or the explicit `--agent-db` path when supplied, and match candidate slots by exact cast/event/option IDs, never treating it as content authority; (5) classify by one central dict: text=`member_name,cast_name_override,event_line,choice_option,choice,event,event_callback,speaker` for text columns; asset=`asset,asset_revision,cast_asset,actor_layout,scene,expression_stage`; rule=`rule_pole_affection,mbti_affinity,ruleset,effect,condition`; structure=`cast,route,route_milestone,calendar_entry,calendar_slot,event_prerequisite,event_cast_binding,boundary,boundary_route,ending` only after runtime-contract supplies its exact fingerprint list. Until then those rows are `unclassified`; mixed tables classify by matched column, with structure pending. (5b) for a cast or member ID, also search the resolved names (all kinds) literally in non-tokenized authoring text (`choice_option.response_contract`, string values of every `extra_json`) and report them as category `note` with `via=literal:<field>`. Print groups in order `text,note,asset,structure,rule,unclassified`, omitting empty groups; within each group sort `table,canonical-PK`: `<category>\\t<table>\\t<canonical JSON PK>\\t<via>\\n`. JSON mode emits one canonical object per row with keys `category,table,pk,via`, same order. `via` is `self|fk:<column>|token:<field>|asset:<column>|agent:candidate_id`. A missing default agent.db yields no queue rows; an explicitly supplied missing path is an error.

## 8 R1, R2, R4 (after ingest lands)

- R1 `agentq.py review stale [--packets DIR]`: approved candidates whose run's persona/voice/prompt/model/effort
  differ from the current registry; optionally write fresh packets.
- R2 `agentq.py review revert ID`: restore the previous approved (now superseded) candidate of the slot; seed rows
  replaced via provenance only; `review_log` action `revert` (schema change).
- R4: for template events (when they exist) approval writes the line only; score comes from the rule table at
  export. Legacy events unchanged.
R1 CLI: `agentq.py review stale [--packets DIR]` loads only currently `approved` candidates. Resolve current persona and machine voice profile paths from the same registry selection rules as `INGEST_SPEC.md` §3, hash their bytes, hash `db/prompts/heroine_reaction.v1.md`, and read `execution.host/provider/model/effort`. Compare each field to its `agent_run` receipt columns (`persona_id/version/sha256`, `voice_profile_id/version/sha256`, `prompt_template_id/sha256`, `host/provider/model/effort`); no model family alias counts as equality. Print `ID\\tEVENT\\tBEAT\\tOPTION\\tCAST\\tREASONS\\n` then rows sorted by candidate ID; `REASONS` is a comma-joined ordered subset `persona,voice,prompt,host,provider,model,effort`. Missing/ambiguous registry records are `ERROR R101: current registry unresolved for <cast_id>` and exit 1; do not mark a row current. `--packets DIR` invokes the existing packet builder for each stale slot at the smallest nonnegative sample index with no successful cache row for the new input hash, and writes `DIR/<candidate_id>/packet.json` and `prompt.md` using its exact v1 format. If a slot lacks an eligible current event/choice, report `ERROR R102: cannot rebuild packet for candidate <ID>` and write nothing (stage all first). The tool never launches agents. An empty result prints only the header; success exit 0.

R2 CLI: `agentq.py review revert ID [--write-seed]` means ID is the currently approved candidate of a slot and its immediately preceding superseded approval is the target. Select that predecessor by the latest `review_log` `supersede` action for ID's slot, not by numeric candidate ID; refuse missing history with `ERROR R201: no previous approved candidate for <ID>`. Revalidate target effective voice and recompute its `rule_delta` from the current rule table; require a non-NULL rule score equal to the stored approved score, including the predefined trap swap, else `ERROR R202: previous candidate rule or voice is no longer valid: <ID>`. Never accept `agent_delta` as a substitute. Without `--write-seed`, print `REVERT_PREVIEW <current_id> -> <previous_id>\\n` plus `SEED_PREVIEW <canonical JSON object>\\n` per affected row and do not mutate queue or seed. With it, require the same seed-authority gate, lock, provenance verification, staging, check, rollback, and queue-last commit as ingest §7; replace only rows whose provenance currently names ID, preserve unrelated authored rows, set current to `superseded`, target to `approved`, set target `approved_delta` to the recomputed rule delta, and append `review_log(action='revert',candidate_id=<current_id>,note='restore <previous_id>')`. Add `revert` to the review_log action CHECK in `agent_schema.sql`; append-only triggers remain. Print `REVERTED <current_id> -> <previous_id>\\n`. A second revert of the same ID is `ERROR R203: candidate is not the current approval: <ID>`; exit 1. Crash recovery follows ingest §7.

R4 is an interface contract only: when event-system supplies a typed template-event marker, option/beat IDs, and a rule table, `seedwrite` writes only the response `event_line` plus its provenance for template candidates. It writes no `effect` row and no agent or approved delta to content seed. The template exporter computes the affection effect from the current rule table using option, cast, beat, pre-choice state, predefined `heroine_trap`, and emotion ordering; it fails on absent rule data. Legacy non-template events retain ingest §7's current effect row behavior. No guessed template marker in `extra_json` and no approval route for an agent score. Test R4 only with a synthetic adapter once the event-system schema exists; before then assert the change-management code leaves legacy seed mapping unchanged and has no template branch.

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
Use a temporary copy of all present `db/seed/*.jsonl`, the runtime actor files, and a temporary `agent.db`; never run `export` against the read-only checkout. Assert exact stdout/stderr, exit status, and SHA-256 of tracked-file copies. Synthetic content fixture for focused tests: `member M01`, `cast.01`, approved assignment `(cast.01,0,M01,approved)`, `member_name(M01,full,ko,"민")`, `speaker.synthetic` linked to `actor.synthetic`, `event_id=ev.synthetic`, `choice_id=ev.synthetic.choice`, options `ev.synthetic.choice.a|b|c`, line `line.synthetic.1` text `"{cast:cast.01|은} 간다."`, a 1×1 PNG `game/images/synthetic.png` with registered SHA-256, and an actor layout with frame `neutral`. Any other fixture text is `Synthetic A/B/C`; it is not game content.

1. Version: remove `seed_meta.jsonl` from a temp copy; `build` exits 1 and stderr is `ERROR S001: seed format 1, schema expects 5; run db/tools/migrate.py\\n`. Run `migrate.py --check` and expect M001; run normally and expect `MIGRATED 1 -> 5 steps=001,002,003,004\\n`; second run is `NOOP seed_format_version=5\\n` with identical seed/report bytes.
2. Golden migration: capture SHA-256 of `year.json`, `saeyan_actor.json`, `lua_actor.json`, and `actors.json`; run all four migrations on a temp copy; `check` returns 0 and regenerated bytes equal each captured file. Keep the nine current three-option exceptions and `pending_rule_exceptions.json` bytes equal.
3. Token table: with full names `민` (ㄴ), `나나` (no final), `별` (ㄹ), test both written forms of all eight pairs: 은/는, 이/가, 을/를, 과/와, 아/야, 이야/야, 이랑/랑, plus 으로/로 (eight pairs total). Expected with `민`: 은, 이, 을, 과, 아, 이야, 이랑, 으로; with `나나`: 는, 가, 를, 와, 야, 야, 랑, 로; with `별`: consonant forms except `로`. Test unchanged `의/에게/도/만`, `full/short/nick` lookup and override, non-Hangul final `A는`, malformed/missing token T001, and no literal token in export.
4. Swap: add `member M02` with full `ko="나나"`, a new member-owned neutral PNG, and assignment seq 1 approved. Expect `casts[0].name="나나"`, `canonicalMemberID="M02"`, `speakers.speaker.synthetic.name="나나"`, synthetic actor `displayNameKo="나나"`, line `"나나는 간다."`, and new neutral frame path. Keep cast ID and role MBTI equal. Omit its art mapping and expect build failure, not old art.
5. Override: `cast_name_override(cast.01,full,ko,"별")` beats M02's `나나`; line is `"별은 간다."`, cast/speaker/actor names are `별`, canonical member remains M02.
6. Review report: input `"새얀이, 새얀이야, 새얀이랑."` produces three rows at original offsets 0, 5, 11 with ambiguity `subject_or_suffix`; verify the report includes every ambiguous match and its rendered text equals original. A name attached to the preceding Korean word sets `boundaryReview=true`.
7. Tombstones: `retired_id(event,"ev.synthetic",...)` with a live event fails C401. Retiring an ending's event fails C402 even when `replaced_by` is supplied. A non-ending removed option ID with tombstone passes; reusing it later fails C401.
8. Impact: `impact cast.01` prints the member-name dependent line as `text` and cast asset as `asset`; `impact asset.member.M01.actor.neutral` prints its revision, cast use, and layout; `impact ev.synthetic` prints event lines and option rows via FK and the event structure rows as `unclassified` until the fingerprint list lands. Assert tab headerless row grammar and lexical order, and `--json` equivalence.
9. Checks: remove the PNG → A001; change one byte → A002; set its rights `private_only` and export `--channel release` → A003; same asset in development/test passes; add unreferenced asset → A101 warning; malformed cast token → T001; remove stage 40 for a cast with stage 0 → A102 warning.
10. Layout: set `actor_layout.base_revision=1`, `asset.current_revision=2`; expect `WARN A103: layout base revision stale cast.01: layout 1, current 2\\n` and exit 0.
11. Queue: make one approved synthetic candidate with matching current hashes and one with old persona SHA; R1 prints only the latter with reason `persona` and `--packets` writes only its packet. Approve A, supersede with B, then `revert B --write-seed`: A becomes approved, B superseded, provenance names A, exact authored rows remain byte-identical, one `revert` log is appended, and `review verify` passes. A changed rule or failed voice returns R202 and changes no bytes. A second `revert B` returns R203. R4's future synthetic template case must write one response line/provenance and zero affection effect rows, then compute the swapped rule score during export.

12. Portraits: after migration 004 on the real seed copy, 16 members M01–M16 with identity refs, 16 `full` names
    (M14 미루, M15 단아, M16 모아), 3 member tombstones, 16 standing assets in `highlight_storage`, zero new `cast_asset`
    rows, and K1 byte identity. With `MIYEONSI_HIGHLIGHT_STORAGE` pointing to an empty temp dir: `WARN A104`, exit 0.
    With one portrait byte changed in a temp copy of the storage root: migration fails `M004`, seed bytes unchanged.
    Creating a member row `N01` afterwards fails `C401`.
13. A004: map a `highlight_storage` asset into `cast_asset` of an exported cast → export fails A004.

## 10 Out of scope

Runtime token rendering, save fingerprint split, castIdentity change (runtime-contract); choice per beat (M1, event-system
designs, applied later); RunState round trip (M5); voice staleness (voice-rules); `docs/DECISIONS.md`.

## 11 Review changes by the db-schema session (2026-11-25)

- Status header rewritten (the TODO marker replacement had damaged it).
- Added H5–H8 (identity portraits from loom PR #29): §1 import file, member `identity_ref`/`idol_member_ref`, `member`
  tombstone kind with N01–N03 → M14–M16, portrait assets in `highlight_storage`, no `cast_asset` wiring (ref-cast owns
  the in-game swap), `lookMemo` kept out of rule/runtime columns (F14).
- Asset `path_root` (`game`/`highlight_storage`), A004 for used assets outside the game root, A104 when the storage root
  is absent on this machine.
- A102 rewritten to the H8 fallback contract (every exported cast, every missing stage).
- Impact: literal-name search in non-tokenized authoring notes, category `note` (Codex NOTES: response_contract and
  extra_json keep literal names).
- Accepted from Codex NOTES without change: Lua actor keeps its current key set (no `displayNameKo`) under K1;
  `asset.member_id` instead of a `member_asset` join table; background/audio rights `unknown`; legacy `FAIL:` drift
  line kept; Python 3.12+ / SQLite 3.45+.
- Still open: runtime-contract structure-fingerprint list (C5 `structure`), event-system M1 and template marker (R4),
  ingest implementation (R1/R2 depend on it), human review of the 73 `이` + 2 `이야` token cases.

## 12 Implementation review (db-schema session, 2026-11-25)

Implemented by Grok 4.6 xhigh (loom-agent run f846cb32, 52 min). The HQ grok profile has no shell, so nothing was run
by the implementer. The reviewer ran everything and fixed:
- `yeardb/assets.check_tombstones` selected `col AS id` but read `r[col]` → KeyError `'event_id'`; every migration
  rolled back (M003). One-line fix.
- `impact` classified ID/FK matches on mixed tables (event, choice, choice_option, event_line, event_callback, speaker)
  as `text`; now `unclassified` per §7 "classify by matched column"; token hits stay `text`. Test 8 adjusted to that rule.
- 2026-11-30 (generation frame PR 6, DB-10 / F153): the structure-fingerprint list landed as
  `db/tools/yeardb/export_paths.py` (`EXPORT_PATHS` x `save_contract.FIELD_CLASSES`). ID/FK matches now take the
  matched column's class (`structure`, `text`, `note`, `production-only`) instead of `unclassified`; agent queue rows
  stay `unclassified`. Test 8 adjusted.
- `review revert --write-seed` printed the seed-authority warning before R201–R203 checks; now only after validation.
- Particle rule clarified: a lone `야` means the vocative pair 아/야; the copula must be written `이야` (it is ambiguous
  otherwise after a name swap). The current seed's two copula cases are already `이야`. Test 3 adjusted.
- Migration tests now start from a frozen version-1 seed `db/tests/fixtures/seed_v1/` (copied from 82eab82), because the
  live seed is migrated in this change.
Results: 59 tests pass; real-seed `migrate.py` 1→5 then NOOP; `yeardb.py check` byte-identical for year.json and the three
actor JSON files; `local_verify.sh` passes. Expected warnings: 16 unused identity portraits (in-game wiring is ref-cast's),
1 unused audio asset, 5 A102 expression fallbacks for cast.01. `db/migrations/003_review.jsonl` lists 76 `이`/`이야`
replacements for human review (one with `boundaryReview=true`).

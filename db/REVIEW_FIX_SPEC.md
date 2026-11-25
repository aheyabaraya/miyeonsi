# Architecture-review fixes DB-04, DB-05, DB-07, DB-12 — implementation specification (skeleton)

Status: SKELETON (2026-11-25). Skeleton by the db-schema session; Codex (Sol, `gpt-6-sol`, medium) fills every
`TODO(codex)`; the db-schema session reviews (§6 wins over earlier sections); Grok 4.6 (xhigh) implements; the
db-schema session runs and reviews.

Source: independent review by Codex Sol (high), 2026-11-25, findings DB-04, DB-05, DB-07, DB-12. The Founder chose to
fix these four in PR 5. DB-01, DB-02, DB-03, DB-06, DB-08, DB-09, DB-10 stay out of scope (§5).

Read first: this file, db/INGEST_SPEC.md (§3 bundle, §5 packet, §6 ingest, §12–14), db/F23_TRAP_SPEC.md (rule delta
and traps), db/F20_VARIANT_SPEC.md (L001–L003 naming), db/schema.sql, db/agent_schema.sql, db/tools/yeardb/*,
db/tools/migrate.py, db/tools/agentq/*, db/tests/*.

## 0 Rules

- K1 stays: `year.json` and the three actor JSON files are byte-identical before and after this change. No seed rows
  change. The seed format stays 12 unless §2 proves a seed change is required (then say so in NOTES, do not add one).
- The approved score is always the current rule score (R4). Nothing here adds a path that approves an agent score.
- Python 3 stdlib only, no network, no runtime (`renpy/**`) changes, tests start from the frozen v1 fixture where a
  migration is involved.
- Error-code namespaces stay distinct (see db/README.md). New codes must not reuse an existing number in any namespace.

## 1 DB-12 Byte comparison is really byte comparison

Problem: `yeardb/cli.py:cmd_check` and `migrate.py:_year_and_actor_hashes` compare `read_text()` strings. Universal
newline reading turns CRLF into LF, so a file whose bytes differ can pass K1.

Change: render the export to UTF-8 bytes and compare with `read_bytes()` of the target. Hashes are computed over the
same bytes. Diff output on failure keeps its current text form.

TODO(codex): exact functions to change, the shared helper (name, module, signature), failure message and code for each
path (keep existing `_compare_fail` / M004 codes), and how a BOM or trailing-newline difference is reported.

## 2 DB-07 NULL holes in content CHECKs and the emotion asset key

Problem: in `condition`, `CHECK (kind <> 'endingReason' OR text_value IN (...))` and
`CHECK (kind <> 'bondAtLeast' OR int_value BETWEEN 0 AND 100)` pass when the value is NULL (a NULL CHECK result is
accepted). `cast_asset.emotion_id` uses `''` as a sentinel and has no link to `emotion`, so any string is accepted.

Change:
- Tighten both `condition` CHECKs with `IS NOT NULL`.
- Audit every other CHECK in `db/schema.sql` and `db/agent_schema.sql` for the same NULL hole and list each one found
  with the fix (or why NULL is intended).
- `cast_asset`: `use = 'emotion'` ⇔ `emotion_id <> ''`, and a non-empty `emotion_id` must exist in `emotion`. Prefer a
  schema-level guard; if SQLite cannot express it with the sentinel, add a build check with a new code.

TODO(codex): exact DDL text for each changed CHECK; the full NULL-hole audit table (table, CHECK, hole, fix);
the cast_asset guard (trigger vs build check, exact SQL or algorithm, code and message); confirm by reading
`db/seed/condition.jsonl` and `db/seed/cast_asset.jsonl` that current rows pass (report counts); whether
`db/schema.sql` line 1 version or `SEED_FORMAT_CURRENT` must change (expected: no, because the seed shape does not
change — justify).

## 3 DB-04 The scene packet carries the beat tag, location and option intent

Problem: `agentq/packet.py` sets `situationTag` to null and `location` to all-null, and the options omit `intent_id`,
although `template_beat.situation_tag_id`, `template_beat.location_id` and `choice_option.intent_id` exist. The
agent lacks context for traps, and changing these values does not change `input_hash`, so stale cached runs are reused.

Change:
- `situationTag` = the beat's `situation_tag_id` (null when the beat has none).
- `location` = `{id, origin, sourcePage}` from the beat's location (null fields when none). TODO(codex): which
  columns/tables supply `origin` and `sourcePage`; if none exist, keep them null and say so.
- Each option gains `intentID` (null when the option has no intent).
- The packet gains the registry provenance that defines those IDs (from `registry_import`: registry name, commit,
  sha256) so a registry update changes `input_hash`.
- Bump `packetSchemaVersion` 1 → 2. The packet object still allows no additional keys; update INGEST_SPEC §5 text and
  the synthetic example accordingly.
- `check_packet_against_content` and ingest verification must accept v2 and refuse v1 packets with a clear code
  (no queued v1 runs exist; agent runs so far: 0).

TODO(codex): exact packet v2 field list in order with types; the registry provenance shape; where in packet.py each
value is read (SQL); the refusal code/message for v1; prompt-template impact (`db/prompts/heroine_reaction.v3.md`
placeholders — does the template need a v4 or does it embed the packet JSON unchanged?); the updated synthetic
example JSON; input_hash change demonstrated by a test.

## 4 DB-05 Approval recomputes the rule score

Problem: `review approve` copies `rule_delta` stored at ingest time into `approved_delta`. If the trap table, a
relation-quality default, or another rule input changes after ingest, the candidate is approved with an old score.
`review stale` does not look at rule inputs. The schema CHECK `approved_delta = rule_delta` only compares stored
values.

Change:
- At `review approve` (with or without `--write-seed`), recompute the rule delta and trap ID for each selected
  candidate with the same rule function ingest uses, against the current seed. If either differs from the stored
  value, refuse the whole approval with a new review code and print each changed candidate (stored vs current).
  Nothing is written to agent.db or the seed in that case.
- The emotion-tag check (`tag_status`) is recomputed the same way; a tag that is no longer allowed also refuses.
- `review stale` also lists candidates whose stored rule delta / trap differs from the current rule result, with a
  distinct reason label.
- No agent.db schema change unless unavoidable. If storing a rule-input hash is required, say why in NOTES and specify
  the `user_version` 3 → 4 upgrade (I-code path) instead of silently adding a column.

TODO(codex): how approve obtains the same rule function and `state` that ingest used (read `__init__._ctx_from_args`,
`contracts.resolve_rule`, `ingest.py`); the new code number and exact message; exact `review stale` output line for the
new reason; interaction with `review revert` and `review verify`; whether the recompute needs `content.db` (build
cost) or reads the seed directly.

## 5 Out of scope

DB-01 beat link for body lines, DB-02 format-5 export, DB-03 template-event seed write (waits for the event-system
marker), DB-06 crash recovery between seed write and queue commit, DB-08 migration verification for format changes,
DB-09 play-mirror vs save v6, DB-10 impact × FIELD_CLASSES. They are listed in the PR 5 body as remaining work.

## 6 Tests (minimum)

TODO(codex): concrete tests with synthetic fixture data, one file per fix or one `test_review_fixes.py`:
- DB-12: a CRLF copy of year.json (and of one actor JSON) fails `check` and fails migration verification.
- DB-07: each tightened CHECK rejects NULL; `cast_asset` rejects `use='emotion'` with `''`, a non-emotion use with a
  non-empty emotion, and an unknown emotion; the live seed still builds.
- DB-04: packet v2 contains the tag, location and intents; changing a beat's `situation_tag_id` or an option's
  `intent_id`, or the registry sha256, changes `input_hash`; a v1 packet is refused at ingest.
- DB-05: ingest a candidate, change the trap value in the fixture seed, approve → refused with the new code, nothing
  written; `review stale` lists it with the new reason; unchanged rules approve as before.
- Full suite still passes; `yeardb.py check` still byte-identical; `migrate.py` still NOOP on the live seed.

## 7 Files

Expected: db/tools/yeardb/cli.py, db/tools/migrate.py, db/schema.sql (and agent_schema.sql only if the audit finds a
hole there), db/tools/yeardb/core.py (if a build check is added), db/tools/agentq/{packet.py, ingest.py, review.py,
contracts.py as needed}, db/prompts/* (only if §3 requires), db/INGEST_SPEC.md §5 text, db/README.md (codes),
docs/DB_ARCHITECTURE.md (codes table), new tests under db/tests/.
TODO(codex): confirm or correct this list.

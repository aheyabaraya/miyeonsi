# DB-08 Migrations that intentionally change exported game files — implementation specification

Status: REVIEWED skeleton (2026-11-27, db-schema session). Codex Sol (`gpt-6-sol`) implements; Codex Luna runs the
Python checks; the db-schema session reviews. Source: architecture review finding DB-08 (2026-11-25).

## 0 Why

`db/tools/migrate.py` finishes every run by exporting the migrated seed and requiring `year.json` and the three actor
JSON files to be byte-identical to the live runtime files (M004). That is right for shape-only migrations, but a
migration that is meant to change game output (for example the coming F16 multi-beat restructure) can never pass it:
the runtime files can only be regenerated from the migrated seed, after the migration. The check also ignores the
format-5 files (`story.json`, `text.ko.json`, `annual-bundle.json`, `story.notes.json`) that `yeardb.py check`
already compares.

## 1 Rules

- Default stays strict: a migration that does not declare an output change must leave every generated file
  byte-identical (same file set as `yeardb.py check`, development channel).
- A migration module may declare `OUTPUT_CHANGE = True`. Then the run does not compare against the live runtime files;
  it still builds, runs `check_rules`, and generates every export file (generation errors still roll back with M004 /
  M003 as today). The developer then runs `python3 db/tools/yeardb.py export` and commits the regenerated runtime files
  in the same PR; `yeardb.py check` and `scripts/local_verify.sh` enforce byte identity from then on.
- Seed format, migration chain, rollback, lock, NOOP behaviour and exit codes are unchanged. No new error codes.
- Python 3 stdlib only, no `renpy/**` changes, synthetic fixture text only.

## 2 Implementation

1. Move the generated-file computation used by `yeardb/cli.py:_generated(args)` into a function callable without
   argparse, e.g. `yeardb.cli.generated_files(seed_dir, runtime_root, year_path, channel='development')` returning
   `({Path: text}, warnings)`. `_generated(args)` calls it. No behaviour change for `export` / `check`.
2. `migrate.py`: replace `_year_and_actor_hashes(seed_dir, runtime_root, year_path)` with
   `_export_hashes(seed_dir, runtime_root, year_path, compare)`. It calls `generated_files(...)`. When `compare` is true,
   each file must satisfy `paths.same_bytes(dest, text)`; on the first mismatch raise
   `CliError('M004', f'phase-1 export differs: {dest.name}')` (files in sorted path order; same message shape as today).
   Return `{'exportSHA256': {<path relative to runtime_root, posix>: sha256}}` plus the existing `yearSHA256` key and the
   per-actor keys (keep those keys and values exactly as today so old report rows stay comparable).
3. In `run_migrate`, `output_change = any(getattr(mod, 'OUTPUT_CHANGE', False) is True for the pending modules)`.
   Call `_export_hashes(new_dir, runtime_root, year_path, compare=not output_change)`.
4. Report rows (`db/migrations/report.jsonl`): add `"outputChange": true|false` to every row of the run, and
   `"check": "output-changed"` instead of `"passed"` when `output_change` is true.
5. Stdout on success with `output_change`: after the existing success lines, print exactly
   `OUTPUT_CHANGED run: python3 db/tools/yeardb.py export\n`. Nothing else changes in stdout/stderr for normal runs.
6. `--check` mode (check_only) is unchanged.

## 3 Tests (one new file `db/tests/test_migration_output.py`, start from the frozen v1 fixture via change_fixture)

- Normal chain v1 → current: still passes against `fixtures/phase1_runtime`; report rows have `outputChange: false`.
- A temporary migrations dir = the real migrations plus a synthetic `013_synthetic_output.py` (`FROM_VERSION` =
  current, `TO_VERSION` = current + 1, patch `SEED_FORMAT_CURRENT` and the schema version line for the test only) that
  changes one `event_line.text` to synthetic text:
  - without `OUTPUT_CHANGE`: exit 1, `ERROR M004: phase-1 export differs: year.json`, seed bytes unchanged;
  - with `OUTPUT_CHANGE = True`: exit 0, stdout ends with the `OUTPUT_CHANGED` line, seed written at the new version,
    report row `outputChange: true`, `check: output-changed`, runtime files untouched (hashes before == after).
- A format-5 file mismatch (when the fixture seed is format-5 ready; otherwise assert year/actor only and say so) is
  caught by the default path.
If patching the schema version for the synthetic step is not possible cleanly, monkeypatch `yeardb.SEED_FORMAT_CURRENT`
and say so in the report.

## 4 Docs (implementer)

`db/README.md` migration section: the `OUTPUT_CHANGE` flag, what the developer must do after it (export, commit
runtime files, regenerate `db/tests/fixtures/phase1_runtime/` only if the v1 chain output changes, say so in the PR).
The reviewer updates `docs/DB_ARCHITECTURE.md`, the design book and the production map.

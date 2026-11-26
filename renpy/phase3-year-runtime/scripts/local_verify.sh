#!/usr/bin/env bash
# Verify the current PR12 worktree without building/uploading a release or editing saves.
# Usage: bash scripts/local_verify.sh [--lint] [--launch]
# Optional: RENPY_SDK=/path/to/renpy-8.5.3-sdk bash scripts/local_verify.sh --lint --launch
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LINT=0
LAUNCH=0
for arg in "$@"; do
  case "$arg" in
    --lint) LINT=1 ;;
    --launch) LINT=1; LAUNCH=1 ;;
    -h|--help)
      echo "Usage: bash scripts/local_verify.sh [--lint] [--launch]"
      echo "  default   : check generated data and run Python regression tests"
      echo "  --lint    : also run Ren'Py SDK lint (RENPY_SDK is required)"
      echo "  --launch  : after lint, launch the game in Ren'Py for manual QA"
      exit 0 ;;
    *) echo "Unknown option: $arg" >&2; exit 2 ;;
  esac
done
cd "$ROOT"
echo "== Miyeonsi PR12 local verification =="
echo "Runtime directory: $ROOT"
if command -v git >/dev/null 2>&1; then
  git -C "$ROOT" rev-parse --short HEAD || true
fi
echo "[1] Verify deterministic authored year and annual module (no rewrite)"
# Content authority is db/seed (2026-11-25). compile_year.py is retired from checks:
# the SHA-locked draft no longer reproduces year.json once the seed is edited (PR 8).
python3 ../../db/tools/yeardb.py check   # db/seed -> SQLite -> year.json must be byte-identical
python3 scripts/build_annual_module.py --check
python3 ../../db/tests/test_format5_export.py
echo "[2] Python: presenter and existing annual / module contracts"
python3 tests/phase3/test_presentation.py
python3 tests/phase3/test_year_paths.py
python3 tests/phase3/test_annual_continuity.py
python3 tests/phase7/test_all_event_modules.py
python3 tests/phase7/test_approved_player_paths.py
echo "[3] Python: PR12 UI source contract"
python3 tests/phase8/test_pr12_ui_contract.py
python3 tests/phase8/test_casanova_eye.py
python3 tests/phase8/test_name_colors.py
echo "[3b] Save contract: compatibility data, release gate, old-save fixtures, text-patch build"
python3 scripts/save_compat.py check
python3 tests/phase9/test_save_contract.py
python3 tests/phase9/test_event_flow.py
python3 tests/phase9/test_speech_tiers.py
python3 tests/phase9/test_format5.py
python3 tests/phase9/test_scene_fill_flow.py
python3 tests/phase9/test_event_merge.py
if [[ "$LINT" == 1 ]]; then
  : "${RENPY_SDK:?Set RENPY_SDK to an extracted RenPy 8.5.3 SDK directory}"
  if [[ ! -x "$RENPY_SDK/renpy.sh" ]]; then
    echo "Ren'Py launcher not executable: $RENPY_SDK/renpy.sh" >&2
    exit 3
  fi
  echo "[4] Ren'Py native lint"
  "$RENPY_SDK/renpy.sh" "$ROOT" lint --error-code
fi
if [[ "$LAUNCH" == 1 ]]; then
  echo "[5] Starting the native Ren'Py window; perform manual screen and save QA."
  "$RENPY_SDK/renpy.sh" "$ROOT"
fi
echo "== Automated commands completed; native click-through and OS package QA must be recorded separately. =="
if command -v git >/dev/null 2>&1; then
  echo "Working tree after checks (review test-generated evidence; never blindly discard):"
  git -C "$ROOT" status --short || true
fi

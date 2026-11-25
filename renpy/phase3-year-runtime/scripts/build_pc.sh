#!/usr/bin/env bash
# Private cloud build only. No upload, signing, publication or store submission.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
: "${RENPY_SDK:?Set RENPY_SDK to the verified scoped RenPy 8.5.3 SDK directory}"
python3 "$ROOT/../../db/tools/yeardb.py" export   # db/seed is the content authority; compile_year.py is retired
python3 "$ROOT/scripts/build_annual_module.py"
python3 "$ROOT/tests/phase3/test_presentation.py"
python3 "$ROOT/tests/phase3/test_year_paths.py"
python3 "$ROOT/tests/phase3/test_annual_continuity.py"
python3 "$ROOT/tests/phase7/test_all_event_modules.py"
python3 "$ROOT/tests/phase7/test_approved_player_paths.py"
python3 "$ROOT/tests/phase8/test_pr12_ui_contract.py"
python3 "$ROOT/tests/phase8/test_casanova_eye.py"
"$RENPY_SDK/renpy.sh" "$ROOT" lint --error-code
(cd "$RENPY_SDK" && ./renpy.sh launcher distribute "$ROOT" --destination "$ROOT/dist" --package win --package mac --package linux --no-update)

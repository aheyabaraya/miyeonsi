#!/usr/bin/env bash
# Pre-merge check: one command, one PASS/FAIL table. Arguments go to `python3 -m db.tools.verify` (see its --help).
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
exec python3 -m db.tools.verify "$@"

#!/usr/bin/env bash
set -euo pipefail
repo_root="$(cd "$(dirname "$0")/../.." && pwd)"
site_root="$repo_root/tools/collab-site"
tmp_root="$(mktemp -d)"
deployed=0
cleanup() {
  result=$?
  if (( result != 0 && deployed == 1 )); then
    (cd "$tmp_root" && vercel rollback --yes) || true
  fi
  rm -rf "$tmp_root"
  exit "$result"
}
trap cleanup EXIT
cd "$repo_root"
# Manuscript review gate queue from the developer's local agent.db (candidates with an automatic review).
python3 db/tools/agentq.py gate export --out "$tmp_root/review-queue.json"
python3 -m db.tools.collab site --out "$tmp_root/site" --review-queue "$tmp_root/review-queue.json"
python3 -m db.tools.collab guard --dir "$tmp_root/site"
cd "$tmp_root/site"
if [[ -d "$site_root/.vercel-link/.vercel" ]]; then
  cp -R "$site_root/.vercel-link/.vercel" .vercel
else
  vercel link --yes --project miyeonsi-collab
fi
# Check the public production alias: per-deployment URLs sit behind Vercel's account login (302),
# and the CLI prints a JSON report on stdout rather than a bare URL.
url="${COLLAB_PROD_URL:-https://miyeonsi-collab.vercel.app}"
vercel deploy --prod --yes > "$tmp_root/deploy.log" 2>&1
deployed=1
sleep 3
for path in / /data/site.json; do
  code="$(curl -sS -o /dev/null -w '%{http_code}' "$url$path")"
  [[ "$code" == 200 ]]
done
for path in /py/check.py /game/index.html /api/propose; do
  code="$(curl -sS -o /dev/null -w '%{http_code}' "$url$path")"
  [[ "$code" == 404 ]]
done
deployed=0
printf '%s\n' "$url"

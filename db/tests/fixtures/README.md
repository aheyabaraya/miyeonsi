# Test fixtures

`seed_v1/` is the version-1 content seed exactly as committed at 82eab82 (before migrations 001–004). Migration tests
start from it so they do not depend on the state of the live `db/seed/`. Do not edit it; a new seed format gets its
own migration, not a fixture change.

`phase1_runtime/` holds the phase-1 runtime files that the v1 seed must export to after migrations 001–012: `year.json`,
the three actor JSON files and the three provenance docs, copied byte-for-byte from main at de8be73. Migration tests
compare against these (see `change_fixture._frozen_phase1_runtime`), so content PRs that change the live game files do
not break them. Do not edit; regenerate only when a migration intentionally changes the phase-1 output, and say so in
the PR. The live seed is still checked against the live game files by `yeardb.py check` and `scripts/local_verify.sh`.


`agentq_canned/line-graph-runs.json` (line graph PR, 2026-11-29) names, for each event the graph ran live, the first
candidate ID of the queue the recordings were made against and the model run of each step. The review and reading packets
carry candidate IDs and the manuscript, so `test_line_graph.RecordedRuns` replays the runs from a copy of the repository
seed and manuscript and a queue that starts at that ID. When the manuscript, the seed, a rule or a prompt changes (a
promotion from the site, for one), a recording is stale and the test skips; record again with
`python3.14 -m db.tools.agentq.graph run --event <id> --record db/tests/fixtures/agentq_canned`.

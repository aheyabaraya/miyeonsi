# Test fixtures

`seed_v1/` is the version-1 content seed exactly as committed at 82eab82 (before migrations 001–004). Migration tests
start from it so they do not depend on the state of the live `db/seed/`. Do not edit it; a new seed format gets its
own migration, not a fixture change.

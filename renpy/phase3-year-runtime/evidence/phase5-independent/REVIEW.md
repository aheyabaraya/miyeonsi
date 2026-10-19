# Independent modular narrative contract review

2026-10-18. Verdict: PASS for the implemented private-development core scope; native engine, input, rendering, and OS packaging are separately reviewed.

## Verified directly
- `python tests/phase5/independent_graph_probes.py "$PWD"`: 14 probes, covering both configured personality paths, both player choices, reconvergence callbacks, duplicate/conflicting commands, save mismatch, eight invalid graph cases, and stale commands from an abandoned equal-revision branch.
- `python tests/phase5/independent_cast_probes.py`: a compiled synthetic two-cast fixture, both ENFP, different canonical identities; per-character overrides change branch and voice, typed effects update only the bound cast, state snapshots roundtrip. This is not a second shipped annual route.
- `python tests/phase5/independent_annual_probes.py`: fresh legal legacy and migrated annual paths each execute 716 commands and produce identical 619-line transcripts, relationship/calendar/completion/ending states. The real migrated activity applies +5 exactly once, returns to agenda, and checkpoints/replay validate. Old-contract gallery records are archived unchanged when the ending is re-earned; current replay works and repeat unlock is idempotent.
- Implementer's `test_modular_graph.py`: independently rerun, 25 tests passed.

Evidence: graph-probes.json, cast-probes.json, annual-probes.json (includes reviewed source hashes), annual-probes.log.

## Findings resolved
1. Isolated review slice did not prove annual integration: normal loader now migrates real activity p3.saeyan.a01 and uses normal calendar return.
2. Graph guidance could miss multi-choice rewards: graph choices are included in a conservative upper bound.
3. Stable ID map typos and kind mismatches: now rejected.
4. Old profile could permanently block re-earned gallery content: incompatible old record is archived, current earned record replaces it.

## Honest boundaries
One actual activity migrated; remaining 50 annual events use the existing compiler. Graph templates, profile values, character overrides and bindings are separate from central execution. New characters still need canonical/cast/speaker/asset registries, starting-state entries, authored content and event bindings; an MBTI label alone does not author a route. New parameter vocabulary requires a schema extension. Explicit graph endings and cycles fail closed pending their adapters/contracts. Production MBTI axis, October comparator and ending policy remain pending. Earlier development save slots are incompatible and preserved, not automatically migrated. No blocking core issue remains in this reviewed scope.

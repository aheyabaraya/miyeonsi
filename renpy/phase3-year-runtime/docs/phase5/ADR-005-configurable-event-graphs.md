# ADR-005: reusable explicit event graphs over the existing reducer

Status: accepted for private development implementation, 2026-10-18. Production narrative/ending rules remain pending.

## Context
Existing events are compiled into linear opening, one choice, response and reconvergence. The user requested node connections whose direction responds to reusable MBTI-style configuration, with independent character identity and maintainable role separation.

## Decision
Keep the existing calendar, typed effect/condition system, transaction reducer and immutable state. Add an explicit DAG compiler and pure JSON loader, resolve author-configured personality parameters separately from identity/voice overrides, and feed normalized nodes into the same reducer. Automatic branch nodes read state/config and settle without a separate reward-bearing transaction. Branch order is explicit priority with a mandatory fallback.

Migrate one real optional annual event with its old stable IDs. Preserve the remaining annual source and its legacy adapter. Expose two sample configurations through an isolated playable review entry, with no claim of multiple completed annual routes. MBTI labels are fictional authoring parameters, not psychological truth.

## Alternatives rejected
- Duplicating the whole annual script for each MBTI: high drift and maintenance cost.
- Only changing affection scores: does not satisfy linked narrative direction.
- Replacing the entire reducer: needless save and transaction risk.
- Runtime Python expressions in content: unsafe and untestable contract.
- Silently remapping development saves: changes semantics without proven migration.

## Consequences
Full configuration enters the catalog fingerprint. Old private saves are rejected without deletion. Same-build checkpoints remain supported. One actual annual event is migrated, not all 51. Explicit graph ending events are blocked until a graph-aware replay adapter exists. Graphs are acyclic in v1; loops need separately designed occurrence and termination semantics.

## Evidence
See MODULAR_NARRATIVE_ARCHITECTURE.ko.md and ../../evidence/phase5/. Four full annual paths have exact command/transcript/state equivalence except the intentional fingerprint boundary. Native verification is reported independently.

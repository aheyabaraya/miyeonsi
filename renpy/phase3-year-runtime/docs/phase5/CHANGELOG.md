# Phase 5 — 2026-10-18

- Added engine-independent personality resolver, explicit event DAG compiler and JSON catalog loader.
- Added editable annual character config and deterministic annual module generator.
- Migrated p3.saeyan.a01 to template binding; original default words, IDs, effects, costs and calendar continuation preserved.
- Added two-configuration development review scene with branch/reconvergence and downstream choice callback.
- Added structural/config validation and private save fingerprint compatibility boundary.
- Added 25 module tests and 11 normal-annual integration tests, plus unchanged annual regression suite.
- Remaining: 50 legacy annual events; graph-ending replay adapter; all-character authoring; production MBTI/gate/ending approvals; Steam release readiness. Native/GitHub results are recorded by the integration reports, not inferred here.

- Fixed prior-contract gallery records blocking re-earned endings: archive old records without deletion and expose the newly earned compatible replay.

## Mouth presentation correction — 2026-10-18

- Replaced the 0.43-second binary metronome with deterministic, uneven short reveal-time mouth gestures and longer rests (17 openings over a 12.11-second authored schedule; less than 20% open exposure). This remains stylized text-reveal animation, not speech/phoneme/audio lip sync.
- Composed blink over the current mouth pose independently; blinking no longer forces the mouth closed. Facial image pixels are unchanged by this code change.
- Retained `slow_done`, `end`, and `interact_done` release behavior and added tests for those signals, repeated releases, noninteractive playback, idle, reduced motion, and simultaneous blink/talk.
- Presentation unit tests: 24 PASS. Native actual-dialogue reveal, skip, idle, and video visual review are separate integration checks; code-only tests do not establish natural appearance.
- Existing open-mouth raster still limits amplitude and facial realism. A generated restrained near-closed, no-visible-teeth mouth candidate is now routed through the original mouth-only crop/mask. Originals are preserved; full-frame generated drift is excluded. Native closeup visual review remains the acceptance boundary. No story, reducer, save, or progression data changes.

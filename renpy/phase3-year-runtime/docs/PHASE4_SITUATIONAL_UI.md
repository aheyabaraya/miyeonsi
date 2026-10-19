# Situational presentation pass · 2026-10-17

Implementation follows the user’s instruction to apply the approved situation-specific references. Shared proposed theme: pearl / neutral ink / cool iris. These are implementation defaults for review, not a claim of separately approved final palette.

## Runtime integration
- Title: one substantial owned Saeyan portrait with preserved native idle facial animation, luminous empty-space layout, restrained vertical navigation.
- Dialogue: close-up framing and compact lower text band; shared speaker identity rail with an explicit `>` + 말하는 중 marker. Only speakers already encountered in the current event appear. Voice-only roles never borrow another member’s face.
- Choices: wider safe portrait area on the left and narrow right-side choices, expanding text, scrolling, ordinal shortcuts, keyboard focus arrow and a short activation guard. The reducer’s existing captured-command revision/token logic remains authoritative.
- Activities: environment stays visible with a compact right-side scrollable activity list.
- Two-shot/ensemble: pure reusable composition model handles two or three visible owned actors. The annual story currently enables only Saeyan. Any Lua two-shot test is a clearly labelled presentation fixture, not a second route or new canonical dialogue.
- Casual: existing authored scene keys determine environment. No cafe or new story location is invented.

The existing 1600×900 virtual canvas is retained so existing utility screens and save/menu actions stay compatible; Ren’Py performs window scaling/letterboxing. This deliberately does not rewrite the project to a new 1920×1080 coordinate system.

## Boundaries
`game/p4_composition.py` returns a read-only view model. `game/situational.rpy` derives it from saved source state. No new RunState fields or progression effects. Core, story, compiled data, actor motion and save adapter remain byte-identical to restored 0.5.0. Existing schema/content/rules/cast/build compatibility keys are retained; UI-only display change does not activate production rules. Native old-save compatibility is unverified until executable tests run.

The bright contemporary campus is original generated art and a presentation replacement for the existing campus_day key, not a new location fact. Original background is preserved. See PHASE4_BACKGROUND_PROVENANCE.txt. Private development only; public release remains pending. Reference screenshots, characters, logos and audio are not included.

## Evidence at this checkpoint
- Restored 0.5.0 source SHA256 bc0cf8adc79942eb3a8215ae7a9bb209499fd2252c6307a5394150e86a1044e7, 44,225,114 bytes.
- Baseline Python: 22 presentation tests + 11 annual tests passed.
- New pure composition and preservation checks: 6 tests passed.
- Native lint, screenshots, keyboard/controller flows, real facial-motion recording, save/load/rollback and resized rendering: pending executable runtime authorization/availability. No synthetic screenshot is represented as native runtime evidence.

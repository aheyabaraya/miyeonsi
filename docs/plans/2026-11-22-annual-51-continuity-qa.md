# PR #11 · 51-event annual continuity QA

## Verified from source data on 2026-11-22

- Read `year.json`, the versioned Q2/Q3 authoring overlay, the Phase3 source draft, and `annual-bundle.json` from PR #10.
- 51 annual events, 14 calendar dates, 101 choices; unique event IDs and 51 source event bindings.
- All examined `choiceMade` references resolve to a real choice ID; no out-of-policy affection effects were found.
- Q1 `lake (+5)`, `library (-5)`, `later (0)`; for each path the Q2 enabled options are `sound (+5)`, `one (0)`, `all (-5)`. This is **9 locally permitted combinations**, not evidence that all paths across the 51 events were exhaustively tested.
- Q3 includes distinct `lake/library/later` conditional memory lines and an additional `sound_role` line.
- Only Q2 choice data and Q3 dialogue lines differ substantively from the frozen Phase3 draft, aside from generated display order.
- Independent connector-side JSON/condition audit completed; it was **not a Python or Ren'Py runtime execution**.

## Added regression tests

`tests/phase3/test_annual_continuity.py`:
1. Verify 51 events, 101 choices, 14 days, unique IDs, bundle bindings, and referenced choices.
2. Advance real reducer `RunState` (not fabricated states) for all Q1 × Q2 9 paths, verify Q2 enabled rows and Q3 conditional memories.
3. Advance legal full-year happy, hidden, bad, and early-close paths to the terminal event.

Run commands from `renpy/phase3-year-runtime`:

```bash
python3 scripts/compile_year.py --check
python3 scripts/build_annual_module.py --check
python3 tests/phase3/test_annual_continuity.py
python3 tests/phase3/test_year_paths.py
python3 tests/phase7/test_all_event_modules.py
python3 tests/phase7/test_approved_player_paths.py
```

## Outstanding

- **NOT RUN in this connected GitHub environment:** the new Python test file and Ren'Py GUI end-to-end clicks. No GitHub Actions runs or enabled workflow were found. Source-level inspection is not a substitute for these executions.
- Manual checks: setup → Q1 lake/library/later → Q2→Q3 → October gate → ending screen, save/quit/reload, scene art/timing and actual reading feel.
- Not an exhaustive enumeration of all possible 51-event histories or a final narrative-quality approval. The next producer-side PR #12 should start with UX/story review using real captured play evidence.

Do not change approved ending rules, release settings, or user saves as part of this QA.

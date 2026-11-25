# Local handoff · PR12 PC UI and annual prototype

**Date:** 2026-11-23  · **Project:** `aheyabaraya/miyeonsi` (private) · **Base:** PR #12 `ui/pr12-campus-vn-redesign`  
**Target:** Mac developer environment + Ren'Py **8.5.3** SDK; PC-first/Steam eventual target; no external release.

## 0. What is actually committed?

PR12 branch includes the PR10 Q1–Q3 year changes, PR11 regression suite, the revised `game/screens.rpy`, `tests/phase8/test_pr12_ui_contract.py`, and this handoff/script.

The separately generated **four PNG mock screenshots and HTML mock preview shown in chat are not actual Ren'Py screenshots and are not committed in the GitHub PR12 branch**. Use this design spec and the native game for acceptance. The repository already contains authored character/background and motion assets. No Ren'Py SDK or user save files are checked in.

## 1. Fetch without disturbing your existing local branches

Run from the **existing local miyeonsi repository root** (where `README.md` and `renpy/` exist):

```bash
git status --short
git fetch origin
git worktree add -b dev/pr12-local ../miyeonsi-pr12-local origin/ui/pr12-campus-vn-redesign
cd ../miyeonsi-pr12-local
git log -1 --oneline
git status --short
```

This makes a **new local worktree and branch** without merging or overwriting your main/local work. If `dev/pr12-local` or `../miyeonsi-pr12-local` already exists, use a new suffix; don't force it.

If you do not have the repository yet, clone with your authorized private-repo account first:

```bash
git clone git@github.com:aheyabaraya/miyeonsi.git
cd miyeonsi
git fetch origin
git worktree add -b dev/pr12-local ../miyeonsi-pr12-local origin/ui/pr12-campus-vn-redesign
cd ../miyeonsi-pr12-local
```

**Update 2026-11-24:** PR10–12 were merged into `main` on 2026-11-23 (`ddde144`); test `main` directly. The original note follows. **Do not test `main` expecting PR12.** At the audit moment, #10/#11/#12 are all open and unmerged. Their stacked base branches are #11→#10, #12→#11.

## 2. Automated sanity checks (no SDK needed)

```bash
cd renpy/phase3-year-runtime
bash scripts/local_verify.sh
```

Runs generator **`--check` only**, then existing annual/presentation tests, PR11 51-event continuity test, approved-profile tests and PR12 UI source-contract test. It stops on failure. Some existing tests can refresh `evidence/` records. Run `git status --short` after testing and review any differences; don't discard unrelated files automatically.

If a generated file is stale, you can intentionally rebuild *within your separate local worktree*:

```bash
python3 scripts/compile_year.py
python3 scripts/build_annual_module.py
git diff -- game/data/year.json game/data/narrative/annual-bundle.json docs/TRANSFORMATION_MANIFEST.json
bash scripts/local_verify.sh
```

Review the diff before any commit; don't hand-edit `year.json`, rewrite the frozen source draft, or edit existing user saves. A generated mismatch is a **FAIL until reconciled**, not a reason to skip the test.

## 3. Ren'Py 8.5.3 SDK lint and actual game window (Mac)

Extract the SDK independently; it's not in this repository. Set the path to **your actual extracted SDK directory** (the one containing executable `renpy.sh`):

```bash
export RENPY_SDK="/absolute/path/to/renpy-8.5.3-sdk"
bash scripts/local_verify.sh --lint
bash scripts/local_verify.sh --launch
```

`--lint` runs all Python checks then `"$RENPY_SDK/renpy.sh" "$PWD" lint --error-code`. `--launch` runs the same checks and lint, then opens the Ren'Py project. If commands fail or `renpy.sh` is not executable, record the full error; correct the path/permission rather than guessing success.

For official standalone Windows/macOS/Linux archives **only after passing local UI QA**, `scripts/build_pc.sh` is a separate packaging command. It builds but doesn't install, sign, upload or publish to Steam. It may regenerate tracked content before checks. Do not run it as the first validation step.

## 4. Actual screen-by-screen manual QA

Write down **OS, SDK version, commit SHA, actions, expected/observed, PASS/FAIL**, and attach *real Ren'Py screenshots* (1600×900 and a smaller supported window). Use a fresh test save path/slots and back up any previous saves before overwriting.

| ID | Action in the live game | Pass condition |
|---|---|---|
| UI-01 | Title screen → Start, Continue, Load, Settings, Quit | Labels, click targets, focus and sprite don't overlap; disabled Continue works |
| UI-02 | Set name, select MBTI (including corner entries), start year | Text not clipped; selected identity persists to story; developer QA folded by default |
| UI-03 | Run Q1 `p3.saeyan.meet` via lake/library/later on separate new runs | Correct selectable actions and visible response; no double-affection on repeated input |
| UI-04 | Continue to Q2 `p3.saeyan.project` | Only prior-choice legal options are enabled; locked items cannot be clicked or keyboard-selected |
| UI-05 | Reach Q3 `p3.saeyan.showing` | Lake/library/later memory lines agree with earlier selections; sound-role memory only when earned |
| UI-06 | Immediately save after a choice, quit, load/continue | Exact run/line/affection retained; replay doesn't re-award +5, no stale toast |
| UI-07 | Toggle text speed, auto/skip, history, high contrast, reduced motion; keyboard arrows, Tab, Enter, Space and 1–9 | All stay operable, readable, and preserve run state |
| UI-08 | Complete one legal calendar-to-ending path and open the ending screen | No blocked mandatory event; ending readable; internal numeric formula not printed in result UI |
| UI-09 | Review each menu/choice panel at full and smaller window sizes | Characters, date, dialogue, choices and action buttons remain visible |
| UI-10 | Return to title, load save, check gallery/replay and settings persistence | Correct view/slot; no cross-run mutation |

Q1/Q2 positive/negative values are `+5/0/-5`, central reducer rules. The accepted October candidate gate is `affection >=80`; hidden/happy ending conditions remain in `docs/DECISIONS.md`. **Do not alter these to make a UI test pass.**

## 5. What to do with failures

- **Data/generator failure**: record exact assertion, input/output hash, any `git diff`; fix in PR10 source/overlay or follow-up PR, not an arbitrary runtime edit.
- **Branch/ending failure**: record legal choice IDs and date; update the test/branch PR as needed after investigating the existing rule contract.
- **UI/Lint/render failure**: capture a real screenshot + relevant traceback, fix `game/screens.rpy` or related styling in PR12, rerun checks.
- **Native platform failure**: log SDK path/version and OS; avoid claiming Windows compatibility from a Mac run.

## 6. Next development after PR12 review

[Current PR10–15 roadmap](../plans/2026-11-23-pc-vn-roadmap.md) → #13 representative 10–20 minute Saeyan vertical slice (genuine art, emotion, sound, branches), #14 PC binary/compatibility verification, #15 external playtest and Steam demo **planning**. No immediate live AI/subjective grading or browser port.

## 7. Copy this evidence block into a PR comment

```text
branch / git HEAD:
OS / CPU:
Ren'Py SDK version and exact folder:
Python version:
command:
result: PASS | FAIL | BLOCKED | NOT_RUN
screens: title / setup / say / choices / save / ending
tested paths: Q1 lake / library / later; Q2; Q3; October; ending
observed:
evidence screenshots/logs:
remaining blockers:
```

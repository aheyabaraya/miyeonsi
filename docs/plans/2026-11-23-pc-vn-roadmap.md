# Miyeonsi · PC-first prototype roadmap (PR #10–#15)

Domain: game delivery / UI / QA  
Type: active plan, **not an approval of new game rules**  
Last reconciled: 2026-11-24 (merge status only; PR10–12 merged 2026-11-23)  
Primary decisions: [DECISIONS](../DECISIONS.md), [Steam/Ren'Py architecture](../ARCHITECTURE.md), [requirements](../specs/REQUIREMENTS.md)

## Confirmed direction

- Platform: **PC first**, Ren'Py runtime stays, Steam is the eventual **goal**, not a completed integration or release.
- Use [Cupid](https://cupid.archerlab.dev/), [The Freak Circus](https://garula.itch.io/the-freak-circus), and [Dating Killmulator](https://coolom-games.itch.io/datingkillmulator) **only as UX/layout references**. Do not copy artwork, copyrighted layout artwork, or assets. Also use Adventures With Anxiety! and Butterfly Soup as secondary reading and choice-meaning references.
- One-heroine vertical slice first: Saeyan's existing 51 **real authored year events** are the story source. The 51 shell placeholder questions are development tools, not player content.
- Primary baseline target: 1600×900 PC; full-screen and smaller-window QA is required. Current confirmed work is *not* a verified Windows binary.
- No new AI free-text input, AI MBTI grader, 16-route hub, Steamworks integration, or full web release in PR #12–#15. These can be separate future proposals after player testing.
- `year.json` remains the runtime compiled catalog. Source baseline and versioned Q2/Q3 overlay remain upstream; do not directly hand-edit the generated file and lose changes on rebuilding.

## Dependencies and deliverables

| PR | Scope | Acceptance gate / intended evidence | Current status on 2026-11-23 |
|---|---|---|---|
| [#10](https://github.com/aheyabaraya/miyeonsi/pull/10) | Q1–Q3 story memory, conditional options, deterministic source overlay | Run compiler, module, Python tests and fresh/native save-resume checks; no branch regression | Merged to `main` 2026-11-23 (`ddde144`) |
| [#11](https://github.com/aheyabaraya/miyeonsi/pull/11) | 51-event continuity and legal-ending test harness | Execute Python tests and verify legal Q1×Q2 paths, endings, and saved state; log failures | Merged 2026-11-23 (`14794c7`) |
| [#12](https://github.com/aheyabaraya/miyeonsi/pull/12) | PC title, say, choice, setup, pause, ending UI redesign | Static UI checks + Ren'Py lint + true 1600×900 screenshots + full keyboard/mouse/save walkthrough | Merged 2026-11-23 (`5028772`); native GUI walkthrough still not recorded |
| #13 (planned) | 10–20 minute **representative playable vertical slice** with Saeyan/narrative beats | Play through coherent beginning/decision/consequence scene with genuine character, background, expression, motion, music, and test-user feedback | NOT STARTED |
| #14 (planned) | **PC build and compatibility QA** — prioritize Windows Steam target, also validate available Mac build | Platform-specific launch, windowing, font, save/resume, assets, archive integrity and re-launch evidence; no Steam publish | NOT STARTED |
| #15 (planned) | External playtesting, narrative/UI iteration, Steam demo release **planning** | Qualitative playtest notes, prioritized fixes, rights/credit checklist and explicit future release decision | NOT STARTED |

**Stacked PR heads (as of 2026-11-23, before merge):** `main` ← `year/three-question-playable` (#10) ← `test/annual-51-continuity` (#11) ← `ui/pr12-campus-vn-redesign` (#12). Testing #12 locally must use the #12 head. Do **not** merge PR12 to `main` before predecessor integration and verification.

## Immediate actions in order

> 2026-11-24: PR10–12 are already on `main`, so steps 1 and 5 below no longer need a separate PR12 worktree or merge order. Steps 2–4 (run checks, open the real UI, fix in place) still apply on `main`.


1. Use [PR12 local handoff](../handoff/2026-11-23-pr12-local-handoff.md) to fetch the actual PR12 head into a **separate local worktree**.
2. Run `scripts/local_verify.sh` and Ren'Py 8.5.3 SDK lint, capture command output, and distinguish PASS/FAIL/BLOCKED.
3. Open the actual game UI and inspect menu, name/MBTI, Q1–Q3 (all three Q1 prefixes), choices, settings, save/load and terminal screens. Capture real screenshots, not the PR12 illustrative mockups.
4. Fix any failures and layout overlap **in PR12**. Re-run the full affected checks. Preserve `docs/DECISIONS.md` and original authored source.
5. After #10/#11/#12 are reviewed and merged in order, begin #13 on the verified baseline.

## Out-of-scope / risk notes

- The test files committed in PR11/12 were authored via the GitHub connector; a successful Python execution in the present connected chat environment **has not been demonstrated**. This plan and static inspection are not a PASS result.
- Phase4/Phase8 legacy fixed-source-hash comparisons have recorded older unrelated failures. If encountered, record the exact path/hash and compare against prior baseline; do not update hash fixtures reflexively.
- `game/options.rpy` continues using a **private development** version and build label. Do not market the current candidate as production-ready.
- Treat copyright, CG asset rights, external SDK executables, saved-game user data, and signing credentials separately from source/UX acceptance.

Reference: [PR12 visual spec](../design/PR12_UI_SPEC.md), [local runnable checks](../../renpy/phase3-year-runtime/scripts/local_verify.sh), [current runtime source](../../renpy/phase3-year-runtime/game/screens.rpy).

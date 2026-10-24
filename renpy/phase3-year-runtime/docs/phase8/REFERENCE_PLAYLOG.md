# Reference playtest: Our Life: Beginnings & Always 1.7.1

Date: 2026-10-18. Cloud desktop only. Official free Linux-compatible PC build from https://gbpatch.itch.io/our-life . Archive approximately 793 MB, ZIP CRC checked before extraction. Official content unmodified; launch executable bits restored. Native executable actually launched and interacted with, not browser screenshots or source-only analysis.

## Coverage and boundaries
Three play/review segments, 11:23–11:40 UTC (20:23–20:40 Korea). First-run tutorial, default fictional character setup, opening narration, four distinct three-option choice screens, first displayed character, configuration, history, manual and automatic save UI, reload and Continue. Brief review pauses between segments. Not a complete route, ending, adult romance scene, performance benchmark or sustained animation/audio assessment. Runtime audio-device warnings mean sound quality is not verified.

## CP1: 11:23–11:28 UTC
- Opened Config and New File. Separate text and auto speeds; seen-text skip and stop-after-choice defaults; animation toggle and outline thickness visible.
- First-run tutorial describes time periods and event vignettes separately; interest and comfort are different values. These are tutorial explanations, not verified long-term route behavior.
- Several minutes of front-loaded tutorial precede story. Our improvement: concise contextual help, with extended tutorial optional.
- Screens: 01-config.png, 02-time-moments.png, 03-relationship-tutorial.png.

## CP2: 11:28–11:34 UTC
- Used default fictional character setup, read opening, selected outgoing response at first three-option choice.
- Auto clicked at choice did not pick an option across observations separated by more than eight seconds. After manual selection, narration advanced automatically.
- Seen-only Skip advanced to next unread line then remained there across observations.
- History opened near newest completed entries, included selected response in a distinct box, and omitted current unadvanced narration. Closing returned to story.
- Lowered text speed and visibly observed partial-letter reveal; restored defaults. Config has no live speed preview. Proposal to add preview is our improvement, not a claimed reference feature.
- Screens: 04-character-setup.png, 05-history.png, 06-first-choice.png, 07-choice-history.png.

## CP3: 11:34–11:40 UTC
- Saved second unresolved choice to manual page1 slot1. Advanced past it to a different choice. Loaded slot1, accepted in-game load confirmation, and verified original second choice returned.
- Selected a different response after reload; both tested responses rejoined same next narration and choice. No claim about hidden variables or later outcomes.
- AUTO page displayed screenshots, fictional character name and timestamp; successive tested choice points appeared automatically. Manual page stayed separate.
- Reached first displayed adult character; fade-in visibly observed. Face remains above dialogue box. Continuous lip-sync, breathing and audio not established.
- Saved this scene to manual slot2, returned to title via confirmation, clicked Continue, and verified same scene returned.
- Screens: 08-manual-save.png, 09-autosave-page.png, 10-choice-restored.png, 11-character-scene.png, 12-continue-restored.png.

## Prioritized transfer to our game
1. Normal player setup separate from QA overrides; short optional/contextual help. Acceptance: fresh player starts without encountering debug state controls.
2. Speed controls give immediate preview/feedback. Acceptance: slow/fast settings demonstrably change preview; closing settings preserves story location.
3. History opens newest entries and distinguishes player choices. Acceptance: open after long dialogue, latest entry visible; choice readable; close does not advance story.
4. Expose separate automatic saves with trustworthy time/context. Acceptance: actual autosave can be selected and restored; manual save remains intact; errors are visible.
5. Save at choice boundaries with deterministic restoration. Acceptance: reload restores unresolved options and relevant story state without duplicate effects.
6. Preserve graph branching and reconvergence. MBTI config influences authored conditions/expressions, while relationship, event and history state stay separate. Reference tutorial supports conceptual separation; our exact architecture remains our design.
7. Preserve approved AAA/photoreal art direction. This title is an interaction reference, not replacement art guidance. No reference images, dialogue or binaries should be copied into our game repository.

## Evidence
PNG files are in evidence/ alongside this report. Captures are short research evidence only, not production assets. Game left running at latest saved scene for inspection; desktop released to own-game QA worker at 11:40 UTC.

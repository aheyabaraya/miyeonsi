# Phase 8 independent GUI acceptance

2026-10-18, 11:43–11:59 UTC (20:43–20:59 Korea). Actual cloud Linux desktop. App 0.6.1-private-development, Ren'Py 8.5.3.26051504. Source runtime launched with isolated HOME through runp8.sh, ordinary graphical display; no dummy video driver, no game-state injection, no code edits by tester. Corrected title source relaunched after implementation freeze at 11:44:47 UTC.

## Result
Representative native GUI acceptance passed after one observed title-layout defect was fixed and retested. This is not full release certification or a complete route playthrough.

## GUI-01: player setup and help
- Normal start showed name and MBTI configuration; advanced development controls were collapsed rather than mixed into normal choices.
- Optional reading help opened, closed and reopened successfully. Controls and safe-skip explanation were readable.
- Started default fictional player and entered first day's story through day hub.
- Evidence: 02-normal-setup.png, 03-reading-help.png.

## GUI-02: reading controls and preview
- Opened story pause menu, then settings. Separate text speed and auto timing controls were visible.
- Actual displayed speed was 34 characters/second, auto wait approximately 4.5 seconds per 50 characters. No claim of testing 36.
- Preview visibly revealed a partial line then completed it. Exited preview and settings; original first story narration was unchanged, not advanced.
- Evidence: 04-speed-preview.png.

## GUI-03: history and choices
- Read opening through first two-option choice, selected the response about a pause signal. Relationship feedback appeared.
- Opened history: latest dialogue visible near bottom; selected response distinguished with player-choice label.
- Evidence: 05-latest-choice-history.png.

## GUI-04: manual save/load
- Saved unresolved first choice to manual slot 1; selected an option and advanced.
- Loading slot showed contextual information and confirmation. Cancelled load, returned to same post-choice narration.
- Reopened load, confirmed, and verified original unresolved two-option choice returned.
- Automatic category displayed three named slots, all empty in this fresh normal session because relevant completion boundaries had not been reached.
- Evidence: 06-manual-choice-restored.png.
- Manual automatic-save/Lua completion restoration was NOT covered here. Separate implementation-worker native automated regression must be reported as automated, not attributed to this GUI session.

## GUI-05: found, fixed and retested title defect
- First title screen footer actions overlapped development disclaimer. Reported to implementation worker before continuing.
- Worker corrected layout; tester exited and relaunched runtime. Footer clean and separately readable.
- Evidence: 01-title-footer-overlap.png before; 07-title-fixed-default.png after.

## GUI-06: actual window/fullscreen acceptance
Window dimensions measured from live native window inventory, not resized screenshot files.
- Initial actual client viewport: 1180×812.
- Fullscreen: 1364×1024, aspect-ratio letterboxing; title readable, no footer overlap.
- Returned through in-game Window setting: actual window 1262×710.
- Used visible desktop window menu Resize, changed to 958×538. Title and settings readable, controls visible; settings Return successfully clicked at this size.
- Resized again using same OS control to exact 1280×720. Title and settings clean; opened settings and returned successfully.
- Exact 960×540 was not measured; the smaller verified viewport was 958×538.
- Evidence: 08-fullscreen-1364x1024.png, 09-settings-958x538.png, 10-title-958x538.png, 11-title-1280x720.png, 12-settings-1280x720.png.

## Limits and follow-on acceptance
- Linux source runtime GUI tested. Windows and macOS packages not executed in this session; packaged Linux smoke belongs to separate regression report.
- No full annual route, Lua completion, every MBTI permutation, long-save migration, audio quality, performance benchmark or prolonged motion/lip-sync review.
- Small-window title/settings tested, not every screen at every size.
- Development labels and QA entry points remain visible intentionally; ordinary setup separation is improved, but this remains a private development build.
- No reference artwork, dialogue or binaries added to game. Approved AAA/photoreal direction preserved.

## Reference traceability
Our Life: Beginnings & Always 1.7.1 official free Linux-compatible PC build, https://gbpatch.itch.io/our-life . Three genuinely played reference checkpoints CP1–CP3 documented separately in REFERENCE_PLAYLOG.md. CP1 informed optional help/setup; CP2 informed history and reading feedback; CP3 informed save/load acceptance. Live preview is our proposed improvement, not a feature claimed in that reference.

Five representative own-game screenshots (02,04,06,09,11) are bundled in gui/ alongside this report. The full12-image research capture set was retained separately by the tester. Finished at fixed title, window1280×720; save slot1 preserved.

# Phase7 native verification / app 0.6.0

## Scope
Official Ren'Py 8.5.3.26051504 on isolated cloud Linux, software rendering and SDL dummy display. Automated native engine input and actual game screenshots, not human play acceptance or a browser recreation. PC and Mac distributables are separate 0.6.0 development candidates; generating a package does not prove execution on that OS.

## Results
- Annual native suite: 18/18 passed. Full happy, romance100 bad, early close, ten restart checkpoints, hidden and decline conditions, rollback, save isolation and actual first earned-gallery replay.
- Integrated UI suite: 15/15 passed. Both routes, initial saves before first dialogue, Lua try/wait/approved runs through four encounters on three dates, cross-event callbacks, mid-dialogue save/load, long Korean text, keyboard/mouse release gating, review isolation and reduced-motion callbacks.
- Final app-label/UI snapshot: 7/7 passed. Exact packaged Linux results and byte-match proof are in `evidence/phase7-native/packaged-summary.json` and `verification.json`.
- Lint clean; statistics count scripted dialogue blocks, not data-driven narrative lines.

## Fixed issue
The first calendar checkpoint could restore a null run state because initialization happened in a resumed screen statement. `renpy.retain_after_load()` now preserves the initialized state. Real native Lua→Saeyan and Saeyan→Lua save loads before the first dialogue verify route, fingerprint and exact state. Slot labels show route/date. Lua slice completion does not unlock Saeyan endings; gallery is scoped accordingly.

## Provenance and limits
Annual suite used frozen final core/data, followed by display-only route/date labels, Lua gallery scope and app version updates. `verification.json` lists exact source differences. Final packaged smoke verifies current runtime bytes with test files injected only into a disposable extraction; delivered ZIPs are unchanged. An initial packaged invocation omitted a shared test helper and was rerun with the complete fixture set; this is recorded separately.

Native old Phase6 save preservation was checked using an actual engine-produced slot, not a fabricated JSON. Old content fingerprints are intentionally incompatible; slots are retained. Save schema/domain version labels remain distinct from app0.6.

Physical window resize is BLOCKED by the dummy display (both requested dimensions still report1600×900). Windows/macOS execution, hardware rendering/audio, Steam integration, release rights and manual full-game acceptance remain untested. Mouth motion is the accepted minimal reveal/stop/idle animation, not phoneme lip sync. No new annual story is claimed for every MBTI configuration.

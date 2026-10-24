# Phase8 verification

## Automated native engine
20 distinct relevant cases have final passing results across recorded runs: normal/advanced setup, help/preview purity, latest-history controls, Lua completion automatic-save cross-route cancel/restore, route selection/defaults/cancel, both Lua choice paths, choice/save/rollback, held input release, long Korean, reduced motion, keyboard/overwrite/load/quit cancel, title, full annual happy path, route rollback, earned-gallery replay, actual Phase7 compatible saves and artificial corrupt-save preservation. Exact case records and source snapshots are in `evidence/phase8/verification.json`.

The exact final PC package passed12 distinct Linux native cases (the10-case package suite plus compatible-previous-build and corrupt-save cases; the keyboard case was rerun with isolated initial preferences). Native test scripts were added only to a disposable extraction. Original deliverable ZIPs remain unchanged;58 packaged runtime files match final source bytes. Mac package ZIP was validated, not executed on macOS.

Independent review additionally passed7 source probes and5 native cases on final title-adjusted source. See `evidence/phase8-independent/INDEPENDENT_REVIEW.json`. Pure regression: all-event16, Lua9, presentation24 passed. Lint is clean.

## Save expectations
App0.6.1 and app0.6.0 have identical content fingerprints, narrative versions and save namespace. Actual Phase7 engine-generated initial saves for both routes load into the Phase8 packaged executable with exact state. Original save bytes are unchanged. The test uses the original isolated HOME as a same-device upgrade, retaining normal Ren'Py save trust rather than bypassing it.

Future schema, invalid cast mapping, missing node and corrupt-byte fixtures are rejected with active state/profile/slot bytes preserved. These artificial fixtures are separate from the actual compatible historical saves.

## Corrections and source provenance
Early diagnostic attempts exposed test setup assumptions as well as real UI defects. They are recorded in verification.json; a failed attempt is not relabeled as a pass. The annual path snapshot differs from final source only in title-menu spacing. The final packaged/independent tests include that correction. Only screens.rpy and options.rpy changed among existing game files, with reading_ux.rpy added. Core, adapter script, narrative data, actor assets and accepted motion are byte-identical to Phase7.

## Actual desktop and remaining limits
Actual cloud Linux desktop interaction verified normal setup, optional help, speed preview, history and manual choice save/load. Title footer overlap was reproduced and fixed, then verified after relaunch. Window-manager controls produced958×538 and exact1280×720 windows; fullscreen1364×1024 and return to window1262×710 also worked. These are measured real-window results, separate from SDL dummy testing. Lua completion/automatic-save restoration is automated-native coverage, not claimed manual play. Representative screenshots are in docs/phase8/gui; GUI_ACCEPTANCE.md contains the complete scope and limits. Windows/macOS execution, hardware/audio acceptance, Steam release and full human playthrough remain unverified. Reference-game play covered its opening only.

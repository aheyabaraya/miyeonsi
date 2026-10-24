# Phase 4 situational UI native QA

Status: native execution completed after user approval on2026-10-18; see ../../docs/PHASE5_NATIVE_QA.md and ../../evidence/phase5-native/ui-consolidated.json. Physical resize remains BLOCKED; physical device/Windows/macOS execution NOT_RUN.

From the runtime project root, use a fresh output directory and the approved SDK:

```sh
python tests/phase3/native/run_native.py . \
  --runner /APPROVED/RUNTIME/renpy.sh \
  --out /tmp/p4-native-situational-final \
  --cases tests/phase3/native_common.rpy tests/phase3/native_ui.rpy tests/phase4/native_situational.rpy \
  --tests p4_native_title p4_native_compositions p4_native_text_scroll p4_native_choice_agenda_save p3_native_ui_motion
```

The runner copies the final game into an isolated snapshot, adds QA fixtures only there, isolates HOME/saves, records source hashes, and invokes each testcase in a fresh engine process. Do not use `--reuse` for final-version evidence. SDL dummy video/audio and software rendering are configured by the runner. A packaged runtime wrapper may have a different filename; pass its verified executable shell wrapper as `--runner` only when its reuse is approved.

## Prepared coverage

- `p4_native_title`: title screenshot.
- `p4_native_compositions`: closeup and supporting-voice fixtures, plus a clearly labelled two-shot presentation showcase. The showcase temporarily registers the existing Lua manifest and supplies a QA-only view model. It does not alter the story catalog, actor assignments, RunState, or production files. It does not establish a canonical Saeyan/Lua scene.
- `p4_native_text_scroll`: all dialogue at 28/31/36 pixels measured within 1330 pixels; 141-pixel viewport explicitly permits scrolling. All choice prompts/options measured at 600/493 pixels. Maximum text screenshot before/after scroll.
- `p4_native_choice_agenda_save`: native fresh start to legal first choice; keyboard second option; duplicate command idempotence; pause cancel; native save/load exact state; rollback exact state; legal agenda capture and read-only guidance dismissal.
- `p3_native_ui_motion`: existing measured own-actor speech, supporting-voice non-animation, reduced-motion and empty-stage checks.

Screenshots remain under the isolated project test output. JSON reports are under the isolated project's `evidence/native-ui`; logs and summary are at the supplied output path. Inspect screenshots manually after execution, especially title/canvas bounds, long dialogue scrolling, choice readability and repeated-key behavior. A passing helper metric alone does not establish readable visual output.

The exact rollback assertion has passed in the native engine. Full-year reachability, trusted replay, Windows/macOS, physical touch, and hardware audio/GPU are outside these four new cases.

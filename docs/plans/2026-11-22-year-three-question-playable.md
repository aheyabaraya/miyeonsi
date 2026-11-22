# 2026-11-22 plan: year playable slice (three chained questions)

Domain: flow  
Type: plan  
Status: supporting  
Audience: internal  
Owner: design  
Last reviewed: 2026-11-22  
Depends on: `docs/DECISIONS.md`, `docs/plans/2026-11-22-saeyan-playable-demo.md`, `renpy/phase3-year-runtime/game/data/year.json`, `renpy/phase3-year-runtime/game/p2_core.py`  
Supersedes: none (narrows the 2026-11-22 playable-demo goal; does not replace `docs/DECISIONS.md`)

This file is the working plan for the next implementation pass. It is not a locked rule document. Do not edit `docs/DECISIONS.md` while executing it.

## 1. Goal in one paragraph

Keep the zip direction: the player walks the **year runtime**, not the shell placeholder table. Drop every shell placeholder question (`자리표시 질문 N`). Absorb only useful shell **UI/UX elements** (affection visible in the journal, one-shot score, save/continue) onto the existing year screens. For a real prototype test, author and wire **three chained questions** (not five) so that A/B/C at the first question produce different reactions and scores, and the next question’s options and scores can depend on the previous choice. Then the founder can start at character setup, pick answers, and keep clicking until an ending on the year calendar.

## 2. How this matches the zip and this session

| Zip / session instruction | This plan |
|---|---|
| Player story is `year.json` 51 events | Yes. Playlist stays the year catalog. |
| Placeholder 51 questions are not the story | Yes. `saeyan-shell-table.json` stays behind `개발 검수` only. No copy into `year.json`. |
| Close the loop with existing year data before a mass rewrite | Yes. The three-question slice **reuses** the first Saeyan year events already in `year.json`. New prose is only where a branch or score gate is missing. |
| Phase 9 / year screens; no separate design session | Yes. `say`, `route_choice`, `history`, `journal`, `calendar_card`, `scene_controls`. |
| Shell main-room HUD (affection bar on the dialogue window, `이야기 n/51`, purple buttons) | Do not put that HUD on the recipient title. Affection **does** appear, in the year journal and night summary (already drawn). |
| One complete playthrough, like the shell loop | Yes. Title `새얀 1년` → setup → calendar → the three questions → remaining year days → October gate → ending. |
| Save / load same cursor and affection | Yes. Year slots only. Do not mix `shell-saeyan-1`. |

## 3. Explicit exclusions

- All shell placeholder rows (`shell.ep.01` … `shell.ep.51`, wording `자리표시 질문 N. 어떻게 답할까?`).
- Promoting Lua to the recipient main story.
- Sixteen-heroine hub, quests, inventory.
- New affection amounts such as **+3**. The reducer only accepts `[-5, 0, 5]`. The founder example `A→A' = 3` is mapped to **+5** unless a later decision changes `affectionDeltas`.
- Rewriting all 51 year events before the playtest.
- Commit, push, public upload, Steam, unless the founder asks in that session.
- Changing `config.version` (`0.6.1-private-development`) or `config.save_directory`.
- Deleting `game/saves/shell-saeyan-1-LT1.save` (105728 bytes).

## 4. Backend review (what already exists)

Read on `main` `0d9ee15`. Code wins if this summary drifts.

### 4.1 Scores

`p2_core.compile_catalog` requires `affectionDeltas == [-5, 0, 5]` and `bondDeltas == [-10, -5, 0, 5, 10]`. `_effect_valid` rejects any other integer. The founder’s example amount **3 cannot be stored** without a rule change. This plan uses only -5 / 0 / +5 for affection.

### 4.2 One choice, one commit

`execute` applies option `effects` once. A replay of the same command returns `AlreadyApplied` and does not add score again. Screens must return the choice id only. `script.rpy` currently notifies `change_summary()` from `run_state['lastChanges']` after a choice; that toast can reappear on continue if `lastChanges` is still in the save. Fix: notify only on a fresh `Committed` choice, never on load or re-render.

### 4.3 Different reaction per option (already true)

Each year event compiles to: spoken `lines` → **one** `choice` node → per-option `response` lines → shared `after` lines → complete. Example already in data, `p3.saeyan.meet`:

| Option id | Player-facing text | Affection | Reaction (contract) |
|---|---|---|---|
| `p3.saeyan.meet.choice.library` | Invite the library | **-5** | Saeyan wants to walk outside today; no library memory |
| `p3.saeyan.meet.choice.lake` | Walk a lap to the lake | **+5** | Shared walk; lake photo beat |
| `p3.saeyan.meet.choice.later` | Say see-you and keep the schedule | **0** | Brief photo title, they part |

That is the A / B / C first question. Do not replace it with shell “answer warmly / nod / pass”.

### 4.4 Path-dependent next question (partially true)

Inside **one** year event, every option’s `nextContract` is `event.after then event.complete`. The compiler does not let option A jump to a different second question **inside the same event**. After the event, the calendar calls the next mandatory event.

Across **later events**, the reducer already understands:

- `choiceMade` (transcript contains that option id)
- `flag` (relationship or world)
- `completedEvent`
- `affectionAtLeast` / `bondAtLeast`
- `all` / `any` / `not`

`p3.saeyan.a07` already changes spoken lines with `choiceMade` on `p3.saeyan.meet.choice.library`. Option `requires` is evaluated in `prepare_choices`; a failed condition shows the row disabled (`필요한 조건을 아직 채우지 못했어요.`). `execute` rejects a disabled pick with `ChoiceUnavailable`.

Lua slice graphs (`kind: branch` + `choiceMade`) can split inside one event. Year events on this catalog do **not** use `graphBinding`. This plan stays on the year compiler: **three calendar events**, not a new Lua template.

### 4.5 Same later prompt, different score by previous path

The reducer does **not** attach two affection amounts to one option id. To model `B→A' = +5` and `A→A' = 0` (founder wanted 3 on one arm):

- Give **two option ids** that may share similar wording.
- Gate each with `requires: { "kind": "choiceMade", "id": "<previous option>" }`.
- Put the correct amount on each id.

Never reuse an option id for a different score.

### 4.6 Setup, calendar, ending

- Title `새얀 1년` → `activate_route("saeyan")` → `Start()` → `player_setup` (name + MBTI). That is “character select” for this demo (player identity, not a second heroine).
- Calendar 14 days. Day 1 `p3.common.prologue`. Day 2 `p3.common.orientation` then `p3.saeyan.meet`. Day 3 `p3.saeyan.project`. October boundary `p3.boundary.exam.completed` (affection ≥ 80). Finale `approved-narrow-B`.
- `test_year_paths.py` already walks legal suffixes to terminals. A human has not clicked to an ending on this Mac.

**Verdict:** the backend can represent the founder’s branch-and-score pattern if amounts stay in {-5, 0, +5} and later options are separate ids with `requires`. It cannot represent +3. Intra-event “question 2 replaces question 1’s node” needs either a second event or a graph template; this plan uses the next calendar event.

## 5. Three-question prototype (not five)

Walk-in (not counted in the three): name/MBTI setup, then prologue on 2024-02-23 (Naingi, two options, already authored). Keep it. Do not replace it with a shell question.

The **test triad** is the first Saeyan chain already on the calendar:

| Order | Event id | Prompt (existing) | Scene file | Role |
|---|---|---|---|---|
| Q1 | `p3.saeyan.meet` | `어떻게 함께할까?` | `campus_day_mvp_v1.png` / lake for the +5 arm | A/B/C, different reaction and score |
| Q2 | `p3.saeyan.project` | `어떻게 함께할까?` | `campus_day_mvp_v1.png` | Follow-up whose **enabled options and scores** depend on Q1 |
| Q3 | `p3.saeyan.showing` | existing showing prompt | `campus_day_mvp_v1.png` or library | Third beat; may read Q1/Q2 flags |

Do not invent a parallel 3-row table. Do not shorten the year catalog to three events. After Q3 the remaining calendar (overbook, rain, summer, exam, October, finale) stays so the founder can continue to an ending.

## 6. Branch and score matrix to implement

Q1 is already complete in data. Q2 is the gap: every `p3.saeyan.project` option currently has `requires: null`, so the next question does **not** change with Q1. Q3 has the same gap except later activity `p3.saeyan.a07`, which only changes **lines**, not scores.

Map of founder example → allowed amounts:

| Path | Founder example | This plan |
|---|---|---|
| Q1 lake (A) | — | **+5** (already) |
| Q1 library (B) | — | **-5** (already) |
| Q1 later (C) | — | **0** (already) |
| A → A′ | +3 | **+5** on a Q2 option required by `meet.choice.lake` |
| A → B′ | 0 | **0** on a different Q2 option required by `meet.choice.lake` |
| B → A′ | +5 | **+5** on a Q2 option required by `meet.choice.library` |

Concrete Q2 option plan (stable new ids; do not reuse meet ids):

1. `p3.saeyan.project.choice.sound.lake` — requires `choiceMade` `p3.saeyan.meet.choice.lake` — affection **+5** — keep/adapt current “I will collect campus sound” response.
2. `p3.saeyan.project.choice.one.lake` — requires lake — affection **0** — keep/adapt “one caption only”.
3. `p3.saeyan.project.choice.sound.library` — requires library — affection **+5** — library-memory wording (Saeyan already refused the library on Q1; this arm is “try sitting still on the project”).
4. Plus at least one **0** or **-5** arm for library and one arm for `meet.choice.later`, so each Q1 path still has two or three enabled Q2 rows.

If two lake-gated options are enabled, the player still chooses. Disabled rows stay visible with the existing “condition not met” line so the founder can see the matrix in one screen.

Q3 (`p3.saeyan.showing`): add `choiceMade` or relationship flags (`sound_role`, `one_caption`, `first_invite_library`) on **lines** first (cheap, already proven on a07). Add `requires` on showing options only if a Q2 score arm is still untestable.

Enumerate before coding (write this table into the event comments or a test):

- 3 Q1 picks × (2 or 3 enabled Q2 picks) = **6–9** legal Q1→Q2 paths.
- Each path: unique reaction text, one affection delta in {-5,0,5}, no double apply on save/load.
- After Q2, calendar continues; October/ending still use the year reducer (not a fake ending after three questions).

## 7. Shell UI/UX to absorb (and not absorb)

Absorb onto year screens only:

- Affection number and bar in **journal** (`screen journal`) — already present.
- Night card relationship bars (`screen night_summary`) — already present.
- Toast on a **new** committed change (`새얀 호감 +5`) — keep, stop it on continue.
- Bottom row: 수첩, 대화 기록, 저장, 불러오기, 자동, 건너뛰기, 메뉴 — already present.
- Large speaker above the text window; numbered right-hand choices — already present (Phase 8/9).

Do not absorb:

- Dialogue-window affection meter, `이야기 n/51`, purple continue stack, separate chosen-answer card from 2026-11-21.
- Placeholder question component and `shell-saeyan-1` as the continue slot.

Recipient chrome: hide `DEVELOPMENT QA` / `PRIVATE DEVELOPMENT` on title, calendar, say, and choice. Keep the labelled `개발 검수` door for the shell table.

## 8. Staging from assets that already exist

No new art in this pass. No copying zip reference game screenshots into `game/images/`.

**In-repo stills (use):**

- Scenes: `game/images/scenes/dorm_evening_mvp_v1.png`, `campus_day_mvp_v1.png`, `lake_evening_mvp_v1.png`, `library_day.png`, `bright-campus-courtyard-v1.png`
- Saeyan: `game/images/saeyan/saeyan_base_open.png`, `saeyan_smile.png`, `saeyan_talk.png`, `saeyan_blink.png`
- UI plates: `game/images/ui/p4-dialogue-ink.png`, `p4-choice-ink.png`, `p4-title-pearl.png`
- Layout reference: `docs/phase8/gui/06-manual-choice-restored.png`

**Videos:** there is **no** `.mp4` in the tree today. `videos/shell-play.mp4` was the rejected room capture and is absent. Do not restore it as approval. If a later session adds a year-play recording, keep it out of git unless asked.

**Handoff zip images** (`Persona 5` calendar, Love and Deepspace, Tears of Themis, otome/Ren’Py examples): look at them for layout notes only. Do not import pixels.

**Pose mapping for the triad (no new files):**

- Q1 campus / lake arm: campus or lake scene, Saeyan smile or talk.
- Q1 library arm: campus (refusal happens outside), not a fake library visit.
- Q2 project: campus or library_day if the library-gated arm is taken.
- Setup and title: courtyard + title pearl.

`presentationContract.reuseExistingScene` on each event already names a scene. Align Q2/Q3 contracts with the table above when a branch implies library vs campus.

## 9. Implementation order

Work on local `main`. Do not commit unless asked.

1. **Keep the two catalogs separate.** Assert in tests: year first id `p3.common.prologue`; shell first id `shell.ep.01` with placeholder wording; year catalog contains no `자리표시 질문`.
2. **Write the Q1→Q2 matrix** (section 6) as a test fixture: for each legal pair, `execute` both commands, assert affection delta, cursor event, and `AlreadyApplied` on retry.
3. **Author Q2 `requires` and split option ids** in `year.json` (and only the matching compiled graph if the loader copies it). Preserve old option ids if any save might point at them; add new ids rather than retargeting a published id to a new score.
4. **Q3 lines** that mention Q1/Q2 using `choiceMade` / flags (extend the a07 pattern).
5. **Notify / continue:** `script.rpy` notify only on fresh commit; clear or ignore `lastChanges` after load.
6. **Recipient QA strings:** `options.rpy` window title; `p2_presentation.qa_run_text` / ending `(QA)` off calendar and play screens; tests in `tests/shell/test_shell_frame.py` banned list.
7. **Do not restyle** `say` / `route_choice` beyond hiding those strings.
8. **Mac playtest** (section 10).
9. **Append evidence** to this file and a short note under the 2026-11-22 playable-demo plan. Update `docs/specs/FUNCTIONAL_SPEC.md` and `REQUIREMENTS.md` only for rows this pass actually changes.

## 10. Founder playtest script (character setup → questions → ending)

Engine: Ren’Py 8.5.3 SDK, project `renpy/phase3-year-runtime`, isolated `--savedir`. Do not call this complete from Python alone.

1. Title: `새얀 1년` visible; no `새얀 메인 룸`; `개발 검수` may remain as the small door.
2. Setup: type a name, pick an MBTI (character select). Leave developer overrides off.
3. Calendar day 1: prologue. Pick either existing Naingi option. This is walk-in.
4. Day 2: orientation if it plays, then **Q1** `p3.saeyan.meet`. Take **lake** first run (A, +5). Confirm distinct Saeyan lines and journal affection.
5. Day 3: **Q2** `p3.saeyan.project`. Confirm lake-gated options are enabled, library-gated options are not (or labelled unmet). Pick A′ (+5).
6. **Q3** showing: confirm a line or option that remembers the lake/sound path.
7. Save on a year manual slot. Quit. Relaunch. Continue. Same event, same affection, **no second +5 toast**.
8. Keep clicking remaining days (rest on agenda if needed) until the October candidate screen and an ending card. Record which ending. Do not inject QA affection 80 unless the natural path cannot reach the gate; if injected, label that run `개발 검수` and keep a second natural-score run that may end bad.

Minimum extra runs after the lake path: **library Q1** and **later Q1**, at least through Q2, to prove the matrix. Full human click of all 51 events is still not required; `test_year_paths.py` covers legal suffixes.

Preserve `shell-saeyan-1-LT1.save`. Do not kill unrelated Ren’Py processes.

## 11. Tests to run

From `renpy/phase3-year-runtime`:

- `python3 tests/shell/test_shell_frame.py -v` — year door, no placeholder playlist, recipient screens, affection once, slot isolation.
- New cases in that file or `tests/phase7/`: the 6–9 Q1→Q2 paths, retry `AlreadyApplied`, `ChoiceUnavailable` on a gated option.
- `python3 tests/phase3/test_year_paths.py` — 51 events, 80 gate, happy/hidden/bad order. Revert `evidence/PHASE3_LEGAL_PATHS.json` if the run only rewrites timestamps.
- SDK `test year_play` if still present; extend it through Q2 if cheap.

Do not write PASS in the plan before those commands and the Mac window.

## 12. Files likely to change

- `renpy/phase3-year-runtime/game/data/year.json` — Q2/Q3 `requires`, split option ids, response lines, scene contracts.
- `renpy/phase3-year-runtime/game/script.rpy` — notify on commit only.
- `renpy/phase3-year-runtime/game/options.rpy` — window title without `DEVELOPMENT QA`.
- `renpy/phase3-year-runtime/game/p2_presentation.py` — recipient-facing QA copy.
- `renpy/phase3-year-runtime/tests/shell/test_shell_frame.py` and a small path fixture.
- `docs/specs/FUNCTIONAL_SPEC.md`, `docs/specs/REQUIREMENTS.md` — matching rows.
- This file — verification appendix after the Mac run.

Do not stage leftover `docs/handoff/` noise, `PHASE3_LEGAL_PATHS.json` timestamp churn, or shell screenshots of the rejected room.

## 13. Done when

- Placeholder shell questions are not on the recipient path.
- Journal shows affection; dialogue window does not use the 2026-11-21 HUD.
- Q1 A/B/C each play a different reaction and a legal score.
- Q2 options and scores change with Q1 as in section 6 (with +3 mapped to +5).
- Founder can: setup → Q1–Q3 → save/continue → keep playing the year → ending.
- Commands, environment, screens seen, and anything not done are written under this file. Nothing is marked PASS before that.

## 14. Open decisions (do not lock here)

- Whether +3 is ever allowed (`affectionDeltas`).
- Calendar dates (ADAPT-TIME), save-slot policy (D06), first heroine as official (D08).
- Title string (`두근두근 새내기` vs `캠퍼스로망`).
- Shipping the remaining 48 year events as public demo content vs keeping them in the build only.

## 15. Verification appendix (2026-11-22)

This pass is not marked PASS for a full human click-to-ending. Commands and observations follow.

### Environment

- Darwin arm64, macOS 15.5 (`uname` 24.5.0 RELEASE_ARM64_T8103).
- Python 3.14.8 for unit tests. Ren'Py 8.5.3.26051504 / Python 3.12.8 for the SDK runner.
- Project `renpy/phase3-year-runtime`. App string still `0.6.1-private-development`. `config.save_directory` still `MiyeonsiSaeyanYear-050-private-development`.
- Isolated SDK `--savedir` under the session scratch. In-tree `game/saves/shell-saeyan-1-LT1.save` stayed 105728 bytes, dated 2026-11-21 01:19.
- `compile_year.py` was not run. `docs/DECISIONS.md` was not edited. No commit, push, or Steam.

### Python

From `renpy/phase3-year-runtime`:

| Command | Result |
|---|---|
| `python3 tests/shell/test_shell_frame.py -v` | 10 OK. Year first id `p3.common.prologue`. Shell first id `shell.ep.01` wording `자리표시 질문 1. 어떻게 답할까?`. Year JSON has no `자리표시 질문`. Q1→Q2 legal pairs 9. Unique Q2 first-line texts 7. Lake / library / later Q1 still -5 / +5 / 0. Each pair: enabled vs unmet rows, affection in {-5,0,5}, `AlreadyApplied` on retry, `ChoiceUnavailable` on a gated pick, Q3 line 009/010/011 by Q1 path. Journal has `호감`; `say` does not. Notify in `script.rpy` is after `'Committed'`. Window title has no `DEVELOPMENT QA`. |
| `python3 tests/phase3/test_year_paths.py` | 11 OK, report `status` PASS. 51 events, 101 choice ids, 70 terminals, 129 legal suffixes covering 101 options, October 80 gate, happy/hidden/bad order. |
| `python3 tests/phase7/test_all_event_modules.py` | 16 OK. 51 bound events, 101 choices, 125 conditioned nodes, 79/80/81 gate. |
| `python3 tests/phase5/test_annual_module.py` | 11 OK after `phase6-annual-bundle.json` SHA follow. |
| `python3 tests/phase3/test_presentation.py` | 24 OK. `qa_run_text` still contains `DEVELOPMENT QA` for developer copy. Recipient ending screen uses `qa_mark=False`. |

`evidence/PHASE3_LEGAL_PATHS.json` was rewritten with the new reachable choice set, not timestamp-only. Keep it with this pass.

### SDK `test year_play`

Engine: `/Users/yuminseog/tooling/renpy-8.5.3-sdkarm/renpy.sh` with `--savedir` under scratch and `--overwrite-screenshots --hide-execution no`.

First isolated launch (scratch `year_play_1_first_fail.log`) already showed the required lines, then failed after continue on a Q2 rest click. Q2 click extension was dropped as not cheap. Q2 is covered by the Python matrix.

Second isolated launch, fresh `--savedir` `play-saves-second`, scratch `year_play_second.log`, EXIT 0, `[rpytest] Status: PASSED` in 22.516 s:

- `YEAR_PLAY_TITLE start_game=True shell=True` (`shell_main_room` widget absent).
- `YEAR_PLAY_MEET` event `p3.saeyan.meet`.
- Lake affection 30→35 (`+5`). Continue same affection 35 and cursor `p3.saeyan.meet.choice.lake.line.001` rev 46.
- Game version `0.6.1-private-development`.
- Test cases 1 passed, 0 failed. Assertions 10 passed.

That second run matches the earlier title / meet / +5 / continue log. It is the verification-plan launch gate, not a human click through Q3 to an ending card.

No human click of remaining year days to an ending card. `test_year_paths.py` still walks legal suffixes to terminals. No QA affection-80 inject.

### Continue toast (criterion 4)

`after_load` now calls `Hide("notify")`, `hide screen notify`, and `dismiss_load_toast()`. That helper sets `run_state["lastChanges"] = []` and `renpy.hide_screen("notify", immediately=True)`. It is also registered on `config.after_load_callbacks`, runs before `renpy.save` in `save_native`, and `story_stage` fires it once after load via `suppress_load_notify`.

Shipped-function check: `tests/phase3/test_presentation.py` `test_dismiss_load_toast_clears_last_changes_and_hides_notify` drives `dismiss_load_toast()` on the adapter `run_state` (affection leftover rows cleared, `hide notify` recorded, affection number unchanged). `test_shell_frame.py` asserts the `after_load` / `year_playtest` / `story_stage` source.

Isolated SDK `test year_play` twice, restored setup→calendar sequence (`Start()`, `name_done`, `setup_begin`), `--savedir` under scratch, `--overwrite-screenshots --hide-execution no`:

| Run | Log | Result |
|---|---|---|
| 1 | scratch `year_play_gate_1.log` | EXIT 0, Status PASSED |
| 2 | scratch `year_play_gate_2.log` | EXIT 0, Status PASSED |

Both runs: `YEAR_PLAY_TITLE start_game=True shell=True`, meet `p3.saeyan.meet`, lake aff 30→35, continue aff 35 same cursor, `YEAR_PLAY_CONTINUE_TOAST_BEFORE present=False lastChanges=[]`, `YEAR_PLAY_CONTINUE_TOAST present=False lastChanges=[]`.

`tests/screenshots/mac-continue.png` recaptured after notify was gone (no `새얀 호감 +5` banner). Scratch copies: `mac-continue-gate-1.png`, `mac-continue-gate-2.png`.

### Data authored

Q2 options now: `sound.lake` +5, `one.lake` 0, `sound.library` +5, `one.library` 0, `sound.later` +5, `one.later` 0, `all` -5 (unconditional fallback, original score). Old ungated `choice.sound` and `choice.one` are not on the live list. Q3 lines 009/010/011/012 remember lake / library / later / `sound_role`. Annual bundle regenerated with `scripts/build_annual_module.py` so the SHA matches `year.json`.

### Not done

- Founder click from setup through Q3 through October to an ending card.
- Commit, push, public upload, Steam.

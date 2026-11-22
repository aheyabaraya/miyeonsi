# Frame status for the one-heroine shell

2026-11-22. 아래 2026-11-21 본문은 에피소드 목록 커밋을 적은 노트다. 그 커밋 `e9dff13`과 그 위의 `000d25f`는 열린 PR #5·#6의 head에 있고 `main` `03c84c0`에는 없다. 받은 사람 입구의 현재 코드는 타이틀 `새얀 1년`이다. 상태 표는 [기능 상태](specs/FUNCTIONAL_SPEC.md)다. 이 노트는 [DECISIONS.md](DECISIONS.md)를 대신하지 않는다. 채팅 문장은 결정 로그에 적히기 전에는 승인 규칙이 아니다.

Date: 2026-11-21. App remains `0.6.1-private-development`. This episode-list change starts from `59bf69c38843795b9b3fa770bcfaefa85d5b270c` and is not merged.

The 2026-11-20 plan named the next build as a copy of this table onto a second person, first candidate Lua. That copy is not done. On 2026-11-21 the founder set a different next step: finish Saeyan's system from the first start through the ending before any second person. This pull request is the episode list only. The main room, a data list of episodes, the save, and the return to the main room are built. A playable path through October and an ending is not.

## Founder decisions for this pull request

These notes do not change `docs/DECISIONS.md`.

Play length stays inside the existing 51 Saeyan year events. One episode is one question with three answers. The list length lives in data. The initial list has 51 rows. A later edit can remove or insert rows without an engine change.

October stays the locked candidate gate, and the ending stays approved-narrow-B. Those two are the next two pull requests, in this order: October, then the ending judgment. They are not this pull request.

For the later ending pull request, a Ninegi bond change will be a score on the chosen answer, limited to the bond amounts `p2_core` already allows: -10, -5, 0, 5, and 10. That field is not implemented in this pull request.

## Producer frame from the 2026-11-20 chat

Build the system shell before more heroine writing. The loop is main room, episode, main room. The main room shows affection and sends the player to a meeting. An episode is a repeated component, sketched as three questions. A hit is +5, a pass is 0, a miss is -5. Affection does not fall below 0 or rise above 100. Finish this loop with one heroine, then copy the shell and fill the other people. MBTI behavior research is later content, not the shell. Balance numbers stay data, behind rules that already exist. There is no separate tuning screen.

## What this branch has

- Markdown notes in [docs/frame-map](frame-map/메인%20룸.md), linked with wikilinks. Obsidian was an example of a reader for that kind of folder. The notes are not an Obsidian plugin, and there is no map server and no database.
- A Saeyan-only main room: name, affection, save, and episode start. The title still has the Saeyan one-year entry beside it. The shell does not list sixteen people, quests, or an inventory.
- A data list of episodes in `game/data/shell/saeyan-shell-table.json`. The shipped list has 51 rows. Each row is one question and three answers. Wording and score are different fields. Allowed affection scores are +5, 0, and -5. The rows are short Korean placeholders, not the year-event prose. Editing that file and starting again is how a row or a score changes. The screen returns a choice id and does not add affection. One chosen answer returns to the main room.
- Affection changes go through `shell_frame.apply_choice`, which calls `p2_core.apply_effect`. That is the same 0–100 clamp as the year. The shell does not rewrite the 51 Saeyan events or move their effect fields.
- Shell saves use the slot `shell-saeyan-1`. The year fingerprint, `config.save_directory` (`MiyeonsiSaeyanYear-050-private-development`), and the year manual, auto, and quick slots are unchanged. A previously compatible year save still resumes the year. The title button `새얀 메인 룸` loads `shell-saeyan-1` when that slot's sidecar passes `shell_slot_resumes_shell`, and the main room then shows the saved affection. `load_native` still accepts only a year save. An empty shell slot starts at affection 0.
- Contract: [SHELL_FRAME.md](../renpy/phase3-year-runtime/docs/SHELL_FRAME.md).
- Before this list, on 2026-11-21, Ren'Py 8.5.3.26051504 ran the three-question shell through `game/shell_playtest.rpy` on this Mac. Three misses from 0 stayed 0. Three hits reached 15. Save, leave, and re-entry showed 15. That run is not the episode list.
- On 2026-11-21, the same Ren'Py SDK ran `game/shell_playtest.rpy` twice on this Mac against this episode list. Each run clicked the year door, then the main room at affection 0, answered one question, returned to the room at affection 5, saved slot `shell-saeyan-1`, left, and entered again at affection 5. Both runs reported 18 assertions passed. They used throwaway save directories and did not open or overwrite an existing year save. Windows and Linux were not part of this play.

## What already matched before this shell

- Heroine affection changes are +5, 0, or -5, clamped to 0–100 in `p2_core.py`.
- October candidates are affection 80 or above. 79 is out. Several candidates stay eligible. The player picks one. The score does not start an ending at the moment it crosses 80.
- Endings are `approved-narrow-B` in `approved-rules.json`. Happy is affection 100 and the identity revealed. Hidden is affection 100, Ninegi bond 100, and the identity still unknown. Anything else is bad.
- The playable year is one heroine, Saeyan, `cast.01`. Lua is a four-meeting slice, not a second year.
- The reducer already returns from an event to the calendar. That return is not the shell main room.

## Chat lines that disagree with the locked rules

Do not code these until `docs/DECISIONS.md` changes. They are still not implemented.

- Fewer than three of the sixteen girls may exceed 80. The runtime has no such cap.
- Reaching 100 opens the hidden ending. The locked hidden ending also needs Ninegi bond 100 and an unrevealed identity. Affection 100 with the identity revealed is the happy ending.
- The first girl to pass 80 starts the ending episode immediately. The runtime waits for the October boundary.

## Packages

Ren'Py SDK stays outside this repository. On 2026-11-20, after the shell-slot load path was in the source, the external SDK `Ren'Py 8.5.3.26051504` linted this project twice with exit 0 and distributed three archives into `renpy/phase3-year-runtime/dist/`. Those archives replace the earlier build from the same day. No `.dmg` was produced. The older `MiyeonsiPhase9Development-0.6.2-private-development-mac.zip` was already there and was not rebuilt.

Windows and Linux are built only. Their binaries were not launched.

- `MiyeonsiPhase8Development-0.6.1-private-development-win.zip` is built. The Windows executable was not launched.
- `MiyeonsiPhase8Development-0.6.1-private-development-linux.tar.bz2` is built. The Linux binaries were not launched.

Mac is launched. `MiyeonsiPhase8Development-0.6.1-private-development-mac.zip` is the rebuilt archive, and its `MiyeonsiPhase8Development.app/Contents/MacOS/MiyeonsiPhase8Development` binary was started twice on this Mac. Both runs printed `SHELL_PROBE_AFFECTION 15` and wrote `15`. That launch does not by itself open a saved shell slot. The slot load is the title entry `shell_entry`, covered by `test_title_entry_loads_the_shell_slot_gate`.

The SDK interpreter `renpy.sh` also started an earlier source twice on this Mac, with affection `15` both times. That interpreter start is separate from these archives. A bundle existing in `dist/` is not, by itself, a launch.

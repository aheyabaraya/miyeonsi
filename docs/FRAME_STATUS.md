# Frame status for the one-heroine shell

Status: reading note for the next session. It does not replace `docs/DECISIONS.md`. A chat line below is not an approved rule until it is written into the decision log.

Date: 2026-11-21. App remains `0.6.1-private-development`. `main` remains `5198d112afa0bf87b8d882844c63a8b981aac701`. This note is on `docs/shell-frame-plan-20261120`.

The 2026-11-20 plan named the next build as a copy of this table onto a second person, first candidate Lua. That copy is not done. On 2026-11-21 the founder set a different next step, and it is not started: finish Saeyan's system from the first start through the ending before any second person. The main room, the three questions, the save, and the return to the main room are built. A playable path through October and an ending is not.

## Producer frame from the 2026-11-20 chat

Build the system shell before more heroine writing. The loop is main room, episode, main room. The main room shows affection and sends the player to a meeting. An episode is a repeated component, sketched as three questions. A hit is +5, a pass is 0, a miss is -5. Affection does not fall below 0 or rise above 100. Finish this loop with one heroine, then copy the shell and fill the other people. MBTI behavior research is later content, not the shell. Balance numbers stay data, behind rules that already exist. There is no separate tuning screen.

## What this branch has

- Markdown notes in [docs/frame-map](frame-map/메인%20룸.md), linked with wikilinks. Obsidian was an example of a reader for that kind of folder. The notes are not an Obsidian plugin, and there is no map server and no database.
- A Saeyan-only main room: name, affection, save, and episode start. The title still has the Saeyan one-year entry beside it. The shell does not list sixteen people, quests, or an inventory.
- One episode component of three questions. Wording and score are different fields in `game/data/shell/saeyan-shell-table.json`. Allowed scores are +5, 0, and -5. Editing that file and starting again is how a score changes. The screen does not add affection.
- Affection changes go through `shell_frame.apply_choice`, which calls `p2_core.apply_effect`. That is the same 0–100 clamp as the year. The shell does not rewrite the 51 Saeyan events or move their effect fields.
- Shell saves use the slot `shell-saeyan-1`. The year fingerprint, `config.save_directory` (`MiyeonsiSaeyanYear-050-private-development`), and the year manual, auto, and quick slots are unchanged. A previously compatible year save still resumes the year. The title button `새얀 메인 룸` loads `shell-saeyan-1` when that slot's sidecar passes `shell_slot_resumes_shell`, and the main room then shows the saved affection. `load_native` still accepts only a year save. An empty shell slot starts at affection 0.
- Contract: [SHELL_FRAME.md](../renpy/phase3-year-runtime/docs/SHELL_FRAME.md).
- On 2026-11-21, Ren'Py 8.5.3.26051504 ran `game/shell_playtest.rpy` through the test command on this Mac. It clicked the year setup button, then the Saeyan main room. Three misses from 0 stayed 0. Three hits reached 15. Save wrote slot `shell-saeyan-1`. Leaving and entering the main room again showed 15. The run reported 27 assertions passed. It used a throwaway save directory, so it did not open or overwrite an existing year save. Windows and Linux were not part of this play.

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

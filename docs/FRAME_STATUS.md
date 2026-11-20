# Frame status for the one-heroine shell

Status: reading note for the next session. It does not replace `docs/DECISIONS.md`. A chat line below is not an approved rule until it is written into the decision log.

Date: 2026-11-20. App on `main`: `0.6.1-private-development`. Commit: `5198d112afa0bf87b8d882844c63a8b981aac701`.

Next build order: [2026-11-20 shell plan](plans/2026-11-20-shell-frame.md).

## Producer frame from the 2026-11-20 chat

Build the system shell before more heroine writing. The loop is main room, episode, main room. The main room shows affection and sends the player to a meeting. An episode is a repeated component, sketched as three questions. A hit is +5, a pass is 0, a miss is -5. Affection does not fall below 0. Finish this loop with one heroine, then copy the shell and fill the other people. MBTI behavior research is later content, not the shell. Balance numbers stay data, behind rules that already exist. There is no separate tuning screen yet.

## What already matches

- Heroine affection changes are +5, 0, or -5, clamped to 0–100 in `p2_core.py`.
- October candidates are affection 80 or above. 79 is out. Several candidates stay eligible. The player picks one. The score does not start an ending at the moment it crosses 80.
- Endings are `approved-narrow-B` in `approved-rules.json`. Happy is affection 100 and the identity revealed. Hidden is affection 100, Ninegi bond 100, and the identity still unknown. Anything else is bad.
- The playable year is one heroine, Saeyan, `cast.01`. Lua is a four-meeting slice, not a second year.
- The reducer already returns from an event to the calendar. That return is not a main-room screen.

## What the chat asked for and the build does not have

- A main user room that lists girls, shows affection, and starts a chapter.
- A blank episode component that can be copied before the prose exists. Saeyan is 14 dates and 51 authored events, not three repeated questions.
- A control that edits the score table without editing the story files.

## Chat lines that disagree with the locked rules

Do not code these until `docs/DECISIONS.md` changes.

- Fewer than three of the sixteen girls may exceed 80. The runtime has no such cap.
- Reaching 100 opens the hidden ending. The locked hidden ending also needs Ninegi bond 100 and an unrevealed identity. Affection 100 with the identity revealed is the happy ending.
- The first girl to pass 80 starts the ending episode immediately. The runtime waits for the October boundary.

## Next frame, if this shell is the work

1. Main room for one heroine, with affection visible, save, and a way into one episode.
2. One episode component that applies +5, 0, or -5 and returns to that room.
3. Leave the Saeyan year prose in place. Do not rewrite it into the shell.
4. Leave the three disputed ending lines in the decision queue.

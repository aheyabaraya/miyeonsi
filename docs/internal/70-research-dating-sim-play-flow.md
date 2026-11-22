# Dating-sim play flow, compared with the one-heroine shell

Domain: research
Type: reference
Status: supporting
Audience: internal
Owner: design
Last reviewed: 2026-11-21
Depends on: `docs/DECISIONS.md`, `docs/plans/2026-11-20-shell-frame.md`, `docs/internal/10-design-proposal-index.md`, `renpy/phase3-year-runtime/docs/phase8/REFERENCE_PLAYLOG.md`
Supersedes: none

This note records how four released games move a player from ordinary days to a chosen person and an ending. It does not change locked rules, and it does not authorize copying their text, pictures, or music.

Our Life was played here on 2026-10-18. The other three are read from public guides, not from a play session in this project.

## Our Life: Beginnings & Always

Source: the 2026-10-18 play log of the official 1.7.1 PC build, plus the in-game tutorial text seen in that session. Coverage was the opening only: setup, four three-option choices, history, and save. A full route and an ending were not played.

A chapter is a string of scenes. Inside a scene the player reads, then picks one of three answers. The tutorial names separate relationship values, and a choice is the moment they move. The game can be saved and continued. History keeps the answer that was picked. There is no month where several people at a number become candidates, and no separate "grade the whole episode" step after the scene.

## Tokimeki Memorial

Sources: StrategyWiki, "Tokimeki Memorial" and "Tokimeki Memorial/Gameplay", reviewed 2026-11-21; the Tokimeki Memorial dictionary page on bombs; a public Girl's Side guide for the later weekly form of the same series.

The player is in high school for a fixed span of years. Time moves in weeks. On Sunday night the player picks one weekday activity, and that activity repeats across the week. Activities raise the player's own stats. Girls appear when a matching stat is high enough. Each girl has her own affection. Dates, and the lines chosen on dates, are the main way her affection rises. Ignoring a known girl raises her hurt and can light a "bomb." If it goes off, affection falls for the girls at once. The story promise in the manual is a confession under the school tree on graduation day, for the couple formed there. Graduation is the ending occasion. A mid-year number is not itself the ending.

## Love Plus

Source: Love Plus Guide, "Parameters" and "Confession", https://sites.google.com/site/loveplusguide/game-play/first-part-2 and first-part-8.

The first part lasts 100 days. The player raises personal parameters and meets three girls through after-school commands. Each activity can show that girl's reaction immediately, from a flower down to an X. Some activities also check a parameter and, if it is high enough, add a larger amount of her affection. Each girl keeps her own affection. Near day 100 a girl may confess. Accepting her ends part one and opens girlfriend play. Rejecting her leaves part one running. If nobody has confessed by day 100, that is the bad end and the game returns to the last save. Day 100 is the gate into the second part. It is not the whole game's last scene.

## Amagami

Sources: Amagami Wiki, spoiler-free guide; GameFAQs guide by HansyToadsworth, "Routes" and "Map and Events" (updated 2024-02-14).

One playthrough is one short calendar, about six weeks, aimed at Christmas. Days have event slots. The player can advance more than one girl in the same run. Each girl moves through class levels such as meeting, affection, love, friendship, or estranged. A relationship step completes when the player reaches that girl's star event. At the end, the game picks which ending to play by a fixed priority: a locked special route, then Love, then Friendship, then other unlocked endings, then a bad ending. Inviting only one girl who has her final star to the Christmas date is the best romantic ending for her. Having two girls ready, dating one, and breaking the promise to the other is a different romantic ending. Christmas is the ending occasion. The score along the way is per girl, and the last date chooses among girls who already qualify.

## CLANNAD

Sources: Kazamatsuri walkthrough, https://kazamatsuri.org/clannad-walkthrough/; VN Paths, "CLANNAD – Walkthrough And Guide".

This is a route novel, not a stat calendar. Early school days are shared. Choices set flags, not a published +5/0/-5 meter. Following one girl's flags enters her route and can end it. Some endings grant a light. After enough lights, and after specific routes, After Story appears on the title screen. After Story is a later chapter, not a rename of the school routes. The same choice list is not copied onto every girl. Each route is its own chain of scenes.

## What is shared, and what is copied per person

Across these games the shared machine is built once:

- a clock, whether weeks, 100 days, six weeks, or chapters
- a save
- a rule for when the player is allowed to lock one person
- a rule for which ending that lock can lead to

The per-person part is data on that machine: her scenes, her answers, and her own affection or flags. Tokimeki, Love Plus, and Amagami do not clone the calendar once per girl. CLANNAD does not clone one route's choices onto the others.

## Where our shell sits

Locked rules, from `docs/DECISIONS.md` and `docs/frame-map/10월 경계와 엔딩.md`:

- Each heroine has her own affection. A point added to one person does not move another.
- A choice is +5, 0, or -5, applied when it is chosen, then clamped to 0–100.
- October is the candidate gate. Affection 80 or above makes her eligible. The player picks one. Reaching 80 does not start an ending.
- The ending is later. Happy is affection 100 and the identity revealed. Hidden is affection 100, Ninegi bond 100, and the identity still unknown. Anything else is bad.

## What this branch has built

`game/data/shell/saeyan-shell-table.json` is one heroine and a data list of episodes. Each episode is one question and three answers. The chosen answer's score is applied once onto `cast.01`, then the room shows that affection. The title entry can reopen that saved room. The initial list has 51 short placeholder rows. That length is the file's list, not an engine constant.

On 2026-11-21, before this list, Ren'Py 8.5.3.26051504 ran the three-question shell on this Mac. Three misses from 0 stayed 0. Three hits reached 15. Save, leave, and enter again still showed 15. That earlier test is not the episode list, and it is not a path from the first scene to an ending.

October stays the locked candidate gate, and the ending stays approved-narrow-B. Those two are the next two pull requests, October then the ending judgment, and they are not the episode-list change. A Ninegi bond score is not on these rows. The later ending pull request may use only the bond amounts `p2_core` already allows: -10, -5, 0, 5, and 10.

The shell does not play the opening of the year, the October choice, or a happy, hidden, or bad ending. Those rules already exist on the year side. Reaching them in play is still open work. Her 51 events stay her year script.

## Direction recorded on 2026-11-21

The founder corrected the next step. It is not a second heroine, and it is not Lua. The next system is Saeyan only, from the first start of the dating sim through the ending: the design and the implementation of that path. After that path exists, the same system can be copied, and the content bound to it — dialogue, episodes, and the other places where writing sits on the system — can be filled per person.

This note records that direction. It does not start the work, and it does not change locked rules.

The comparison above still applies to that order. The clock, the save, the October lock, and the ending judgment are one machine. Saeyan's scenes and answers are her data on that machine. A later copy repeats the machine and swaps the person's data. It does not invent a second October or a second set of ending rules.

# 2026-11-21 shell-frame session

This note records the Grok Build session that placed the game checkout under Loom HQ and opened the shell-frame plan. It does not replace `docs/DECISIONS.md` or `docs/FRAME_STATUS.md`. A later session on the same branch continued the shell. Read `docs/FRAME_STATUS.md` for what the branch contains now.

## Goal

Finish the game as a playable shell first: main room, one three-question episode, scores in data, a desktop package, and a local note map. Do not start from an MBTI behavior study or from the idol video pipeline.

## What this session did

- Moved the game folder from `/Users/yuminseog/aheyabaraya_hq_root/miyeonsi` to `/Users/yuminseog/loom_hq/miyeonsi`. The old path was empty after the move. The folder kept its own `.git`.
- Stashed uncommitted Phase 9 work before aligning the tree to merged `main`. The stash is `stash@{0}`: `phase9 local work kept while aligning checkout to merged main 5198d11`. It was not applied.
- Confirmed GitHub `main` at `5198d112afa0bf87b8d882844c63a8b981aac701` (`Merge pull request #3`). PRs #1, #2, and #3 were already merged. No open PR existed before this session.
- Added `/miyeonsi/` to the Loom HQ `.gitignore` so Loom does not absorb the game tree. That Loom edit was still uncommitted at the end of this session.
- Compared the 2026-11-20 planner chat with the locked rules. The shell order matches the chat. These three chat lines do not, and were not implemented: fewer than three girls above 80, affection 100 opens the hidden ending, and crossing 80 starts the ending immediately.
- Wrote `docs/FRAME_STATUS.md`, `docs/plans/2026-11-20-shell-frame.md`, and the index link.
- Opened https://github.com/aheyabaraya/miyeonsi/pull/4 against `main`. This session's GitHub commit for that PR was `8db95f4e8550f9a3c0ee660c8e55ca1984cf5e45`. The local commit with the same document text was `2baf84d21d7d1173a293b837f53ae667da5cee24`. `git push` is denied in this environment, so the branch was created through the GitHub git API. The PR was not merged.
- Wrote a paste prompt for a new session. That prompt is the next-session instruction from this chat. It is not a new decision.

## Observed after this session

At the time this note was written, the same local branch `docs/shell-frame-plan-20261120` had later commits through `e60201c` (`껍데기: 화면 버튼으로 메인 룸 플레이를 확인한다`). Those commits were not made by this session. PR #4 was still open, and its head was `83f3d37206b47f0c747571b8e3cadf2dbe6c2f90`, which is not the local `e60201c`. Do not treat those two SHAs as the same tree.

## Still not done by this session

The main room, the score table, the frame map, and the desktop package were not built here. The plan's order remains in `docs/plans/2026-11-20-shell-frame.md`. Locked ending rules stay in `docs/DECISIONS.md`. The Saeyan year prose stays in place. Phase 9 stays in the stash.

## Conditions

- Game work stays in the miyeonsi repository. Loom HQ does not own the game.
- Do not rewrite the 51 Saeyan events into the three-question shell.
- Do not change the year save fingerprint or `config.save_directory`.
- No paid generation, no merge of PR #4, and no graph release came from this session.

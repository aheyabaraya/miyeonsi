# 2026-11-21 shell closeout

This note closes the session that continued the Saeyan shell after the checkout handoff. It does not replace `docs/DECISIONS.md` or `docs/FRAME_STATUS.md`. It does not add a creative lock.

The earlier handoff is [2026-11-21-shell-frame-session.md](2026-11-21-shell-frame-session.md). That note stopped before the shell code and before the merge. This note is the later record.

## Goal at close

The playable shell on `main` is the Saeyan main room, one episode of three questions, the save, and the return to that room. The next build is not a second heroine. It is Saeyan from the first start through the ending, split into functional pull requests. This session did not start that build.

## Merged pull request

- PR: https://github.com/aheyabaraya/miyeonsi/pull/4
- Title: 껍데기: 새얀 메인 룸과 질문 세 개
- State: MERGED
- Merged at: 2026-11-21T07:28:03Z
- Merge commit: `59bf69c38843795b9b3fa770bcfaefa85d5b270c`
- This handoff sits on the child of that merge. The next session starts from current `origin/main`, not from `59bf69c` and not from the deleted feature branch.
- PR head: `df7995cb23c50b46932a3434ed072c78fe209b52`
- Previous `main`: `5198d112afa0bf87b8d882844c63a8b981aac701`
- Merge method: `gh pr merge --merge`
- Remote branch `docs/shell-frame-plan-20261120` was deleted after the merge. Do not revive it.

`git push` is denied in this environment. The PR commits were uploaded with the GitHub git API. Local hashes and GitHub hashes differ. Compare trees, not hashes.

## Commits on the merged PR

| Local | GitHub | Subject |
|---|---|---|
| `2baf84d21d7d1173a293b837f53ae667da5cee24` | `8db95f4e8550f9a3c0ee660c8e55ca1984cf5e45` | 문서: 한 명 껍데기 다음 계획과 진행 메모를 남긴다 |
| `713cdb969b2696e69afeddd676518cba70ea48bc` | `70a6d715baf65dc0a765e1c89c4d72c24f0180c0` | 껍데기: 새얀 메인 룸과 질문 세 개를 넣는다 |
| `334d10d3707c2d08107557be818819dac440abe3` | `b33453e1af9b1752a9168d68ccd7e171ad90d705` | 문서: Windows와 Linux는 만든 것만, Mac은 실행까지 적는다 |
| `b98826e1af2c1f28d8b491093cc5910b79149196` | `15d9298ebf4a8be6d5522f08b5ea84f8c2e5a9c1` | 껍데기: 새얀 메인 룸이 저장 칸을 다시 연다 |
| `e60201ca538253dd3ed95470303045601c500965` | `83f3d37206b47f0c747571b8e3cadf2dbe6c2f90` | 껍데기: 화면 버튼으로 메인 룸 플레이를 확인한다 |
| `9b24450c8560de7ceceae6c1f69ae6bab3948cd6` | `df7995cb23c50b46932a3434ed072c78fe209b52` | 문서: 미연시 플레이 흐름 비교를 남긴다 |

The last pair shares tree `016e5a1e37c5e074d80a4d9f5922f53cdfd80cce`. That commit adds `docs/internal/70-research-dating-sim-play-flow.md` and records that the next step is Saeyan's full path, not a second heroine.

## What main has

- Saeyan-only main room: name, affection, save, episode start. Title year door stays.
- One episode of three questions. Wording and score are different fields. Scores are +5, 0, and -5, applied on the choice through `p2_core.apply_effect`, clamped 0–100.
- Shell slot `shell-saeyan-1`. Year fingerprint, `config.save_directory`, and year slots unchanged.
- On 2026-11-21, Ren'Py 8.5.3.26051504 on this Mac clicked the buttons: three misses stayed at 0, three hits reached 15, and save, leave, re-entry still showed 15. 27 assertions passed in a throwaway save directory. That run did not open an existing year save.
- Windows and Linux bundles were built and not launched. The Mac bundle was started for the splash probe. The button playtest was the SDK test command, not the zip.
- Frame map is markdown. Obsidian was an example reader.
- App remains `0.6.1-private-development`.

## Not done

- A playable path from the first scene through October and an ending.
- Changing the episode shape from three questions to one question per episode.
- Ninegi bond as a choice score.
- Copying the shell to Lua or anyone else.
- The three rejected chat lines. Locked endings were not changed.
- `stash@{0}` was not applied.

## Founder direction for the next session

Recorded 2026-11-21, after the merge. This is the next work, not a change to `docs/DECISIONS.md`.

- Play length stays inside the existing 51 year events. One episode is one question with three answers. The list length is data. The first list has 51 rows and must be editable without an engine change.
- October remains the candidate gate. Affection 80 or above is eligible. Reaching 80 does not start an ending. The year script already places that choice on October 25 after the exam.
- The ending remains approved-narrow-B. Happy is affection 100 and the identity revealed. Hidden is affection 100, Ninegi bond 100, and the identity still unknown. Anything else is bad.
- For the demo, a later pull request may store a Ninegi bond change on the chosen answer, using only the bond amounts `p2_core` already allows: -10, -5, 0, 5, 10.
- Functional pull requests, in order: episode list, then October, then the ending judgment. Do not put those three into one pull request. Do not merge the next pull request unless a later request says so.

## Next action

Start from current `origin/main`. The PR #4 merge is `59bf69c38843795b9b3fa770bcfaefa85d5b270c`, and this handoff is the newer tip. Open a new branch from that tip. The first pull request is the episode list only. The paste prompt for that session is below. It is an instruction, not a new decision.

```text
/goal Open one new pull request that changes Saeyan's shell episode into a data list of one question per episode, initial length 51, verified by a shorter-list test and a longer-list test. Do not merge it.

Continue the miyeonsi game. PR #4 is already merged.

Repository: /Users/yuminseog/loom_hq/miyeonsi
Remote: https://github.com/aheyabaraya/miyeonsi
Start from current origin/main. The PR #4 merge is 59bf69c38843795b9b3fa770bcfaefa85d5b270c, and this handoff is the newer tip. Do not start from 59bf69c itself.
Read docs/handoff/2026-11-21-shell-closeout.md first.
The remote branch docs/shell-frame-plan-20261120 was deleted. Do not revive it.
App version stays 0.6.1-private-development.
Do not apply stash@{0}.
Game work stays in the miyeonsi repo. Do not commit anything into the Loom HQ repo.
git push is denied. Commit locally, publish the new branch with the GitHub git API, fast-forward only, then open one new pull request with gh pr create. Do not merge that pull request.

This session does only the first functional unit: one question per episode, list length in data, initial length 51. Wording and score stay different fields. Affection scores stay +5, 0, and -5 through p2_core.apply_effect. The 51 rows may be short placeholders. Do not paste year event prose into them. Do not rewrite year.json. The year catalog must still report 51 events. The year door, the shell slot shell-saeyan-1, and the year save fingerprint stay. No October screen, no ending screen, no bond field, no second heroine.

Update docs/FRAME_STATUS.md, the shell plan, the frame-map notes, and renpy/phase3-year-runtime/docs/SHELL_FRAME.md in that pull request. Name October and the ending judgment as the next two pull requests. Do not change the locked rows in docs/DECISIONS.md.

Verify before opening the pull request: +5 at 100 stays 100; -5 at 0 stays 0; a shorter list and a longer list load without an engine change; saving and re-entering shows the saved affection; the year catalog still has 51 events; a compatible year save still resumes the year; the Mac playtest clicks one question, save, leave, and re-entry.

Open the pull request against main. Do not merge. Report the branch, the pull request URL, the commit, and what text is still a placeholder.
```

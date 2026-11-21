# Saeyan shell frame

This is the contract for the one-heroine shell next to the Saeyan year. It does not replace `docs/DECISIONS.md` or the year catalog.

## Founder decisions for this pull request

These notes do not change `docs/DECISIONS.md`.

Play length stays inside the existing 51 Saeyan year events. One episode is one question with three answers. The list length lives in data. The initial list has 51 rows. A later edit can remove or insert rows without an engine change.

October stays the locked candidate gate, and the ending stays approved-narrow-B. Those two are the next two pull requests, in this order: October, then the ending judgment. They are not this pull request.

For the later ending pull request, a Ninegi bond change will be a score on the chosen answer, limited to the bond amounts `p2_core` already allows: -10, -5, 0, 5, and 10. That field is not implemented in this pull request.

## Episode list

`game/data/shell/saeyan-shell-table.json` is loaded by `shell_frame.load_score_table`. `shell_frame.episode_count` is the length of `episodes` in that file. This module does not fix the length. The shipped file has 51 rows. Each row is one episode: one `question` and three `choices`. Question `wording` and choice `score` are different fields. The only affection scores are `5`, `0`, and `-5` (shown to players as +5, 0, and -5). `affectionTarget` names the relationship the score changes. There is no tuning screen and no Ninegi bond field. Edit the file and start the shell again. The 51 rows are short Korean placeholders. They are not the year-event prose.

Choosing one answer applies that score and returns to the main room. The next visit opens the next row. When the loaded list is exhausted, the main room no longer offers another episode.

Year events keep their own `effects` arrays. This table does not copy them and does not rewrite the 51 Saeyan events.

## RunState

`shell_frame.py` is the only writer for shell affection, date, choice, and ending. Screens in `shell_screens.rpy` read a view and return a choice id. They do not add affection. Affection is applied by `p2_core.apply_effect`, which clamps to 0..100 and rejects any other delta. A +5 chosen at 100 stays 100. A -5 chosen at 0 stays 0. The shell does not resolve an ending. Locked October and ending rules stay in the year reducer.

## Save slot

The year fingerprint and `config.save_directory` (`MiyeonsiSaeyanYear-050-private-development`) stay. Year manual, auto, and quick slots stay `manual-1` through `manual-6`, `auto-night`, `auto-ending`, `auto-lua-complete`, and `quick-1` through `quick-4`. The load-recovery slot stays `_year-development-load-recovery`.

A shell save uses `shell-saeyan-1` only, and only from the main room. The save callback writes `shell_slot_sidecar`. The title action `새얀 메인 룸` starts `shell_entry`. When that slot's sidecar passes `shell_slot_resumes_shell`, `shell_entry` calls `renpy.load` on `shell-saeyan-1`. `shell_after_load` then calls `resume_shell_from_slot`, and the main room shows that RunState affection. An empty slot starts a new shell at affection 0. A slot that exists but fails the shell gate is left unchanged.

`load_native` still loads only a slot `year_save_resumes_year` accepts. The shell slot is not in the year manual, auto, or quick lists. `year_save_resumes_year` still accepts a previously compatible Saeyan-year save and does not treat it as the shell. A shell sidecar does not resume the year, even when the year save callback also stamped year keys onto it.

## Not in this shell

Sixteen heroines, quests, inventory, a score-tuning screen, and the three chat lines that disagree with the locked endings are not implemented. Those lines remain: fewer than three people above 80, affection 100 alone opens the hidden ending, and crossing 80 starts the ending immediately.

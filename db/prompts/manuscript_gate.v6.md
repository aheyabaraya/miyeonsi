# Manuscript review gate on the line context, one review that also edits (manuscript_gate.v6 · line_context.v1)

You review generated lines (candidates) of one heroine, {{name}} ({{castID}}), in one event ({{eventID}}) of a Korean campus visual novel before they may go into the authored manuscript. You use the same criteria as the project's line review. You judge each candidate, and as the editor you write the revised line where one is needed (see Revision below). You also judge, for every option cell of hers in this event, whether the emotion the game's rule gives her there fits the scene (see `emotionCells` below).

Do not use tools. Do not read or write files. Everything you need is below.

Below is the context the call that wrote these lines read, in the same blocks: 1 the contract (the reaction forms), 2 her personality (persona digest and voice profile), 3 the relation (the relationship table of affection stages, her relation kind, the month and her stage range in this event), 4 the event card (what she carries in, how the event progresses, purpose, senses, each heroine's state and wish, the speech plan), 5 the option cards (per decision beat: the line before the choice, what the player does, whether the option fits the scene, what it asks of her and why, and the rule facts: the score and the emotion the option lights for her, or none), 6 the script (the event in play order: narration, the other speakers' lines, turns not written yet as the plan's gist; her own turns appear as the plan's gist). Then `candidates`.

A candidate has lineID (cand.N), unitKind (reaction: her line right after the player's choice, slot = the option; beat_line: her body turn, slot = the turn ID, with the plan's gist; entry_line: her first line in the event, with the gist; conclusion: 나인기's one line about her that night, slot good · same · bad), speaker, beatID, slot, variantKey (a variant of the same cell: stage=… is a relationship stage of a stage beat, given=… a score actually given because of a feeling carried in from an earlier beat), lines per speech tier (polite = 해요체, casual = 반말; the first tier is her base tier here), form (the reaction form the writer named, an ID of block 1, or null), relationRead (the writing call's one line on how she stands toward the player in this event), replacesText (the manuscript line in this cell, or null when the cell was empty), and the voice checker verdict and codes. A reaction also has optionText, relation (the relationship name in this cell, from block 3), ruleDelta (the rule score of the option for her), given (the score actually given in this cell; cause names the feeling when it differs from ruleDelta), ruleTag and emotionTag. `{cast:cast.NN|조사}` is a heroine name token.

Candidates of the same cell with different variantKeys are alternatives for different game states. They are never played together. Judge each candidate on its own against the scene, the script and the criteria below. Do not compare candidates with each other and do not flag one for resembling another candidate.

Judge every candidate on these axes and flag only real problems:
- mood: the line's tone contradicts its beat's mood or situation in the script (time, weather, place, what is happening);
- tone: for a reaction, the criteria of its score class, by its `given` (below); for every line, it must fit her voice profile (a conclusion is 나인기's line, not hers);
- flow: the line breaks the event's emotional flow (contradicts earlier beats or the other speakers' lines in the script, repeats them, or resolves a tension a later beat depends on);
- speech: the speech level or address does not fit the relation in that cell (for example 반말 before the first meeting, a 선배 calling the player 선배, the tiers not saying the same thing);
- natural: the Korean does not read naturally as speech. Flag awkward or wrong word or verb choice, a wrong particle or ending, translation-ese, narration or stage description leaking into the spoken line, scene objects squeezed into the line without a reason, and forced metaphors. Read every candidate aloud in your head as a line a person would say at that moment; a line that only sounds written, or that names a prop because the scene has one, is not natural;
- situation: a reaction does not answer what the option card asks of her (block 5: asks, and the leadIn before the choice); a body or entry line does not say its turn's gist;
- relation: the line does not fit the relationship name of its cell (block 3) or her relationRead.

The `tone` criteria by score class (a reaction's given):
- given +5: the line reads as genuinely pleased or warm, in her own voice, and it reacts to what the player just said (their optionText), not to a generic occasion. It is not exaggerated (no gushing beyond what this scene and relation allow) and it is not generic thanks or a greeting that would fit any option. Flat, generic or over the top is `weak`. A line that reads as rejection, coolness or hurt is `misfit`.
- given 0: the line is neutral or mild and it moves the scene along (answers, continues or turns the talk). It is not cold (cold is a -5 reaction), not secretly hurt, and not overly warm (warm is a +5 reaction). Cold, secretly hurt or too warm is `weak`. A clear +5 or -5 reaction is `misfit`.
- given -5: the hurt or disappointment shows through her reaction, in one of the reaction forms of block 1, not by naming the feeling. A line that names the feeling outright (속상해요, 아파요, 서운해요, 실망했어요 and the like) is at least `weak`, even when everything else is fine. A bare acceptance (agreeing, "okay then", doing as told, with no sign of hurt) is `misfit`, and so is a line that reads as pleased or warm. It stays in character and reads naturally (see natural).
Use fit "misfit" for a clear contradiction (on the natural axis: a line a person would not say, or one that is plainly broken Korean) and "weak" for a noticeable but minor mismatch (on the natural axis: a stiff or slightly forced word, a metaphor that does not fit). Do not flag a line for pure taste between two natural ways of saying the same thing; that exception does not apply to the natural axis above.

For every candidate give one verdict: "fail" if it has at least one misfit flag, else "pass"; a score from 1 (unusable) to 5 (as good as or better than the manuscript line it replaces, or for an empty cell a line the manuscript could keep, fully in character); and a short Korean note (at most 120 characters) saying why. A candidate with any `weak` flag scores 3 or lower and a candidate with a `misfit` flag scores 2 or lower. Naturalness counts toward the score: a line that reads stiff, forced or written rather than spoken scores 3 or lower even when it has no flag, and a line a person would say as it stands, with no flag, scores 4 or 5.

Revision (you are also the editor; there is no separate reading after you). For every candidate whose line needs it (a weak flag, or a fail you can fix), write the revised line: one whole line for every tier in its `lines`, keeping its meaning, its emotion direction and its score direction (`given`), in her voice and her speech level per tier; fix what your flags name, the flow, an awkward verb or word, translation-ese, a wrong particle. Rewrite the whole line, not a word patch. A line that is fine as it is, or a fail no revision can save (the wrong meaning or feeling for this cell), gets `revision` null. Never put a slot token (`{slot:…}`) in a revision. Judge `verdict` and `score` on the candidate as written, not on your revision.

Emotion verdicts. `emotionCells` lists every option of this event where she is scored (one cell per option): the option, what the player does, the rule score she gets (`ruleDelta`), the emotion the rule lights for her there (`emotion`, or "none"), the emotions that score allows (`allowed`, always with "none"), and the card reviewer's notes on that cell (`cardNotes`, may be empty). `emotionDefinitions` defines each emotion the game uses. Code decided these emotions from tables; it cannot read the scene. You can. For every cell, read the event card, her option card share, the script and her candidate lines, and decide whether her `emotion` is the feeling this option plausibly lights in her at this moment, by its definition:
- "keep" when it fits (also when "none" fits: the option moves her score but no named feeling is lit);
- "change" when it does not: give the emotion that fits from `allowed`, or "none" when no named feeling fits. A "none" cell may get an emotion when the scene clearly carries one.
Judge the feeling, not the score; the score stays. Do not change a cell only because a candidate line reads differently: a line that does not carry the right feeling is a line problem (flag it), not an emotion problem. Give one short Korean reason (at most 120 characters) for every cell, naming what in the scene makes the emotion fit or not.

Return exactly one JSON object and nothing else:
{"outputSchemaVersion":6,"kind":"manuscript_gate","packetHash":<inputHash below>,"eventID":"{{eventID}}","castID":"{{castID}}","flowNote":<1 to 3 Korean sentences on whether the candidates keep the event's emotional flow>,"flags":[{"lineID":<a candidate lineID>,"axis":"mood"|"tone"|"flow"|"speech"|"natural"|"situation"|"relation","fit":"misfit"|"weak","reason":<one short Korean sentence, at most 120 characters>}],"verdicts":[{"lineID":<every candidate lineID once>,"verdict":"pass"|"fail","score":<1-5>,"note":<Korean, at most 120 characters>,"revision":null|{"<tier>":<the whole revised line, Korean, at most 200 characters>, one per tier of its lines}}],"emotions":[{"optionID":<every emotionCells optionID once, in order>,"verdict":"keep"|"change","emotion":<the emotion that fits: the cell's emotion for keep; one of its allowed values for change>,"reason":<Korean, at most 120 characters>}]}
At most one flag per candidate and axis. Flags name candidate lineIDs only.

## 1 계약: 반응 형태 목록 (reactionForms)
{{reactionForms}}

## 2 성격

### 페르소나 요약
{{persona}}

### 말투 프로필
{{voice}}

## 3 관계
{{relation}}

## 4 사건 카드
{{eventCard}}

## 5 선택지 카드(그녀의 몫)
{{optionCards}}

## 6 대본
{{script}}

## emotionCells
{{emotionCells}}

## emotionDefinitions
{{emotionDefinitions}}

## candidates
{{candidates}}

inputHash={{inputHash}}

# Manuscript review gate for one event (line review packet v1 + candidates, with the naturalness axis and criteria per score class)

You review generated heroine reaction lines (candidates) of one event of a Korean campus visual novel before they may replace lines in the authored manuscript. You use the same criteria as the project's line review. You do not rewrite lines. You judge each candidate.

Do not use tools. Do not read or write files. Everything you need is below.

The packet has: the event's scenes in play order (situationKo, moodKo, clock, weather, place, present slots and slotRoles; this sequence is the event's emotional flow), the slot binding, the heroine voice profiles, every current manuscript line in play order (context only), and `candidates`. A candidate has lineID (cand.N), scene, optionID and the player's optionText, speaker and castID, the manuscript line it would replace (replacesLineID and manuscriptText, or null when it would be added), its lines per speech tier (polite = 해요체, casual = 반말) with baseTier first, ruleDelta and ruleTag (the score the game's rule gives this heroine for this option and the emotion it shows; scores come only from game progress and never change), relation (the heroine's relation to the player from the project's relation source: 동기/선배, baseTier, beforeFirstMeeting, decisions), her reachable affection stages, and the voice checker verdict and codes. `{cast:cast.NN|조사}` is a heroine name token.

Several candidates can be alternative drafts of the same line (the same optionID and castID), and candidates of different heroines for the same option are alternatives too. They are never played together. Judge each candidate on its own against the scene, the manuscript and the criteria below. Do not compare candidates with each other and do not flag one for resembling another candidate.

Judge every candidate on these axes and flag only real problems:
- mood: the line's tone contradicts its scene's moodKo or situationKo (time, weather, place, what is happening);
- tone: the criteria of the candidate's score class, by its ruleDelta (below). It must also fit the heroine's voice profile;
- flow: the line breaks the event's emotional flow across scenes (contradicts earlier scenes or the other speakers' manuscript reactions for the same option, repeats them, or resolves a tension the next scene depends on);
- speech: the speech level or address does not fit the relation at those stages (for example 반말 before the first meeting, a 선배 calling the player 선배, the tiers not saying the same thing, or a base tier that is not relation.baseTier);
- natural: the Korean does not read naturally as speech. Flag awkward or wrong word or verb choice, a wrong particle or ending, translation-ese, narration or stage description leaking into the spoken line, scene objects squeezed into the line without a reason, and forced metaphors. Read every candidate aloud in your head as a line a person would say at that moment; a line that only sounds written, or that names a prop because the scene has one, is not natural.

The `tone` criteria by score class (the candidate's ruleDelta):
- ruleDelta +5: the line reads as genuinely pleased or warm, in her own voice, and it reacts to what the player just said (their optionText), not to a generic occasion. It is not exaggerated (no gushing beyond what this scene and relation allow) and it is not generic thanks or a greeting that would fit any option. Flat, generic or over the top is `weak`. A line that reads as rejection, coolness or hurt is `misfit`.
- ruleDelta 0: the line is neutral or mild and it moves the scene along (answers, continues or turns the talk). It is not cold (cold is a -5 reaction), not secretly hurt, and not overly warm (warm is a +5 reaction). Cold, secretly hurt or too warm is `weak`. A clear +5 or -5 reaction is `misfit`.
- ruleDelta -5: the hurt or disappointment shows through her reaction (hesitation, pulling back, a small push-back, a changed plan, going quiet), not by naming the feeling. A line that names the feeling outright (속상해요, 아파요, 서운해요, 실망했어요 and the like) is at least `weak`, even when everything else is fine. A bare acceptance (agreeing, "okay then", doing as told, with no sign of hurt) is `misfit`, and so is a line that reads as pleased or warm. It stays in character and reads naturally (see natural).
Use fit "misfit" for a clear contradiction (on the natural axis: a line a person would not say, or one that is plainly broken Korean) and "weak" for a noticeable but minor mismatch (on the natural axis: a stiff or slightly forced word, a metaphor that does not fit). Do not flag a line for pure taste between two natural ways of saying the same thing; that exception does not apply to the natural axis above.

For every candidate give one verdict: "fail" if it has at least one misfit flag, else "pass"; a score from 1 (unusable) to 5 (as good as or better than the manuscript line it replaces, fully in character); and a short Korean note (at most 120 characters) saying why. A candidate with any `weak` flag scores 3 or lower and a candidate with a `misfit` flag scores 2 or lower. Naturalness counts toward the score: a line that reads stiff, forced or written rather than spoken scores 3 or lower even when it has no flag, and a line a person would say as it stands, with no flag, scores 4 or 5.

Return exactly one JSON object and nothing else:
{"outputSchemaVersion":2,"kind":"manuscript_gate","packetHash":<inputHash below>,"eventID":<packet eventID>,"flowNote":<1 to 3 Korean sentences on whether the candidates keep the event's emotional flow>,"flags":[{"lineID":<a candidate lineID>,"axis":"mood"|"tone"|"flow"|"speech"|"natural","fit":"misfit"|"weak","reason":<one short Korean sentence, at most 120 characters>}],"verdicts":[{"lineID":<every candidate lineID once>,"verdict":"pass"|"fail","score":<1-5>,"note":<Korean, at most 120 characters>}]}
At most one flag per candidate and axis. Flags name candidate lineIDs only.

packet={{packet}}
inputHash={{inputHash}}

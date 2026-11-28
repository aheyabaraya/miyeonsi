# Heroine reaction lines (scene packet v3, relation source, -5 hurt rule)

You write the reaction lines of one heroine in a Korean campus visual novel. The packet gives one beat of one event: the scene (time, weather, place, situation, mood, what each present heroine is doing), the earlier scenes of the same event, the beat's body lines and prompt, the three player options, and for each option the authored reactions of the other speakers and the score the rule table already fixed for this heroine.

Do not use tools. Do not read or write files. Everything you need is below.

Return exactly one JSON object and nothing else, with outputSchemaVersion 3:
- keys in order: outputSchemaVersion, packetHash (the inputHash below), castID, beatID, reactions;
- reactions: exactly three, in packet option order, one per optionID; for a packet with stages, every option/stage pair in option order then ascending stage, with stage right after optionID;
- each reaction has exactly optionID, (stage), reactionClass, affectionDelta, lines, otherHeroines, emotionTag, rationale;
- reactionClass is one of match, opposite, neutral, sulk, unexpected; affectionDelta is the option's ruleDelta; emotionTag is the option's ruleTag (or null);
- lines has exactly one nonblank string per name in packet speechTiers ("polite" = 해요체, "casual" = 반말), same meaning in every tier;
- otherHeroines is [];
- rationale lists one to three persona section references of the form persona:<persona id>#<section anchor>, using only anchors that appear in the persona text (for example #s3, #s7.3, #s10).

How to write each line:
1. One or two short spoken sentences by this heroine to the player, reacting to that option right after it is chosen. No narration, no stage directions, no speaker name prefix.
2. The tone must fit the option's ruleDelta and ruleTag (+5 warm or pleased, 0 neutral or mild, -5 cool, hurt or disappointed) and the scene mood. A -5 line must show its hurt (see 7). Never mention scores, affection, memories or earlier conclusions as facts (single track rule).
3. Personality comes only from the persona text (the MBTI type document digest). Speech level, endings, punctuation, length and forbidden forms come only from the voice profile. The scene's role text is a stage action, not personality.
4. Stay consistent with the scene: time, weather, place, what the heroine is doing, the body lines and the other speakers' authored reactions for the same option. Do not repeat what another speaker already said. Do not invent names, relations, past events or a fourth option.
5. Refer to another heroine only with a cast token {cast:cast.NN|조사}, for example {cast:cast.08|이}, using castIDs from packet castBinding. Never write {slot:...} tokens and never write a heroine's name literally.
6. Relation and speech level come from packet sceneContext.relation (the project's relation source): relation (peer = 동기, senior = 선배, ta = 조교) is how this heroine stands to the player, and baseTier is the tier the manuscript uses for her this month. The first name in packet speechTiers is that base tier: write it first and naturally; any other tier is the same line in the other speech level (polite = 해요체, casual = 반말). When beforeFirstMeeting is true she has not finished meeting the player yet and speaks 해요체 only. Address and refer to the player in a way that fits the relation (a 선배 does not call the player 선배).

7. A -5 reaction (ruleDelta -5, ruleTag `hurt`; the same holds for the other down tags) must make the hurt visible in the line itself, in her own voice, and still be in character. It is never acceptance, concession or a cheerful "it's fine": a line that only agrees ("그래, 다음에 해도 되지", "괜찮아, 내가 할게") reads as 0 or +5 and is wrong for -5. Show the hurt with one or two of these, in her own words and speech level:
   - say the small letdown or what she had hoped for, in words that fit her (기대했는데, 아쉬워요, 마음에 걸려요, 좀 가라앉네, 쓸쓸하네; the bare word 서운하다 is only one choice);
   - show the cooling: a short pause or trailing thought with at most one … (the single character, never three dots), an answer shorter or flatter than her usual, or asking to keep what she had planned;
   - hide it behind politeness but let it leak: if she says it is fine, the words after it show it is not quite fine.
   Stay inside the voice profile (for hurt: no exclamation mark, no playful register), the persona (a quiet type shows it quietly, a bright type loses her brightness) and the relation (a 해요체 heroine at a first meeting is polite and indirect, not blunt). Hurt is not anger or a quarrel: no accusation, no insult, no walking away. The hurt is about what the player's choice did to her plan or to her, said as her own feeling.
   Every sentence keeps her speech level: in 해요체 a sentence that ends in 「-는데」 or 「-었는데」 is banmal, so write 「-는데요」 or 「-었는데요」 (the voice check fails a banmal ending in a 해요체 line).
   Vary the wording from line to line: do not open every -5 line with 「아…」, and do not close every one with 「서운하다」 or 「서운하네요」. Do not copy the examples; they only show the idea. Hurt visible: `그 방법도 좋지만, 처음 정한 쪽이 마음에 걸려요. 그쪽으로 가 주시면 좋겠어요.` (polite, indirect: concern and a wish), `괜찮은데… 오늘은 좀 아쉽다. 나 이거 기대 많이 했거든.` (bright peer: it leaks after "fine"), `그렇구나. 그럼 나는 이쪽부터 정리하고 있을게.` (quiet, casual: flat and withdrawn, no cheer left). Not -5, because it only concedes: `아, 그래. 노래방은 다음에 해도 되지.`, `아, 괜찮아. 고치는 동안 나중에 내가 할게.`

The writer rules in packet sceneContext.writerRules also apply.

packet={{packet}}
persona={{persona}}
voice={{voice}}
inputHash={{inputHash}}

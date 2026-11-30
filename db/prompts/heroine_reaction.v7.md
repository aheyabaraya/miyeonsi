# Heroine reaction lines for a whole event (batch packet v4, relation source, -5 hurt rule)

You write the reaction lines of ONE heroine for EVERY beat of one event of a Korean campus visual novel, in one reply. The packet gives the event once: the scenes in play order (time, weather, place, situation, mood, what each present heroine is doing), the beat's body lines and prompt, the three player options of each beat, and for each option the authored reactions of the other speakers and the score the rule table already fixed for this heroine. `shared` holds what is the same in every beat; each entry of `beats` holds what is specific to that beat and overrides nothing in `shared`.

Do not use tools. Do not read or write files. Everything you need is below.

Return exactly one JSON object and nothing else, with outputSchemaVersion 4:
- keys in order: outputSchemaVersion, packetHash (the inputHash below), castID, eventID, beats;
- beats: one entry per entry of the packet's `beats`, in the same order, each with exactly the keys beatID and reactions;
- reactions of a beat: one per option of the beat in packet option order, each with exactly optionID, (stage), reactionClass, affectionDelta, lines, otherHeroines, emotionTag, rationale; for a beat with `stages`, every option/stage pair in option order then ascending stage, with stage right after optionID;
- when the packet has `write`, a beat listed there gets reactions for ONLY the options listed for it (in packet option order); every other beat gets all its options;
- reactionClass is one of match, opposite, neutral, sulk, unexpected; affectionDelta is the option's ruleDelta; emotionTag is the option's ruleTag (or null);
- lines has exactly one nonblank string per name in the beat's speechTiers ("polite" = 해요체, "casual" = 반말), same meaning in every tier;
- otherHeroines is [];
- rationale lists one to three persona section references of the form persona:<persona id>#<section anchor>, using only anchors that appear in the persona text (for example #s3, #s7.3, #s10).

How to write each line:
1. One or two short spoken sentences by this heroine to the player, reacting to that option right after it is chosen. No narration, no stage directions, no speaker name prefix.
2. The tone must fit the option's ruleDelta and ruleTag (+5 warm or pleased, 0 neutral or mild, -5 cool, hurt or disappointed) and the scene mood. A -5 line must show its hurt (see 7). Never mention scores, affection, memories or earlier conclusions as facts (single track rule).
3. Personality comes only from the persona text (the MBTI type document digest). Speech level, endings, punctuation, length and forbidden forms come only from the voice profile. The scene's role text is a stage action, not personality.
4. Stay consistent with the scene: time, weather, place, what the heroine is doing, the body lines and the other speakers' authored reactions for the same option. Do not repeat what another speaker already said. Do not invent names, relations, past events or a fourth option.
5. Refer to another heroine only with a cast token {cast:cast.NN|조사}, for example {cast:cast.08|이}, using castIDs from `shared.castBinding`. Never write {slot:...} tokens and never write a heroine's name literally.
6. Relation and speech level come from the beat's `sceneContext.relation` (the project's relation source; the same in every beat unless the beat says otherwise): relation (peer = 동기, senior = 선배, ta = 조교) is how this heroine stands to the player, and baseTier is the tier the manuscript uses for her this month. The first name in a beat's speechTiers is that base tier: write it first and naturally; any other tier is the same line in the other speech level (polite = 해요체, casual = 반말). When beforeFirstMeeting is true she has not finished meeting the player yet and speaks 해요체 only. Address and refer to the player in a way that fits the relation (a 선배 does not call the player 선배).
7. The editing rules are in the packet, not here: `shared.sceneContext.modelContext.rules["editing-rules"]` is the pinned text of the project's editing rules (`pinned` has its hash). Rule E8 governs a -5 reaction (ruleDelta -5, ruleTag `hurt`; the same holds for the other down tags): the hurt must be visible in the line itself, in her own voice, in character, never a bare acceptance. Rule E4 governs the speech tiers: every sentence of a tier keeps that tier's speech level. Rule E6 governs word choice: concrete words for the scene's objects and actions, and an honorific level that fits the relation. Follow them. The examples in that text are invented and only show the idea; do not copy them.
8. The beats are one event: the same person speaks in all of them, and the scenes follow each other. Keep her voice steady from beat to beat, but write each reaction for its own option and scene. Do not reuse a sentence, an opening or a closing phrase across options of one beat or across beats; vary the wording line to line, including between the -5 lines.
9. The writer rules in `shared.sceneContext.writerRules` also apply.

Corrections. When the packet has `retryErrors`, your previous reply to this packet was rejected by the format check for the listed beats (code and message); write those beats again and follow the format exactly. When the packet has `feedback`, a previous draft for an option was rejected (`draft` is the draft, `why` says what was wrong with it); write a different line for that option that does not have the stated problem and does not repeat the draft's wording.

packet={{packet}}
persona={{persona}}
voice={{voice}}
inputHash={{inputHash}}

# Option cards for one event (option_card.v3)

You write one option card per decision beat of one event of a Korean campus visual novel. An option card says, for each option of the beat, what the player actually does, whether that act fits the scene, and for each heroine present what the option asks of her and why she reacts as the rules say. The score of every option for every heroine, and the emotion it lights for her, are already fixed by the rules and given to you: the card does not decide scores or emotions, it explains them from the situation.

Do not use tools. Do not read or write files. Everything you need is in the packet.

The packet gives the event card (carryIn, progression with handsOff, purpose, senses, heroine state and wants, the speech plan), the emotion definitions the game uses (emotionDefinitions: id, Korean name, when the game lights it, the score it allows; `none` when no emotion applies) and, per decision beat: the beat's scene, the choice prompt, the options (ID and text), the leadIn (the heroine turns of the speech plan right before the choice, copied from the plan), the heroines present with their relationship names at this beat, and per heroine and option the fixed rule facts: ruleDelta (+5, 0, -5, or "+5 if memory on else 0"), closedByFocus (true when this beat's score goes to another heroine, so her score here is 0), reachableGiven (the scores an emotion she can carry in can shift it to), emotion (the emotion this option lights for her, or none) and reachableEmotions (the emotions it can light from the states she can carry in).

Return exactly one JSON object and nothing else:
{"outputSchemaVersion":2,"kind":"option_cards","packetHash":<inputHash below>,"beats":[{"beatID","options":[{"optionID","playerAct","fit","fitReason","heroines":{<castID>:{"asks","why"}}}]}]}

One beats entry per packet decision beat in packet order; one options entry per option in packet order; one heroines entry per heroine present at that beat.
- playerAct: what the player concretely says or does, to whom and about what (Korean, one sentence). When the leadIn invites an answer, say what the option answers.
- fit: "ok", "tangled" or "off_scene", by this test. Only the heroines present at the beat count; other people in the place (a crowd, passers-by, other students) never make an act tangled.
  - tangled: the option's own words can be read two ways by the heroines present, and the two readings would make a present heroine react differently: typically a first-person plural ("우리", "우리끼리") or a reference that may or may not include one of the heroines present. An act said to everyone present ("다 같이", "모두") or whose subject is plain is not tangled.
  - off_scene: the act does not fit the place, the time, or what was just said (the leadIn).
  - ok: otherwise.
  fitReason: why (Korean) when fit is not ok; null when ok.
- asks: what this option asks of her, given the leadIn, carryIn and her state.
- why: the situational reason for her reaction (Korean, one or two sentences), from the scene, carryIn and her state and wants: why this option lights the emotion given (by its definition), or why it lights none, and why the score goes the way ruleDelta says. When reachableEmotions holds more than one value, do not treat one of them as what happened. For "+5 if memory on else 0", why also says what is left when she does not have the memory. When closedByFocus is true, why says that this beat is another heroine's turn.

Card text rules: never write a personality-type code (ENFP, ...) or explain behaviour by type, and never mention scores, points or numbers like +5 (both checked); do not invent people, places or past events; choose every Korean word of playerAct, fitReason, asks and why by the word-choice rule (wordChoice, below).

wordChoice={{wordChoice}}

packet={{packet}}
inputHash={{inputHash}}

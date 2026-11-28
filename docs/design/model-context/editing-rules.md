# Editing rules (model-context source `editing-rules`)

Status: 2026-11-28 (Founder). Read by every model run that revises or writes a heroine line: the editor reading (`gate read`, prompt `editor_reading.v3`) and the reaction generation (prompt `heroine_reaction.v6`). Both prompts point here and do not repeat these rules. The text is pinned in `docs/design/model-context/index.json`; a change to it needs `python3 -m db.tools.modelctx build` and a review of the change.

Every Korean example line below is invented for this document. None of them is a line of any packet. Never treat an example as a candidate line and never copy one into an answer.

## E1 A revision is a local edit of the draft

You change only the span your reading names: the flawed word, particle, ending or short phrase. Every other word of the draft stays as written. A tier gets one to three edits, and at most two words or phrases change in it. If one or two small edits do not fix the flaw, do not revise: keep the draft (`pass`) or, when the line does not fit the scene or the person at all, `reject`.

## E2 Keep what the draft says

Keep the draft's actions (verbs), its objects (nouns), its meaning, its emotion direction, what each sentence is (a question stays a question, an exclamation stays an exclamation) and the order and number of its sentences. Never add a sentence, a new idea or a new object. Never reorder words or sentences.

## E3 Never swap one action for another

A verb may change only to a more natural word for the SAME action. If the new verb names a different action (another thing being done, another object handled, another result), the edit is a rewrite and is not allowed: keep the draft.

The test: would a reader who sees both versions say "she is doing the same thing, only better said"? If not, the action changed.

- Same action, allowed: 「수건을 접어 둘게」 -> 「수건을 개어 둘게」 (fold); 「이 줄은 내가 고쳐 볼게」 -> 「이 줄은 내가 손봐 볼게」 (fix); 「그 얘기를 들으니까 마음이 조금 접히네」 -> 「…마음이 조금 무겁네」 (the same feeling, a more natural word).
- Different action, not allowed: 「이 화분은 내가 닦아 볼게」 -> 「이 화분은 내가 옮길게」 (wipe -> carry); 「안내문을 펼쳐 볼게」 -> 「안내문을 접어 둘게」 (unfold -> fold); 「끈은 내가 묶어 둘게」 -> 「끈은 내가 풀어 볼게」 (tie -> untie).
- The same holds for an object: a noun changes only to a more natural word for the same object (「안내문」 -> 「안내 글」), never to another object (「안내문」 -> 「입장권」).

## E4 Every speech tier gets the same edit

`polite` (해요체) and `casual` (반말) say the same thing. Make the same fix in both, each in its own speech level, so they still say the same thing. Never edit one tier and leave the other. Every sentence of a tier keeps that tier's speech level: in 해요체 an ending in 「-는데」 or 「-었는데」 is banmal, so write 「-는데요」 or 「-었는데요」.

## E5 Prefer the draft

If the draft already reads naturally, keep it. If you are not sure a change is better, keep it. A different but equally natural word is not a reason to edit. A natural confirming question (「…해 주시는 거죠?」) is not made better by turning it into a statement.

## E6 Word choice

- Use the concrete word for what the scene shows: the object that is on the table and what the people are physically doing. Read the beat's narration for both.
- The honorific level fits the relation and the first-meeting distance: -시-, 주시다, 해요체 endings, and how she addresses the player (a 선배 does not call the player 선배; a 해요체 heroine who has just met the player is polite and indirect, not blunt).
- Fix awkward verb choices, translation-ese and wrong particles or endings. Do not polish a natural line.
- All of these are fixed locally (E1) and keep the same action (E3).

## E7 Say it before you change it

For each edit, copy the verb of the span exactly as it is written in the span, copy the verb you put in its place exactly as it is written in your replacement, and say whether they are the same action. Write `false` when you are not sure: an edit that is not the same action is not made, and that is the right outcome. A span without a verb has no verb to copy (`null`), and its replacement has none either.

## E8 A -5 line shows the hurt

A -5 reaction (rule delta -5, tag `hurt`; the same holds for the other down tags) makes the hurt visible in the line itself, in her own voice, and stays in character. It is never acceptance, concession or a cheerful "it's fine": a line that only agrees (「그래, 이번엔 그렇게 하자」, 「괜찮아, 내가 할게」) reads as 0 or +5 and is wrong for -5. Show the hurt with one or two of these, in her own words and speech level:

- say the small letdown or what she had hoped for, in words that fit her (기대했는데, 아쉬워요, 마음에 걸려요, 좀 가라앉네, 쓸쓸하네; the bare word 서운하다 is only one choice);
- show the cooling: a short pause or trailing thought with at most one … (the single character, never three dots), an answer shorter or flatter than her usual, or asking to keep what she had planned;
- hide it behind politeness but let it leak: if she says it is fine, the words after it show it is not quite fine.

Stay inside the voice profile (for hurt: no exclamation mark, no playful register), the persona (a quiet type shows it quietly, a bright type loses her brightness) and the relation. Hurt is not anger or a quarrel: no accusation, no insult, no walking away. The hurt is about what the player's choice did to her plan or to her, said as her own feeling.

Vary the wording from line to line: do not open every -5 line with 「아…」 and do not close every one with 「서운하다」 or 「서운하네요」. The examples only show the idea; do not copy them.

- Hurt visible: 「그 방법도 좋지만, 처음 정한 쪽이 마음에 걸려요. 그쪽으로 가 주시면 좋겠어요.」 (polite, indirect: concern and a wish); 「괜찮은데… 오늘은 좀 아쉽다. 나 이거 기대 많이 했거든.」 (bright peer: it leaks after "fine"); 「그렇구나. 그럼 나는 이쪽부터 정리하고 있을게.」 (quiet, casual: flat and withdrawn, no cheer left).
- Not -5, because it only concedes: 「응, 알겠어. 이번엔 네 쪽으로 하자.」, 「아, 괜찮아. 포스터는 내가 나중에 붙일게.」

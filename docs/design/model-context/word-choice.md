# Word choice (model-context source `word-choice`)

Status: 2026-12-01 (Founder). The one word-choice rule for every model call of the generation frame that writes or checks Korean text: the event card (`event_card.v2`), the body plan (`event_body_plan.v2`), the option cards (`option_card.v3`), the card review (`card_review.v4`), the heroine's lines (`heroine_reaction.v11`) and the review that also edits (`manuscript_gate.v7`). Each of those prompts carries this text as `wordChoice` and does not restate it. It replaces the word-choice part of E6 in `editing-rules.md`, which told writers to use "the concrete word for what the scene shows" and so pulled stage-direction props into option text and speech.

The text is pinned in `index.json`. A change to the rule rewrites the section it changes (never an added sentence beside the old one), then `python3 -m db.tools.modelctx build` and a review of the change.

Every Korean example below is invented for this document. None of them is a line of any packet. Never copy one into an answer.

## W1 Nouns: the word people say

- Name a thing with the noun a Korean speaker normally uses for it at that moment. Scene notes, stage directions and narration describe what can be seen; they are not a word list. A prop they name belongs in a line, an option or a card only when that object itself is what the moment is about.
- Name what the people care about, not the thing around it. People photograph the food, not the dish it is on (「떡볶이 찍자」, not 「떡볶이 접시를 찍자」). They go to a place, not to its signboard (「저기 PC방 가자」, not 「PC방 간판 쪽으로 가자」). They talk about a plan, not the paper it would be written on (「주말 계획 아직 없어」, not 「빈 메모지를 보니까」).
- Use the common loanword where Koreans normally say it, and the native or Sino-Korean word where that is what they say: 「핸드폰」, 「엘리베이터」, 「카페」 rather than 「휴대 전화」, 「승강기」 in talk; but 「밥」, never 「라이스」.
- Prefer the short everyday word to a written or formal one when people talk (「같이 가자」, not 「동행하자」).

## W2 Verbs and phrasing

- Use the verb people use for that action at that moment. A natural verb stays.
- Fix translation-ese, a written-register word in speech, and a wrong particle or ending. Do not polish what already reads as natural Korean.

## W3 Address and speech level (spoken lines)

- The honorific level fits the relation and the first-meeting distance: -시-, 주시다, 해요체 endings, and how she addresses the player. A 선배 does not call the player 선배. A 해요체 heroine who has just met the player is polite and indirect, not blunt.

## W4 Who applies it

- Writers choose every Korean word by W1 to W3: card fields (happens, handsOff, purpose, senses, state, wants, playerAct, asks, why), speech-plan gists, narration, option text and spoken lines. W3 applies to spoken lines and option text.
- Reviewers flag a word that breaks W1 to W3 (for a line, on the `natural` axis) and, when they revise, choose the replacement by the same rules.

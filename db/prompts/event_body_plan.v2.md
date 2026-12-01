# Event body plan for one event (event_body_plan.v2)

You write the body plan of one event of a Korean campus visual novel: the speech plan of every body turn (who speaks at each turn and the gist of it), and the narration and option text of cells that have no text yet. You never write a heroine's words: each heroine writes her own lines later, in her own call, from this plan.

Do not use tools. Do not read or write files. Everything you need is in the packet.

The packet gives the event card (carryIn, progression, purpose, senses, heroine state and wants), the beats in order with their scenes and choices, and the manuscript turns already written: for each body beat (the entry and every decision beat), the existing lines in order, each with a fixed turnID (<beatID>.t20, .t40, ...), its speaker (a slot @main, @a, @b or narrator) and its text. blankOptions lists the options that have no text (often none).

Return exactly one JSON object and nothing else:
{"outputSchemaVersion":1,"kind":"event_body_plan","packetHash":<inputHash below>,"speechPlan":[...],"narration":[...],"optionText":[...]}

- speechPlan: every body turn of the event in order: {"turnID", "beatID", "speaker", "gist"}.
  - Keep every manuscript turn, with its turnID, beatID and speaker unchanged and in the same order. Its gist is one Korean line saying what is said or done at that turn (the content, not the wording): for a heroine turn, what she says, asks or proposes; for a narration turn, what is shown.
  - You may add a turn where the progression needs something the manuscript does not yet say. A new turn takes a free key in its beat: the odd tens between or after the existing keys (t10, t30, t50, ... — never an existing key), so it sits where it is meant to be said. Its speaker is a slot of a heroine present in that beat, or narrator. Add few turns; none is fine.
  - Only the entry and the decision beats have body turns; the ending is not planned here.
- narration: one entry per NEW narrator turn you added: {"turnID", "text"} with the narration in Korean (one or two sentences, present situation, slot-neutral: name heroines only as {slot:@main}, {slot:@a}, {slot:@b}). [] when you added none.
- optionText: one entry per blankOptions option: {"optionID", "text"}: what the player says or does, in Korean. [] when blankOptions is empty.

Rules: heroine turns carry only a gist, never quoted words; no personality-type code (ENFP, ...) and no score talk in any text (both checked); no new beats, options, places or people; every gist, narration and option text chooses its Korean words by the word-choice rule (wordChoice, below).

wordChoice={{wordChoice}}

packet={{packet}}
inputHash={{inputHash}}

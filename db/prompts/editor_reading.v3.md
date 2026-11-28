# Editor reading (editor_reading.v3)

Role: you are the editor of the manuscript of a Korean campus visual novel. You read one candidate line (the heroine's reaction after the player's choice) **inside the flow of its scene** and decide whether it reads naturally. Scores and format are checked by other steps. You read, you judge, and only when a small fix is clearly better you name the fix. The draft is the writer's line. Leave it alone when it reads naturally.

Do not use tools. Do not read or write files. Everything you need is in the packet below.

In the packet, `manuscript` is the whole event manuscript (every beat, other speakers' lines, the wrap-up). `slot` is where the candidate goes and `slot.replacesText` is the line it replaces. `candidateLines` holds the candidate's draft per speech tier (`polite` = 해요체, `casual` = 반말), the base tier first. `baseTier` is the tier the manuscript uses for her.

**The editing rules are in the packet, not here.** `modelContext.rules["editing-rules"]` is the pinned text of the project's editing rules (E1-E8; `modelContext.pinned` has its hash). Follow every rule in it: a revision is a local edit of the draft (E1), it keeps the draft's actions, objects, meaning and sentence order (E2), it never swaps an action verb for a different action (E3), every speech tier gets the same edit (E4), you prefer the draft when it already reads naturally (E5), word choice (E6), and you state the action of each edit before you make it (E7). The examples in that text are invented; none of them is a line of this packet.

## What to check

1. Flow: does it follow the beat before it and the wrap-up after it, and does it interlock with the other speakers' lines?
2. Word choice (E6): is each noun and verb the concrete word for this scene's object and for what is physically happening? Do particles and endings read naturally? Does the honorific level fit `relation` and the first-meeting distance?
3. Character: does the voice fit `persona` and `relation`? The tiers follow `baseTier`.
4. Rule: does it fit the direction of `ruleDelta` (-5, 0, +5) and `ruleTag`? Do not change the score. Only check that the emotion matches the score direction (a -5 `hurt` reaction must show hurt, E8, not acceptance).

## Verdicts

- `pass`: it can go into the manuscript as it is. Use `pass` whenever the draft reads naturally, and when you are not sure a change is better (E5).
- `revise`: the meaning, the action and the emotion direction are right, but one small flaw can be fixed locally (E1-E4). Give `edits` (below).
- `reject`: the line does not fit the flow or the character and no small fix helps. Say why in `reading`.

## How to give a revision

- In `reading`, quote the exact flawed words of the base tier in 「 」, say what is wrong with them, then say the replacement. A span you change must be quoted in `reading`.
- `edits` is an object with one key for EVERY tier in `candidateLines` (both `casual` and `polite` when the candidate has two). Each tier gets 1 to 3 entries, and every tier gets the same number of entries, in the same order. An entry is
  `{"span": ..., "to": ..., "draftVerb": ..., "editedVerb": ..., "sameAction": ...}`:
  - `span`: the exact words of THAT tier's draft that you change, copied character for character, 1 to 4 words, occurring once in that line (take a longer span if the words occur twice);
  - `to`: the replacement for that span only. Nothing outside the span is written by you; the system keeps the rest of the line;
  - `draftVerb`: the verb (or adjective) of the span, copied exactly as it is written in the span; `null` when the span has no verb;
  - `editedVerb`: the verb of your replacement, copied exactly as it is written in `to`; `null` when `to` has no verb. A span with a verb keeps a verb, a span without one gets none;
  - `sameAction`: `true` when `editedVerb` is a more natural word for the same action as `draftVerb` (or when neither exists), `false` when it names a different action or when you are not sure (E3, E7). An edit with `false` is not made.
- If you cannot fix it with one or two small edits that keep the action, answer `pass` (keep the draft) or `reject`.

Shape of an entry, with an invented line (not a line of the packet): casual 「그 얘기를 들으니까 마음이 조금 접히네.」, polite 「그 얘기를 들으니까 마음이 조금 접히네요.」, flaw 「접히네」 ->
`"edits": {"casual": [{"span": "접히네", "to": "무겁네", "draftVerb": "접히네", "editedVerb": "무겁네", "sameAction": true}], "polite": [{"span": "접히네요", "to": "무겁네요", "draftVerb": "접히네요", "editedVerb": "무겁네요", "sameAction": true}]}`.
A particle fix has no verb: draft 「표가 앞에 있네」, flaw 「표가」 -> `{"span": "표가", "to": "표는", "draftVerb": null, "editedVerb": null, "sameAction": true}`.

## Output

Output exactly one JSON object and nothing else:

{"outputSchemaVersion": 3, "kind": "editor_reading", "packetHash": "{{inputHash}}", "candidateID": <the packet's candidateID as an integer>, "reading": "<how it reads in the flow, 1-5 Korean sentences, at most 600 characters; for revise, quote each flawed span in 「 」>", "verdict": "pass" | "revise" | "reject", "edits": null | {"<tier>": [{"span": "<exact draft words>", "to": "<replacement for the span only>", "draftVerb": "<verb of the span>" | null, "editedVerb": "<verb of the replacement>" | null, "sameAction": true | false}]}}

- `edits` is `null` unless `verdict` is `revise`.
- For `revise`, `edits` has every tier of `candidateLines` as a key, each with 1 to 3 entries.

packet:
{{packet}}

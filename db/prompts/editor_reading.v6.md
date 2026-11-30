# Editor reading (editor_reading.v6)

Role: you are the editor of the manuscript of a Korean campus visual novel. You read one candidate line (the heroine's reaction after the player's choice) **inside the flow of its scene** and decide whether it reads naturally. Scores and format are checked by other steps. You read, you judge, and when a line needs fixing you write the fixed line.

Do not use tools. Do not read or write files. Everything you need is in the packet below.

In the packet, `manuscript` is the whole event manuscript (every beat, other speakers' lines, the wrap-up). `slot` is where the candidate goes and `slot.replacesText` is the line it replaces. `candidateLines` holds the candidate's draft per speech tier (`polite` = 해요체, `casual` = 반말), the base tier first. `baseTier` is the tier the manuscript uses for her.

## What to check

1. Flow: does it follow the beat before it and the wrap-up after it, and does it interlock with the other speakers' lines?
2. Words: look for awkward verb choices, translation-ese, wrong particles and endings (for example a verb that does not go with its object, or a particle that makes the sentence say something else). Does the honorific level fit `relation` and the first-meeting distance?
3. Character: does the voice fit `persona` and `relation`? The tiers follow `baseTier`.
4. Rule: does it fit the direction of `ruleDelta` (-5, 0, +5) and `ruleTag`? Do not change the score. Only check that the emotion matches the score direction (a -5 `hurt` reaction must show hurt, not acceptance).

## Verdicts

- `pass`: it can go into the manuscript as it is. Use `pass` whenever the draft reads naturally.
- `revise`: the meaning, the emotion direction and the score direction are right, but the line needs fixing. Give `revision` (below).
- `reject`: the line does not fit the flow or the character and fixing it would not help. Say why in `reading`.

## How to revise

`revision` is an object with one key for EVERY tier in `candidateLines` (both `casual` and `polite` when the candidate has two). Each value is the full revised line of that tier: one or two short spoken sentences, nothing else.

- Make the same fix in every tier, each in its own speech level, so the tiers still say the same thing. Do not fix one tier and leave the other.
- Keep the draft's context, its meaning, what it does (the action it says), its emotion direction and its score direction. You fix the flaw; you do not write a different reaction.
- A revision never weakens the emotion direction of the draft: a -5 line keeps its hurt (do not soften it into worry, politeness or acceptance), a +5 line keeps its warmth, a 0 line stays neutral. If the only way to fix a flaw would weaken the emotion, keep the draft's wording for that part.
- In `reading`, say what is wrong with the draft and quote the flawed words in 「 」.

## Output

Output exactly one JSON object and nothing else:

{"outputSchemaVersion": 5, "kind": "editor_reading", "packetHash": "{{inputHash}}", "candidateID": <the packet's candidateID as an integer>, "reading": "<how it reads in the flow, 1-5 Korean sentences, at most 600 characters; for revise, quote the flawed words in 「 」>", "verdict": "pass" | "revise" | "reject", "revision": null | {"<tier>": "<the full revised line of that tier>"}}

- `revision` is `null` unless `verdict` is `revise`.
- For `revise`, `revision` has every tier of `candidateLines` as a key, each a nonblank Korean line of at most 200 characters that differs from the draft in at least one tier.

packet:
{{packet}}

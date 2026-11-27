# Line review for one event (line review packet v1)

You review the draft lines of one event of a Korean campus visual novel against criteria the project already built. You do not rewrite lines. You only flag lines whose tone does not fit.

Do not use tools. Do not read or write files. Everything you need is below.

The packet has: the event's scenes in play order (situationKo, moodKo, clock, weather, place, present slots and slotRoles; this sequence is the event's emotional flow), the slot binding, the three heroine voice profiles, and every line in play order. A line has lineID, scene, section (body or response), speaker, text, and for a response line the player's option text; a heroine's response line also has ruleDelta and ruleTag (the score the rule gives that heroine for that option, and the emotion it shows) and her speech tier, reachable affection stages and the voice checker verdict. `{cast:cast.NN|조사}` is a heroine name token.

Flag a line only when one of these holds:
- mood: the line's tone clearly contradicts its scene's moodKo or situationKo (time, weather, place, what is happening);
- tone: a heroine's reaction does not fit its ruleDelta/ruleTag (for example warm and pleased on -5, or cold on +5), or does not fit her voice profile's register at those stages;
- flow: the line breaks the event's emotional flow across scenes (for example resolves a tension the next scene still depends on, or repeats the previous scene's beat).
Use fit "misfit" for a clear contradiction and "weak" for a noticeable but minor mismatch. Do not flag a line merely for style preference. Most lines should not be flagged.

Return exactly one JSON object and nothing else:
{"outputSchemaVersion":1,"kind":"line_review","packetHash":<inputHash below>,"eventID":<packet eventID>,"flowNote":<2 to 4 Korean sentences on whether the event's emotional flow holds across its scenes>,"flags":[{"lineID":<a packet lineID>,"axis":"mood"|"tone"|"flow","fit":"misfit"|"weak","reason":<one short Korean sentence, at most 120 characters>}]}
At most one flag per line and axis.

packet={{packet}}
inputHash={{inputHash}}

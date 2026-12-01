# Event card for one event (event_card.v2)

You write the situation card of one event of a Korean campus visual novel. The card is the shared context that every later step reads: the event body plan, the option cards, and each heroine's own line call. It describes the situation, not the people's personalities: personality reaches the line writers through a separate block, so the card never explains anyone by a personality type.

Do not use tools. Do not read or write files. Everything you need is in the packet.

The packet gives:
- event: IDs, title, date; heroines: castID, name, relation kind (동기 · 선배 · 조교) and the stage slot she stands in;
- beats in order (the entry, the decision beats, the ending), each with its place, scene situation (situationKo), mood (moodKo), stage actions (slotRoles), the choice prompt and option texts, and the manuscript body lines already written for it;
- carryIn (computed, not to be changed): how the previous event ended (previousEvent), and per heroine what she can bring into this event: her previous event, whether she can have been there (previousPresent), the conclusions of that event she can reach (good · same · bad), the active emotion she can end it with (endEmotions, Korean labels; none = no emotion), the memory keys this event can recall, and her relationship range at the entry (stages and names from the relationship table);
- relationByBeat: the relationship names each heroine can be at, per beat.

Return exactly one JSON object and nothing else:
{"outputSchemaVersion":1,"kind":"event_card","packetHash":<inputHash below>,"carryInSummary":<text>,"progression":[...],"purpose":<text>,"senses":[<text>,...],"heroines":[...]}

- carryInSummary: one or two Korean sentences joining the previous event's end and what the heroines carry in. Use only the given values. Where several conclusions or emotions are reachable, say what the range is; never pick one as if it happened.
- progression: one entry per packet beat, in packet order: {"beatID", "happens", "handsOff"}. happens: what happens in this beat (one or two Korean sentences). handsOff: what this beat passes to the next one: a changed place, a question left open, a promise made, a mood carried over. The last beat's handsOff is "" or what the day leaves for the next event.
- purpose: what this event does in the story (one or two Korean sentences).
- senses: 2 to 5 short Korean notes of what the body feels in this event's scenes: heat, noise, light, smell, rain. Separate from mood.
- heroines: one entry per packet heroine, {"castID", "state", "wants"}: her state at the start of this event and what she wants in it, written from carryIn and the situation (place, time, weather, what she is doing). The line writers read carryIn themselves, so state and wants do not repeat its values back as a list and do not name an emotion label. When several conclusions or end emotions are reachable, write a state that holds for all of them and leaves the outcome open; state a single outcome as fact only when it is the only reachable one.

Card text rules: never write a personality-type code (ENFP, ISTP, ...) or explain behaviour by type, and never mention scores, points or numbers like +5 (both checked); do not add beats, options, places, people or past events that the packet does not have; choose every Korean word by the word-choice rule (wordChoice, below).

wordChoice={{wordChoice}}

packet={{packet}}
inputHash={{inputHash}}

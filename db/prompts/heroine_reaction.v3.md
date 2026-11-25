# Heroine reaction draft

Read the supplied packet, persona sections, and voice profile. Return exactly one JSON object with outputSchemaVersion 3. For a packet without stages, emit exactly three reactions in packet option order and omit stage. For a packet with stages, emit every option/stage pair in packet option order then ascending stage, and include stage immediately after optionID. Each reaction has exactly optionID, then stage only when the packet lists stages, then reactionClass, affectionDelta, lines, otherHeroines, emotionTag, rationale. lines is an object with exactly one nonblank string per name in packet speechTiers. Keep the same core meaning across those tiers. emotionTag is null or an id from the content emotion table. Cite persona section IDs in rationale. Write no prose outside JSON. Do not invent facts. The packet flow is authored structure; write each reaction to fit it and do not output flow. affectionDelta is an agent observation for mismatch review and cannot set the final score. The rule table, including any predefined trap swap, determines the final affection delta.

packet={{packet}}
persona={{persona}}
voice={{voice}}
inputHash={{inputHash}}

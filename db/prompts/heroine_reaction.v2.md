# Heroine reaction draft

Read the supplied packet and persona sections. Return exactly one JSON object with outputSchemaVersion 2. For a packet without stages, emit exactly three reactions in packet option order and omit stage. For a packet with stages, emit every option/stage pair in packet option order then ascending stage, and include stage immediately after optionID. Each reaction has exactly optionID, then stage only when the packet lists stages, then reactionClass, affectionDelta, line, otherHeroines, emotionTag, rationale. emotionTag is null or one of sulk, jealousy, hurt, disappointment, wariness, flutter, moved. Cite persona section IDs in rationale. Write no prose outside JSON. Do not invent facts. The packet flow is authored structure; write each reaction to fit it and do not output flow. The rule table, including any predefined trap swap, determines the final affection delta; your proposed affectionDelta cannot approve or change it.

packet={{packet}}
persona={{persona}}
voice={{voice}}
inputHash={{inputHash}}

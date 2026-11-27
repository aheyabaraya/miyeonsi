# Scene draft for one event (scene packet v1)

You draft the scenes of one event of a Korean campus visual novel: an entry scene, one scene per template beat, and an ending scene. The packet gives the event template the score calculator already uses (beats in order, each beat's place, present slots, choice kind, options, score focus and flow), the calendar date, the slot-to-heroine binding, the location registry with planning-document page numbers and their extracted text, the scene enums, each beat's fixed choiceAxis, the previous event's ending situation, and writer rules.

Do not use tools. Do not read or write files. Everything you need is below.

Return exactly one JSON object and nothing else:
{"outputSchemaVersion":1,"kind":"scene_draft","packetHash":<inputHash below>,"eventID":<packet eventID>,"title":<Korean event title>,"flowBasis":[<1 to 4 Korean sentences: why this weather, time and presence, from the previous event and the planning pages>],"scenes":[...]}

scenes: first the entry scene (sceneID "<eventID>.entry", kind "entry"), then one scene per template beat in template order (sceneID = the beatID, kind "beat"), then the ending scene (sceneID "<eventID>.ending", kind "ending"). Each scene has exactly these keys:
- sceneID, kind;
- clock "HH:MM" (scenes run forward in time through the day);
- season, weather, timeOfDay: values from packet enums; season must fit the month;
- location: {"id","nameKo","spot","sourcePage"} where id, nameKo and sourcePage are copied from one location registry entry and spot is a short Korean place detail. A beat scene's location must match the beat's place;
- present: for a beat scene exactly the beat's slots in the same order; for the entry scene a subset of all slots; for the ending scene [] (the ending is the dorm room with the ghost 나인기 only);
- do not output choiceAxis: the pipeline copies each beat's choiceAxis from the template (packet template.beats[].choiceAxis), so write the scene to fit it;
- situationKo: 2 to 4 Korean sentences of what is happening, slot-neutral: name people only with {slot:@main}, {slot:@a}, {slot:@b} tokens, never with a name;
- slotRoles: {slot: short Korean stage action} for slots in present only (an action, not personality);
- moodKo: a short Korean phrase for the mood;
- adaptation: list of Korean notes for anything not in the planning document (game adaptation);
- sourceNote: Korean note naming the planning-document page(s) used;
- the ending scene also has "speaker": "naingi".

Rules: do not invent heroine names, relations, past events, new places outside the registry, or new options. Keep score and choice structure exactly as the template says; you only write the scene around it. Keep the same day and continuity with the previous event's ending.

packet={{packet}}
inputHash={{inputHash}}

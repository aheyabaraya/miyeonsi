"""Pure, deterministic situational view model. Never imports the narrative reducer.
Coordinates target the existing 1600x900 virtual canvas, scaled by Ren'Py.
Supporting voices remain labelled voices, never substituted character portraits.
"""

# Scene-fill mock (docs/design/scene-fill/mock/m03-b5.jpg): final portraits shown 540x720,
# tops at y=240 (bottom 960, cropped by the 900 canvas), centres by count.
PORTRAIT_SAY_X = {1: [800], 2: [528, 1072], 3: [320, 800, 1280]}
PORTRAIT_CHOICE = {1: ([340], 1.0, 960), 2: ([230, 600], .8, 900), 3: ([160, 400, 640], .6, 860)}


def compose(actor_ids, speaker_id, participants, choosing, scene, name_for, speaker_actor=None, portrait=False):
    actors = list(dict.fromkeys(actor_ids))
    if len(actors) > 3:
        keep = set(actors[:3])
        if speaker_actor in actors and speaker_actor not in keep:
            keep.remove(actors[2])
            keep.add(speaker_actor)
        actors = [actor for actor in actors if actor in keep]
    count = len(actors)
    if choosing:
        xs = [340] if count == 1 else ([250, 595] if count == 2 else [170 + i * 230 for i in range(min(count, 3))])
        zoom = 1.48 if count == 1 else .78 if count == 2 else .60
        bottom = 1260 if count == 1 else 920
    else:
        xs = [900] if count == 1 else ([490, 1120] if count == 2 else [310 + i * 490 for i in range(min(count, 3))])
        zoom = 1.48 if count == 1 and scene != 'dorm_evening' else 1.22 if count == 1 else 1.0 if count < 3 else .78
        bottom = 1320 if zoom >= 1.4 else 1190 if zoom > 1 else 1030
    if portrait and count:
        if count >= 3 and not choosing:
            # Scene-fill mock: the event's main heroine (first listed) stands in the centre.
            actors = [actors[1], actors[0]] + actors[2:]
        if choosing:
            xs, zoom, bottom = PORTRAIT_CHOICE[min(count, 3)]
        else:
            xs, zoom, bottom = PORTRAIT_SAY_X[min(count, 3)], 1.0, 960
    shown = actors[:len(xs)]
    voices = list(dict.fromkeys(participants))
    if speaker_id not in ('narrator', None) and speaker_id not in voices:
        voices.append(speaker_id)
    # Keep the active voice visible without requiring all thirteen members at once.
    if len(voices) > 4:
        keep = set(voices[:4])
        if speaker_id in voices and speaker_id not in keep:
            keep.remove(voices[3])
            keep.add(speaker_id)
        voices = [sid for sid in voices if sid in keep][:4]
    return {'composition': 'closeup' if count == 1 else 'two_shot' if count == 2 else 'ensemble' if count > 2 else 'environment',
            'environment': scene, 'choice': bool(choosing),
            'actors': [_portrait_actor(actor, x, bottom, zoom) if portrait else {'actorID': actor, 'x': x, 'bottom': bottom, 'zoom': zoom,
                        # Conservative head/face region for the current 2:3 owned art.
                        # Includes eyes and mouth; no overlay may intersect this region.
                        'faceSafe': (x - 333*zoom + .20*666*zoom,
                                     bottom - 998*zoom + .05*998*zoom,
                                     .65*666*zoom, .42*998*zoom)} for actor, x in zip(shown, xs)],
            'participants': [{'speakerID': sid, 'name': name_for(sid), 'active': sid == speaker_id} for sid in voices]}


def _portrait_actor(actor, x, bottom, zoom):
    # Final portraits are 540x720 head-and-shoulders; the face sits in the upper half.
    w, h = 540 * zoom, 720 * zoom
    return {'actorID': actor, 'x': x, 'bottom': bottom, 'zoom': zoom,
            'faceSafe': (x - .25 * w, bottom - h + .08 * h, .5 * w, .38 * h)}

"""Event fields shared by the production and test format-5 converters."""
import copy

# These fields are represented by the format-5 title key or expanded node graph.
GRAPH_FIELDS = frozenset((
    'title', 'scene', 'lines', 'after', 'choice', 'reasonVariantLines',
    'reasonVariants', 'entryNodeID', 'completionNodeID', 'graphBinding',
    'start', 'nodes', 'beats', 'beatChain',
))


# Beat fields a format-5 `beats[]` row keeps from the authored beat chain (one list for the exporter and
# the test converter): presentation, the stage cast (also by choice) and the score-focus skip condition.
BEAT_FIELDS = ('id', 'order', 'scene', 'sceneInfo', 'audio', 'video', 'activeCastIDs', 'activeCastByChoice', 'showWhen')


def copy_fields(event, classify, contract_error):
    """Keep every non-document event field not replaced by the node graph."""
    result = {}
    for field, value in event.items():
        if field in GRAPH_FIELDS:
            continue
        try:
            kind = classify('events[].' + field)
        except contract_error:
            # A branch may add a field before its contract classification lands.
            # Preserve it here; catalog compilation still requires classification.
            kind = 'S'
        if kind != 'D':
            result[field] = copy.deepcopy(value)
    return result


def encode_display(event, eid, put):
    """Move authored badge and audio caption text to the text table."""
    info = event.get('sceneInfo')
    if isinstance(info, dict):
        for field in ('weather', 'clock', 'place'):
            if isinstance(info.get(field), str):
                info[field + 'Key'] = put('event.%s.scene.%s' % (eid, field), info.pop(field))
    for index, cue in enumerate(_audio_cues(event)):
        if isinstance(cue, dict) and isinstance(cue.get('captionKo'), str):
            cue['captionKey'] = put('event.%s.audio.%d.caption' % (eid, index), cue.pop('captionKo'))


def decode_display(event, text):
    info = event.get('sceneInfo')
    if isinstance(info, dict):
        for field in ('weather', 'clock', 'place'):
            key = info.pop(field + 'Key', None)
            if key is not None:
                info[field] = text(key, allow_empty=True)
    for cue in _audio_cues(event):
        if isinstance(cue, dict) and 'captionKey' in cue:
            cue['captionKo'] = text(cue.pop('captionKey'), allow_empty=True)


def _audio_cues(event):
    audio = event.get('audio')
    if isinstance(audio, list):
        return audio
    if isinstance(audio, dict) and isinstance(audio.get('cues'), list):
        return audio['cues']
    return ()

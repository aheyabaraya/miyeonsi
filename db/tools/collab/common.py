"""Pure helpers shared by the collab commands and the site builder (no repository writes)."""
import re

CAST_NAMES = {'cast.01': '새얀', 'cast.04': '루아', 'cast.08': '나츠'}


class CheckFailure(Exception):
    def __init__(self, code, message):
        self.code, self.message = code, message
        super().__init__(message)


def pointer(parts):
    return '/' + '/'.join(str(part).replace('~', '~0').replace('/', '~1') for part in parts)


def pointer_parts(value):
    if not isinstance(value, str) or not value.startswith('/') or value == '/':
        raise CheckFailure('PATCH_PATH', 'JSON pointer가 올바르지 않습니다: ' + str(value))
    parts = value[1:].split('/')
    if any(re.search(r'~(?![01])', part) for part in parts):
        raise CheckFailure('PATCH_PATH', 'JSON pointer 이스케이프가 올바르지 않습니다: ' + value)
    return [part.replace('~1', '/').replace('~0', '~') for part in parts]


def row_group(parts):
    label = {'lines': '본문', 'linesByFocus': '초점 줄', 'conclusions': '결론',
             'prompt': '질문'}.get(parts[0], parts[0])
    if parts[0] == 'options' and len(parts) >= 2:
        label = '선택지 ' + str(parts[1])
        if 'reactions' in parts: label += ' 반응'
        if 'memoryLines' in parts: label += ' 기억 줄'
        if 'reactionsByFocus' in parts: label += ' 초점 반응'
        if 'textByFocus' in parts: label += ' 초점 글'
        if 'variants' in parts: label += ' 변형'
    for part in parts:
        if part in CAST_NAMES: label += '(' + CAST_NAMES[part] + ')'
    if parts[0] == 'conclusions' and parts[-1] in ('good', 'same', 'bad'):
        label += '·' + {'good': '좋음', 'same': '보통', 'bad': '나쁨'}[parts[-1]]
    return label


def text_rows(scene):
    """Every editable string of a lines-file scene object (not sceneID, key, speaker, voiceOff, generated or turn).

    lineArray: pointer of the line array when the row is the text of a {speaker, text} line item, else None.
    voiceOff: that line item's per-line voice rule exceptions.
    turn: the body line's turn ID (generation frame PR 6 `turn`, an ID the promotion writes, never an editable row).
    variantKey: the key of a keyed reaction line (PR 6 `variants: [{key, text, generated?}]`); its speaker is the base
    reaction's, but the variant row does not offer the speaker (speakerPath None). A promoted variant (`generated`) is
    locked like a promoted line.
    """
    rows = []
    option_keys = [o.get('key', str(i)) for i, o in enumerate(scene.get('options', []))]
    def walk(value, parts=(), speaker=None, speaker_path=None, line_item=None, owner=None):
        if isinstance(value, dict):
            if isinstance(value.get('speaker'), str):
                speaker = value['speaker']
                speaker_path = pointer(parts + ('speaker',))
            for key, item in value.items():
                if key in ('sceneID', 'key', 'speaker', 'voiceOff', 'generated', 'turn'): continue
                walk(item, parts + (key,), speaker, speaker_path, value if key == 'text' and line_item is value else None,
                     value if key == 'text' else None)
        elif isinstance(value, list):
            items = line_array(value, parts)
            for index, item in enumerate(value):
                walk(item, parts + (index,), speaker, speaker_path, item if items else None)
        elif isinstance(value, str):
            display = list(parts)
            if len(display) > 1 and display[0] == 'options' and isinstance(display[1], int):
                display[1] = option_keys[display[1]]
            variant = owner if owner is not None and len(parts) >= 3 and parts[-3] == 'variants' else None
            turn = owner.get('turn') if owner is not None and isinstance(owner.get('turn'), str) else None
            rows.append({'path': pointer(parts), 'group': row_group(display), 'speaker': speaker,
                         'speakerPath': None if variant is not None else speaker_path, 'text': value,
                         'lineArray': pointer(parts[:-2]) if line_item is not None else None,
                         'voiceOff': list(line_item.get('voiceOff', [])) if line_item is not None else [],
                         'locked': bool(line_item is not None and 'generated' in line_item) or
                                   bool(variant is not None and 'generated' in variant),
                         'turn': turn,
                         'variantKey': variant.get('key') if variant is not None and isinstance(variant.get('key'), str)
                                       else None})
    walk(scene)
    return rows


# A promoted line (manuscript review gate) carries `generated` (tiers + provenance); only `agentq gate promote`
# writes it, so the site shows it locked and `apply-changeset` refuses to change it.
# Generation frame PR 6 (design 9.2, 13.2): a heroine's reaction item may carry `variants` ([{key, text, generated?}],
# keyed lines; a promoted one is refused by its own `generated` like a promoted line) and a body line may carry
# `turn` (the turn ID `<beat>.t<order>` a promoted beat_line fills).
LINE_KEYS = ({'speaker', 'text'}, {'speaker', 'text', 'voiceOff'}, {'speaker', 'text', 'generated'},
             {'speaker', 'text', 'variants'}, {'speaker', 'text', 'voiceOff', 'variants'},
             {'speaker', 'text', 'generated', 'variants'},
             {'speaker', 'text', 'turn'}, {'speaker', 'text', 'voiceOff', 'turn'}, {'speaker', 'text', 'generated', 'turn'})


def line_item(item):
    return isinstance(item, dict) and set(item) in LINE_KEYS


def line_array(value, parts):
    if not isinstance(value, list): return False
    if value:
        return all(line_item(item) for item in value)
    return bool(parts) and (parts[-1] in ('lines', 'reactions') or
                            any(part in ('linesByFocus', 'reactionsByFocus') for part in parts))

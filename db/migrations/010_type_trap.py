"""type_trap registry import and choice_option.intent_id (version 10 -> 11)."""
import copy, pathlib, sys

TOOLS = pathlib.Path(__file__).resolve().parents[1] / 'tools'
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))
from yeardb.registry import REGISTRY_DIR_REL, load_010_rows  # noqa: E402

FROM_VERSION = 10
TO_VERSION = 11


def migrate(tables, ctx):
    out = copy.deepcopy(tables)
    mbti = {r['code'] for r in out.get('mbti_type') or []}
    emotion = {r['emotion_id'] for r in out.get('emotion') or []}
    directory = pathlib.Path(ctx.repo_root) / REGISTRY_DIR_REL
    tags, intents, traps, imports = load_010_rows(directory, mbti, emotion)
    out['registry_import'] = imports
    out['situation_tag'] = tags
    out['option_intent'] = intents
    out['type_trap'] = traps
    options = []
    for row in out.get('choice_option') or []:
        rebuilt = {}
        for key, val in row.items():
            rebuilt[key] = val
            if key == 'appeal':
                rebuilt['intent_id'] = None
        if 'intent_id' not in rebuilt:
            rebuilt['intent_id'] = None
        options.append(rebuilt)
    options.sort(key=lambda r: (r.get('option_id') is None, r.get('option_id')))
    out['choice_option'] = options
    return out

"""Single implementation of the five-step per-choice score rule.

The F83 affection cap lives in the game module renpy/phase3-year-runtime/game/affection_cap.py
(imported here, re-exported as release_date / upper_bound / is_capped) so the game and the
calculator share one implementation.
"""
import json
import re
import sys
from functools import lru_cache
from .model import DESIGN, ROOT, SEED, jsonl

_old_path = list(sys.path)
try:
    sys.path.insert(0, str(ROOT / 'renpy/phase3-year-runtime/game'))
    import affection_cap  # noqa: E402
finally:
    sys.path[:] = _old_path

release_date = affection_cap.release_date
upper_bound = affection_cap.upper_bound
is_capped = affection_cap.is_capped


@lru_cache(None)
def data():
    return (jsonl('rule_pole_affection')[0],
            {r['emotion_id']: r for r in jsonl('emotion')},
            {(r['mbti'], r['situation_tag_id'], r['intent_id']): r for r in jsonl('type_trap')})


@lru_cache(None)
def cap_rule():
    """rules.affectionCap from the seed row (F83), or None when the seed has no row."""
    if not (SEED / 'rule_affection_cap.jsonl').exists():
        return None
    rows = jsonl('rule_affection_cap')
    if not rows:
        return None
    row = rows[0]
    return {'value': row['cap_value'], 'months': row['months'], 'releaseBy': row['release_by']}


@lru_cache(None)
def type_tags(mbti):
    path = ROOT / 'docs/research/mbti/types' / (mbti + '.md')
    content = path.read_text()
    section = content.split('### 7.1 ', 1)[1].split('### 7.2 ', 1)[0]
    result = {}
    for line in section.splitlines():
        cells = [c.strip() for c in line.split('|')]
        if len(cells) > 4 and cells[1] in 'EISNTFJP' and len(cells[1]) == 1:
            found = re.search(r'`(sulk|jealousy|hurt|disappointment|wariness|flutter|moved)`', cells[3])
            result[cells[1]] = found.group(1) if found else None
    return result


@lru_cache(None)
def relationship_tags(mbti):
    content = (ROOT / 'docs/research/mbti/types' / (mbti + '.md')).read_text()
    section = content.split('### 7.3 ', 1)[1].split('### 7.4 ', 1)[0]
    result = {}
    for line in section.splitlines():
        cells = [cell.strip() for cell in line.split('|')]
        if len(cells) > 4 and cells[2] in ('−5', '+5', '0'):
            tag = re.search(r'`(sulk|jealousy|hurt|disappointment|wariness|flutter|moved|flustered|anger)`', cells[3])
            if tag:
                result[cells[1]] = tag.group(1)
    return result


@lru_cache(None)
def jealousy_minimum():
    source = json.loads((DESIGN / 'first-month.event.json').read_text())
    return source['rules']['triggerParams']['other_heroine_chosen']['minAffection']


def score(option, beat, slot, mbti, state):
    """Return given amount, clamped affection, emotion, and trap provenance."""
    pole, emotions, traps = data()
    old = state['affection']
    family = option.get('family')
    favored = option.get('favors')
    if favored == '@d':
        favored = state.get('driftSlot')
        if favored is None and slot in ('@a', '@b'):
            return {'given': None, 'affection': None, 'emotion': state.get('emotion'), 'reason': 'D presence focus unresolved'}
    trap = None
    if family == 'personality':
        appeal = option.get('appeal')
        amount = pole['neutral_amount'] if appeal is None else (pole['match_amount'] if appeal in mbti else pole['mismatch_amount'])
    elif family == 'memory':
        recall = set(option.get('recall', []))
        if (recall - {None}) & set(state.get('memories', [])):
            amount = pole['match_amount']
        elif None in recall:
            return {'given': None, 'affection': None, 'emotion': state.get('emotion'),
                    'reason': 'memory key unresolved'}
        else:
            amount = pole['neutral_amount']
    else:
        amount = option.get('authored', {}).get(slot)
        if amount is None:
            if favored and favored != slot:
                amount = pole['neutral_amount']
            else:
                return {'given': None, 'affection': None, 'emotion': state.get('emotion'), 'reason': 'authored value undecided'}
        intent = option.get('intent')
        if beat.get('situation') and intent:
            trap = traps.get((mbti, beat['situation'], beat['situation'] + '.' + intent))
            if trap:
                amount = trap['delta']
    if favored and favored != slot:
        amount = pole['neutral_amount']
    previous = state.get('emotion')
    soothed = previous is not None and option.get('sootheFor') == previous
    if previous and not soothed:
        shift = emotions[previous]['read_shift']
        if shift == 'capPositive' and amount > 0:
            amount = pole['neutral_amount']
        elif shift == 'neutralToNegative' and amount == 0:
            amount = pole['mismatch_amount']
        elif shift == 'negativeToNeutral' and amount < 0:
            amount = pole['neutral_amount']
    if slot in beat.get('capSlots', ()) and amount > 0:
        amount = pole['neutral_amount']
    current = None if soothed or previous == 'hurt' else previous
    tag = trap['emotion_tag'] if trap else option.get('emotionTag')
    if not tag and favored and favored != slot and old >= jealousy_minimum():
        tag = 'jealousy'
    if not tag and family == 'personality' and option.get('appeal') and not (favored and favored != slot):
        tag = type_tags(mbti).get(option['appeal'])
    if not tag and option.get('reactionKind'):
        tag = next((value for key, value in relationship_tags(mbti).items()
                    if key == option['reactionKind'] or key.startswith(option['reactionKind'])), None)
    if not tag and soothed and amount > 0:
        tag = 'moved'
    if not tag and beat.get('choiceKind') == 'relationship':
        tag = 'sulk' if amount < 0 else 'moved' if amount > 0 else None
    if not tag and beat.get('highExpectation') and amount == 0:
        tag = 'disappointment'
    if not tag and state.get('firstReaction') and old == 0:
        tag = 'wariness'
    if tag in ('anger', 'flustered'):
        if tag == 'anger' and beat.get('choiceKind') == 'relationship' and amount < 0:
            current = 'sulk'
    elif tag and amount in json.loads(emotions[tag]['allowed_deltas']):
        # A type-table tag can become invalid after an active emotion shifts the score.
        current = tag
    return {'given': amount, 'affection': max(0, min(100, old + amount)),
            'emotion': current, 'tag': tag, 'trap': trap['trap_id'] if trap else None}


def legacy_amount(option, cast_id):
    """Read an already-authored year.json choice effect without inventing a score."""
    return sum(effect['amount'] for effect in option.get('effects', [])
               if effect['kind'] == 'affection' and effect['gameCastID'] == cast_id)

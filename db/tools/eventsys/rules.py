"""Single implementation of the five-step per-choice score rule and of the beat score-focus rule."""
import datetime
import json
import re
from functools import lru_cache
from .model import DESIGN, ROOT, jsonl


@lru_cache(None)
def data():
    return (jsonl('rule_pole_affection')[0],
            {r['emotion_id']: r for r in jsonl('emotion')},
            {(r['mbti'], r['situation_tag_id'], r['intent_id']): r for r in jsonl('type_trap')})


@lru_cache(None)
def enabled_emotions():
    """The emotions the game lights now (`emotion.enabled`; Founder 2026-12-01: hurt and flutter). An emotion that is
    off keeps its definition and lines; a tag it would give becomes none, and it is never an active emotion."""
    return frozenset(e for e, row in data()[1].items() if row.get('enabled', 1) == 1)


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
    previous = state.get('emotion') if state.get('emotion') in enabled_emotions() else None
    soothed = previous is not None and option.get('sootheFor') == previous
    if previous and not soothed:
        shift = emotions[previous]['read_shift']
        if shift == 'capPositive' and amount > 0:
            amount = pole['neutral_amount']
        elif shift == 'neutralToNegative' and amount == 0:
            amount = pole['mismatch_amount']
        elif shift == 'negativeToNeutral' and amount < 0:
            amount = pole['neutral_amount']
    if amount > 0 and not may_gain(beat, slot, state.get('present')):
        amount = pole['neutral_amount']
    current = None if soothed or previous == 'hurt' else previous
    # F175: the batch review's correction of this option x heroine cell wins over every tag below (an explicit 'none'
    # lights nothing); emotion_override.annotate puts it on the options every rule caller loads. The score stays.
    override = (option.get('emotionOverride') or {}).get(slot)
    if override is not None:
        tag = None if override == 'none' else override
    else:
        tag = _rule_tag(option, beat, slot, mbti, state, trap, amount, soothed)
    if tag in emotions and tag not in enabled_emotions():
        tag = None          # an emotion that is off lights nothing (emotion.enabled, the override included)
    if tag in ('anger', 'flustered'):
        if tag == 'anger' and beat.get('choiceKind') == 'relationship' and amount < 0 and 'sulk' in enabled_emotions():
            current = 'sulk'
    elif tag and amount in json.loads(emotions[tag]['allowed_deltas']):
        # A type-table tag can become invalid after an active emotion shifts the score.
        current = tag
    return {'given': amount, 'affection': max(0, min(100, old + amount)),
            'emotion': current, 'tag': tag, 'trap': trap['trap_id'] if trap else None}


def _rule_tag(option, beat, slot, mbti, state, trap, amount, soothed):
    """The tag the rule gives one option x slot without a review correction: the trap tag, the option tag, jealousy,
    the type table, the relationship table, moved on soothe, sulk/moved of a relationship choice, disappointment,
    wariness, in that order."""
    family, favored, old = option.get('family'), option.get('favors'), state['affection']
    if favored == '@d':
        favored = state.get('driftSlot')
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
    return tag


def legacy_amount(option, cast_id):
    """Read an already-authored year.json choice effect without inventing a score."""
    return sum(effect['amount'] for effect in option.get('effects', [])
               if effect['kind'] == 'affection' and effect['gameCastID'] == cast_id)


# ---------------------------------------------------------------------------------------------------
# Score focus (Founder play check 2026-11-27 and PR #50 review): which bound slots may gain at a beat.
# One rule for the calculator, the score table and the seed. Data carries only the policy:
#   beat `scoreFocus`: 'shared' (every bound slot may gain) or 'rotate' (one slot gains);
#   event `pacing.mainChances`: the EV16 count of @main +5 chances in that event (option A 3/1/2/2).
# Never a per-beat slot list. See docs/design/event-system/README.md 2.1/2.3 and formulas.md 4.4.

SHARED, ROTATE = 'shared', 'rotate'
MAIN = '@main'
SLOT_ORDER = ('@main', '@a', '@b')
# Every pacing window is open from this date (window.LATEST): rotate beats then open to all but @main.
WINDOWS_OPEN = '2024-09-20'


def focus_mode(beat):
    """The beat's policy; when the template leaves it out: memory, favors and @focus beats are shared."""
    if beat.get('scoreFocus'):
        return beat['scoreFocus']
    if beat.get('slots') == ['@focus'] or any(o.get('family') == 'memory' or o.get('favors') for o in beat.get('options', [])):
        return SHARED
    return ROTATE


def may_gain(beat, slot, present=None):
    """True when `slot` may take a positive score at this beat (the plan in beat['focus']).

    `present` is accepted for callers that pass the stage; a slot outside the plan's open list never gains
    (a beat whose open slots are all absent is skipped instead, `shown`)."""
    plan = beat.get('focus')
    return not plan or slot == '@focus' or slot in plan['open']


def show_slots(beat):
    """Slots whose presence shows this beat, or None when it is always shown (rule step 5).

    A rotate beat, and a shared beat that closes a bound slot (@main past her count), are shown only while
    a slot they open to is present. A beat nobody can win stays shown, so R11 reports it instead of hiding it."""
    plan = beat.get('focus')
    if not plan or not plan['open'] or plan['open'] == ['@focus']:
        return None
    if plan['mode'] == ROTATE or set(plan['open']) != set(beat.get('slots', [])):
        return list(plan['open'])
    return None


def shown(beat, present=None):
    """True when the beat is played with `present` (a set of slots; None = everyone bound)."""
    slots = show_slots(beat)
    return slots is None or present is None or any(slot in present for slot in slots)


def gains(beat, slot, mbti):
    """State-free: some option can raise this slot here before any focus rule (memory counts)."""
    if slot not in beat.get('slots', []) and beat.get('slots') != ['@focus']:
        return False
    bare = {key: value for key, value in beat.items() if key != 'focus'}
    for option in beat.get('options', []):
        if option.get('family') == 'memory' and option.get('recall'):
            return True
        result = score(option, bare, slot, mbti, {'affection': 50, 'emotion': None, 'memories': [], 'driftSlot': slot})
        if (result['given'] or 0) > 0:
            return True
    return False


@lru_cache(None)
def introduced_before(date):
    """Casts a seed event outside the four common events introduces on a calendar day before `date`."""
    entries = {row['entry_id']: row['date'] for row in jsonl('calendar_entry')}
    day = {row['event_id']: entries[row['entry_id']] for row in jsonl('calendar_slot') if row.get('event_id')}
    return frozenset(row['cast_id'] for row in jsonl('effect')
                     if row['kind'] == 'flag' and row['relationship_flag_id'] == 'introduced' and row['value'] == 1
                     and row.get('on_complete_event_id') and not row['on_complete_event_id'].startswith('p3.common.m')
                     and day.get(row['on_complete_event_id'], '9999') < date)


def event_date(event):
    return event.get('date') or event['monthKey'] + '-01'


def _spaced(count, items):
    """`count` evenly spaced picks from `items`; a tie goes to the earlier item."""
    picks = []
    for k in range(min(count, len(items))):
        position = (k + 0.5) * len(items) / count - 0.5
        index = int(position) if position - int(position) <= 0.5 else int(position) + 1
        picks.append(items[index])
    return picks


def plan(events, bindings):
    """Score focus for every beat of the common events, in calendar order.

    bindings: {eventID: {'slots': {slot: castID}, 'mbti': {castID: MBTI}}} (the slot candidates bound).
    Returns {beatID: {'mode', 'open': [slots]}}.

    1. @main's EV16 count (`pacing.mainChances`) is spent on memory beats, then beats where @main stands
       alone, then the other shared beats in beat order; past the count that shared beat closes to her.
    2. What is left goes to rotate beats where @main can gain, evenly spaced (ties to the earlier beat).
    3. Every other rotate beat opens to one slot that can gain: fewest chances so far in the year
       (common events, everyone present, each shared beat a chance for every open slot), then the heroine
       met for the first time at this event, then the one picked less recently, then slot order.
    4. From WINDOWS_OPEN every heroine's pacing window is open: rotate beats open to every slot but @main.
    5. A beat is shown only while a slot it opens to is present (`shown`): a rotate beat, and a shared beat
       closed to @main past her count. Otherwise it is skipped, so it never shows only 0/-5 and never hands
       its +5 to someone else (Founder: no blocking; F83 pacing; PR #50 option C). A shared beat open to every
       bound slot is always shown."""
    counts, last, result, tick = {}, {}, {}, 0
    for event in sorted(events, key=event_date):
        binding = bindings[event['eventID']]
        slots, mbti = binding['slots'], binding['mbti']
        bound = [slot for slot in SLOT_ORDER if slot in slots] + sorted(set(slots) - set(SLOT_ORDER))
        date = event_date(event)
        new = {slot for slot in bound if slots[slot] not in introduced_before(date)}
        late = date >= WINDOWS_OPEN
        quota = (event.get('pacing') or {}).get('mainChances')
        beats = event['beats']
        mode = {beat['beatID']: focus_mode(beat) for beat in beats}
        able = {beat['beatID']: [slot for slot in bound if slot in beat['slots'] and gains(beat, slot, mbti[slots[slot]])]
                for beat in beats}
        main_open, used = {}, 0
        alone = [b['beatID'] for b in beats if b['slots'] == [MAIN]]
        memory = [b['beatID'] for b in beats if mode[b['beatID']] == SHARED and MAIN in b['slots']
                  and any(o.get('family') == 'memory' for o in b['options'])]
        # A @focus beat counts too: @main may be the one the player walked with.
        shared = [b['beatID'] for b in beats if mode[b['beatID']] == SHARED and b['beatID'] not in memory
                  and (MAIN in b['slots'] or b['slots'] == ['@focus'])]
        for bid in memory + alone:
            main_open[bid] = True
            used += 1
        for bid in shared:
            main_open[bid] = quota is None or used < quota
            used += main_open[bid]
        rotate_main = [b['beatID'] for b in beats if mode[b['beatID']] == ROTATE and b['beatID'] not in alone
                       and MAIN in able[b['beatID']]]
        left = len(rotate_main) if quota is None else max(0, quota - used)
        main_pick = set(_spaced(left, rotate_main)) if not late else set()

        def rank(slot):
            return (counts.get(slot, 0), 0 if slot in new else 1, last.get(slot, -1), bound.index(slot))

        for beat in beats:
            tick += 1
            bid = beat['beatID']
            if beat['slots'] == ['@focus']:
                entry = {'mode': SHARED, 'open': ['@focus']}
                for slot in bound:
                    counts[slot] = counts.get(slot, 0) + 1
                result[bid] = entry
                continue
            here = [slot for slot in bound if slot in beat['slots']]
            if mode[bid] == SHARED:
                opened = [slot for slot in here if slot != MAIN or main_open.get(bid, True)]
            elif bid in alone or bid in main_pick:
                opened = [MAIN]
            else:
                others = sorted((slot for slot in able[bid] if slot != MAIN), key=rank)
                opened = others if late else others[:1]
            for slot in opened:
                counts[slot] = counts.get(slot, 0) + 1
                last[slot] = tick
            result[bid] = {'mode': mode[bid], 'open': opened}
    return result


def binding_of(event, swap=False):
    """The prototype binding of an event (fixture slot candidates checked against the seed), optionally
    with the @a and @b casts swapped (a template bound to other casts, or presence ranking)."""
    from .model import cast_data
    data = cast_data(event)
    slots = dict(data['slots'])
    if swap and '@a' in slots and '@b' in slots:
        slots['@a'], slots['@b'] = slots['@b'], slots['@a']
    return {'slots': slots, 'mbti': data['mbti']}


def annotate(events, swap=False):
    """Attach the score-focus plan to every beat (beat['focus']); returns the plan."""
    found = plan(events, {event['eventID']: binding_of(event, swap) for event in events})
    for event in events:
        for beat in event['beats']:
            beat['focus'] = found[beat['beatID']]
    return found

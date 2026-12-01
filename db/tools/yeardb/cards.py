"""Generation-frame cards: the event_card.v1 / option_card.v2 contracts and their deterministic checks (F152, F158, F173).

docs/design/generation-frame/README.md sections 5.1, 5.2, 5.4 and 11. One module, two callers:
  - `yeardb check` (core.check_rules) runs `check_seed_cards` on the approved cards in the seed tables `event_card` and
    `option_card`: contract version, field values and hash binding inside each card (v1 also the feel/ruleDelta
    direction);
  - the agent queue (db/tools/agentq/cards.py) runs `check_card` on every draft before it can be approved, and adds the
    checks that need the repository (stale skeleton/scenes/manuscript hashes, live rule values, calculator carryIn).

Cards never set a score or an emotion. `ruleDelta`, `closedByFocus`, `reachableGiven`, `emotion` and
`reachableEmotions` are read-only copies of the score rule (eventsys rules.score, reach.option_facts); a card only
explains them. option_card.v2 (F173, Founder 2026-12-01) replaced v1's model-written `feel` (comfortable / neutral /
burden, a three-value copy of ruleDelta) by the emotion the rules light for her (`emotion`: one of the seven emotions
or `none`) and the emotions she can light from the states she can carry in (`reachableEmotions`). v1 cards stay
checkable (the drafts made before v2); new cards are v2. The checks here are pure: they read the card dicts and the seed
skeleton rows, never the model, the network or the repository files.

A card (the dict a draft holds) is the contract fields plus optional `provenance` / `status`. The card hash is the
sha256 of the canonical card without those two keys, so the same content hashes the same in the queue and in the seed.
The seed row keeps the hashes of the event card in columns and the rest in body_json; `card_from_seed_row` rebuilds
the card, so `card_hash` is the same on both sides.
"""
import hashlib
import json
import re

EVENT_CARD = 'event_card.v1'
OPTION_CARD = 'option_card.v2'
OPTION_CARD_V1 = 'option_card.v1'
OPTION_CONTRACTS = (OPTION_CARD_V1, OPTION_CARD)
CONTRACTS = (EVENT_CARD,) + OPTION_CONTRACTS
NOT_HASHED = ('provenance', 'status')

FEELS = ('comfortable', 'neutral', 'burden')
FEEL_DELTA = {'comfortable': 5, 'neutral': 0, 'burden': -5}
FITS = ('ok', 'tangled', 'off_scene')
CONCLUSIONS = ('good', 'same', 'bad')
EMOTIONS = ('sulk', 'jealousy', 'hurt', 'disappointment', 'wariness', 'flutter', 'moved')
NO_EMOTION = 'none'
CARD_EMOTIONS = EMOTIONS + (NO_EMOTION,)
# per heroine of an option: what the model writes, then the read-only rule facts
HEROINE_KEYS_V1 = ('asks', 'feel', 'why', 'ruleDelta', 'closedByFocus', 'reachableGiven')
HEROINE_KEYS = ('asks', 'why', 'ruleDelta', 'closedByFocus', 'reachableGiven', 'emotion', 'reachableEmotions')
RULE_FACTS_V1 = ('ruleDelta', 'closedByFocus', 'reachableGiven')
RULE_FACTS = RULE_FACTS_V1 + ('emotion', 'reachableEmotions')
STAGES = (0, 20, 40, 60, 80)
SLOT_SPEAKERS = ('@main', '@a', '@b')
NARRATOR = 'narrator'
BEAT_KINDS = ('entry', 'beat', 'ending')
# The score table's value for a memory-recall option (eventsys score_table.cell): +5 when the memory is on, else 0.
MEMORY_DELTA = '+5 if memory on else 0'
MEMORY_FEELS = ('comfortable', 'neutral')

EVENT_KEYS = ('contract', 'eventID', 'gameEventID', 'beats', 'sceneIDs', 'scenesHash', 'manuscriptHash',
              'skeletonHash', 'carryIn', 'progression', 'purpose', 'senses', 'heroines', 'speechPlan')
OPTION_KEYS = ('contract', 'gameEventID', 'beatID', 'choiceID', 'optionIDs', 'eventCardHash', 'leadIn', 'options')
OPTIONAL_KEYS = NOT_HASHED
# Seed columns that hold event-card fields outside body_json.
EVENT_HASH_COLUMNS = (('skeleton_hash', 'skeletonHash'), ('scenes_hash', 'scenesHash'),
                      ('manuscript_hash', 'manuscriptHash'))

TURN_RE = re.compile(r'^(?P<beat>.+)\.t(?P<key>[1-9][0-9]*)$')
TALK_RE = re.compile(r'^(?P<beat>.+)\.talk(?P<k>[1-9][0-9]*)\.(?P<key>[a-z])$')
CAST_RE = re.compile(r'^cast\.[0-9]{2}$')
TYPE_RE = re.compile(r'(?<![A-Za-z])[EI][SN][TF][JP](?![A-Za-z])')
SCORE_RE = re.compile(r'[+\-−]\s*[05](?![0-9])|점수')

FAIL, HOLD = 'fail', 'hold'
NOTE = 'note'      # F175: a card reviewer's emotion-fit remark; never holds a card, goes to the batch review


# ------------------------------------------------------------------------------------------------ hashing

def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(',', ':'))


def sha256_of(obj):
    return 'sha256:' + hashlib.sha256(canonical(obj).encode('utf-8')).hexdigest()


def card_hash(card):
    """Content hash of a card: every contract field, without provenance and status."""
    return sha256_of({k: v for k, v in card.items() if k not in NOT_HASHED})


def skeleton(rows):
    """The structure a card must not change, from seed rows of one event (dict of table -> rows).

    Beat IDs and order, the choice of each beat, option IDs with the score-relevant fields and flow, and the cast
    binding. Option text is not skeleton: the event body plan writes it (F155)."""
    beats = sorted(rows.get('template_beat', ()), key=lambda r: r['order_key'])
    choices = {r['beat_id']: r for r in rows.get('choice', ())}
    options = {}
    for r in sorted(rows.get('choice_option', ()), key=lambda r: (r['beat_id'], r['display_order'])):
        options.setdefault(r['beat_id'], []).append(
            {k: r.get(k) for k in ('option_id', 'display_order', 'appeal', 'intent_id', 'favors_slot',
                                   'soothe_for_emotion', 'flow')})
    return {
        'beats': [{'beatID': b['beat_id'], 'orderKey': b['order_key'], 'stageSplit': b.get('stage_split'),
                   'focusFrom': b.get('focus_from_beat_id'),
                   'choice': ({'choiceID': choices[b['beat_id']]['choice_id'],
                               'family': choices[b['beat_id']]['choice_family']}
                              if b['beat_id'] in choices else None),
                   'options': options.get(b['beat_id'], [])} for b in beats],
        'binding': sorted(({k: r[k] for k in ('cast_id', 'role', 'seq')} for r in rows.get('event_cast_binding', ())),
                          key=lambda r: (r['role'], r['seq'])),
    }


def skeleton_hash(rows):
    return sha256_of(skeleton(rows))


def skeleton_rows(conn, event_id):
    """Seed rows of one event that make its skeleton, read from a content database connection."""
    def q(sql):
        cur = conn.execute(sql, (event_id,))
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]
    return {'template_beat': q('SELECT * FROM template_beat WHERE event_id=?'),
            'choice': q('SELECT * FROM choice WHERE event_id=?'),
            'choice_option': q('SELECT * FROM choice_option WHERE event_id=?'),
            'event_cast_binding': q('SELECT * FROM event_cast_binding WHERE event_id=?')}


# ------------------------------------------------------------------------------------------------ seed rows

def seed_row(card, provenance):
    """The seed row (event_card or option_card) of an approved card. provenance: dict (model, prompt, approver...)."""
    contract = card['contract']
    if contract == EVENT_CARD:
        body = {k: v for k, v in card.items() if k not in NOT_HASHED + ('contract',)
                and k not in dict(EVENT_HASH_COLUMNS).values()}
        row = {'event_id': card['gameEventID'], 'contract': contract, 'body_json': body,
               'provenance_json': provenance}
        for column, key in EVENT_HASH_COLUMNS:
            row[column] = card[key]
        return 'event_card', row
    if contract in OPTION_CONTRACTS:
        body = {k: v for k, v in card.items() if k not in NOT_HASHED + ('contract', 'eventCardHash')}
        return 'option_card', {'event_id': card['gameEventID'], 'beat_id': card['beatID'], 'contract': contract,
                               'body_json': body, 'event_card_hash': card['eventCardHash'],
                               'provenance_json': provenance}
    raise ValueError(f'unknown card contract {contract!r}')


def _json(value):
    return json.loads(value) if isinstance(value, str) else value


def card_from_seed_row(table, row):
    body = dict(_json(row['body_json']) or {})
    if table == 'event_card':
        card = {'contract': row['contract'], **body}
        for column, key in EVENT_HASH_COLUMNS:
            card[key] = row[column]
        return card
    if table == 'option_card':
        return {'contract': row['contract'], **body, 'eventCardHash': row['event_card_hash']}
    raise ValueError(f'not a card table: {table}')


# ------------------------------------------------------------------------------------------------ checks

def finding(code, severity, where, message):
    return {'code': code, 'severity': severity, 'where': where, 'message': message}


def status(findings):
    """'fail' (cannot be approved), 'hold' (approvable; the named options hold their lines) or 'ok'."""
    severities = {f['severity'] for f in findings}
    return FAIL if FAIL in severities else HOLD if HOLD in severities else 'ok'


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _card_text(out, where, value):
    """Model-written card sentences: no MBTI type letters (F158: situation, not type) and no score talk (5.2)."""
    if TYPE_RE.search(value):
        out.append(finding('C008', FAIL, where, f'card text names a personality type: {value!r}'))
    if SCORE_RE.search(value):
        out.append(finding('C008', FAIL, where, f'card text talks about the score: {value!r}'))


def _need_text(out, where, value, card_text=True):
    if not _text(value):
        out.append(finding('C001', FAIL, where, 'needs non-empty text'))
        return
    if card_text:
        _card_text(out, where, value)


def _keys(out, where, obj, required, optional=()):
    if not isinstance(obj, dict):
        out.append(finding('C001', FAIL, where, 'needs an object'))
        return False
    missing = [k for k in required if k not in obj]
    extra = [k for k in obj if k not in required and k not in optional]
    if missing:
        out.append(finding('C001', FAIL, where, 'missing ' + ', '.join(missing)))
    if extra:
        out.append(finding('C001', FAIL, where, 'unknown ' + ', '.join(extra)))
    return not missing


def turn_beat(turn_id):
    """(beat ID, kind) of a speech-plan turn ID: body turn `<beat>.t<key>` (key 10, 20, ...) or dialogue-choice
    answer `<beat>.talk<k>.<choice key>` (F159, beat widening). None when the ID has neither shape."""
    m = TURN_RE.match(turn_id or '')
    if m and int(m.group('key')) % 10 == 0:
        return m.group('beat'), 'body'
    m = TALK_RE.match(turn_id or '')
    if m:
        return m.group('beat'), 'talk'
    return None


def lead_in(event_card, beat_id):
    """The option card's leadIn for one beat: the beat's heroine body turns of the speech plan, in plan order
    (5.2 `leadIn` is a copy of the plan; narration and dialogue-choice answers are not lead-in)."""
    out = []
    for turn in event_card.get('speechPlan') or ():
        parsed = turn_beat(turn.get('turnID'))
        if parsed == (beat_id, 'body') and turn.get('speaker') != NARRATOR:
            out.append({'turnID': turn['turnID'], 'speaker': turn['speaker'], 'gist': turn['gist']})
    return out


def check_event_card(card):
    """Deterministic checks of one event_card.v1 dict. Returns findings."""
    out = []
    if not _keys(out, 'card', card, EVENT_KEYS, OPTIONAL_KEYS):
        return out
    if card['contract'] != EVENT_CARD:
        out.append(finding('C001', FAIL, 'contract', f'expected {EVENT_CARD}'))
    for key in ('eventID', 'gameEventID', 'scenesHash', 'manuscriptHash', 'skeletonHash'):
        _need_text(out, key, card[key], card_text=False)
    beats = card['beats']
    beat_ids, decision_beats = [], []
    if not isinstance(beats, list) or not beats:
        out.append(finding('C001', FAIL, 'beats', 'needs a non-empty list'))
        beats = []
    for n, beat in enumerate(beats):
        where = f'beats[{n}]'
        if not _keys(out, where, beat, ('beatID', 'order', 'kind', 'choiceID', 'optionIDs')):
            continue
        beat_ids.append(beat['beatID'])
        if beat['kind'] not in BEAT_KINDS:
            out.append(finding('C002', FAIL, where, f'kind {beat["kind"]!r} not in {BEAT_KINDS}'))
        if beat['kind'] == 'beat' and beat['choiceID']:
            decision_beats.append(beat['beatID'])
        if not isinstance(beat['optionIDs'], list) or (beat['choiceID'] is None) != (not beat['optionIDs']):
            out.append(finding('C001', FAIL, where, 'optionIDs must list the options of the choice (empty without one)'))
    if len(set(beat_ids)) != len(beat_ids):
        out.append(finding('C001', FAIL, 'beats', 'beat IDs repeat'))
    if not isinstance(card['sceneIDs'], list) or not all(_text(s) for s in card['sceneIDs']):
        out.append(finding('C001', FAIL, 'sceneIDs', 'needs a list of scene IDs'))

    carry = card['carryIn']
    heroine_ids = []
    if _keys(out, 'carryIn', carry, ('previousEvent', 'heroines', 'summary')):
        prev = carry['previousEvent']
        if prev is not None:
            _keys(out, 'carryIn.previousEvent', prev,
                  ('eventID', 'title', 'date', 'endingSituationKo', 'endingMoodKo'))
        if not isinstance(carry['heroines'], dict) or not carry['heroines']:
            out.append(finding('C001', FAIL, 'carryIn.heroines', 'needs one entry per heroine'))
        else:
            for cid, value in carry['heroines'].items():
                where = f'carryIn.heroines.{cid}'
                heroine_ids.append(cid)
                if not CAST_RE.match(cid):
                    out.append(finding('C002', FAIL, where, 'not a cast ID'))
                if not _keys(out, where, value, ('previousEventID', 'previousPresent', 'conclusions', 'endEmotions',
                                                 'recall', 'relationRange')):
                    continue
                if not set(value['conclusions'] or ()) <= set(CONCLUSIONS):
                    out.append(finding('C002', FAIL, where, f'conclusions outside {CONCLUSIONS}'))
                if not set(value['endEmotions'] or ()) <= set(EMOTIONS) | {None}:
                    out.append(finding('C002', FAIL, where, 'endEmotions outside the emotion list'))
                if value['previousEventID'] is None and (value['conclusions'] or value['endEmotions']):
                    out.append(finding('C001', FAIL, where, 'conclusions without a previous event'))
                rng = value['relationRange']
                if _keys(out, where + '.relationRange', rng, ('stages', 'relationKo')):
                    if not rng['stages'] or not set(rng['stages']) <= set(STAGES) or \
                            len(rng['relationKo']) != len(rng['stages']):
                        out.append(finding('C002', FAIL, where + '.relationRange', 'one relation name per stage'))
        _need_text(out, 'carryIn.summary', carry['summary'])

    progression = card['progression']
    seen = []
    if not isinstance(progression, list):
        out.append(finding('C001', FAIL, 'progression', 'needs a list'))
        progression = []
    for n, step in enumerate(progression):
        where = f'progression[{n}]'
        if not _keys(out, where, step, ('beatID', 'happens', 'handsOff')):
            continue
        seen.append(step['beatID'])
        if step['beatID'] not in beat_ids:
            out.append(finding('C001', FAIL, where, f'{step["beatID"]} is not a beat of this event'))
        _need_text(out, where + '.happens', step['happens'])
        if n < len(progression) - 1:
            _need_text(out, where + '.handsOff', step['handsOff'])
        elif step['handsOff'] is not None and not isinstance(step['handsOff'], str):
            out.append(finding('C001', FAIL, where + '.handsOff', 'needs text'))
        elif step['handsOff']:
            _card_text(out, where + '.handsOff', step['handsOff'])
    if [b for b in beat_ids if b in seen] != seen or len(set(seen)) != len(seen):
        out.append(finding('C001', FAIL, 'progression', 'steps must follow the beat order once each'))
    for beat_id in decision_beats:
        if beat_id not in seen:
            out.append(finding('C001', FAIL, 'progression', f'no step for decision beat {beat_id}'))
    _need_text(out, 'purpose', card['purpose'])
    if not isinstance(card['senses'], list) or not card['senses']:
        out.append(finding('C001', FAIL, 'senses', 'needs a non-empty list'))
    else:
        for n, sense in enumerate(card['senses']):
            _need_text(out, f'senses[{n}]', sense)

    heroines = card['heroines']
    listed = []
    if not isinstance(heroines, list) or not heroines:
        out.append(finding('C001', FAIL, 'heroines', 'needs a non-empty list'))
        heroines = []
    for n, h in enumerate(heroines):
        where = f'heroines[{n}]'
        if not _keys(out, where, h, ('castID', 'state', 'wants', 'relationByBeat')):
            continue
        listed.append(h['castID'])
        _need_text(out, where + '.state', h['state'])
        _need_text(out, where + '.wants', h['wants'])
        by_beat = h['relationByBeat']
        if not isinstance(by_beat, dict) or not set(by_beat) <= set(beat_ids):
            out.append(finding('C001', FAIL, where + '.relationByBeat', 'keys must be beats of this event'))
        elif not all(isinstance(v, list) and v and all(_text(x) for x in v) for v in by_beat.values()):
            out.append(finding('C001', FAIL, where + '.relationByBeat', 'needs relation names per beat'))
    if sorted(listed) != sorted(heroine_ids) or len(set(listed)) != len(listed):
        out.append(finding('C010', FAIL, 'heroines', 'heroines must match carryIn.heroines one to one'))

    plan = card['speechPlan']
    turn_ids = []
    if not isinstance(plan, list):
        out.append(finding('C001', FAIL, 'speechPlan', 'needs a list'))
        plan = []
    order = {b: i for i, b in enumerate(beat_ids)}
    last = (-1, -1)
    for n, turn in enumerate(plan):
        where = f'speechPlan[{n}]'
        if not _keys(out, where, turn, ('turnID', 'beatID', 'speaker', 'gist')):
            continue
        turn_ids.append(turn['turnID'])
        parsed = turn_beat(turn['turnID'])
        if parsed is None or parsed[0] != turn['beatID'] or turn['beatID'] not in order:
            out.append(finding('C009', FAIL, where, f'turn ID {turn["turnID"]!r} does not name a beat of this event'))
        elif parsed[1] == 'body':
            key = (order[turn['beatID']], int(TURN_RE.match(turn['turnID']).group('key')))
            if key <= last:
                out.append(finding('C009', FAIL, where, 'body turns must follow beat order and order key'))
            last = max(last, key)
        speaker = turn['speaker']
        if speaker not in SLOT_SPEAKERS + (NARRATOR,) and not CAST_RE.match(str(speaker)):
            out.append(finding('C009', FAIL, where, f'speaker {speaker!r} is not a slot, a cast ID or narrator'))
        _need_text(out, where + '.gist', turn['gist'])
    if len(set(turn_ids)) != len(turn_ids):
        out.append(finding('C009', FAIL, 'speechPlan', 'turn IDs repeat'))
    return out


def _delta_feels(delta):
    if delta == MEMORY_DELTA:
        return MEMORY_FEELS
    if delta in (-5, 0, 5) and type(delta) is int:
        return tuple(f for f, d in FEEL_DELTA.items() if d == delta)
    return None


def check_option_card(card, event_card=None):
    """Deterministic checks of one option card (v2, or a v1 draft); with its event card, the binding and leadIn checks
    too. Whether `emotion` / `reachableEmotions` equal what the rules compute now is the repository check (C012)."""
    out = []
    if not _keys(out, 'card', card, OPTION_KEYS, OPTIONAL_KEYS):
        return out
    if card['contract'] not in OPTION_CONTRACTS:
        out.append(finding('C001', FAIL, 'contract', f'expected {OPTION_CARD}'))
    v1 = card['contract'] == OPTION_CARD_V1
    for key in ('gameEventID', 'beatID', 'choiceID', 'eventCardHash'):
        _need_text(out, key, card[key], card_text=False)
    option_ids = card['optionIDs'] if isinstance(card['optionIDs'], list) else []
    lead = card['leadIn']
    if not isinstance(lead, list):
        out.append(finding('C001', FAIL, 'leadIn', 'needs a list'))
        lead = []
    for n, turn in enumerate(lead):
        if _keys(out, f'leadIn[{n}]', turn, ('turnID', 'speaker', 'gist')):
            _need_text(out, f'leadIn[{n}].gist', turn['gist'])
    options = card['options']
    if not isinstance(options, list) or [o.get('optionID') for o in options if isinstance(o, dict)] != option_ids \
            or not option_ids:
        out.append(finding('C001', FAIL, 'options', 'one entry per option ID, in optionIDs order'))
        options = [o for o in options if isinstance(o, dict)] if isinstance(options, list) else []
    casts = None
    for n, option in enumerate(options):
        where = f'options[{n}]'
        if not _keys(out, where, option, ('optionID', 'playerAct', 'fit', 'fitReason', 'heroines')):
            continue
        _need_text(out, where + '.playerAct', option['playerAct'])
        if option['fit'] not in FITS:
            out.append(finding('C002', FAIL, where + '.fit', f'{option["fit"]!r} not in {FITS}'))
        elif option['fit'] != 'ok':
            _need_text(out, where + '.fitReason', option['fitReason'])
            out.append(finding('C007', HOLD, where, f'{option["optionID"]} is {option["fit"]}: its lines hold until '
                                                     'a person fixes the option or the event'))
        elif option['fitReason'] not in (None, '') and not _text(option['fitReason']):
            out.append(finding('C001', FAIL, where + '.fitReason', 'needs text or null'))
        heroines = option['heroines']
        if not isinstance(heroines, dict) or not heroines:
            out.append(finding('C001', FAIL, where + '.heroines', 'needs one entry per present heroine'))
            continue
        if casts is None:
            casts = sorted(heroines)
        elif sorted(heroines) != casts:
            out.append(finding('C010', FAIL, where + '.heroines', 'every option lists the same heroines'))
        for cid, part in heroines.items():
            w = f'{where}.heroines.{cid}'
            if not _keys(out, w, part, HEROINE_KEYS_V1 if v1 else HEROINE_KEYS):
                continue
            _need_text(out, w + '.asks', part['asks'])
            _need_text(out, w + '.why', part['why'])
            if not v1:
                _check_rule_facts(out, w, part)
                if part['emotion'] not in CARD_EMOTIONS:
                    out.append(finding('C005', FAIL, w + '.emotion', f'{part["emotion"]!r} not in {CARD_EMOTIONS}'))
                lights = part['reachableEmotions']
                if not isinstance(lights, list) or not lights or not set(lights) <= set(CARD_EMOTIONS) \
                        or len(set(lights)) != len(lights):
                    out.append(finding('C005', FAIL, w + '.reachableEmotions',
                                       f'needs a non-empty list of distinct values from {CARD_EMOTIONS}'))
                continue
            if part['feel'] not in FEELS:
                out.append(finding('C002', FAIL, w + '.feel', f'{part["feel"]!r} not in {FEELS}'))
                continue
            if not isinstance(part['closedByFocus'], bool):
                out.append(finding('C001', FAIL, w + '.closedByFocus', 'needs true or false'))
            given = part['reachableGiven']
            if not isinstance(given, list) or not set(given) <= {-5, 0, 5}:
                out.append(finding('C002', FAIL, w + '.reachableGiven', 'needs a list of -5, 0, 5'))
            allowed = _delta_feels(part['ruleDelta'])
            if allowed is None:
                out.append(finding('C002', FAIL, w + '.ruleDelta', f'{part["ruleDelta"]!r} is not a rule value'))
            elif part['closedByFocus'] is True and part['feel'] != 'neutral':
                out.append(finding('C006', FAIL, w, 'the score focus closes this slot here (another heroine\'s turn): '
                                                    'feel must be neutral'))
            elif part['feel'] not in allowed:
                out.append(finding('C005', FAIL, w, f'feel {part["feel"]} does not match ruleDelta '
                                                    f'{part["ruleDelta"]}'))
    if event_card is not None:
        out.extend(check_binding(card, event_card))
    return out


def _check_rule_facts(out, w, part):
    if not isinstance(part['closedByFocus'], bool):
        out.append(finding('C001', FAIL, w + '.closedByFocus', 'needs true or false'))
    given = part['reachableGiven']
    if not isinstance(given, list) or not set(given) <= {-5, 0, 5}:
        out.append(finding('C002', FAIL, w + '.reachableGiven', 'needs a list of -5, 0, 5'))
    if _delta_feels(part['ruleDelta']) is None:
        out.append(finding('C002', FAIL, w + '.ruleDelta', f'{part["ruleDelta"]!r} is not a rule value'))


def check_binding(option_card, event_card):
    """Option card <-> event card: hash, event, beat, choice, options, heroines and leadIn (a copy of the plan)."""
    out = []
    if option_card.get('eventCardHash') != card_hash(event_card):
        out.append(finding('C003', FAIL, 'eventCardHash', 'differs from the event card hash (the card is stale)'))
    if option_card.get('gameEventID') != event_card.get('gameEventID'):
        out.append(finding('C003', FAIL, 'gameEventID', 'differs from the event card'))
    beat = next((b for b in event_card.get('beats') or () if isinstance(b, dict)
                 and b.get('beatID') == option_card.get('beatID')), None)
    if beat is None or beat.get('kind') != 'beat' or not beat.get('choiceID'):
        out.append(finding('C003', FAIL, 'beatID', 'not a decision beat of the event card'))
    else:
        if beat.get('choiceID') != option_card.get('choiceID'):
            out.append(finding('C003', FAIL, 'choiceID', 'differs from the event card beat'))
        if beat.get('optionIDs') != option_card.get('optionIDs'):
            out.append(finding('C003', FAIL, 'optionIDs', 'differ from the event card beat'))
    known = {h.get('castID') for h in event_card.get('heroines') or () if isinstance(h, dict)}
    for option in option_card.get('options') or ():
        if isinstance(option, dict) and isinstance(option.get('heroines'), dict) \
                and not set(option['heroines']) <= known:
            out.append(finding('C010', FAIL, f'options.{option.get("optionID")}.heroines',
                               'names a heroine the event card does not have'))
            break
    if option_card.get('leadIn') != lead_in(event_card, option_card.get('beatID')):
        out.append(finding('C004', FAIL, 'leadIn', 'differs from the speech plan turns of this beat'))
    return out


def check_card(card, event_card=None):
    """Findings for one card of either contract (event_card for an option card enables the binding checks)."""
    contract = card.get('contract') if isinstance(card, dict) else None
    if contract == EVENT_CARD:
        return check_event_card(card)
    if contract in OPTION_CONTRACTS:
        return check_option_card(card, event_card)
    return [finding('C001', FAIL, 'contract', f'unknown card contract {contract!r}')]


# ------------------------------------------------------------------------------------------------ seed check

def _rows(conn, sql, *args):
    cur = conn.execute(sql, args)
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def check_seed_cards(conn):
    """`yeardb check` for the approved cards in the seed. Returns (problems, warnings).

    Problems (export fails): contract or field errors, an option card whose event card hash or leadIn differs.
    Warnings ((code, event ID, message), as the other yeardb warnings): a card whose skeleton hash no longer matches the seed (the event's structure changed after approval;
    the card must be redone, the export itself is unaffected because cards are never exported)."""
    problems, warnings = [], []
    events = {}
    for row in _rows(conn, 'SELECT * FROM event_card ORDER BY event_id'):
        card = card_from_seed_row('event_card', row)
        events[row['event_id']] = card
        for f in check_event_card(card):
            if f['severity'] == FAIL:
                problems.append(f'event_card {row["event_id"]} {f["code"]} {f["where"]}: {f["message"]}')
        if card.get('gameEventID') != row['event_id']:
            problems.append(f'event_card {row["event_id"]} C003 gameEventID: differs from the row key')
        current = skeleton_hash(skeleton_rows(conn, row['event_id']))
        if row['skeleton_hash'] != current:
            warnings.append(('C011', row['event_id'], f'event_card {row["event_id"]}: the event structure changed after '
                             'approval (skeletonHash); redo the cards'))
    for row in _rows(conn, 'SELECT * FROM option_card ORDER BY event_id, beat_id'):
        card = card_from_seed_row('option_card', row)
        where = f'option_card {row["event_id"]} {row["beat_id"]}'
        for f in check_option_card(card, events.get(row['event_id'])):
            if f['severity'] == FAIL:
                problems.append(f'{where} {f["code"]} {f["where"]}: {f["message"]}')
        if (card.get('gameEventID'), card.get('beatID')) != (row['event_id'], row['beat_id']):
            problems.append(f'{where} C003 beatID: differs from the row key')
    return problems, warnings

"""Generation-frame cards and cell views on the collab site (generation frame PR 7).

docs/design/generation-frame/README.md 13.1 (collab site), 5.1 / 5.2 (cards), 9.1 (variant key), 4 (F134). Display side
only; the edits a person sends back are the ops in card_ops.py.

  - `export(agent_db)`: the card queue (agent.db `card_candidate`, outside git) read through a read-only connection,
    as the JSON artifact `miyeonsi.card_queue.v1` that `collab site --card-queue` reads. Like the review queue export,
    it is the one reviewed hand-off between the private queue and the public site. Pending and approved rows only.
  - `blocks(items)`: the public allow-list of each card: the event card of a chapter and the option card of a beat
    scene. Rule values (ruleDelta, closedByFocus, reachableGiven), input hashes, provenance, turn IDs and recall keys
    never leave. The emotion an option lights for a heroine (option_card.v2, F173) leaves only as its Korean name
    (`emotionKo`, plus `reachableEmotionsKo` when the rules allow more than one), read-only like the review item's rule
    tag; a v1 draft's `feel` leaves as `feelKo`, read-only, with the card marked `oldVersion`. Array order is kept as in
    the draft, so the site can name a field by its JSON pointer for `card.set`.
  - `variant_view(...)`: a review item's F134 relationship name, stage and given axes as one Korean label
    (「관계: 편한 친구 · 실제 0」), from the one variant-key registry (agentq.variants) and the one relationship table
    (relations.relation_stages).
"""
import json
from pathlib import Path
import sqlite3

from db.tools.collab.common import CheckFailure

CARD_QUEUE_SCHEMA = 'miyeonsi.card_queue.v1'
SHOWN_STATUS = ('pending', 'approved')
CONCLUSION_KO = {'good': '좋음', 'same': '보통', 'bad': '나쁨'}
# What a check code means to the person deciding (db/tools/yeardb/cards.py C001-C010, agentq/cards.py C011-C012,
# agentq/cardgen.py K101). The finding's own message is shown only for the card review (K101): its reason is about the
# card's sentences. The others can quote rule values, so the site shows the label and the field.
FINDING_KO = {
    'C001': '칸 형식이 맞지 않음', 'C002': '허용된 값이 아님', 'C003': '사건 카드와 묶음이 맞지 않음(낡은 카드)',
    'C004': '도입 말이 발화 계획과 다름', 'C005': '감정 값이 맞지 않음(옛 판: 편함·부담이 규칙 방향과 다름)',
    'C006': '다른 히로인 차례로 닫힌 자리',
    'C007': '장면과 맞지 않는 선택지 · 이 선택지의 줄은 보류', 'C008': '카드 글에 성격 유형이나 점수 이야기',
    'C009': '발화 계획의 차례가 맞지 않음', 'C010': '히로인 목록이 맞지 않음',
    'C011': '뼈대·장면·원고가 바뀜(낡은 카드)', 'C012': '계산된 값과 다름', 'K101': '카드 검토 보류',
}
REVIEW_PREFIX = 'card review: '
OPTION_CARD_V1 = 'option_card.v1'
FEEL_KO = {'comfortable': '편함', 'neutral': '보통', 'burden': '부담'}     # option_card.v1 only


# ------------------------------------------------------------------------------------------------ export

def default_agent_db():
    import os
    from db.tools.agentq import store
    return Path(os.environ.get('MIYEONSI_AGENT_DB', str(store.DEFAULT_AGENT_DB)))


def export(agent_db):
    """The card queue as `miyeonsi.card_queue.v1` (read-only: never upgrades or writes the queue).

    A queue made before the card tables (generation frame PR 2) has no `card_candidate`: the export is empty."""
    path = Path(agent_db)
    if not path.is_file():
        raise CheckFailure('CARD_QUEUE', '카드 대기열(agent DB)이 없습니다: ' + str(path))
    conn = sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)
    conn.row_factory = sqlite3.Row
    try:
        if conn.execute("SELECT count(*) FROM sqlite_master WHERE type='table' AND name='card_candidate'").fetchone()[0] == 0:
            return {'schema': CARD_QUEUE_SCHEMA, 'items': []}
        rows = conn.execute('SELECT * FROM card_candidate WHERE review_status IN (?, ?) ORDER BY card_id', SHOWN_STATUS)
        items = [{'cardID': r['card_id'], 'kind': r['kind'], 'gameEventID': r['event_id'], 'beatID': r['beat_id'],
                  'cardHash': r['card_hash'], 'checkStatus': r['check_status'],
                  'findings': json.loads(r['check_findings_json']), 'reviewStatus': r['review_status'],
                  'revisionOf': r['revision_of'], 'author': r['author'], 'createdAt': r['created_at'],
                  'card': json.loads(r['draft_json'])} for r in rows]
    finally:
        conn.close()
    return {'schema': CARD_QUEUE_SCHEMA, 'items': items}


def write_export(agent_db, out):
    doc = export(agent_db)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    return {'out': str(out), 'cards': len(doc['items']), 'messages': ['카드 대기열을 내보냈습니다.']}


def load(path):
    doc = json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(doc, dict) or doc.get('schema') != CARD_QUEUE_SCHEMA or not isinstance(doc.get('items'), list):
        raise CheckFailure('SITE_CARDS', '카드 대기열 형식이 다릅니다: ' + str(path))
    return doc['items']


# ------------------------------------------------------------------------------------------------ public blocks

def _text(value):
    return value if isinstance(value, str) else None


def _list(value):
    return value if isinstance(value, list) else []


def _dict(value):
    return value if isinstance(value, dict) else {}


def _strings(values):
    return [v for v in _list(values) if isinstance(v, str)]


def _findings(findings):
    out = []
    for f in _list(findings):
        f = _dict(f)
        code = _text(f.get('code')) or '?'
        message = _text(f.get('message')) if code == 'K101' else None
        if message and message.startswith(REVIEW_PREFIX):
            message = message[len(REVIEW_PREFIX):]
        out.append({'code': code, 'severity': _text(f.get('severity')), 'where': _text(f.get('where')),
                    'labelKo': FINDING_KO.get(code, code), 'message': message})
    return out


def _head(item, scene):
    return {'cardID': item['cardID'], 'cardHash': item['cardHash'], 'scene': scene, 'status': item['reviewStatus'],
            'check': item['checkStatus'], 'revision': item.get('revisionOf') is not None,
            'findings': _findings(item.get('findings'))}


def _speaker(value, slot_cast):
    """A speech-plan speaker as the site names it: a cast ID (slots resolved through the event's binding) or narrator."""
    value = _text(value)
    return slot_cast.get(value, value) if value else None


def _emotion_ko(value):
    from db.tools.agentq.gate import TAG_KO
    return '없음' if value is None else TAG_KO.get(value, value) if isinstance(value, str) else None


def _card_emotion_ko(value):
    """An option card emotion (the seven emotions or `none`, yeardb/cards.CARD_EMOTIONS) in Korean."""
    return '없음' if value == 'none' else _emotion_ko(value) if isinstance(value, str) else None


def _option_heroine(cid, h):
    reach = [e for e in (_card_emotion_ko(x) for x in _list(h.get('reachableEmotions'))) if e]
    return {'castID': cid, 'asks': _text(h.get('asks')), 'why': _text(h.get('why')),
            'emotionKo': _card_emotion_ko(h.get('emotion')), 'reachableEmotionsKo': reach if len(reach) > 1 else [],
            'feelKo': FEEL_KO.get(h.get('feel'), _text(h.get('feel'))) if 'feel' in h else None}


def event_block(item, scene_of, slot_cast, entry_scene):
    card = _dict(item.get('card'))
    carry = _dict(card.get('carryIn'))
    prev = carry.get('previousEvent')
    prev = _dict(prev) if prev is not None else None
    heroines = _dict(carry.get('heroines'))
    return {
        **_head(item, entry_scene),
        'carryIn': {
            'summary': _text(carry.get('summary')),
            'previous': ({'title': _text(prev.get('title')), 'date': _text(prev.get('date')),
                          'situationKo': _text(prev.get('endingSituationKo')), 'moodKo': _text(prev.get('endingMoodKo'))}
                         if prev is not None else None),
            'heroines': [{'castID': cid,
                          'relationKo': _strings(_dict(_dict(h).get('relationRange')).get('relationKo')),
                          'conclusionsKo': [CONCLUSION_KO.get(c, c) for c in _strings(_dict(h).get('conclusions'))],
                          'emotionsKo': [e for e in (_emotion_ko(x) for x in _list(_dict(h).get('endEmotions'))) if e]}
                         for cid, h in sorted(heroines.items())]},
        'progression': [{'scene': scene_of.get(_dict(s).get('beatID')), 'happens': _text(_dict(s).get('happens')),
                         'handsOff': _text(_dict(s).get('handsOff'))} for s in _list(card.get('progression'))],
        'purpose': _text(card.get('purpose')),
        'senses': [_text(s) for s in _list(card.get('senses'))],
        'heroines': [{'castID': _text(_dict(h).get('castID')), 'state': _text(_dict(h).get('state')),
                      'wants': _text(_dict(h).get('wants'))} for h in _list(card.get('heroines'))],
        'speechPlan': [{'scene': scene_of.get(_dict(t).get('beatID')), 'speaker': _speaker(_dict(t).get('speaker'), slot_cast),
                        'gist': _text(_dict(t).get('gist'))} for t in _list(card.get('speechPlan'))],
    }


def option_block(item, scene, slot_cast, option_text, event_card_hash):
    card = _dict(item.get('card'))
    bound = _text(card.get('eventCardHash'))
    return {
        **_head(item, scene),
        'eventCardMatches': None if event_card_hash is None else bound == event_card_hash,
        'oldVersion': card.get('contract') == OPTION_CARD_V1,
        'leadIn': [{'scene': scene, 'speaker': _speaker(_dict(t).get('speaker'), slot_cast), 'gist': _text(_dict(t).get('gist'))}
                   for t in _list(card.get('leadIn'))],
        'options': [{'key': (_text(_dict(o).get('optionID')) or '').rsplit('.', 1)[-1] or None,
                     'text': option_text.get(_dict(o).get('optionID')),
                     'playerAct': _text(_dict(o).get('playerAct')), 'fit': _text(_dict(o).get('fit')),
                     'fitReason': _text(_dict(o).get('fitReason')),
                     'heroines': [_option_heroine(cid, _dict(h))
                                  for cid, h in sorted(_dict(_dict(o).get('heroines')).items())]}
                    for o in _list(card.get('options'))],
    }


def _current(items):
    """One row per card key: the newest pending draft (what a person decides next), else the approved card."""
    picked = {}
    for item in sorted(items, key=lambda i: i['cardID']):
        key = (item['kind'], item['gameEventID'], item.get('beatID'))
        old = picked.get(key)
        if old is None or item['reviewStatus'] == 'pending' or old['reviewStatus'] != 'pending':
            picked[key] = item
    return picked


def blocks(items, option_text=None):
    """({design event ID: event card block}, {scene ID: option card block}, [skipped card IDs]).

    A card of a game event the event table no longer lists, or of a beat with no scene, is skipped (listed)."""
    from db.tools.eventsys import event_table
    design = {e['eventID']: e for e in event_table.load_scenes()['events']}
    option_text = option_text or {}
    events, options, skipped = {}, {}, []
    picked = _current(items)
    for kind in ('event_card', 'option_card'):
        for (k, game_event, beat), item in sorted(picked.items(), key=lambda kv: (kv[0][1], kv[0][2] or '')):
            if k != kind:
                continue
            row = event_table.by_game(game_event)
            scenes = (design.get(row['eventID']) or {}).get('scenes') if row else None
            if not scenes:
                skipped.append(item['cardID'])
                continue
            scene_of = {event_table.game_beat_id(row, s['sceneID'], s['kind']): s['sceneID'] for s in scenes}
            slot_cast = event_table.slot_cast(row)
            if kind == 'event_card':
                entry = next((s['sceneID'] for s in scenes if s['kind'] == 'entry'), scenes[0]['sceneID'])
                events[row['eventID']] = event_block(item, scene_of, slot_cast, entry)
            elif beat in scene_of:
                shown = events.get(row['eventID'])
                options[scene_of[beat]] = option_block(item, scene_of[beat], slot_cast, option_text,
                                                       shown['cardHash'] if shown else None)
            else:
                skipped.append(item['cardID'])
    return events, options, skipped


# ------------------------------------------------------------------------------------------------ review item cell

UNIT_KO = {'reaction': '반응', 'beat_line': '본문 줄', 'entry_line': '도입 첫마디', 'conclusion': '결론',
           'narration': '서술', 'option_text': '선택지 글', 'aside': '한마디'}


def variant_view(variant_key, stages=None, before_meeting=False):
    """{'variantKey', 'stage', 'given', 'relationNameKo', 'variantKo'} for one review item.

    The relationship (F134) is the stage axis's name for a keyed line; for the base line it is every stage the heroine
    can be at on that beat (`stages`, the packet's affectionStage); before her first meeting it is 「처음 보는 사이」
    whatever the score (F151). `given` is the score actually given (emotion shift, F150), shown as 「실제 0」."""
    from db.tools.agentq import variants
    from db.tools.agentq.hashing import AgentqError
    from db.tools.voice import relations
    key = variant_key if variant_key is not None else variants.DEFAULT
    try:
        axes = variants.parse(key)
    except AgentqError as exc:
        raise CheckFailure('SITE_REVIEW', '검토 항목의 변형 키가 올바르지 않습니다: ' + exc.message) from None
    names = {r['stage']: r['relationKo'] for r in relations.relation_stages()}
    if before_meeting:
        shown = [names[0]]
    elif 'stage' in axes:
        shown = [names[axes['stage']]]
    else:
        shown = [names[s] for s in (stages or []) if s in names]
    parts = (['관계: ' + ', '.join(shown)] if shown else []) + \
            (['실제 ' + (f'{axes["given"]:+d}' if axes['given'] else '0')] if 'given' in axes else [])
    return {'variantKey': key, 'stage': axes.get('stage'), 'given': axes.get('given'),
            'relationNameKo': ', '.join(shown) or None, 'variantKo': ' · '.join(parts) or None}

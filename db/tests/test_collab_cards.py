"""Generation frame PR 7: the collab site's cards and cell views, the card ops and their pull path.

Offline: the card queue is a temporary agent.db (never the real one), checks and the promote job are injected where the
repository facts or the seed authority would be needed, and no Supabase call is made.

Run: python3 -m unittest db.tests.test_collab_cards
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

from db.tools.collab import __main__ as collab, card_ops, pull, site, site_cards
from db.tools.collab.common import CheckFailure
from db.tools.collab.site_guard import _walk, guard

EVENT = 'p3.common.m07'
B3 = 'p3.common.m07.b3'
RULE_KEYS = {'ruleDelta', 'closedByFocus', 'reachableGiven', 'emotion', 'reachableEmotions', 'feel', 'provenance',
             'turnID', 'recall', 'eventCardHash', 'skeletonHash', 'scenesHash', 'manuscriptHash', 'relationByBeat'}


def event_card():
    return {
        'contract': 'event_card.v1', 'eventID': 'ev.2024-07.summer', 'gameEventID': EVENT,
        'beats': [{'beatID': EVENT + '.entry', 'order': 0, 'kind': 'entry', 'choiceID': None, 'optionIDs': []},
                  {'beatID': B3, 'order': 300, 'kind': 'beat', 'choiceID': B3 + '.decision',
                   'optionIDs': [B3 + '.choice.a', B3 + '.choice.b']}],
        'sceneIDs': ['ev.2024-07.summer.entry', 'm07.b3'], 'scenesHash': 'sha256:s', 'manuscriptHash': 'sha256:m',
        'skeletonHash': 'sha256:k',
        'carryIn': {'previousEvent': {'eventID': 'ev.2024-05.festival', 'title': '5월 축제', 'date': '2024-05-24',
                                      'endingSituationKo': '기숙사 방. 밤비.', 'endingMoodKo': '피곤함'},
                    'heroines': {'cast.01': {'previousEventID': 'ev.2024-05.festival', 'previousPresent': [True],
                                             'conclusions': ['good', 'bad'], 'endEmotions': [None, 'jealousy'],
                                             'recall': ['mem.m05_concert'],
                                             'relationRange': {'stages': [40, 60], 'relationKo': ['편한 친구', '호감 있는 친구']}},
                                 'cast.04': {'previousEventID': 'ev.2024-05.festival', 'previousPresent': [True],
                                             'conclusions': ['same'], 'endEmotions': [None], 'recall': [],
                                             'relationRange': {'stages': [40], 'relationKo': ['편한 친구']}}},
                    'summary': '축제는 밤비 속에 끝났다.'},
        'progression': [{'beatID': EVENT + '.entry', 'happens': '마지막 수업 날이다.', 'handsOff': '점심으로 이어진다.'},
                        {'beatID': B3, 'happens': '노래방 간판 앞에 선다.', 'handsOff': None}],
        'purpose': '남은 방학을 정하기 시작한다.', 'senses': ['매미 소리', '아스팔트 열기'],
        'heroines': [{'castID': 'cast.01', 'state': '칠판을 찍는다.', 'wants': '방학 목록을 시작하고 싶다.',
                      'relationByBeat': {B3: ['편한 친구']}},
                     {'castID': 'cast.04', 'state': '창가에 있다.', 'wants': '그늘에 있고 싶다.',
                      'relationByBeat': {B3: ['편한 친구']}}],
        'speechPlan': [{'turnID': EVENT + '.entry.t20', 'beatID': EVENT + '.entry', 'speaker': 'narrator', 'gist': '강의실.'},
                       {'turnID': B3 + '.t40', 'beatID': B3, 'speaker': '@main', 'gist': '노래방에 가자며 간판을 가리킨다.'},
                       {'turnID': B3 + '.t80', 'beatID': B3, 'speaker': '@a', 'gist': '사람이 많다고 한다.'}],
        'provenance': {'turnSources': {B3 + '.t40': 'manuscript'}},
    }


def card_hash(card):
    body = {k: v for k, v in card.items() if k not in ('provenance', 'status')}
    return 'sha256:' + hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False,
                                                 separators=(',', ':')).encode('utf-8')).hexdigest()


def option_card(event_hash):
    """option_card.v2 (F173): per heroine the model's asks / why and the rules' facts, emotion and reachableEmotions."""
    part = lambda asks, emotion, delta, reach=None: {'asks': asks, 'why': '이유 ' + asks, 'ruleDelta': delta,
                                                     'closedByFocus': False, 'reachableGiven': [delta],
                                                     'emotion': emotion, 'reachableEmotions': reach or [emotion]}
    return {
        'contract': 'option_card.v2', 'gameEventID': EVENT, 'beatID': B3, 'choiceID': B3 + '.decision',
        'optionIDs': [B3 + '.choice.a', B3 + '.choice.b'], 'eventCardHash': event_hash,
        'leadIn': [{'turnID': B3 + '.t40', 'speaker': '@main', 'gist': '노래방에 가자며 간판을 가리킨다.'}],
        'options': [{'optionID': B3 + '.choice.a', 'playerAct': '다 같이 들어가자고 한다.', 'fit': 'ok', 'fitReason': None,
                     'heroines': {'cast.01': part('같이 들어가 달라', 'flutter', 5),
                                  'cast.04': part('그늘에서 나오라', 'wariness', -5, ['jealousy', 'wariness'])}},
                    {'optionID': B3 + '.choice.b', 'playerAct': '우리끼리 조용한 데 가자고 한다.', 'fit': 'tangled',
                     'fitReason': '우리가 누구인지 두 갈래로 들린다.',
                     'heroines': {'cast.01': part('간판을 거두라', 'disappointment', -5),
                                  'cast.04': part('작은 쪽으로 가자', 'none', 0)}}],
    }


def option_card_v1(event_hash):
    """A draft made before F173: option_card.v1 with the model-written feel and no emotion."""
    card = option_card(event_hash)
    card['contract'] = 'option_card.v1'
    feels = {5: 'comfortable', 0: 'neutral', -5: 'burden'}
    for option in card['options']:
        for part in option['heroines'].values():
            del part['emotion'], part['reachableEmotions']
            part['feel'] = feels[part['ruleDelta']]
    return card


def queue_items():
    ev = event_card()
    h = card_hash(ev)
    old = copy.deepcopy(ev)
    old['purpose'] = '예전 목적.'
    opt = option_card(h)
    common = {'revisionOf': None, 'author': 'model', 'createdAt': '2026-11-30T00:00:00Z'}
    return [
        dict(common, cardID=4, kind='event_card', gameEventID=EVENT, beatID=None, cardHash=card_hash(old), checkStatus='ok',
             findings=[], reviewStatus='approved', card=old),
        dict(common, cardID=17, kind='event_card', gameEventID=EVENT, beatID=None, cardHash=h, checkStatus='hold',
             findings=[{'code': 'K101', 'severity': 'hold', 'where': 'progression.' + B3 + '.happens',
                        'message': 'card review: 원고에 없는 일을 적었다.'},
                       {'code': 'C012', 'severity': 'fail', 'where': 'options.x', 'message': 'differs: {"ruleDelta":5}'}],
             reviewStatus='pending', card=ev),
        dict(common, cardID=20, kind='option_card', gameEventID=EVENT, beatID=B3, cardHash=card_hash(opt), checkStatus='hold',
             findings=[{'code': 'C007', 'severity': 'hold', 'where': 'options[1]', 'message': 'b is tangled'}],
             reviewStatus='pending', card=opt),
        dict(common, cardID=99, kind='event_card', gameEventID='p3.nowhere', beatID=None, cardHash='sha256:' + '0' * 64,
             checkStatus='ok', findings=[], reviewStatus='pending', card={'contract': 'event_card.v1'}),
    ]


def write_queue(directory, items=None):
    path = Path(directory) / 'card-queue.json'
    path.write_text(json.dumps({'schema': site_cards.CARD_QUEUE_SCHEMA, 'items': items or queue_items()},
                               ensure_ascii=False), encoding='utf-8')
    return path


def keys_in(value):
    if isinstance(value, dict):
        return set(value) | set().union(*(keys_in(v) for v in value.values())) if value else set()
    if isinstance(value, list):
        return set().union(*(keys_in(v) for v in value)) if value else set()
    return set()


class CardBlocks(unittest.TestCase):
    def test_blocks_show_the_current_card_and_no_rule_values(self):
        option_text = {B3 + '.choice.a': '다 같이 가자!', B3 + '.choice.b': '우리끼리 조용한 데 갈까?'}
        events, options, skipped = site_cards.blocks(queue_items(), option_text)
        self.assertEqual(skipped, [99])                                   # an event the event table does not list
        ev = events['ev.2024-07.summer']
        self.assertEqual((ev['cardID'], ev['status'], ev['check'], ev['scene']), (17, 'pending', 'hold',
                                                                                    'ev.2024-07.summer.entry'))
        self.assertEqual([s['scene'] for s in ev['progression']], ['ev.2024-07.summer.entry', 'm07.b3'])
        self.assertEqual([(t['scene'], t['speaker']) for t in ev['speechPlan']],
                         [('ev.2024-07.summer.entry', 'narrator'), ('m07.b3', 'cast.01'), ('m07.b3', 'cast.04')])
        self.assertEqual(ev['carryIn']['heroines'][0], {'castID': 'cast.01', 'relationKo': ['편한 친구', '호감 있는 친구'],
                                                        'conclusionsKo': ['좋음', '나쁨'], 'emotionsKo': ['없음', '질투']})
        self.assertEqual([(f['code'], f['message']) for f in ev['findings']],
                         [('K101', '원고에 없는 일을 적었다.'), ('C012', None)])   # rule values in C012 never shown
        opt = options['m07.b3']
        self.assertTrue(opt['eventCardMatches'])
        self.assertEqual([(o['key'], o['text'], o['fit']) for o in opt['options']],
                         [('a', '다 같이 가자!', 'ok'), ('b', '우리끼리 조용한 데 갈까?', 'tangled')])
        self.assertEqual(opt['options'][0]['heroines'][1], {'castID': 'cast.04', 'asks': '그늘에서 나오라',
                                                            'why': '이유 그늘에서 나오라', 'emotionKo': '경계',
                                                            'reachableEmotionsKo': ['질투', '경계'], 'feelKo': None})
        self.assertFalse(opt['oldVersion'])
        # One reachable emotion is not listed again; `none` reads 없음.
        self.assertEqual([(h['emotionKo'], h['reachableEmotionsKo']) for o in opt['options'] for h in o['heroines']],
                         [('설렘', []), ('경계', ['질투', '경계']), ('실망', []), ('없음', [])])
        self.assertEqual(opt['leadIn'], [{'scene': 'm07.b3', 'speaker': 'cast.01', 'gist': '노래방에 가자며 간판을 가리킨다.'}])
        self.assertEqual(keys_in(ev) & RULE_KEYS, set())
        self.assertEqual(keys_in(opt) & RULE_KEYS, set())

    def test_v1_draft_shows_feel_read_only_as_the_old_version(self):
        items = queue_items()
        items[2]['card'] = option_card_v1(card_hash(items[1]['card']))
        _e, options, _s = site_cards.blocks(items)
        opt = options['m07.b3']
        self.assertTrue(opt['oldVersion'])
        self.assertEqual([(h['feelKo'], h['emotionKo'], h['reachableEmotionsKo']) for o in opt['options']
                          for h in o['heroines']],
                         [('편함', None, []), ('부담', None, []), ('부담', None, []), ('보통', None, [])])
        self.assertEqual(keys_in(opt) & RULE_KEYS, set())
        errors = []
        _walk({'chapters': [{'id': 'c', 'title': 't', 'scenes': [{'id': 'm07.b3', 'optionCard': opt}]}]},
              'root', 'site', errors)
        self.assertEqual(errors, [])

    def test_finding_labels_name_the_emotion_check(self):
        self.assertIn('감정', site_cards.FINDING_KO['C005'])

    def test_option_card_bound_to_another_event_card_is_marked(self):
        items = queue_items()
        items[2]['card']['eventCardHash'] = 'sha256:' + '1' * 64
        _e, options, _s = site_cards.blocks(items)
        self.assertIs(options['m07.b3']['eventCardMatches'], False)
        _e, options, _s = site_cards.blocks([items[2]])                    # no event card shown: unknown
        self.assertIsNone(options['m07.b3']['eventCardMatches'])

    def test_public_data_carries_cards_and_passes_the_guard(self):
        with tempfile.TemporaryDirectory() as temp:
            data = site.public_data(card_queue=write_queue(temp))
        chapter = next(c for c in data['chapters'] if c['id'] == 'ev.2024-07.summer')
        self.assertEqual(chapter['eventCard']['cardID'], 17)
        scene = next(s for s in chapter['scenes'] if s['id'] == 'm07.b3')
        self.assertEqual(scene['optionCard']['cardID'], 20)
        errors = []
        _walk(data, 'root', 'site', errors)
        self.assertEqual(errors, [])
        # Card strings never become editable lines (rows come from the lines files only).
        texts = {r['text'] for c in data['chapters'] for s in c['scenes'] for r in s['rows']}
        self.assertNotIn('노래방 간판 앞에 선다.', texts)
        self.assertNotIn('다 같이 들어가자고 한다.', texts)
        plain = site.public_data()
        self.assertFalse(any('eventCard' in c or any('optionCard' in s for s in c['scenes']) for c in plain['chapters']))

    def test_guard_refuses_rule_values_and_nested_structure_in_cards(self):
        _e, options, _s = site_cards.blocks(queue_items())
        opt = options['m07.b3']
        root = {'chapters': [{'id': 'c', 'title': 't', 'scenes': [{'id': 'm07.b3', 'optionCard': opt}]}]}
        errors = []
        _walk(root, 'root', 'site', errors)
        self.assertEqual(errors, [])
        opt['options'][0]['heroines'][0]['ruleDelta'] = 5
        opt['options'][0]['heroines'][0]['emotion'] = 'flutter'
        opt['options'][0]['playerAct'] = {'html': '<b>'}
        _walk(root, 'root', 'site', errors)
        self.assertEqual(errors, ['site/chapters/0/scenes/0/optionCard/options/0/playerAct: forbidden value',
                                  'site/chapters/0/scenes/0/optionCard/options/0/heroines/0/emotion: forbidden key',
                                  'site/chapters/0/scenes/0/optionCard/options/0/heroines/0/ruleDelta: forbidden key'])

    def test_built_site_with_cards_passes_guard(self):
        with tempfile.TemporaryDirectory() as temp:
            queue = write_queue(temp)
            with patch.object(site, 'public_config', return_value='window.COLLAB_CONFIG = {"SUPABASE_URL": "", '
                                                                    '"SUPABASE_ANON_KEY": ""};\n'):
                result = site.build(Path(temp) / 'site', allow_empty_config=True, card_queue=queue)
            self.assertTrue(guard(Path(temp) / 'site')['ok'])
            self.assertEqual(result['cards'], 2)

    def test_export_is_read_only_and_lists_pending_and_approved(self):
        from db.tools.agentq import cards, store
        with tempfile.TemporaryDirectory() as temp:
            db = Path(temp) / 'agent.db'
            conn = store.open_agent_db(db)
            try:
                with store.transaction(conn):
                    first = cards.insert_draft(conn, event_card(), [], 'model')
                    second = cards.insert_draft(conn, option_card(card_hash(event_card())), [], 'model')
                    gone = cards.insert_draft(conn, dict(event_card(), purpose='버린 판'), [], 'model')
                    conn.execute("UPDATE card_candidate SET review_status='rejected', decided_by='p', decided_at='t' "
                                 'WHERE card_id=?', (gone,))
            finally:
                conn.close()
            before = db.read_bytes()
            doc = site_cards.export(db)
            self.assertEqual(db.read_bytes(), before)
            self.assertEqual([(i['cardID'], i['kind'], i['reviewStatus']) for i in doc['items']],
                             [(first, 'event_card', 'pending'), (second, 'option_card', 'pending')])
            self.assertEqual(doc['items'][0]['cardHash'], card_hash(event_card()))
            empty = Path(temp) / 'old.db'
            import sqlite3
            sqlite3.connect(empty).execute('CREATE TABLE agent_run (run_id TEXT)').connection.close()
            self.assertEqual(site_cards.export(empty)['items'], [])
            with self.assertRaises(CheckFailure):
                site_cards.export(Path(temp) / 'missing.db')


class CellView(unittest.TestCase):
    def test_variant_key_reads_as_relationship_and_given(self):
        view = site_cards.variant_view('stage=40|given=0', [20, 40], False)
        self.assertEqual((view['stage'], view['given'], view['relationNameKo'], view['variantKo']),
                         (40, 0, '편한 친구', '관계: 편한 친구 · 실제 0'))
        self.assertEqual(site_cards.variant_view('', [20, 40])['variantKo'], '관계: 얼굴과 이름을 아는 사이, 편한 친구')
        self.assertEqual(site_cards.variant_view('stage=60', [20, 40], True)['variantKo'], '관계: 처음 보는 사이')
        self.assertEqual(site_cards.variant_view('given=5')['variantKo'], '실제 +5')
        self.assertEqual(site_cards.variant_view('given=-5', [80])['variantKo'], '관계: 썸 · 실제 -5')
        self.assertEqual(site_cards.variant_view(None, None)['variantKey'], '')
        with self.assertRaises(CheckFailure) as cm:
            site_cards.variant_view('stage=30')
        self.assertEqual(cm.exception.code, 'SITE_REVIEW')

    def test_review_items_degrade_without_frame_fields(self):
        base = {'candidateID': 1, 'gateKey': 'k', 'chapter': 'ev.2024-07.summer', 'scene': 'm07.b3', 'optionKey': 'a',
                'optionText': 'x', 'castID': 'cast.01', 'nameKo': '새얀', 'manuscriptText': 'y', 'manuscriptTier': 'polite',
                'lines': [{'tier': 'polite', 'tierKo': '해요체', 'text': 'z'}], 'ruleDelta': 5, 'ruleTagKo': None,
                'relationKo': '동기', 'speechKo': '기본 해요체',
                'auto': {'verdict': 'pass', 'score': 4, 'note': 'n', 'reviewer': 'r', 'flags': []}, 'decision': None}
        framed = dict(base, candidateID=2, unitKind='reaction', slot=B3 + '.choice.a', variantKey='stage=40|given=0',
                      stages=[20, 40], beforeFirstMeeting=False, relationRead='  한 걸음 떨어져 먼저 챙긴다.  ',
                      scriptHash='sha256:a', currentScriptHash='sha256:b')
        same = dict(framed, candidateID=3, currentScriptHash='sha256:a')
        only = dict(framed, candidateID=4, currentScriptHash=None)
        beat = dict(base, candidateID=5, unitKind='beat_line', slot=B3 + '.t40', optionKey=None, optionText=None)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'queue.json'
            path.write_text(json.dumps({'schema': 'miyeonsi.review_queue.v1', 'items': [base, framed, same, only, beat]},
                                       ensure_ascii=False), encoding='utf-8')
            items = {i['candidateID']: i for i in site.review_items(path)}
        self.assertEqual({k: items[1][k] for k in site.CELL_KEYS},
                         {'unitKind': 'reaction', 'slot': None, 'variantKey': '', 'stage': None, 'given': None,
                          'relationNameKo': None, 'variantKo': None, 'relationRead': None, 'scriptChanged': False})
        self.assertEqual((items[2]['variantKo'], items[2]['relationRead'], items[2]['scriptChanged']),
                         ('관계: 편한 친구 · 실제 0', '한 걸음 떨어져 먼저 챙긴다.', True))
        self.assertFalse(items[3]['scriptChanged'])
        self.assertFalse(items[4]['scriptChanged'])
        self.assertEqual((items[5]['unitKind'], items[5]['slot']), ('beat_line', B3 + '.t40'))
        errors = []
        _walk({'review': list(items.values())}, 'root', 'site', errors)
        self.assertEqual(errors, [])


# Generation frame PR 6 (#71, a sibling branch on #70, not this PR's base) widens LINE_KEYS so a reaction item may
# carry `variants` and a body line `turn`. These fixtures copy that shape; LINE_KEYS is patched to PR 6's value where
# the line-item test depends on it.
PR6_LINE_KEYS = ({'speaker', 'text'}, {'speaker', 'text', 'voiceOff'}, {'speaker', 'text', 'generated'},
                 {'speaker', 'text', 'variants'}, {'speaker', 'text', 'voiceOff', 'variants'},
                 {'speaker', 'text', 'generated', 'variants'},
                 {'speaker', 'text', 'turn'}, {'speaker', 'text', 'voiceOff', 'turn'}, {'speaker', 'text', 'generated', 'turn'})


def pr6_scene():
    gen = {'tiers': {'polite': '[시험] 해요체'}, 'candidateID': 990001, 'runID': 'run.test', 'inputHash': 'sha256:test',
           'approvedAt': '2026-11-30T00:00:00Z', 'emotionTag': None}
    return {'sceneID': 'm07.b5',
            'lines': [{'speaker': 'narrator', 'text': '소나기가 쏟아진다.', 'turn': 'm07.b5.t100'},
                      {'speaker': 'saeyan', 'text': '우산 하나뿐이네!', 'turn': 'm07.b5.t200', 'generated': gen}],
            'prompt': '어떻게 할까?',
            'options': [{'key': 'b', 'text': '같이 쓰자.',
                         'reactions': [{'speaker': 'saeyan', 'text': '좋아.',
                                        'variants': [{'key': 'stage=40', 'text': '응, 같이 쓰자.', 'generated': gen},
                                                     {'key': 'given=0', 'text': '음, 그래.'}]}]}]}


class ManuscriptShapesOfPR6(unittest.TestCase):
    def rows(self):
        from db.tools.collab import common
        return {r['path']: r for r in common.text_rows(pr6_scene())}

    def test_turn_is_a_label_and_promoted_variants_are_locked(self):
        from db.tools.collab import common
        with patch.object(common, 'LINE_KEYS', PR6_LINE_KEYS):
            rows = self.rows()
        self.assertFalse([p for p in rows if p.endswith('/turn') or '/generated' in p])
        first, promoted = rows['/lines/0/text'], rows['/lines/1/text']
        self.assertEqual((first['turn'], first['lineArray'], first['locked']), ('m07.b5.t100', '/lines', False))
        self.assertEqual((promoted['turn'], promoted['locked']), ('m07.b5.t200', True))
        base = rows['/options/0/reactions/0/text']
        self.assertEqual((base['variantKey'], base['speakerPath'], base['locked']),
                         (None, '/options/0/reactions/0/speaker', False))
        keyed = rows['/options/0/reactions/0/variants/0/text']
        self.assertEqual((keyed['variantKey'], keyed['locked'], keyed['speaker'], keyed['speakerPath'], keyed['lineArray'],
                          keyed['group']), ('stage=40', True, 'saeyan', None, None, '선택지 b 반응 변형'))
        free = rows['/options/0/reactions/0/variants/1/text']
        self.assertEqual((free['variantKey'], free['locked']), ('given=0', False))
        self.assertEqual(rows['/options/0/text']['variantKey'], None)        # an option's own key is not a variant key

    def test_without_pr6_line_keys_turn_and_variant_lock_still_hold(self):
        rows = self.rows()
        self.assertFalse([p for p in rows if p.endswith('/turn')])
        self.assertTrue(rows['/options/0/reactions/0/variants/0/text']['locked'])

    def test_public_rows_carry_labels_and_pass_the_guard(self):
        from db.tools.collab import common
        with patch.object(common, 'LINE_KEYS', PR6_LINE_KEYS):
            rows = [site.public_row(r) for r in common.text_rows(pr6_scene())]
        by_path = {r['path']: r for r in rows}
        self.assertEqual(by_path['/lines/0/text']['turn'], 'm07.b5.t100')
        self.assertEqual((by_path['/options/0/reactions/0/variants/0/text']['variantKo'],
                          by_path['/options/0/reactions/0/variants/0/text']['locked']), ('관계: 편한 친구', True))
        self.assertEqual(by_path['/options/0/reactions/0/variants/1/text']['variantKo'], '실제 0')
        self.assertNotIn('turn', by_path['/prompt'])
        self.assertIsNone(site.variant_name('memory=1'))                      # not a registry key: shown raw
        errors = []
        _walk({'chapters': [{'id': 'ev.2024-07.summer', 'title': 't', 'scenes': [{'id': 'm07.b5', 'rows': rows}]}]},
              'root', 'site', errors)
        self.assertEqual(errors, [])


def rows_of(*ops, batch='00000000-0000-4000-8000-0000000000c1'):
    return [{'id': i + 1, 'batch_id': batch, 'chapter': 'ev.2024-07.summer', 'scene_id': op['scene'], 'op': op['op'],
             'new_value': op, 'author': '검토자', 'note': '카드 검토'} for i, op in enumerate(ops)]


class CardOps(unittest.TestCase):
    def setUp(self):
        from db.tools.agentq import cards, store
        self.cards, self.store = cards, store
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.ctx = argparse.Namespace(agent_db=Path(self.temp.name) / 'agent.db')
        conn = store.open_agent_db(self.ctx.agent_db)
        try:
            with store.transaction(conn):
                self.event = cards.insert_draft(conn, event_card(), [], 'model')
                self.option = cards.insert_draft(conn, option_card(card_hash(event_card())), [], 'model')
        finally:
            conn.close()
        self.checked, self.promoted = [], []

    def check(self, card, event_card_):
        self.checked.append((card['contract'], event_card_ is not None))
        return []

    def promote(self, conn, ids):
        self.promoted.append(sorted(ids))
        return {'ok': True, 'log': []}

    def apply(self, rows, accept):
        return card_ops.apply_rows(self.ctx, rows, accept=accept, cards=self.cards, check=self.check, promote=self.promote)

    def table(self):
        conn = self.store.open_agent_db(self.ctx.agent_db)
        try:
            return [dict(r) for r in conn.execute('SELECT card_id, kind, review_status, revision_of, decided_by, '
                                                  'draft_json FROM card_candidate ORDER BY card_id')]
        finally:
            conn.close()

    def ops(self):
        eh, oh = card_hash(event_card()), card_hash(option_card(card_hash(event_card())))
        return (eh, oh,
                {'op': 'card.decision', 'scene': 'ev.2024-07.summer.entry', 'cardID': self.event, 'cardHash': eh,
                 'decision': 'approve'},
                {'op': 'card.set', 'scene': 'm07.b3', 'cardID': self.option, 'cardHash': oh,
                 'path': '/options/0/playerAct', 'value': '간판을 보고 다 같이 들어가자고 한다.'},
                {'op': 'card.set', 'scene': 'm07.b3', 'cardID': self.option, 'cardHash': oh,
                 'path': '/options/1/fitReason', 'value': ''},
                {'op': 'card.decision', 'scene': 'm07.b3', 'cardID': self.option, 'cardHash': oh, 'decision': 'approve',
                 'note': '좋아요'})

    def test_validate_op_allows_only_model_filled_fields(self):
        good = {'op': 'card.set', 'cardID': 3, 'cardHash': 'sha256:' + 'a' * 64, 'path': '/purpose', 'value': '목적'}
        card_ops.validate_op(good)
        for path in ('/options/0/heroines/cast.01/ruleDelta', '/eventID', '/carryIn/heroines/cast.01/conclusions',
                     '/leadIn/0/gist', '/purpose/x', '/options/0/heroines/cast.01/reachableGiven', '/beats/0/kind',
                     '/heroines/0/relationByBeat', '/provenance'):
            with self.assertRaises(card_ops.CardOpError, msg=path):
                card_ops.validate_op(dict(good, path=path))
        for bad in ({'path': '/options/0/fit', 'value': 'maybe'}, {'value': '  '}, {'value': 'x' * 1001},
                    {'cardID': True}, {'cardHash': 'abc'}):
            with self.assertRaises(card_ops.CardOpError, msg=bad):
                card_ops.validate_op(dict(good, **bad))
        card_ops.validate_op(dict(good, path='/options/0/fitReason', value=''))
        for path in ('/options/0/playerAct', '/options/1/fit', '/options/2/heroines/cast.16/asks',
                     '/options/2/heroines/cast.16/why'):
            card_ops.validate_op(dict(good, path=path, value='ok'))

    def test_rule_facts_and_v1_feel_are_read_only(self):
        from db.tools.yeardb.cards import RULE_FACTS
        good = {'op': 'card.set', 'cardID': 3, 'cardHash': 'sha256:' + 'a' * 64, 'value': 'flutter'}
        self.assertEqual(set(RULE_FACTS), {'ruleDelta', 'closedByFocus', 'reachableGiven', 'emotion', 'reachableEmotions'})
        for fact in RULE_FACTS:
            for path in (f'/options/0/heroines/cast.01/{fact}', f'/options/0/heroines/cast.01/{fact}/0'):
                with self.assertRaises(card_ops.CardOpError, msg=path) as cm:
                    card_ops.validate_op(dict(good, path=path))
                self.assertIn('규칙이 정하는 칸이라 읽기 전용', cm.exception.message)
        with self.assertRaises(card_ops.CardOpError) as cm:
            card_ops.validate_op(dict(good, path='/options/0/heroines/cast.04/feel', value='burden'))
        self.assertIn('옛 판(option_card.v1)', cm.exception.message)
        self.assertEqual(card_ops.ENUMS, {'fit': ('ok', 'tangled', 'off_scene')})        # no feel enum (F173)
        self.assertIsNone(card_ops.card_kind_of('/options/0/heroines/cast.04/feel'))
        with self.assertRaises(card_ops.CardOpError) as cm:
            card_ops.validate_op(dict(good, path='/purpose/x'))
        self.assertIn('고칠 수 없는 카드 칸', cm.exception.message)
        decision = {'op': 'card.decision', 'cardID': 3, 'cardHash': good['cardHash'], 'decision': 'approve'}
        card_ops.validate_op(decision)
        for bad in ({'decision': 'pass'}, {'note': 'x' * 501}):
            with self.assertRaises(card_ops.CardOpError):
                card_ops.validate_op(dict(decision, **bad))

    def test_changeset_validation_keeps_card_ops_alone(self):
        _eh, _oh, decide, edit, _clear, _dec = self.ops()
        base = {'schema': 'collab.changeset.v1', 'id': '20261130T120000-abcdef', 'author': '검토자', 'note': ''}
        self.assertEqual(len(collab.validate_changeset(dict(base, part='cards', ops=[decide, edit]), self.temp.name)), 2)
        scene = {'op': 'scene.set', 'scene': 'm07.b3', 'field': 'moodKo', 'value': '덥다'}
        with self.assertRaises(CheckFailure) as cm:
            collab.validate_changeset(dict(base, part='mixed', ops=[decide, scene]), self.temp.name)
        self.assertEqual(cm.exception.code, 'BAD_CHANGESET')
        with self.assertRaises(CheckFailure):
            collab.validate_changeset(dict(base, part='cards', ops=[dict(edit, path='/eventCardHash')]), self.temp.name)
        with self.assertRaises(CheckFailure):
            collab.validate_changeset(dict(base, part='writing', ops=[decide]), self.temp.name)
        for path in ('/options/0/heroines/cast.01/emotion', '/options/0/heroines/cast.01/reachableEmotions/0'):
            with self.assertRaises(CheckFailure) as cm:
                collab.validate_changeset(dict(base, part='cards', ops=[dict(edit, path=path, value='moved')]),
                                          self.temp.name)
            self.assertEqual(cm.exception.code, 'BAD_CHANGESET')
            self.assertIn('규칙이 정하는 칸이라 읽기 전용', str(cm.exception))

    def test_pull_refuses_a_rule_fact_edit_that_skipped_validation(self):
        _eh, oh, _decide, edit, _clear, _dec = self.ops()
        before = self.table()
        out, promoted = self.apply(rows_of(dict(edit, path='/options/0/heroines/cast.01/emotion', value='moved')),
                                   accept=True)
        self.assertEqual([o['message'].split(':')[0] for o in out], ['CARD_PATH'])
        self.assertIsNone(promoted)
        self.assertEqual(self.table(), before)

    def test_edit_of_a_v1_draft_stays_v1_and_keeps_feel(self):
        conn = self.store.open_agent_db(self.ctx.agent_db)
        try:
            with self.store.transaction(conn):
                old = self.cards.insert_draft(conn, option_card_v1(card_hash(event_card())), [], 'model')
        finally:
            conn.close()
        oh = card_hash(option_card_v1(card_hash(event_card())))
        why = {'op': 'card.set', 'scene': 'm07.b3', 'cardID': old, 'cardHash': oh,
               'path': '/options/0/heroines/cast.04/why', 'value': '그늘을 좋아해서 버겁다.'}
        out, _promoted = self.apply(rows_of(why), accept=True)
        self.assertTrue(all(o['ok'] and o['applied'] for o in out), out)
        draft = json.loads(self.table()[-1]['draft_json'])
        self.assertEqual(draft['contract'], 'option_card.v1')
        self.assertEqual(draft['options'][0]['heroines']['cast.04']['feel'], 'burden')
        self.assertEqual(draft['options'][0]['heroines']['cast.04']['why'], '그늘을 좋아해서 버겁다.')

    def test_listing_writes_nothing(self):
        before = self.table()
        _eh, _oh, *ops = self.ops()
        out, promoted = self.apply(rows_of(*ops), accept=False)
        self.assertTrue(all(o['ok'] and not o['applied'] and o['message'].startswith('PENDING_CONFIRM') for o in out))
        self.assertIsNone(promoted)
        self.assertEqual(self.table(), before)
        self.assertEqual(self.checked, [])

    def test_accept_revises_decides_and_promotes(self):
        lines = sorted((collab.ROOT / 'docs/design/scene-fill/lines').glob('*.json'))
        lines_before = {p: p.read_bytes() for p in lines}
        _eh, _oh, *ops = self.ops()
        out, promoted = self.apply(rows_of(*ops), accept=True)
        self.assertTrue(all(o['ok'] and o['applied'] for o in out), out)
        table = {r['card_id']: r for r in self.table()}
        revision = max(table)
        self.assertEqual(table[self.event]['review_status'], 'approved')
        self.assertEqual(table[self.option]['review_status'], 'superseded')
        self.assertEqual((table[revision]['review_status'], table[revision]['revision_of'], table[revision]['decided_by']),
                         ('approved', self.option, '검토자'))
        draft = json.loads(table[revision]['draft_json'])
        self.assertEqual(draft['options'][0]['playerAct'], '간판을 보고 다 같이 들어가자고 한다.')
        self.assertIsNone(draft['options'][1]['fitReason'])
        self.assertEqual(draft['options'][0]['heroines']['cast.01']['ruleDelta'], 5)      # read-only copies kept
        self.assertEqual(draft['provenance']['revisedBy']['paths'], ['/options/0/playerAct', '/options/1/fitReason'])
        self.assertEqual(self.checked, [('option_card.v2', False)])                       # one revision, one check
        rule = draft['options'][0]['heroines']['cast.04']
        self.assertEqual((rule['emotion'], rule['reachableEmotions']), ('wariness', ['jealousy', 'wariness']))
        self.assertEqual(promoted, {'ok': True, 'log': []})
        self.assertEqual(self.promoted, [[self.event, revision]])
        self.assertEqual({p: p.read_bytes() for p in lines}, lines_before)               # no lines file touched

    def test_stale_and_refused_cards_leave_the_queue_alone(self):
        eh, oh, decide, edit, _clear, _dec = self.ops()
        before = self.table()
        stale = dict(decide, cardHash='sha256:' + 'f' * 64)
        missing = dict(edit, path='/options/9/playerAct')
        decide_missing = {'op': 'card.decision', 'scene': 'm07.b3', 'cardID': self.option, 'cardHash': oh,
                          'decision': 'reject'}
        out, promoted = self.apply(rows_of(stale, missing, decide_missing), accept=True)
        self.assertEqual([o['message'].split(':')[0] for o in out], ['CARD_STALE', 'CARD_PATH', 'CARD_REFUSED'])
        self.assertIsNone(promoted)
        self.assertEqual(self.table(), before)
        # An approved card cannot be approved again; a card from another event card kind path is refused.
        self.apply(rows_of(decide), accept=True)
        out, _p = self.apply(rows_of(decide), accept=True)
        self.assertIn('is approved now', out[0]['message'])
        out, _p = self.apply(rows_of(dict(edit, cardID=self.event, cardHash=eh)), accept=True)
        self.assertTrue(out[0]['message'].startswith('CARD_PATH'))

    def test_pull_card_batch_lists_until_accepted_and_marks_delivery(self):
        class Client:
            def __init__(self): self.marks = []
            def mark(self, *a): self.marks.append(a)
        _eh, _oh, *ops = self.ops()
        rows = rows_of(*ops)
        hooks = {'ctx': self.ctx, 'cards': self.cards, 'check': self.check, 'promote': self.promote}
        args = argparse.Namespace(dry_run=False, no_apply=False, reject_failed=False, accept_cards=False)
        client = Client()
        result = pull.card_batch(rows, args, client, **hooks)
        self.assertFalse(result['applied'])
        self.assertIn('--accept-cards', result['confirm'])
        self.assertEqual(client.marks, [])
        args.accept_cards = True
        result = pull.card_batch(rows, args, client, **hooks)
        self.assertTrue(result['applied'])
        self.assertEqual(client.marks, [('collab_changes', rows[0]['batch_id'], 'delivered', 'cards')])
        with self.assertRaises(ValueError):
            pull.card_batch(rows + rows_of({'op': 'scene.set', 'scene': 'm07.b3', 'field': 'moodKo', 'value': 'x'}),
                            args, client, **hooks)
        with self.assertRaises(ValueError):
            pull.card_batch(rows_of(dict(ops[1], path='/eventID')), args, client, **hooks)

    def test_pull_routes_card_batches(self):
        _eh, _oh, decide, *_rest = self.ops()

        class Client:
            def changes(self, *a): return rows_of(decide)
        args = argparse.Namespace(since=None, chapter=None, batch=None, dry_run=False, no_apply=False, branch=False,
                                  pr=False, reject_failed=False, accept_cards=False)
        with patch.object(pull, 'card_batch', return_value={'batch': 'b', 'applied': False}) as routed:
            result = pull.run(args, client=Client(), apply=lambda d: self.fail('apply-changeset called'))
        routed.assert_called_once()
        self.assertTrue(result['ok'])

    def test_offline_cards_changeset_is_accepted(self):
        _eh, _oh, decide, *_rest = self.ops()
        changeset = {'schema': 'collab.changeset.v1', 'id': '20261130T120000-abcdef', 'part': 'cards',
                     'author': '검토자', 'note': '', 'ops': [decide]}
        result = collab.apply_card_changeset(changeset, [decide], {}, ctx=self.ctx, cards=self.cards, check=self.check,
                                             promote=self.promote)
        self.assertEqual((result['part'], result['applied']), ('cards', 1))
        self.assertEqual(self.promoted, [[self.event]])
        with self.assertRaises(CheckFailure) as cm:
            collab.apply_card_changeset(changeset, [decide], {}, ctx=self.ctx, cards=self.cards, check=self.check,
                                        promote=self.promote)
        self.assertEqual(cm.exception.code, 'CARD_OPS')


class ChangeStoreMigration(unittest.TestCase):
    def test_latest_op_check_lists_every_site_op(self):
        migrations = sorted((collab.ROOT / 'tools/collab-site/supabase/migrations').glob('*.sql'))
        latest = next(p for p in reversed(migrations) if 'collab_changes_op_check check' in p.read_text(encoding='utf-8'))
        text = latest.read_text(encoding='utf-8')
        listed = set(re.findall(r"'([a-z]+\.[A-Za-z]+)'", text[text.index('collab_changes_op_check check'):
                                                                text.index('));', text.index('collab_changes_op_check check'))]))
        self.assertEqual(listed, set(collab.CHANGESET_OPS) | {'line.voiceException', 'review.decision'})
        self.assertIn('collab_changes_card_shape', text)
        self.assertIn("'approve','reject'", text)


if __name__ == '__main__':
    unittest.main()

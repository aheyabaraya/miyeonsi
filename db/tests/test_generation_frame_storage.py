#!/usr/bin/env python3
"""Generation-frame PR 2: storage base and deterministic checks (no model calls).

docs/design/generation-frame/README.md sections 5.1, 5.2, 9, 11, 12 and 17 (PR 2):
  - migration 016 (seed format 16 -> 17): seed tables event_card / option_card, empty, production-only;
  - filled card tables change no exported byte and no save fingerprint; `yeardb check` runs the card contract;
  - the card contract checks (option_card.v2: the emotion facts; a v1 draft's feel = ruleDelta direction; leadIn = speech
    plan, hash binding, type letters, fit hold);
  - DB-10 impact names the card tables production-only;
  - agent DB schema v4: candidate rebuilt with slot_id / variant_key / new unit kinds, every row and id kept;
  - card_candidate, decisions and the `card promote` job (preview, write, crash recovery, seed authority);
  - calculator: carry_in on entry rows and per-axis cell counts.
Synthetic card text only; no model, no network, never the real agent queue.
"""
import contextlib, copy, hashlib, io, json, os, pathlib, shutil, sqlite3, sys, tempfile, unittest
from unittest import mock

TESTS = pathlib.Path(__file__).resolve().parent
ROOT = TESTS.parents[1]
sys.path.insert(0, str(TESTS))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
import change_fixture as fx  # noqa: E402
import yeardb  # noqa: E402
from yeardb import cards as ycards, impact  # noqa: E402
from yeardb.cli import generated_files  # noqa: E402
from yeardb.errors import ExportError  # noqa: E402
from yeardb.paths import RUNTIME, SEED, YEAR  # noqa: E402
from db.tools.agentq import cards, jobs, store, variants  # noqa: E402
from db.tools.agentq.hashing import AgentqError  # noqa: E402
from db.tools.eventsys import agent_rule, count, ranges, reach  # noqa: E402

EVENT = 'p3.common.m07'
B2, B3 = f'{EVENT}.b2', f'{EVENT}.b3'
FEEL = {5: 'comfortable', 0: 'neutral', -5: 'burden', reach.MEMORY_DELTA: 'comfortable'}   # option_card.v1 drafts


def _jsonl(path):
    return [json.loads(x) for x in pathlib.Path(path).read_text(encoding='utf-8').splitlines() if x.strip()]


def _kind(beat_id):
    return 'entry' if beat_id.endswith('.entry') else 'ending' if beat_id.endswith('.end') else 'beat'


def synthetic_event_card(conn, det=None):
    """A contract-valid event card for 7월 whose deterministic fields are the calculator's (creative text synthetic)."""
    det = det or cards.deterministic(EVENT)
    skeleton = ycards.skeleton(ycards.skeleton_rows(conn, EVENT))
    beats = [{'beatID': b['beatID'], 'order': b['orderKey'], 'kind': _kind(b['beatID']),
              'choiceID': b['choice']['choiceID'] if b['choice'] else None,
              'optionIDs': [o['option_id'] for o in b['options']]} for b in skeleton['beats']]
    hashes = cards.current_hashes(ROOT, EVENT, conn)
    plan = [{'turnID': f'{B2}.t10', 'beatID': B2, 'speaker': '@main', 'gist': '먹기 전에 사진부터 찍자고 한다'},
            {'turnID': f'{B2}.t20', 'beatID': B2, 'speaker': 'narrator', 'gist': '창밖 운동장과 얼음 컵'},
            {'turnID': f'{B2}.t30', 'beatID': B2, 'speaker': '@a', 'gist': '텅 빈 운동장이 낯설다고 말한다'},
            {'turnID': f'{B3}.t10', 'beatID': B3, 'speaker': '@main', 'gist': '노래방 간판을 가리킨다'},
            {'turnID': f'{B3}.talk1.a', 'beatID': B3, 'speaker': '@b', 'gist': '짧게 대답한다'}]
    return {'contract': ycards.EVENT_CARD, 'eventID': det['eventID'], 'gameEventID': EVENT, 'beats': beats,
            'sceneIDs': [f'{det["eventID"]}.entry', 'm07.b1'], **hashes,
            'carryIn': {'previousEvent': det['previousEvent'], 'heroines': det['carryIn'],
                        'summary': '축제가 끝나고 두 달, 방학 직전의 느슨한 공기'},
            'progression': [{'beatID': b['beatID'], 'happens': '무슨 일이 일어난다',
                             'handsOff': '' if n == len(beats) - 1 else '다음 장소로 넘어간다'}
                            for n, b in enumerate(beats)],
            'purpose': '여름방학을 앞두고 세 사람과의 거리를 다시 잰다', 'senses': ['매미 소리', '뜨거운 햇빛'],
            'heroines': [{'castID': cid, 'state': '더워서 지쳐 있다', 'wants': '그늘에 들어가고 싶다',
                          'relationByBeat': det['relationByBeat'][cid]} for cid in sorted(det['carryIn'])],
            'speechPlan': plan, 'provenance': {'model': 'synthetic'}}


def synthetic_option_card(event_card, beat_id, det=None):
    det = det or cards.deterministic(EVENT)
    beat = next(b for b in event_card['beats'] if b['beatID'] == beat_id)
    casts = sorted({cid for (b, _o, cid) in det['facts'] if b == beat_id})
    options = []
    for option_id in beat['optionIDs']:
        heroines = {}
        for cid in casts:
            facts = det['facts'][(beat_id, option_id, cid)]
            heroines[cid] = {'asks': '같이 가자는 말에 답하라고 한다', 'why': '상황에서 그렇다', **facts}
        options.append({'optionID': option_id, 'playerAct': '모두에게 말한다', 'fit': 'ok', 'fitReason': None,
                        'heroines': heroines})
    return {'contract': ycards.OPTION_CARD, 'gameEventID': EVENT, 'beatID': beat_id, 'choiceID': beat['choiceID'],
            'optionIDs': beat['optionIDs'], 'eventCardHash': ycards.card_hash(event_card),
            'leadIn': ycards.lead_in(event_card, beat_id), 'options': options}


def _write_rows(seed_dir, table, rows):
    from db.tools.agentq import seedwrite
    cols, pk = seedwrite._schema_cols(table)
    (pathlib.Path(seed_dir) / f'{table}.jsonl').write_text(seedwrite._write_jsonl_bytes(rows, cols, pk),
                                                           encoding='utf-8')


class Migration016(unittest.TestCase):
    """Down (no card tables, format 16) and up through the real migration runner on a copy of the live seed."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = pathlib.Path(self.tmp.name)
        self.seed = root / 'seed'
        self.seed.mkdir()
        for p in SEED.glob('*.jsonl'):
            shutil.copy2(p, self.seed / p.name)
        for table in ('event_card', 'option_card', 'rule_reaction_speaker'):   # 016's tables, then 017's
            (self.seed / f'{table}.jsonl').unlink()
        (self.seed / 'seed_meta.jsonl').write_text('{"id":1,"seed_format_version":16}\n', encoding='utf-8')
        self.migrations = fx.copy_migrations(root / 'migrations')

    def migrate(self, *extra):
        return fx.run_migrate(['--seed-dir', str(self.seed), '--migrations-dir', str(self.migrations), *extra])

    def test_up_adds_empty_tables_and_changes_no_export_byte(self):
        steps = [s for s in fx.MIGRATION_STEPS if s >= '016']
        code, out, err = self.migrate()
        self.assertEqual(code, 0, err)
        self.assertEqual(out, f'MIGRATED 16 -> {fx.FORMAT} steps={",".join(steps)}\n')
        for name in ('event_card.jsonl', 'option_card.jsonl', 'seed_meta.jsonl'):
            self.assertEqual((self.seed / name).read_bytes(), (SEED / name).read_bytes(), name)
        row = _jsonl(self.migrations / 'report.jsonl')[0]
        self.assertEqual((row['step'], row['fromVersion'], row['toVersion'], row['check'], row['outputChange']),
                         ('016', 16, 17, 'passed', False))
        for rel, digest in row['exportSHA256'].items():
            self.assertEqual(hashlib.sha256((RUNTIME / rel).read_bytes()).hexdigest(), digest, rel)

    def test_rollback_and_refusal(self):
        before = fx.snapshot_jsonl(self.seed)
        code, _out, err = self.migrate('--inject-fail', 'after_first_replace')
        self.assertEqual(code, 1)
        self.assertTrue(err.startswith('ERROR M003: migration rolled back'), err)
        self.assertEqual(fx.snapshot_jsonl(self.seed), before)
        mod = next(m for num, _n, m in fx.load_migrate().load_migrations(self.migrations) if num == '016')
        self.assertEqual(mod.migrate({}, None), {'event_card': [], 'option_card': []})
        with self.assertRaises(ValueError):
            mod.migrate({'event_card': [{'event_id': EVENT}]}, None)


class FilledCardsAreNotExported(unittest.TestCase):
    """Approved cards in the seed: `yeardb check` passes, every exported file and the save fingerprints are the same
    bytes as without them (cards are production-only)."""

    @classmethod
    def setUpClass(cls):
        conn = yeardb.build(':memory:')
        try:
            cls.det = cards.deterministic(EVENT)
            cls.event_card = synthetic_event_card(conn, cls.det)
        finally:
            conn.close()
        cls.option_cards = [synthetic_option_card(cls.event_card, b, cls.det) for b in (B2, B3)]

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.seed = pathlib.Path(self.tmp.name) / 'seed'
        shutil.copytree(SEED, self.seed)

    def fill(self, event_card=None, option_cards=None):
        event_card = event_card or self.event_card
        _write_rows(self.seed, 'event_card', [ycards.seed_row(event_card, {'cardID': 1})[1]])
        _write_rows(self.seed, 'option_card', [ycards.seed_row(c, {'cardID': 2 + n})[1]
                                               for n, c in enumerate(option_cards or self.option_cards)])

    def test_contract_valid_cards(self):
        self.assertEqual(ycards.check_event_card(self.event_card), [])
        for card in self.option_cards:
            self.assertEqual(ycards.check_option_card(card, self.event_card), [])
        conn = yeardb.build(':memory:')
        try:
            for card in [self.event_card] + self.option_cards:
                event = None if card is self.event_card else self.event_card
                self.assertEqual(cards.check_repository(card, event, ROOT, conn, self.det), [])
        finally:
            conn.close()

    def test_exports_and_save_fingerprints_unchanged(self):
        base, _warnings = generated_files(SEED, RUNTIME, YEAR)
        self.fill()
        conn = yeardb.build(':memory:', self.seed)
        try:
            self.assertEqual(conn.execute('SELECT count(*) FROM event_card').fetchone()[0], 1)
            self.assertEqual(conn.execute('SELECT count(*) FROM option_card').fetchone()[0], 2)
            yeardb.check_rules(conn)
        finally:
            conn.close()
        filled, _warnings = generated_files(self.seed, RUNTIME, YEAR)
        self.assertEqual(sorted(map(str, filled)), sorted(map(str, base)))
        for path, text in filled.items():
            self.assertEqual(text, base[path], str(path))
            self.assertEqual(text.encode('utf-8') if isinstance(text, str) else text, pathlib.Path(path).read_bytes())
        sys.path.insert(0, str(RUNTIME / 'game'))
        try:
            import save_contract
        finally:
            sys.path.remove(str(RUNTIME / 'game'))
        year = json.loads(filled[YEAR])
        live = json.loads(YEAR.read_text(encoding='utf-8'))
        self.assertEqual(save_contract.fingerprints(year), save_contract.fingerprints(live))
        self.assertEqual(save_contract.rules_fingerprint(year), save_contract.rules_fingerprint(live))
        self.assertNotIn('speechPlan', filled[YEAR])

    def test_seed_check_fails_on_a_broken_card(self):
        broken = copy.deepcopy(self.option_cards)
        part = broken[1]['options'][0]['heroines']['cast.01']       # b3 a: +5 for 새얀
        part['emotion'] = 'joy'                                       # not one of the seven emotions
        self.fill(option_cards=broken)
        conn = yeardb.build(':memory:', self.seed)
        try:
            with self.assertRaises(ExportError) as cm:
                yeardb.check_rules(conn)
        finally:
            conn.close()
        self.assertIn('C005', str(cm.exception))
        # a new event card text (another hash) leaves the option cards unbound
        moved = dict(self.event_card, purpose='다른 목적')
        self.fill(event_card=moved)
        conn = yeardb.build(':memory:', self.seed)
        try:
            with self.assertRaises(ExportError) as cm:
                yeardb.check_rules(conn)
        finally:
            conn.close()
        self.assertIn('C003', str(cm.exception))

    def test_stale_skeleton_only_warns(self):
        self.fill(event_card=dict(self.event_card, skeletonHash='sha256:' + '0' * 64),
                  option_cards=[dict(c, eventCardHash=ycards.card_hash(dict(self.event_card,
                                                                            skeletonHash='sha256:' + '0' * 64)))
                                for c in self.option_cards])
        conn = yeardb.build(':memory:', self.seed)
        try:
            warnings = yeardb.check_rules(conn)
        finally:
            conn.close()
        self.assertIn('C011', [w[0] for w in warnings])

    def test_impact_names_card_tables_production_only(self):
        self.fill()
        rows = impact.impact_rows(self.seed, EVENT)
        groups = {(table, group) for group, table, _pk, _via in rows if table in ('event_card', 'option_card')}
        self.assertEqual(groups, {('event_card', 'production-only'), ('option_card', 'production-only')})


class CardContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        conn = yeardb.build(':memory:')
        try:
            cls.det = cards.deterministic(EVENT)
            cls.event_card = synthetic_event_card(conn, cls.det)
        finally:
            conn.close()

    def codes(self, findings):
        return {f['code'] for f in findings}

    def test_lead_in_is_the_beat_heroine_turns_of_the_plan(self):
        self.assertEqual(ycards.lead_in(self.event_card, B2),
                         [{'turnID': f'{B2}.t10', 'speaker': '@main', 'gist': '먹기 전에 사진부터 찍자고 한다'},
                          {'turnID': f'{B2}.t30', 'speaker': '@a', 'gist': '텅 빈 운동장이 낯설다고 말한다'}])
        card = synthetic_option_card(self.event_card, B2, self.det)
        card['leadIn'] = card['leadIn'][:1]
        self.assertIn('C004', self.codes(ycards.check_option_card(card, self.event_card)))

    def test_emotion_is_the_rules_fact(self):
        """option_card.v2 (F173): the emotion an option lights for her is the rules tag (or none), copied like ruleDelta;
        a value outside the seven emotions fails the contract (C005), a valid one that is not the rules tag fails the
        repository check (C012)."""
        card = synthetic_option_card(self.event_card, B3, self.det)
        self.assertEqual(card['contract'], 'option_card.v2')
        b = card['options'][1]
        self.assertEqual(b['optionID'], f'{B3}.choice.b')
        # 7월 b3 b: 새얀 -5 lights hurt (her type table); 루아 and 나츠 are closed by the score focus and light nothing
        self.assertEqual({cid: (p['ruleDelta'], p['emotion']) for cid, p in b['heroines'].items()},
                         {'cast.01': (-5, 'hurt'), 'cast.04': (0, 'none'), 'cast.08': (0, 'none')})
        self.assertEqual(b['heroines']['cast.01']['emotion'],
                         agent_rule.rule_tag(f'{B3}.choice.b', 'cast.01', B3))        # = the packets' ruleTag
        self.assertNotIn('feel', b['heroines']['cast.01'])
        self.assertEqual(ycards.check_option_card(card, self.event_card), [])
        b['heroines']['cast.01']['emotion'] = 'joy'
        self.assertIn('C005', self.codes(ycards.check_option_card(card, self.event_card)))
        b['heroines']['cast.01']['emotion'] = 'flutter'                    # a real emotion, not the rules tag
        self.assertEqual(ycards.check_option_card(card, self.event_card), [])
        conn = yeardb.build(':memory:')
        try:
            self.assertIn('C012', self.codes(cards.check_repository(card, self.event_card, ROOT, conn, self.det)))
            b['heroines']['cast.01']['emotion'] = 'hurt'
            b['heroines']['cast.01']['reachableEmotions'] = ['hurt', 'flutter']
            self.assertIn('C012', self.codes(cards.check_repository(card, self.event_card, ROOT, conn, self.det)))
        finally:
            conn.close()
        b['heroines']['cast.01']['reachableEmotions'] = []
        self.assertIn('C005', self.codes(ycards.check_option_card(card, self.event_card)))

    def test_a_v1_draft_still_checks_feel(self):
        card = synthetic_option_card(self.event_card, B3, self.det)
        card['contract'] = 'option_card.v1'
        for option in card['options']:
            for part in option['heroines'].values():
                part['feel'] = 'neutral' if part['closedByFocus'] else FEEL[part['ruleDelta']]
                del part['emotion'], part['reachableEmotions']
        self.assertEqual(ycards.check_option_card(card, self.event_card), [])
        card['options'][1]['heroines']['cast.04']['feel'] = 'comfortable'
        self.assertIn('C006', self.codes(ycards.check_option_card(card, self.event_card)))
        card['options'][1]['heroines']['cast.04']['feel'] = 'neutral'
        card['options'][1]['heroines']['cast.01']['feel'] = 'neutral'
        self.assertIn('C005', self.codes(ycards.check_option_card(card, self.event_card)))

    def test_tangled_option_holds_and_needs_a_reason(self):
        card = synthetic_option_card(self.event_card, B3, self.det)
        card['options'][1]['fit'] = 'tangled'
        found = ycards.check_option_card(card, self.event_card)
        self.assertEqual(ycards.status(found), ycards.FAIL)          # no reason yet
        card['options'][1]['fitReason'] = '셋이 있는 자리에서 「우리」가 누구인지 모호하다'
        found = ycards.check_option_card(card, self.event_card)
        self.assertEqual((ycards.status(found), self.codes(found)), (ycards.HOLD, {'C007'}))

    def test_card_text_names_no_type_and_no_score(self):
        for text in ('ENFP라서 신난다', '+5니까 좋아한다', '점수가 오른다'):
            card = dict(self.event_card, purpose=text)
            self.assertIn('C008', self.codes(ycards.check_event_card(card)), text)
        card = dict(self.event_card, purpose='36가지 메뉴 중 절반만 열린 식당')
        self.assertEqual(ycards.check_event_card(card), [])

    def test_turn_ids_and_speakers(self):
        self.assertEqual(ycards.turn_beat(f'{B2}.t10'), (B2, 'body'))
        self.assertEqual(ycards.turn_beat(f'{B3}.talk2.c'), (B3, 'talk'))
        for bad in (f'{B2}.t15', f'{B2}.t0', f'{B2}.talk.a', 'x'):
            self.assertIsNone(ycards.turn_beat(bad), bad)
        card = copy.deepcopy(self.event_card)
        card['speechPlan'][0]['speaker'] = 'saeyan'
        card['speechPlan'][2]['turnID'] = f'{B2}.t05'
        self.assertIn('C009', self.codes(ycards.check_event_card(card)))
        card = copy.deepcopy(self.event_card)
        card['speechPlan'][0], card['speechPlan'][2] = card['speechPlan'][2], card['speechPlan'][0]
        self.assertIn('C009', self.codes(ycards.check_event_card(card)))

    def test_hash_ignores_provenance_and_status(self):
        h = ycards.card_hash(self.event_card)
        self.assertEqual(ycards.card_hash(dict(self.event_card, provenance={'x': 1}, status='approved')), h)
        self.assertNotEqual(ycards.card_hash(dict(self.event_card, purpose='다른')), h)
        table, row = ycards.seed_row(self.event_card, {'cardID': 9})
        self.assertEqual(table, 'event_card')
        back = ycards.card_from_seed_row(table, dict(row, body_json=json.dumps(row['body_json'], ensure_ascii=False)))
        self.assertEqual(ycards.card_hash(back), h)

    def test_repository_checks_catch_stale_and_changed_fields(self):
        conn = yeardb.build(':memory:')
        try:
            card = dict(self.event_card, manuscriptHash='sha256:' + '1' * 64)
            self.assertIn('C011', self.codes(cards.check_repository(card, None, ROOT, conn, self.det)))
            card = copy.deepcopy(self.event_card)
            card['carryIn']['heroines']['cast.04']['conclusions'] = ['good']
            self.assertIn('C012', self.codes(cards.check_repository(card, None, ROOT, conn, self.det)))
            option = synthetic_option_card(self.event_card, B3, self.det)
            option['options'][0]['heroines']['cast.01']['ruleDelta'] = 0
            self.assertIn('C012', self.codes(cards.check_repository(option, self.event_card, ROOT, conn, self.det)))
        finally:
            conn.close()


class QueueV4(unittest.TestCase):
    """agent.db schema v3 -> v4: the candidate rebuild keeps every row and id; the new cells and their CHECKs."""

    V3 = (TESTS / 'test_line_batch.py').read_text(encoding='utf-8')

    def v3_queue(self, path):
        """A v3 queue as the line-graph PR left it: the v3 schema file of that PR plus unit_kind, gate and graph rows."""
        text = (store.AGENT_SCHEMA).read_text(encoding='utf-8')
        v3 = (text[:text.index('-- BEGIN candidate v4')] + store.V3_CANDIDATE_SQL + text[text.index('-- END candidate v4'):])
        v3 = v3.replace("'manuscript_promote','card_promote'", "'manuscript_promote'").replace(
            'PRAGMA user_version = 4;', 'PRAGMA user_version = 3;')
        raw = sqlite3.connect(str(path))
        raw.executescript(v3)
        raw.execute("ALTER TABLE candidate ADD COLUMN unit_kind TEXT NOT NULL DEFAULT 'reaction'")
        raw.execute("INSERT INTO agent_run (run_id,input_hash,packet_json,packet_schema_version,prompt_template_id,"
                    "prompt_template_sha256,persona_id,persona_version,persona_sha256,voice_profile_id,"
                    "voice_profile_version,voice_profile_sha256,host,provider,model,effort,format_status,ingested_at) "
                    "VALUES ('r','h','{}',3,'p','s','a','1','s','v','1','s','h','grok','m','e','ok','t')")
        for n, (status, stage) in enumerate((('approved', None), ('pending', 40), ('rejected', None)), 1):
            raw.execute('INSERT INTO candidate (candidate_id,run_id,event_id,beat_id,option_id,cast_id,stage,flow,'
                        'reaction_class,agent_delta,rule_delta,score_status,tag_status,lines_json,rationale_json,'
                        'voice_status,review_status,approved_delta) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                        (n * 10, 'r', EVENT, B3, f'{B3}.choice.{"abc"[n - 1]}', 'cast.01', stage, 'next_beat',
                         'match', 5, 5, 'match', 'ok', '{"casual":"줄"}', '[]', 'pass', status,
                         5 if status == 'approved' else None))
        raw.execute("INSERT INTO review_log (candidate_id, action, actor, at) VALUES (10, 'approve', 't', 'now')")
        raw.commit()
        raw.close()
        conn = sqlite3.connect(str(path))
        conn.row_factory = sqlite3.Row
        from db.tools.agentq import gate, graphdb
        gate.ensure_tables(conn)
        graphdb.ensure_tables(conn)
        conn.execute("INSERT INTO graph_run VALUES ('g','t','v',?,?, 'reaction','[]',NULL,'done',NULL,'n','n',NULL)",
                     (EVENT, 'ev.2024-07.summer'))
        conn.execute("INSERT INTO graph_candidate VALUES ('g', 20, 'generate')")
        conn.execute("INSERT INTO gate_decision (candidate_id, decision, actor, source, decided_at) "
                     "VALUES (10, 'pass', 't', 'cli', 'now')")
        conn.commit()
        conn.close()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = pathlib.Path(self.tmp.name) / 'agent.db'
        self.v3_queue(self.path)

    def test_upgrade_keeps_rows_and_ids(self):
        before = sqlite3.connect(str(self.path))
        rows = before.execute('SELECT candidate_id, review_status, stage, lines_json FROM candidate ORDER BY 1').fetchall()
        before.close()
        original = self.path.read_bytes()
        conn = store.open_agent_db(self.path)
        try:
            self.assertEqual(conn.execute('PRAGMA user_version').fetchone()[0], store.SCHEMA_VERSION)
            self.assertEqual([tuple(r) for r in conn.execute(
                'SELECT candidate_id, review_status, stage, lines_json FROM candidate ORDER BY 1')], rows)
            self.assertEqual([tuple(r) for r in conn.execute('SELECT candidate_id, slot_id, variant_key FROM candidate '
                                                             'ORDER BY 1')],
                             [(10, f'{B3}.choice.a', ''), (20, f'{B3}.choice.b', 'stage=40'), (30, f'{B3}.choice.c', '')])
            self.assertEqual(conn.execute('PRAGMA foreign_key_check').fetchall(), [])
            for sql in ("SELECT count(*) FROM graph_candidate WHERE candidate_id=20",
                        "SELECT count(*) FROM gate_decision WHERE candidate_id=10",
                        "SELECT count(*) FROM review_log WHERE candidate_id=10"):
                self.assertEqual(conn.execute(sql).fetchone()[0], 1)
            self.assertIn('card_promote', conn.execute("SELECT sql FROM sqlite_master WHERE name='approval_job'")
                          .fetchone()[0])
            self.assertIn('approval_job', conn.execute("SELECT sql FROM sqlite_master WHERE name='graph_run'")
                          .fetchone()[0])
        finally:
            conn.close()
        self.assertEqual(self.path.with_name('agent.db.v3.bak').read_bytes(), original)
        store.open_agent_db(self.path).close()           # opening again changes nothing

    def test_new_cells_and_checks(self):
        conn = store.open_agent_db(self.path)
        try:
            base = {'run_id': 'r', 'event_id': EVENT, 'lines_json': '{"casual":"…"}', 'rationale_json': '[]',
                    'voice_status': 'pass', 'review_status': 'pending'}
            store.insert_candidate(conn, dict(base, unit_kind='beat_line', beat_id=B2, cast_id='cast.01',
                                              slot_id=f'{B2}.t10'))
            store.insert_candidate(conn, dict(base, unit_kind='entry_line', cast_id='cast.04', slot_id='entry'))
            store.insert_candidate(conn, dict(base, unit_kind='conclusion', cast_id='cast.04', slot_id='good'))
            store.insert_candidate(conn, dict(base, unit_kind='narration', beat_id=B2, slot_id=f'{B2}.t20'))
            store.insert_candidate(conn, dict(base, unit_kind='aside', event_id=None, cast_id='cast.04',
                                              slot_id='aside.sulk.40', variant_key='stage=40'))
            reaction = dict(base, beat_id=B3, option_id=f'{B3}.choice.a', cast_id='cast.08', flow='next_beat',
                            reaction_class='match', agent_delta=5, rule_delta=5, score_status='match', tag_status='ok')
            store.insert_candidate(conn, dict(reaction, variant_key='stage=40|given=0'))
            row = conn.execute("SELECT stage, slot_id FROM candidate WHERE variant_key='stage=40|given=0'").fetchone()
            self.assertEqual(tuple(row), (40, f'{B3}.choice.a'))
            store.insert_candidate(conn, dict(reaction, stage=60))
            self.assertEqual(conn.execute('SELECT variant_key FROM candidate WHERE stage=60').fetchone()[0], 'stage=60')
            for bad in (dict(base, unit_kind='beat_line', beat_id=B2, slot_id='x'),               # no heroine
                        dict(base, unit_kind='conclusion', cast_id='cast.04', slot_id='great'),
                        dict(base, unit_kind='entry_line', cast_id='cast.04', slot_id='b1'),
                        dict(base, unit_kind='narration', beat_id=B2, slot_id='x', cast_id='cast.01'),
                        dict(reaction, flow=None)):
                with self.assertRaises(sqlite3.IntegrityError, msg=str(bad)):
                    store.insert_candidate(conn, bad)
            with self.assertRaises(sqlite3.IntegrityError):              # the stage mirror
                conn.execute("UPDATE candidate SET stage=20 WHERE variant_key='stage=40|given=0'")
            with self.assertRaises(AgentqError):
                store.insert_candidate(conn, dict(reaction, variant_key='given=0|stage=40'))
            with self.assertRaises(AgentqError):
                store.insert_candidate(conn, dict(reaction, variant_key='stage=40', stage=60))
        finally:
            conn.close()

    def test_an_older_writer_still_inserts_a_reaction(self):
        store.open_agent_db(self.path).close()
        raw = sqlite3.connect(str(self.path))
        raw.execute('INSERT INTO candidate (run_id,event_id,beat_id,option_id,cast_id,flow,reaction_class,agent_delta,'
                    "score_status,tag_status,lines_json,rationale_json,voice_status) VALUES ('r',?,?,?, 'cast.04',"
                    "'next_beat','match',0,'match','ok','{}','[]','pass')", (EVENT, B2, f'{B2}.choice.b'))
        raw.execute('PRAGMA user_version=3')                       # an older checkout resets the number
        raw.commit()
        self.assertEqual(raw.execute("SELECT slot_id, variant_key FROM candidate WHERE beat_id=?", (B2,)).fetchone(),
                         (f'{B2}.choice.b', ''))
        raw.close()
        conn = store.open_agent_db(self.path)
        try:
            self.assertEqual(conn.execute('PRAGMA user_version').fetchone()[0], store.SCHEMA_VERSION)
        finally:
            conn.close()

    def test_one_approved_per_cell_counts_the_variant_key(self):
        conn = store.open_agent_db(self.path)
        try:
            conn.execute("INSERT INTO agent_run SELECT 'r2', input_hash || '2', sample_index, packet_json, "
                         "packet_schema_version, prompt_template_id, prompt_template_sha256, persona_id, persona_version,"
                         " persona_sha256, voice_profile_id, voice_profile_version, voice_profile_sha256, host, provider,"
                         " model, effort, exact_model_match, native_session_id, started_at, ended_at, exit_code, "
                         "raw_output_json, raw_output_sha256, output_schema_version, format_status, format_errors_json,"
                         " ingested_at, relation_read FROM agent_run WHERE run_id='r'")
            row = dict(conn.execute('SELECT * FROM candidate WHERE candidate_id=10').fetchone())   # approved, key ''
            row.pop('candidate_id')
            row.update(run_id='r2', review_status='pending')
            approve = "UPDATE candidate SET review_status='approved', approved_delta=rule_delta WHERE variant_key=?"
            store.insert_candidate(conn, dict(row, variant_key='given=0'))
            conn.execute(approve, ('given=0',))                     # another variant of the same cell: allowed
            store.insert_candidate(conn, dict(row, variant_key=''))
            with self.assertRaises(sqlite3.IntegrityError):         # the default line of the cell is approved (10)
                conn.execute(approve + ' AND run_id=?', ('', 'r2'))
        finally:
            conn.close()

    def test_variant_keys(self):
        self.assertEqual(variants.key(stage=40, given=0), 'stage=40|given=0')
        self.assertEqual(variants.key(given=-5), 'given=-5')
        self.assertEqual(variants.parse(''), {})
        for bad in ('given=0|stage=40', 'stage=30', 'mood=1', 'stage=040', 'stage', 'stage=40|stage=40'):
            with self.assertRaises(AgentqError, msg=bad):
                variants.parse(bad)
        with self.assertRaises(AgentqError):
            variants.validate('stage=40', declared=('given',))


class CardQueueAndPromote(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        conn = yeardb.build(':memory:')
        try:
            cls.det = cards.deterministic(EVENT)
            cls.event_card = synthetic_event_card(conn, cls.det)
        finally:
            conn.close()
        cls.option_cards = [synthetic_option_card(cls.event_card, b, cls.det) for b in (B2, B3)]

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = pathlib.Path(self.tmp.name)
        self.seed = root / 'seed'
        shutil.copytree(SEED, self.seed)
        self.conn = store.open_agent_db(root / 'agent.db')
        self.addCleanup(self.conn.close)
        self.ctx = mock.Mock(seed_dir=self.seed, agent_db=root / 'agent.db', repo_root=ROOT, inject_fail=None,
                             actor='tester')

    def test_a_queue_from_before_option_card_v2_is_widened(self):
        """F173: an agent queue whose card_candidate allows only the v1 contracts is rebuilt on open: every card and id
        stays (the v1 drafts stay v1), a backup is kept, and a v2 card can then be queued."""
        root = pathlib.Path(self.tmp.name) / 'old'
        root.mkdir()
        path = root / 'agent.db'
        conn = store.open_agent_db(path)
        v1 = copy.deepcopy(self.option_cards[0])
        v1['contract'] = 'option_card.v1'
        for option in v1['options']:
            for part in option['heroines'].values():
                part['feel'] = 'neutral' if part['closedByFocus'] else FEEL[part['ruleDelta']]
                del part['emotion'], part['reachableEmotions']
        old_ddl = cards.CARD_DDL.replace(",'option_card.v2'", '').replace(
            " OR (kind = 'option_card' AND contract = 'option_card.v2')", '')
        conn.execute('DROP TABLE card_candidate')
        conn.executescript(old_ddl)
        ids = [cards.insert_draft(conn, self.event_card, ycards.check_card(self.event_card), 'model'),
               cards.insert_draft(conn, v1, ycards.check_card(v1, self.event_card), 'model')]
        conn.commit()
        conn.close()
        conn = store.open_agent_db(path)
        try:
            self.assertIn("'option_card.v2'", conn.execute(
                "SELECT sql FROM sqlite_master WHERE name='card_candidate'").fetchone()[0])
            self.assertEqual([(r['card_id'], r['contract']) for r in conn.execute(
                'SELECT card_id, contract FROM card_candidate ORDER BY card_id')],
                list(zip(ids, ['event_card.v1', 'option_card.v1'])))
            v2 = cards.insert_draft(conn, self.option_cards[1], ycards.check_card(self.option_cards[1], self.event_card),
                                    'model')
            self.assertEqual(conn.execute('SELECT contract FROM card_candidate WHERE card_id=?', (v2,)).fetchone()[0],
                             'option_card.v2')
        finally:
            conn.close()
        self.assertTrue((root / 'agent.db.cards-v1.bak').is_file())

    def add(self, card, findings=None):
        with store.transaction(self.conn):
            return cards.insert_draft(self.conn, card, findings if findings is not None else
                                      ycards.check_card(card, self.event_card if 'beatID' in card else None), 'model')

    def promote(self, **kw):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            cards.promote(self.conn, self.ctx, **kw)
        return out.getvalue()

    def test_decisions(self):
        event = self.add(self.event_card)
        option = self.add(self.option_cards[0])
        with self.assertRaises(AgentqError) as cm:
            cards.decide(self.conn, option, 'approve', 'tester')       # its event card is not approved yet
        self.assertEqual(cm.exception.code, 'K006')
        broken = copy.deepcopy(self.option_cards[1])
        broken['options'][0]['heroines']['cast.01']['emotion'] = 'joy'
        bad = self.add(broken)
        cards.decide(self.conn, event, 'approve', 'tester')
        cards.decide(self.conn, option, 'approve', 'tester', 'ok')
        with self.assertRaises(AgentqError) as cm:
            cards.decide(self.conn, bad, 'approve', 'tester')
        self.assertEqual(cm.exception.code, 'K005')
        cards.decide(self.conn, bad, 'reject', 'tester', 'emotion')
        # a new event card revision: the old one is superseded, the option card bound to it goes stale
        newer = self.add(dict(self.event_card, purpose='다른 목적'))
        cards.decide(self.conn, newer, 'approve', 'tester')
        status = dict(self.conn.execute('SELECT card_id, review_status FROM card_candidate').fetchall())
        self.assertEqual(status, {event: 'superseded', option: 'stale', bad: 'rejected', newer: 'approved'})

    def test_promote_writes_the_seed_once_and_recovers_a_crash(self):
        event = self.add(self.event_card)
        options = [self.add(c) for c in self.option_cards]
        for card_id in [event] + options:
            cards.decide(self.conn, card_id, 'approve', 'tester')
        before = {n: (self.seed / n).read_bytes() for n in ('event_card.jsonl', 'option_card.jsonl')}
        out = self.promote()                                        # preview writes nothing
        self.assertIn(f'CARD_PROMOTE_PREVIEW {event} event_card {EVENT}', out)
        self.assertEqual({n: (self.seed / n).read_bytes() for n in before}, before)
        self.ctx.inject_fail = 'job_after_first_file'
        with mock.patch.dict(os.environ, {'MIYEONSI_SEED_AUTHORITY': 'db-seed'}):
            with self.assertRaises(AgentqError):
                self.promote(write_seed=True)
        self.assertNotEqual((self.seed / 'event_card.jsonl').read_bytes(), before['event_card.jsonl'])
        self.assertEqual(jobs.recover(self.conn) and len(jobs.open_jobs(self.conn)), 0)
        self.assertEqual({n: (self.seed / n).read_bytes() for n in before}, before)
        self.ctx.inject_fail = None
        out = self.promote(write_seed=True)
        self.assertIn('CARD_PROMOTED', out)
        self.assertEqual(len(_jsonl(self.seed / 'event_card.jsonl')), 1)
        self.assertEqual([r['beat_id'] for r in _jsonl(self.seed / 'option_card.jsonl')], [B2, B3])
        conn = yeardb.build(':memory:', self.seed)
        try:
            yeardb.check_rules(conn)
        finally:
            conn.close()
        self.assertIn('nothing to promote', self.promote(write_seed=True))
        job = self.conn.execute("SELECT kind, state FROM approval_job WHERE kind='card_promote' AND state='done'")
        self.assertEqual(len(job.fetchall()), 1)
        # an event card revision promoted alone drops the seed option cards bound to the old one
        newer = self.add(dict(self.event_card, purpose='다른 목적'))
        cards.decide(self.conn, newer, 'approve', 'tester')
        out = self.promote(write_seed=True)
        self.assertIn(f'CARD_DROP_STALE option_card {EVENT} {B2}', out)
        self.assertEqual(_jsonl(self.seed / 'option_card.jsonl'), [])

    def test_repo_seed_needs_the_authority_switch(self):
        event = self.add(self.event_card)
        cards.decide(self.conn, event, 'approve', 'tester')
        self.ctx.seed_dir = SEED
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop('MIYEONSI_SEED_AUTHORITY', None)
            with self.assertRaises(AgentqError) as cm:
                self.promote(write_seed=True)
        self.assertEqual(cm.exception.code, 'R004')


class Calculator(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = ranges.calculate()['rows']

    def test_carry_in_on_entry_rows(self):
        entry = {(r['event_id'], r['game_cast_id']): r['carry_in'] for r in self.rows if r['scene_kind'] == 'entry'}
        self.assertTrue(all('carry_in' not in r for r in self.rows if r['scene_kind'] != 'entry'))
        self.assertIsNone(entry[('ev.2024-03.opening', 'cast.01')]['previous_event'])
        self.assertIsNone(entry[('ev.2024-04.m16.meet', 'cast.16')]['previous_event'])
        summer = entry[('ev.2024-07.summer', 'cast.04')]
        self.assertEqual(summer['previous_event'], 'ev.2024-05.festival')
        self.assertEqual(summer['conclusions'], ['good', 'same', 'bad'])
        self.assertIn('flutter', summer['end_emotions'])        # 2026-12-01: only hurt and flutter are on
        self.assertTrue(set(summer['end_emotions']) <= {None, 'hurt', 'flutter'})
        self.assertTrue(set(summer['end_emotions']) <= set(ycards.EMOTIONS) | {None})

    def test_axis_counts(self):
        result = count.calculate()
        axes = result['axis_cells']
        cells = reach.cells(range_rows=self.rows)
        self.assertEqual(axes['total']['base'], len(cells))
        summer = axes['events']['ev.2024-07.summer']
        self.assertEqual(summer['base'], 45)
        self.assertEqual(summer['stage'], 27)            # b5 is the stage beat: 9 cells x 3 more stages
        self.assertEqual(summer['total'], summer['base'] + summer['given'] + summer['stage'] + summer['stageGiven'])
        self.assertEqual(result['stage_split_total'], axes['total']['total'])
        self.assertEqual(axes['events']['ev.2024-04.m16.meet']['stage'], 0)

    def test_given_variant_only_where_an_emotion_reaches(self):
        cells = {(c['gameBeatID'], c['optionKey'], c['castID']): c for c in reach.cells(range_rows=self.rows)}
        for key, cell in cells.items():
            self.assertLessEqual(len(cell['shiftedGiven']), 1, key)           # F150: at most one variant per cell
            if cell['shiftedGiven']:
                self.assertNotIn(cell['shiftedGiven'][0], [cell['ruleDelta']], key)
        self.assertEqual(cells[(B3, 'b', 'cast.04')]['closedByFocus'], True)


if __name__ == '__main__':
    unittest.main()

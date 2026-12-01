"""F175 batch emotion review (generation frame PR 11): the review judges every option cell's emotion and its corrections
apply at once, recorded, revertible; one correction round per cell per batch; card emotion-fit issues are notes.

Offline: no model call. The live run is recorded in docs/portfolio/2026-12-01-emotion-review-grok.md.
"""
import json
import pathlib
import sqlite3
import sys
import tempfile
import types
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'db/tools'))
from db.tests.test_emotion_override import LUA_B, MOA_A, OverrideSeed, _row  # noqa: E402
from db.tools.eventsys import reach  # noqa: E402
from agentq import cardgen, emotion_review, gatectx, store  # noqa: E402
from agentq.cards import contract  # noqa: E402
from agentq.hashing import AgentqError, FormatError  # noqa: E402

BEAT = 'p3.common.m07.b4'


def _cell(option, delta, emotion, beat=BEAT):
    return {'optionID': option, 'beatID': beat, 'optionText': '-', 'playerAct': '-', 'ruleDelta': delta,
            'emotion': emotion, 'allowed': emotion_review.allowed(delta), 'cardNotes': []}


class CardFactsTest(unittest.TestCase):
    def test_card_facts_follow_the_override(self):
        def cell(rows, option, cast):
            return next(r for r in rows if r['optionID'] == option and r['castID'] == cast)
        before = reach.cells()
        # 2026-12-01 switch: 감동 (moved) is off, so 7월 b4 루아 b lights none; 서운함 (hurt) stays on
        self.assertEqual((cell(before, LUA_B, 'cast.04')['emotion'], cell(before, MOA_A, 'cast.16')['emotion']),
                         ('none', 'hurt'))
        with OverrideSeed([_row(LUA_B, 'cast.04', 'flutter'), _row(MOA_A, 'cast.16', None)]):
            after = reach.cells()
        self.assertEqual((cell(after, LUA_B, 'cast.04')['emotion'], cell(after, MOA_A, 'cast.16')['emotion']),
                         ('flutter', 'none'))
        self.assertEqual(cell(after, MOA_A, 'cast.16')['reachableEmotions'], ['none'])


class ReplyTest(unittest.TestCase):
    PACKET = {'eventID': 'p3.common.m07', 'castID': 'cast.04',
              'candidates': [{'lineID': 'cand.1', 'candidateID': 1, 'lines': {'casual': '응.'}}],
              'emotionCells': [_cell(LUA_B, 5, 'moved'), _cell('p3.common.m07.b4.choice.a', -5, 'sulk')]}

    def reply(self, emotions):
        return json.dumps({'outputSchemaVersion': 6, 'kind': 'manuscript_gate', 'packetHash': 'h',
                           'eventID': 'p3.common.m07', 'castID': 'cast.04', 'flowNote': '이어진다.', 'flags': [],
                           'verdicts': [{'lineID': 'cand.1', 'verdict': 'pass', 'score': 4, 'note': '좋다.',
                                         'revision': None}],
                           'emotions': emotions}, ensure_ascii=False)

    def test_shape(self):
        keep_b = {'optionID': LUA_B, 'verdict': 'keep', 'emotion': 'moved', 'reason': '맞는다.'}
        change_a = {'optionID': 'p3.common.m07.b4.choice.a', 'verdict': 'change', 'emotion': 'none', 'reason': '없다.'}
        got = gatectx.validate_review(self.reply([keep_b, change_a]), self.PACKET, 'h')
        self.assertEqual(got['emotions'][1]['emotion'], 'none')
        for bad in ([keep_b],                                                          # a cell missing
                    [change_a, keep_b],                                                # out of order
                    [dict(keep_b, emotion='flutter'), change_a],                       # keep names another emotion
                    [dict(keep_b, verdict='change'), change_a],                        # change names the same one
                    [keep_b, dict(change_a, emotion='joy')],                           # not an emotion
                    [keep_b, dict(change_a, reason='')]):
            with self.assertRaises(FormatError):
                gatectx.validate_review(self.reply(bad), self.PACKET, 'h')


class SwitchTest(unittest.TestCase):
    def test_the_review_may_choose_only_emotions_that_are_on(self):
        self.assertEqual(emotion_review.allowed(5), ['flutter', 'none'])
        self.assertEqual(emotion_review.allowed(0), ['none'])
        self.assertEqual(emotion_review.allowed(-5), ['hurt', 'none'])
        self.assertEqual([d['id'] for d in cardgen.emotion_definitions()], ['hurt', 'flutter', 'none'])


class ApplyTest(unittest.TestCase):
    def setUp(self):
        from db.tests.test_emotion_override import every_emotion_on
        patch = every_emotion_on()
        patch.start()
        self.addCleanup(patch.stop)
        self.tmp = tempfile.TemporaryDirectory()
        base = pathlib.Path(self.tmp.name)
        (base / 'seed').mkdir()
        (base / 'seed' / 'emotion_override.jsonl').write_text('', encoding='utf-8')
        self.ctx = types.SimpleNamespace(seed_dir=base / 'seed', agent_db=base / 'agent.db')
        self.conn = store.open_agent_db(self.ctx.agent_db)

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def seed(self):
        text = (self.ctx.seed_dir / 'emotion_override.jsonl').read_text(encoding='utf-8')
        return [json.loads(x) for x in text.splitlines() if x.strip()]

    def test_apply_reject_founder_revert(self):
        cells = [_cell(LUA_B, 5, 'moved'), _cell('p3.common.m07.b4.choice.a', -5, 'sulk')]
        verdicts = [{'optionID': LUA_B, 'verdict': 'change', 'emotion': 'flutter', 'reason': '여유를 지켜 준 설렘.'},
                    {'optionID': 'p3.common.m07.b4.choice.a', 'verdict': 'change', 'emotion': 'flutter',
                     'reason': '틀린 고침.'}]
        with store.transaction(self.conn):
            rows = emotion_review.apply(self.ctx, self.conn, 'p3.common.m07', 'cast.04', cells, verdicts, 'run-1')
        self.assertEqual([r['status'] for r in rows], ['applied', 'rejected'])
        self.assertIn('does not allow score -5', rows[1]['check_note'])
        seed = self.seed()
        self.assertEqual([(r['option_id'], r['cast_id'], r['emotion_id'], r['run_id']) for r in seed],
                         [(LUA_B, 'cast.04', 'flutter', 'run-1')])
        # the second review of the batch disagrees again: the Founder decides, nothing is written
        with store.transaction(self.conn):
            again = emotion_review.apply(self.ctx, self.conn, 'p3.common.m07', 'cast.04',
                                         [_cell(LUA_B, 5, 'flutter')],
                                         [{'optionID': LUA_B, 'verdict': 'change', 'emotion': 'none',
                                           'reason': '다시 다르다.'}], 'run-2', round_=2)
        self.assertEqual(again[0]['status'], 'founder')
        self.assertEqual(self.seed(), seed)
        listed = emotion_review.report_rows(self.conn, 'p3.common.m07')
        self.assertEqual([r['status'] for r in listed], ['applied', 'rejected', 'founder'])
        # revert puts the seed back
        self.conn.close()
        self.assertEqual(emotion_review.revert(self.ctx, rows[0]['correction_id']), 0)
        self.conn = store.open_agent_db(self.ctx.agent_db)
        self.assertEqual(self.seed(), [])
        self.assertEqual(emotion_review.report_rows(self.conn)[0]['status'], 'reverted')
        with self.assertRaises(AgentqError):
            emotion_review.revert(self.ctx, rows[1]['correction_id'])      # a rejection has nothing to revert

    def test_none_to_emotion_and_the_repo_seed_is_refused(self):
        with store.transaction(self.conn):
            rows = emotion_review.apply(self.ctx, self.conn, 'p3.m16.meet', 'cast.16',
                                        [_cell('p3.m16.meet.b1.choice.c', 0, 'none', 'p3.m16.meet.b1')],
                                        [{'optionID': 'p3.m16.meet.b1.choice.c', 'verdict': 'change',
                                          'emotion': 'wariness', 'reason': '처음 보는 사이의 경계.'}], 'run-3')
        self.assertEqual((rows[0]['status'], rows[0]['old_emotion'], rows[0]['new_emotion']),
                         ('applied', 'none', 'wariness'))
        repo = types.SimpleNamespace(seed_dir=store.REPO_SEED, agent_db=self.ctx.agent_db)
        with self.assertRaises(AgentqError):
            with store.transaction(self.conn):
                emotion_review.apply(repo, self.conn, 'p3.m16.meet', 'cast.16',
                                     [_cell('p3.m16.meet.b1.choice.c', 0, 'none', 'p3.m16.meet.b1')],
                                     [{'optionID': 'p3.m16.meet.b1.choice.c', 'verdict': 'change',
                                       'emotion': 'wariness', 'reason': '경계.'}], 'run-4')


class CardNoteTest(unittest.TestCase):
    def test_emotion_fit_is_a_note(self):
        check = cardgen.check_review_reply(['event', BEAT])
        reply = {'outputSchemaVersion': 1, 'kind': 'card_review', 'packetHash': 'h',
                 'cards': [{'card': 'event', 'verdict': 'pass', 'issues': []},
                           {'card': BEAT, 'verdict': 'flag', 'issues': [
                               {'where': 'options[1].heroines.cast.04.why', 'kind': 'emotion_fit', 'issue': '감동 아님.'},
                               {'where': 'options[0].playerAct', 'kind': 'other', 'issue': '불분명.'}]}]}
        check(reply, 'h')
        notes = [cardgen.review_finding(i) for i in reply['cards'][1]['issues']]
        self.assertEqual([(f['code'], f['severity']) for f in notes], [('K102', 'note'), ('K101', 'hold')])
        self.assertEqual(contract.status(notes[:1]), 'ok')            # a note never holds the card
        with self.assertRaises(FormatError):
            check({**reply, 'cards': [reply['cards'][0], {**reply['cards'][1], 'issues': [
                {'where': 'x', 'issue': 'no kind'}]}]}, 'h')
        self.assertEqual(cardgen.PROMPTS['card_review'], 'card_review.v4')


if __name__ == '__main__':
    unittest.main()


class OneReviewTest(unittest.TestCase):
    """F176: one review that also edits. A revision keeps every tier, no slot token, not the draft; a -5 v10 line needs
    no second route."""

    def test_revision_shape(self):
        drafts = {'polite': '그래요.', 'casual': '그래.'}
        self.assertIsNone(gatectx.revision_problem({'polite': '그렇군요.', 'casual': '그렇구나.'}, drafts))
        self.assertIn('E009', gatectx.revision_problem({'polite': '그렇군요.'}, drafts))
        self.assertIn('E011', gatectx.revision_problem({'polite': '{slot:x}요.', 'casual': '응.'}, drafts))
        self.assertIn('E010', gatectx.revision_problem(dict(drafts), drafts))

    def test_minus_five_v10_line_needs_one_review(self):
        from agentq import gate
        self.assertEqual((gate.CONTEXT_PROMPT_ID, gatectx.GATE_ID), ('manuscript_gate.v7', 'manuscript_gate.v7'))
        # v6 reviews and readings still count for heroine_reaction.v10 lines (word-choice rule, 2026-12-01)
        self.assertEqual(gate.CONTEXT_REVIEW_PROMPTS, ('manuscript_gate.v6', 'manuscript_gate.v7'))
        self.assertIn('manuscript_gate.v6', gate.CURRENT_READING_PROMPTS)
        self.assertIn('manuscript_gate.v7', gate.CURRENT_READING_PROMPTS)
        conn = sqlite3.connect(':memory:')
        conn.row_factory = sqlite3.Row
        conn.execute('CREATE TABLE gate_review (review_id INTEGER PRIMARY KEY, candidate_id, lines_sha256, prompt_id, '
                     'provider, verdict, auto_status, score)')
        conn.execute("INSERT INTO gate_review VALUES (1, 7, 'sha', 'manuscript_gate.v6', 'grok', 'pass', 'pass', 4)")
        cand = {'candidate_id': 7, 'rule_delta': -5}
        st = gate.review_state(conn, cand, sha='sha', auto_of=lambda r: r['auto_status'], prompt='manuscript_gate.v6')
        self.assertEqual((st['status'], st['missing']), ('pass', []))
        st3 = gate.review_state(conn, cand, sha='sha', auto_of=lambda r: r['auto_status'], prompt='manuscript_gate.v3')
        self.assertIsNone(st3)

"""Editor reading (gate read, Founder 2026-11-28): the reply parser with its local-edit validator, the site gate and
the table constraints.

The live model call and the canned replay are exercised through `gate read --canned` in the repo runbook; these
tests cover the parts that decide what reaches the collab site. The validator itself is measured in test_local_edit."""
import json, sqlite3, unittest

from db.tests.test_local_edit import edit
from db.tools.agentq import gate
from db.tools.agentq.hashing import FormatError

H = 'a' * 64
CASUAL = '가격별로 놓으면 문구가 뒤에 남네. 나는 그게 조금 아쉬워.'
POLITE = '가격별로 놓으면 문구가 뒤에 남네요. 저는 그게 조금 아쉬워요.'
PACKET = {'candidateID': 7, 'baseTier': 'casual', 'candidateLines': {'casual': CASUAL, 'polite': POLITE}}
ONE = {'candidateID': 7, 'baseTier': 'polite', 'candidateLines': {'polite': '제가 간격을 덜 봤나 봐요. 다시 맞춰 볼게요.'}}
BOTH_EDITS = {'casual': [edit('문구가 뒤에 남네', '문구는 뒤로 밀리네')],
              'polite': [edit('문구가 뒤에 남네요', '문구는 뒤로 밀리네요')]}


def reply(**changes):
    obj = {'outputSchemaVersion': 3, 'kind': 'editor_reading', 'packetHash': H, 'candidateID': 7,
           'reading': '앞 비트의 질문에 바로 이어진다.', 'verdict': 'pass', 'edits': None}
    obj.update(changes)
    return json.dumps(obj, ensure_ascii=False)


def revise(edits, reading='「문구가 뒤에 남네」는 어색하다.'):
    return reply(verdict='revise', reading=reading, edits=edits)


class ValidateReading(unittest.TestCase):
    def test_pass_with_null_edits(self):
        obj = gate.validate_reading(reply(), PACKET, H)
        self.assertEqual((obj['verdict'], obj['status'], obj['revision']), ('pass', 'pass', None))

    def test_revise_needs_edits(self):
        with self.assertRaises(FormatError) as cm:
            gate.validate_reading(reply(verdict='revise', edits=None), PACKET, H)
        self.assertEqual(cm.exception.code, 'E008')

    def test_pass_must_not_carry_edits(self):
        with self.assertRaises(FormatError) as cm:
            gate.validate_reading(reply(edits=BOTH_EDITS), PACKET, H)
        self.assertEqual(cm.exception.code, 'E008')

    def test_edit_shape_is_checked(self):
        ok = edit('a', 'b')
        for bad in ({'casual': []}, {'casual': 'x'}, {'casual': [{'span': 'a'}]}, {'casual': [{'span': 'a', 'to': 1}]},
                    {'casual': [dict(ok, why='c')]},
                    {'casual': [{k: v for k, v in ok.items() if k != 'sameAction'}]},      # the statement is required
                    {'casual': [{k: v for k, v in ok.items() if k != 'draftVerb'}]},
                    {'casual': [dict(ok, sameAction='true')]}, {'casual': [dict(ok, sameAction=None)]},
                    {'casual': [dict(ok, draftVerb=3)]}, {'casual': [dict(ok, editedVerb='  ')]},
                    {'casual': [edit(str(i), 'x') for i in range(4)]}):
            with self.subTest(bad=bad), self.assertRaises(FormatError) as cm:
                gate.validate_reading(revise(bad), PACKET, H)
            self.assertEqual(cm.exception.code, 'E009')

    def test_a_local_edit_of_every_tier_builds_the_revision(self):
        obj = gate.validate_reading(revise(BOTH_EDITS), PACKET, H)
        self.assertEqual(obj['status'], 'revise')
        self.assertEqual(obj['revision'], {'casual': '가격별로 놓으면 문구는 뒤로 밀리네. 나는 그게 조금 아쉬워.',
                                           'polite': '가격별로 놓으면 문구는 뒤로 밀리네요. 저는 그게 조금 아쉬워요.'})
        self.assertEqual(obj['findings'], [])

    def test_one_tier_only_falls_back_to_the_draft(self):
        # The first reading revised only the casual tier of #4, #5 and #6: the tiers drifted apart.
        obj = gate.validate_reading(revise({'casual': BOTH_EDITS['casual']}), PACKET, H)
        self.assertEqual((obj['status'], obj['revision']), (gate.OVEREDIT, None))
        self.assertEqual({f['code'] for f in obj['findings']}, {'tier_missing'})

    def test_case_3_the_action_change_falls_back_to_the_draft(self):
        draft = '응, 알겠어. 이 젤 색은 내가 마저 맞춰 볼게.'
        packet = {'candidateID': 7, 'baseTier': 'casual', 'candidateLines': {'casual': draft}}
        edits = {'casual': [edit('알겠어', '그래'), edit('젤 색은', '젤은'),
                            edit('마저 맞춰 볼게', '색깔별로 마저 주울게')]}
        reading = '「알겠어」와 「젤 색은」과 「마저 맞춰 볼게」가 어색하다.'
        obj = gate.validate_reading(revise(edits, reading), packet, H)
        self.assertEqual((obj['status'], obj['revision']), (gate.OVEREDIT, None))
        self.assertIn('too_many_content_hunks', {f['code'] for f in obj['findings']})

    def test_case_5_reordered_sentences_fall_back_to_the_draft(self):
        draft = '엽서마다 다른 이야기가 붙는 거구나. 고르던 문구를 그 첫 줄로 두면 좋겠어.'
        packet = {'candidateID': 7, 'baseTier': 'casual', 'candidateLines': {'casual': draft}}
        edits = {'casual': [edit('엽서마다 다른 이야기가 붙는 거구나. 고르던', '고르던'),
                            edit('그 첫 줄로 두면 좋겠어.', '그 이야기의 첫 줄로 두면 좋겠어. 엽서마다 다른 장면이 그려질 것 같아.')]}
        reading = '「엽서마다 다른 이야기가 붙는 거구나. 고르던」, 「그 첫 줄로 두면 좋겠어.」가 어색하다.'
        obj = gate.validate_reading(revise(edits, reading), packet, H)
        self.assertEqual((obj['status'], obj['revision']), (gate.OVEREDIT, None))

    def test_case_12_a_question_turned_into_a_statement_falls_back_to_the_draft(self):
        packet = {'candidateID': 7, 'baseTier': 'polite',
                  'candidateLines': {'polite': '아, 같이 주워 주시는 거죠? 그럼 이쪽부터 모을게요.'}}
        edits = {'polite': [edit('주시는 거죠?', '주시네요.')]}
        obj = gate.validate_reading(revise(edits, '「주시는 거죠?」가 어색하다.'), packet, H)
        self.assertEqual((obj['status'], obj['revision']), (gate.OVEREDIT, None))
        self.assertIn('speech_act_changed', {f['code'] for f in obj['findings']})

    def test_a_single_word_fix_is_kept(self):
        edits = {'polite': [edit('덜 봤나', '잘 못 봤나')]}
        obj = gate.validate_reading(revise(edits, '「덜 봤나」의 동사가 어색하다.'), ONE, H)
        self.assertEqual(obj['revision'], {'polite': '제가 간격을 잘 못 봤나 봐요. 다시 맞춰 볼게요.'})

    def test_sameAction_false_falls_back_to_the_draft(self):
        # Founder 2026-11-28: an edit the model itself calls a different action is not made.
        packet = {'candidateID': 7, 'baseTier': 'casual', 'candidateLines': {'casual': '알겠어. 이 화분은 내가 닦아 볼게.'}}
        edits = {'casual': [edit('닦아 볼게', '옮길게', sameAction=False)]}
        obj = gate.validate_reading(revise(edits, '「닦아 볼게」가 어색하다.'), packet, H)
        self.assertEqual((obj['status'], obj['revision']), (gate.OVEREDIT, None))
        self.assertEqual({f['code'] for f in obj['findings']}, {'action_changed'})

    def test_an_unstated_verb_falls_back_to_the_draft(self):
        packet = {'candidateID': 7, 'baseTier': 'casual', 'candidateLines': {'casual': '알겠어. 이 화분은 내가 닦아 볼게.'}}
        edits = {'casual': [edit('닦아 볼게', '옮길게', draftVerb=None, editedVerb=None)]}
        obj = gate.validate_reading(revise(edits, '「닦아 볼게」가 어색하다.'), packet, H)
        self.assertEqual(obj['status'], gate.OVEREDIT)
        self.assertIn('verb_unstated', {f['code'] for f in obj['findings']})

    def test_packet_hash_must_match(self):
        with self.assertRaises(FormatError) as cm:
            gate.validate_reading(reply(packetHash='b' * 64), PACKET, H)
        self.assertEqual(cm.exception.code, 'E004')

    def test_candidate_must_match(self):
        with self.assertRaises(FormatError) as cm:
            gate.validate_reading(reply(candidateID=8), PACKET, H)
        self.assertEqual(cm.exception.code, 'E005')

    def test_unknown_verdict_is_rejected(self):
        with self.assertRaises(FormatError) as cm:
            gate.validate_reading(reply(verdict='maybe'), PACKET, H)
        self.assertEqual(cm.exception.code, 'E007')

    def test_extra_key_and_old_schema_are_rejected(self):
        with self.assertRaises(FormatError) as cm:
            gate.validate_reading(reply(score=5), PACKET, H)
        self.assertEqual(cm.exception.code, 'E002')
        with self.assertRaises(FormatError) as cm:
            gate.validate_reading(reply(outputSchemaVersion=1), PACKET, H)
        self.assertEqual(cm.exception.code, 'E003')


class SiteGate(unittest.TestCase):
    def test_only_pass_or_voice_checked_revision_or_kept_draft_reaches_the_site(self):
        self.assertFalse(gate.reading_ok(None))
        self.assertTrue(gate.reading_ok({'verdict': 'pass', 'revisionCheck': None}))
        self.assertFalse(gate.reading_ok({'verdict': 'reject', 'revisionCheck': None}))
        self.assertTrue(gate.reading_ok({'verdict': 'revise', 'revisionCheck': 'pass'}))
        self.assertTrue(gate.reading_ok({'verdict': 'revise', 'revisionCheck': 'warn'}))
        self.assertFalse(gate.reading_ok({'verdict': 'revise', 'revisionCheck': 'fail'}))
        # The validator dropped the revision: the human sees the draft with the reading's note.
        self.assertTrue(gate.reading_ok({'verdict': gate.OVEREDIT, 'revisionCheck': None}))


class ReadingTable(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(':memory:')
        self.conn.executescript(gate.GATE_DDL)

    def tearDown(self):
        self.conn.close()

    def insert(self, verdict, revision_json, sha='x', prompt='editor_reading.v2'):
        self.conn.execute('INSERT INTO gate_reading (candidate_id, lines_sha256, provider, model, effort, prompt_id, '
                          'run_id, input_hash, output_sha256, verdict, reading, revision_json, read_at) '
                          'VALUES (1,?,?,?,?,?,?,?,?,?,?,?,?)',
                          (sha, 'grok', 'grok-4.6', 'xhigh', prompt, 'r', 'h', 'o', verdict, 't', revision_json, 't'))

    def test_revise_requires_a_revision_row_and_pass_forbids_one(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.insert('revise', None)
        with self.assertRaises(sqlite3.IntegrityError):
            self.insert('pass', '{"base": "x"}')
        self.insert('revise', '{"casual": "고친 줄"}')
        self.insert('pass', None, sha='y')

    def test_a_kept_draft_has_no_revision_row(self):
        self.insert(gate.OVEREDIT, None)
        with self.assertRaises(sqlite3.IntegrityError):
            self.insert(gate.OVEREDIT, '{"casual": "x"}', sha='z')

    def test_a_new_prompt_reads_again_without_losing_the_old_reading(self):
        self.insert('pass', None, prompt='editor_reading.v1')
        self.insert('pass', None, prompt='editor_reading.v3')
        with self.assertRaises(sqlite3.IntegrityError):
            self.insert('pass', None, prompt='editor_reading.v3')


V1_TABLE = """
CREATE TABLE candidate (candidate_id INTEGER PRIMARY KEY);
CREATE TABLE gate_reading (
  reading_id INTEGER PRIMARY KEY, candidate_id INTEGER NOT NULL REFERENCES candidate(candidate_id),
  lines_sha256 TEXT NOT NULL, provider TEXT NOT NULL, model TEXT NOT NULL, effort TEXT NOT NULL, run_id TEXT NOT NULL,
  input_hash TEXT NOT NULL, output_sha256 TEXT NOT NULL, reported_model TEXT,
  verdict TEXT NOT NULL CHECK (verdict IN ('pass','revise','reject')), reading TEXT NOT NULL,
  revision_json TEXT CHECK (revision_json IS NULL OR json_valid(revision_json)),
  revision_check TEXT CHECK (revision_check IS NULL OR revision_check IN ('pass','warn','fail')),
  read_at TEXT NOT NULL, CHECK ((verdict = 'revise') = (revision_json IS NOT NULL)));
CREATE UNIQUE INDEX gate_reading_once ON gate_reading(candidate_id, lines_sha256, provider, model, effort);
INSERT INTO candidate VALUES (1), (2);
INSERT INTO gate_reading (candidate_id, lines_sha256, provider, model, effort, run_id, input_hash, output_sha256,
  verdict, reading, revision_json, revision_check, read_at)
  VALUES (1, 's', 'grok', 'grok-4.6', 'xhigh', 'r1', 'h', 'o', 'revise', '읽기', '{"casual":"고친 줄"}', 'pass', 't'),
         (2, 's', 'grok', 'grok-4.6', 'xhigh', 'r2', 'h', 'o', 'pass', '읽기', NULL, NULL, 't');
"""


class MigrateReadingTable(unittest.TestCase):
    def test_a_v1_table_keeps_its_rows_and_gains_the_new_columns(self):
        conn = sqlite3.connect(':memory:')
        conn.isolation_level = None
        conn.row_factory = sqlite3.Row
        conn.executescript(V1_TABLE)
        gate.ensure_tables(conn)
        rows = conn.execute('SELECT * FROM gate_reading ORDER BY reading_id').fetchall()
        self.assertEqual([(r['candidate_id'], r['verdict'], r['prompt_id'], r['proposal_json']) for r in rows],
                         [(1, 'revise', 'editor_reading.v1', None), (2, 'pass', 'editor_reading.v1', None)])
        self.assertEqual(rows[0]['revision_json'], '{"casual":"고친 줄"}')
        conn.execute("INSERT INTO gate_reading (candidate_id, lines_sha256, provider, model, effort, prompt_id, run_id, "
                     "input_hash, output_sha256, verdict, reading, read_at) VALUES (1,'s','grok','grok-4.6','xhigh',"
                     "'editor_reading.v2','r3','h','o','revise_rejected_overedit','읽기','t')")
        gate.ensure_tables(conn)     # a second call is a no-op
        self.assertEqual(conn.execute('SELECT count(*) FROM gate_reading').fetchone()[0], 3)
        conn.close()


if __name__ == '__main__':
    unittest.main()

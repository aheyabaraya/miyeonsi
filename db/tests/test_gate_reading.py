"""Editor reading (gate read, Founder 2026-11-28): the reply parser, the site gate and the table constraints.

The live model call and the canned replay are exercised through `gate read --canned` in the repo runbook; these
tests cover the parts that decide what reaches the collab site.
"""
import json, sqlite3, unittest

from db.tools.agentq import gate
from db.tools.agentq.hashing import FormatError

H = 'a' * 64
PACKET = {'candidateID': 7}


def reply(**changes):
    obj = {'outputSchemaVersion': 1, 'kind': 'editor_reading', 'packetHash': H, 'candidateID': 7,
           'reading': '앞 비트의 질문에 바로 이어진다.', 'verdict': 'pass', 'revision': None}
    obj.update(changes)
    return json.dumps(obj, ensure_ascii=False)


class ValidateReading(unittest.TestCase):
    def test_pass_with_null_revision(self):
        obj = gate.validate_reading(reply(), PACKET, H)
        self.assertEqual(obj['verdict'], 'pass')

    def test_revise_needs_a_proposed_line(self):
        with self.assertRaises(FormatError) as cm:
            gate.validate_reading(reply(verdict='revise', revision=None), PACKET, H)
        self.assertEqual(cm.exception.code, 'E008')

    def test_revise_with_a_line_is_accepted(self):
        obj = gate.validate_reading(reply(verdict='revise', revision='와, 자, 지금 다 같이 들어가자.'), PACKET, H)
        self.assertEqual(obj['revision'], '와, 자, 지금 다 같이 들어가자.')

    def test_pass_must_not_carry_a_revision(self):
        with self.assertRaises(FormatError) as cm:
            gate.validate_reading(reply(revision='고친 줄'), PACKET, H)
        self.assertEqual(cm.exception.code, 'E008')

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

    def test_extra_key_is_rejected(self):
        with self.assertRaises(FormatError) as cm:
            gate.validate_reading(reply(score=5), PACKET, H)
        self.assertEqual(cm.exception.code, 'E002')


class SiteGate(unittest.TestCase):
    def test_only_pass_or_voice_checked_revision_reaches_the_site(self):
        self.assertFalse(gate.reading_ok(None))
        self.assertTrue(gate.reading_ok({'verdict': 'pass', 'revisionCheck': None}))
        self.assertFalse(gate.reading_ok({'verdict': 'reject', 'revisionCheck': None}))
        self.assertTrue(gate.reading_ok({'verdict': 'revise', 'revisionCheck': 'pass'}))
        self.assertTrue(gate.reading_ok({'verdict': 'revise', 'revisionCheck': 'warn'}))
        self.assertFalse(gate.reading_ok({'verdict': 'revise', 'revisionCheck': 'fail'}))


class ReadingTable(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(':memory:')
        self.conn.executescript(gate.GATE_DDL)

    def tearDown(self):
        self.conn.close()

    def insert(self, verdict, revision_json, sha='x'):
        self.conn.execute('INSERT INTO gate_reading (candidate_id, lines_sha256, provider, model, effort, run_id, '
                          'input_hash, output_sha256, verdict, reading, revision_json, read_at) '
                          'VALUES (1,?,?,?,?,?,?,?,?,?,?,?)',
                          (sha, 'grok', 'grok-4.6', 'xhigh', 'r', 'h', 'o', verdict, 't', revision_json, 't'))

    def test_revise_requires_a_revision_row_and_pass_forbids_one(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.insert('revise', None)
        with self.assertRaises(sqlite3.IntegrityError):
            self.insert('pass', '{"base": "x"}')
        self.insert('revise', '{"casual": "고친 줄"}')
        self.insert('pass', None, sha='y')


if __name__ == '__main__':
    unittest.main()

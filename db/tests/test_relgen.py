"""Relation proposal parser (relgen, Founder 2026-11-28): the reply must end in one proposal object for the 13 types."""
import copy, json, unittest

from db.tools.agentq import relgen
from db.tools.agentq.hashing import FormatError

H = 'c' * 64


def cast(mbti, relation='peer'):
    return {'mbti': mbti, 'relation': relation, 'relationKo': relgen.RELATION_KO[relation],
            'firstMeeting': {'tier': 'polite', 'placeKo': '도서관 앞', 'monthMd': '2024-03'},
            'timeline': [{'fromMonth': '2024-03', 'baseTier': 'polite', 'casualFrom': '호감 20 이상, 첫 만남 뒤',
                          'noteKo': '첫 만남 전까지 해요체.'},
                         {'fromMonth': '2024-05', 'baseTier': 'casual', 'casualFrom': '호감 20 이상', 'noteKo': '반말.'}],
            'reason': 'gdd.extracted 3쪽; mbti.ENFJ'}


def proposal(casts=None, **changes):
    obj = {'outputSchemaVersion': 1, 'kind': 'relation_proposal', 'packetHash': H,
           'casts': casts if casts is not None else [cast(m) for m in relgen.PENDING_MBTI]}
    obj.update(changes)
    return json.dumps(obj, ensure_ascii=False)


class FinalObject(unittest.TestCase):
    def test_narration_before_the_answer_is_allowed(self):
        text = '파일을 읽겠습니다.\n패킷을 확인했습니다.\n' + proposal()
        self.assertEqual(relgen.validate_proposal(text, H)['kind'], 'relation_proposal')

    def test_text_after_the_answer_is_rejected(self):
        with self.assertRaises(FormatError) as cm:
            relgen.validate_proposal(proposal() + '\n끝.', H)
        self.assertEqual(cm.exception.code, 'F002')

    def test_no_object_is_rejected(self):
        with self.assertRaises(FormatError):
            relgen.validate_proposal('설명만 있습니다.', H)


class Casts(unittest.TestCase):
    def test_exactly_the_thirteen_types(self):
        casts = [cast(m) for m in relgen.PENDING_MBTI[:-1]]
        with self.assertRaises(FormatError) as cm:
            relgen.validate_proposal(proposal(casts), H)
        self.assertEqual(cm.exception.code, 'R005')

    def test_first_meeting_is_polite(self):
        casts = [cast(m) for m in relgen.PENDING_MBTI]
        casts[0]['firstMeeting']['tier'] = 'casual'
        with self.assertRaises(FormatError) as cm:
            relgen.validate_proposal(proposal(casts), H)
        self.assertEqual(cm.exception.code, 'R008')

    def test_timeline_starts_polite_in_2024_03(self):
        casts = [cast(m) for m in relgen.PENDING_MBTI]
        casts[1]['timeline'][0]['baseTier'] = 'casual'
        with self.assertRaises(FormatError) as cm:
            relgen.validate_proposal(proposal(casts), H)
        self.assertEqual(cm.exception.code, 'R009')

    def test_relation_label_must_match(self):
        casts = [cast(m) for m in relgen.PENDING_MBTI]
        casts[2] = copy.deepcopy(casts[2]); casts[2]['relation'] = 'senior'
        with self.assertRaises(FormatError) as cm:
            relgen.validate_proposal(proposal(casts), H)
        self.assertEqual(cm.exception.code, 'R007')

    def test_packet_hash_must_match(self):
        with self.assertRaises(FormatError) as cm:
            relgen.validate_proposal(proposal(packetHash='d' * 64), H)
        self.assertEqual(cm.exception.code, 'R004')


if __name__ == '__main__':
    unittest.main()

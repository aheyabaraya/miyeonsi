"""Local-edit validator (Founder 2026-11-28): a reading's revision may fix only the flawed word, particle or phrase.

Offline, no model. The cases are the Founder-reviewed revisions of the 21 generated lines (new-heroine cycle, chat
review 2026-11-28): the accepted local edits (#2, #4 casual, #6 casual, #10, #13, #15, #17, #18, #19) and the three the
Founder flagged (#3 changed the action, #5 reordered the sentences and added one, #12 flattened a natural question).
The thresholds in db/tools/agentq/localedit.py are set from these numbers; `Measured` pins them so a change of a
threshold has to look at the cases again."""
import unittest

from db.tools.agentq import localedit as L

# (label, draft, revision) of the accepted local edits.
ACCEPTED = [
    ('#2', '어, 응. 장식 옆에 비슷한 색 젤을 모아 둘게.', '그래, 장식 옆에 비슷한 색 젤을 모아 둘게.'),
    ('#4 casual', '가격별로 놓으면 문구가 뒤에 남네. 나는 그게 조금 아쉬워.', '가격별로 놓으면 문구는 뒤로 밀리네. 나는 그게 조금 아쉬워.'),
    ('#6 casual', '알겠어. 뒷면 문구는 이어서 고를게.', '알겠어. 뒷면 문구는 마저 고를게.'),
    ('#10', '지금은 그 친구 표정이 더 걸려서요. 나누는 건 조금 이따, 마음부터 봐도 될까요?',
     '지금은 그 친구 표정이 더 마음에 걸려서요. 나누는 건 조금 이따 하고, 그 친구부터 살펴봐도 될까요?'),
    ('#13', '정말요? 이야기 나눌 사람이 생겨서 저녁이 벌써 기대돼요.', '정말요? 같이 이야기할 수 있어서 저녁이 벌써 기대돼요.'),
    ('#15', '먼저 접어 주시네요. 저녁은 부담 갖지 않으셔도 돼요.', '먼저 접으시네요. 저녁은 부담 갖지 않으셔도 돼요.'),
    ('#17', '지금 바꾸면 손이 꼬일 것 같아서요. 적어 둔 순서부터 가면 안 될까요?',
     '지금 바꾸면 일이 꼬일 것 같아서요. 적어 둔 순서대로 가면 안 될까요?'),
    ('#18', '천천히 보셔도 돼요. 어느 쪽이 나을지, 같이 정해 주면 좋겠어요.',
     '천천히 보셔도 돼요. 어느 쪽이 나을지는 같이 정하면 좋겠어요.'),
    ('#19', '제가 간격을 덜 봤나 봐요. 다시 맞춰 볼게요.', '제가 간격을 잘 못 봤나 봐요. 다시 맞춰 볼게요.'),
]
N3 = ('#3', '응, 알겠어. 이 젤 색은 내가 마저 맞춰 볼게.', '응, 그래. 이 젤은 내가 색깔별로 마저 주울게.')
N5 = ('#5', '엽서마다 다른 이야기가 붙는 거구나. 고르던 문구를 그 첫 줄로 두면 좋겠어.',
      '고르던 문구를 그 이야기의 첫 줄로 두면 좋겠어. 엽서마다 다른 장면이 그려질 것 같아.')
N12 = ('#12', '아, 같이 주워 주시는 거죠? 그럼 이쪽부터 모을게요.', '아, 같이 주워 주시네요. 그럼 이쪽부터 모을게요.')


def codes(findings):
    return {f['code'] for f in findings}


class Accepted(unittest.TestCase):
    def test_every_accepted_local_edit_passes(self):
        for label, draft, revision in ACCEPTED:
            with self.subTest(label):
                self.assertEqual(L.check_tier(draft, revision), [])

    def test_a_sentence_may_merge_into_the_next(self):
        # #2: 「어, 응. 장식…」 -> 「그래, 장식…」 drops a sentence boundary; that is not an added sentence.
        self.assertEqual(L.measure(ACCEPTED[0][1], ACCEPTED[0][2])['sentences'], (2, 1))
        self.assertEqual(L.check_tier(ACCEPTED[0][1], ACCEPTED[0][2]), [])


class Rejected(unittest.TestCase):
    def test_3_changed_the_action_and_edited_four_places(self):
        _l, draft, revision = N3
        found = codes(L.check_tier(draft, revision))
        self.assertIn('too_many_content_hunks', found)   # 4 words replaced, added or dropped (max 2)
        self.assertIn('too_many_hunks', found)
        self.assertIn('too_little_kept', found)           # keeps 0.44 of the draft's words (min 0.45)

    def test_3_is_also_caught_when_the_reading_names_only_the_verb(self):
        _l, draft, revision = N3
        found = L.check_tier(draft, revision, spans=['맞춰 볼게'])
        self.assertIn('outside_span', codes(found))       # 알겠어, 색, 색깔별로 changed outside the named span

    def test_5_reordered_the_sentences_and_added_a_new_one(self):
        _l, draft, revision = N5
        found = codes(L.check_tier(draft, revision))
        self.assertIn('reordered', found)                 # 엽서마다 / 다른 deleted in one place, added in another
        self.assertIn('hunk_too_large', found)            # a 6-word hunk (max 4)
        self.assertIn('too_many_content_hunks', found)

    def test_12_turned_a_natural_question_into_a_statement(self):
        _l, draft, revision = N12
        self.assertEqual(codes(L.check_tier(draft, revision)), {'speech_act_changed'})

    def test_an_added_sentence_is_refused(self):
        found = codes(L.check_tier('알겠어요. 고쳐 볼게요.', '알겠어요. 고쳐 볼게요. 다음에는 잘할게요.'))
        self.assertIn('sentence_added', found)

    def test_reordered_short_sentences_are_refused(self):
        found = codes(L.check_tier('알겠어. 이어서 고를게.', '이어서 고를게. 알겠어.'))
        self.assertIn('reordered', found)

    def test_no_change_is_not_a_revision(self):
        self.assertEqual(codes(L.check_tier('알겠어요.', '알겠어요.')), {'no_change'})

    def test_name_tokens_are_one_word_and_their_dots_do_not_split_sentences(self):
        draft = '{cast:cast.08|이} 먼저 접어 주시네요. 저녁은 괜찮아요.'
        self.assertEqual(L.eojeols(draft)[0], '{cast:cast.08|이}')
        self.assertEqual(L.sentence_count(draft), 2)
        self.assertEqual(L.check_tier(draft, draft.replace('접어 주시네요', '접으시네요')), [])


class Measured(unittest.TestCase):
    """The thresholds sit just outside the accepted cases and inside the rejected ones."""

    def test_thresholds_against_the_cases(self):
        accepted = [L.measure(d, r) for _l, d, r in ACCEPTED]
        self.assertLessEqual(max(m['contentHunks'] for m in accepted), L.MAX_CONTENT_HUNKS)
        self.assertEqual(max(m['contentHunks'] for m in accepted), 2)          # #10 sets the content limit
        self.assertLessEqual(max(m['hunks'] for m in accepted), L.MAX_HUNKS)
        self.assertEqual(max(m['hunks'] for m in accepted), 2)
        self.assertEqual(max(m['largestSide'] for m in accepted), L.MAX_SIDE)  # #10 and #13 set the hunk size
        self.assertGreaterEqual(min(m['keptShare'] for m in accepted), L.MIN_KEPT)
        self.assertEqual(min(m['keptShare'] for m in accepted), 0.5)           # #13 sets the kept share
        m3 = L.measure(N3[1], N3[2])
        self.assertEqual((m3['contentHunks'], m3['hunks'], m3['keptShare']), (4, 4, 0.444))
        m5 = L.measure(N5[1], N5[2])
        self.assertEqual(m5['largestSide'], 6)


class FirstReadingReplay(unittest.TestCase):
    """The revisions the first reading (editor_reading.v1) stored for #4, #5 and #6 changed the casual tier and left the
    polite tier as it was. Run through the revision-level check they are refused (Founder 2026-11-28, point 2)."""

    DRAFTS = {
        4: ({'casual': '가격별로 놓으면 문구가 뒤에 남네. 나는 그게 조금 아쉬워.', 'polite': '가격별로 놓으면 문구가 뒤에 남네요. 저는 그게 조금 아쉬워요.'},
            {'casual': '가격별로 놓으면 문구는 뒤로 밀리네. 나는 그게 조금 아쉬워.', 'polite': '가격별로 놓으면 문구가 뒤에 남네요. 저는 그게 조금 아쉬워요.'}),
        5: ({'casual': N5[1], 'polite': '엽서마다 다른 이야기가 붙는 거군요. 고르던 문구를 그 첫 줄로 두면 좋겠어요.'},
            {'casual': N5[2], 'polite': '엽서마다 다른 이야기가 붙는 거군요. 고르던 문구를 그 첫 줄로 두면 좋겠어요.'}),
        6: ({'casual': '알겠어. 뒷면 문구는 이어서 고를게.', 'polite': '알겠어요. 뒷면 문구는 이어서 고를게요.'},
            {'casual': '알겠어. 뒷면 문구는 마저 고를게.', 'polite': '알겠어요. 뒷면 문구는 이어서 고를게요.'}),
    }

    def test_a_tier_left_unchanged_is_refused_even_when_the_edit_itself_is_local(self):
        for cid in (4, 6):                       # the casual edits are local (#4 casual and #6 casual were accepted)
            drafts, revision = self.DRAFTS[cid]
            self.assertEqual(L.check_tier(drafts['casual'], revision['casual']), [])
            found = L.check_revision(drafts, revision)
            self.assertEqual(codes(found), {'tier_missing'}, cid)
            self.assertEqual([f['tier'] for f in found], ['polite'])

    def test_5_is_refused_for_both_reasons(self):
        drafts, revision = self.DRAFTS[5]
        found = codes(L.check_revision(drafts, revision))
        self.assertIn('tier_missing', found)
        self.assertIn('reordered', found)

    def test_the_same_edit_in_every_tier_passes(self):
        drafts, revision = self.DRAFTS[4]
        revision = dict(revision, polite='가격별로 놓으면 문구는 뒤로 밀리네요. 저는 그게 조금 아쉬워요.')
        self.assertEqual(L.check_revision(drafts, revision), [])


# ------------------------------------------------------------------ edits and tiers (judge)

CASUAL = '가격별로 놓으면 문구가 뒤에 남네. 나는 그게 조금 아쉬워.'
POLITE = '가격별로 놓으면 문구가 뒤에 남네요. 저는 그게 조금 아쉬워요.'
READING = '「문구가 뒤에 남네」는 어색하다. 문구가 밀린다는 아쉬움은 맞다.'


def edit(span, to, **stated):
    """An edit entry. The action statement defaults to what a compliant model would write: the last verb of the span
    and of the replacement (null when there is none) and sameAction true; `stated` overrides any field."""
    found, new = L.predicates(span), L.predicates(to)
    entry = {'span': span, 'to': to, 'draftVerb': found[-1] if found else None,
             'editedVerb': new[-1] if new else None, 'sameAction': True}
    entry.update(stated)
    return entry


class Tiers(unittest.TestCase):
    drafts = {'casual': CASUAL, 'polite': POLITE}

    def test_a_revision_covers_every_tier_with_the_same_edit(self):
        edits = {'casual': [edit('문구가 뒤에 남네', '문구는 뒤로 밀리네')],
                 'polite': [edit('문구가 뒤에 남네요', '문구는 뒤로 밀리네요')]}
        revision, findings = L.judge(self.drafts, edits, reading=READING, base_tier='casual')
        self.assertEqual(findings, [])
        self.assertEqual(revision['casual'], '가격별로 놓으면 문구는 뒤로 밀리네. 나는 그게 조금 아쉬워.')
        self.assertEqual(revision['polite'], '가격별로 놓으면 문구는 뒤로 밀리네요. 저는 그게 조금 아쉬워요.')

    def test_editing_only_one_tier_is_refused(self):
        # #4, #5 and #6 of the first reading: the casual tier was revised and the polite tier left as it was.
        edits = {'casual': [edit('문구가 뒤에 남네', '문구는 뒤로 밀리네')]}
        revision, findings = L.judge(self.drafts, edits, reading=READING, base_tier='casual')
        self.assertIsNone(revision)
        self.assertEqual(codes(findings), {'tier_missing'})

    def test_tiers_that_carry_a_different_number_of_edits_are_refused(self):
        edits = {'casual': [edit('문구가 뒤에 남네', '문구는 뒤로 밀리네'), edit('조금', '많이')],
                 'polite': [edit('문구가 뒤에 남네요', '문구는 뒤로 밀리네요')]}
        revision, findings = L.judge(self.drafts, edits, reading=READING + ' 「조금」', base_tier='casual')
        self.assertIsNone(revision)
        self.assertEqual(codes(findings), {'tier_count_differs'})

    def test_tiers_that_say_different_things_are_refused(self):
        edits = {'casual': [edit('문구가 뒤에 남네', '문구는 뒤로 밀리네')],
                 'polite': [edit('문구가 뒤에 남네요', '값이 앞에 서네요')]}
        revision, findings = L.judge(self.drafts, edits, reading=READING, base_tier='casual')
        self.assertIsNone(revision)
        self.assertIn('tier_drift', codes(findings))

    def test_an_unknown_tier_is_refused(self):
        edits = {'casual': [edit('문구가 뒤에 남네', '문구는 뒤로 밀리네')], 'polite': [edit('문구가 뒤에 남네요', '문구는 뒤로 밀리네요')],
                 'formal': [edit('x', 'y')]}
        self.assertIn('tier_unknown', codes(L.judge(self.drafts, edits)[1]))

    def test_a_span_that_is_not_in_the_draft_or_occurs_twice_is_refused(self):
        one = {'casual': CASUAL}
        self.assertIn('span_not_found', codes(L.judge(one, {'casual': [edit('없는 말', '있는 말')]})[1]))
        self.assertIn('span_ambiguous', codes(L.judge({'casual': '그게 좋아. 그게 맞아.'}, {'casual': [edit('그게', '이게')]})[1]))

    def test_overlapping_spans_are_refused(self):
        found = L.judge({'casual': CASUAL}, {'casual': [edit('문구가 뒤에', '문구는 뒤로'), edit('뒤에 남네', '밀리네')]})[1]
        self.assertIn('span_overlap', codes(found))

    def test_the_base_tier_span_must_be_named_in_the_reading(self):
        edits = {'casual': [edit('문구가 뒤에 남네', '문구는 뒤로 밀리네')], 'polite': [edit('문구가 뒤에 남네요', '문구는 뒤로 밀리네요')]}
        revision, findings = L.judge(self.drafts, edits, reading='어색한 말이 있다.', base_tier='casual')
        self.assertIsNone(revision)
        self.assertEqual(codes(findings), {'span_not_named'})

    def test_5_expressed_as_edits_is_refused(self):
        # The Founder's #5: the model rewrote both sentences. As edits it needs spans of whole sentences, which the
        # budget (hunk size, moved words) refuses.
        _l, draft, revision = N5
        edits = {'casual': [edit('엽서마다 다른 이야기가 붙는 거구나. 고르던', '고르던'),
                            edit('그 첫 줄로 두면 좋겠어.', '그 이야기의 첫 줄로 두면 좋겠어. 엽서마다 다른 장면이 그려질 것 같아.')]}
        rev, findings = L.judge({'casual': draft}, edits, reading='「엽서마다 다른 이야기가 붙는 거구나. 고르던」 …')
        self.assertIsNone(rev)
        self.assertTrue(codes(findings) & {'too_many_content_hunks', 'hunk_too_large', 'reordered', 'sentence_added'})
        self.assertEqual(revision.count('.'), 2)


class Action(unittest.TestCase):
    """The action statement (editing rules E3, E7): the model names the verb of the span and of the replacement and
    says whether they are the same action. The validator drops the revision unless the statement holds."""

    one = {'casual': '알겠어. 이 화분은 내가 닦아 볼게.'}
    reading = '「닦아 볼게」가 어색하다.'

    def judge(self, entry):
        return L.judge(self.one, {'casual': [entry]}, reading=self.reading, base_tier='casual')

    def test_a_same_action_word_change_is_accepted(self):
        revision, findings = self.judge(edit('닦아 볼게', '닦아 둘게', draftVerb='닦아 볼게', editedVerb='닦아 둘게'))
        self.assertEqual(findings, [])
        self.assertEqual(revision['casual'], '알겠어. 이 화분은 내가 닦아 둘게.')

    def test_sameAction_false_drops_the_revision(self):
        revision, findings = self.judge(edit('닦아 볼게', '옮길게', draftVerb='닦아 볼게', editedVerb='옮길게',
                                             sameAction=False))
        self.assertIsNone(revision)
        self.assertEqual(codes(findings), {'action_changed'})

    def test_one_swapped_verb_that_the_budget_cannot_see_is_dropped_when_the_model_says_so(self):
        # One content hunk, one word of change: inside every syntactic bound. Only the statement stops it.
        found = L.check_tier(self.one['casual'], '알겠어. 이 화분은 내가 옮길게.', spans=['닦아 볼게'])
        self.assertEqual(found, [])
        revision, findings = self.judge(edit('닦아 볼게', '옮길게', sameAction=False))
        self.assertIsNone(revision)
        self.assertIn('action_changed', codes(findings))

    def test_a_particle_or_ending_fix_without_a_verb_is_accepted(self):
        revision, findings = L.judge({'casual': '표가 앞에 많아.'}, {'casual': [edit('표가', '표는')]},
                                     reading='「표가」가 어색하다.', base_tier='casual')
        self.assertEqual(findings, [])
        self.assertEqual(revision['casual'], '표는 앞에 많아.')

    def test_a_verb_ending_fix_that_keeps_the_verb_is_accepted(self):
        drafts = {'casual': '약속을 늦게 말했어서 미안해.'}
        revision, findings = L.judge(drafts, {'casual': [edit('말했어서', '말해서')]}, reading='「말했어서」가 어색하다.',
                                     base_tier='casual')
        self.assertEqual(findings, [])
        self.assertEqual(revision['casual'], '약속을 늦게 말해서 미안해.')

    def test_the_stated_verbs_must_be_in_the_text(self):
        found = codes(self.judge(edit('닦아 볼게', '닦아 둘게', draftVerb='문질러 볼게'))[1])
        self.assertIn('verb_not_in_span', found)
        found = codes(self.judge(edit('닦아 볼게', '닦아 둘게', editedVerb='씻어 둘게'))[1])
        self.assertIn('verb_not_in_replacement', found)

    def test_a_verb_the_edit_does_not_state_is_dropped(self):
        # The span holds a verb and the model says it has none: the statement is incomplete.
        revision, findings = self.judge(edit('닦아 볼게', '닦아 둘게', draftVerb=None, editedVerb=None))
        self.assertIsNone(revision)
        self.assertIn('verb_unstated', codes(findings))

    def test_a_verb_added_or_dropped_is_dropped(self):
        drafts = {'casual': '표가 앞에 많아.'}
        revision, findings = L.judge(drafts, {'casual': [edit('앞에', '앞에 둘게', draftVerb=None, editedVerb='둘게')]},
                                     reading='「앞에」가 어색하다.', base_tier='casual')
        self.assertIsNone(revision)
        self.assertIn('verb_added', codes(findings))
        revision, findings = self.judge(edit('닦아 볼게', '정리', draftVerb='닦아 볼게', editedVerb=None))
        self.assertIsNone(revision)
        self.assertIn('verb_dropped', codes(findings))

    def test_every_tier_must_state_the_same_action(self):
        drafts = {'casual': '이 화분은 내가 닦아 볼게.', 'polite': '이 화분은 제가 닦아 볼게요.'}
        edits = {'casual': [edit('닦아 볼게', '닦아 둘게')], 'polite': [edit('닦아 볼게요', '닦아 둘게요', sameAction=False)]}
        revision, findings = L.judge(drafts, edits, reading='「닦아 볼게」가 어색하다.', base_tier='casual')
        self.assertIsNone(revision)
        self.assertEqual(codes(findings), {'action_changed'})
        edits = {'casual': [edit('닦아 볼게', '닦아 둘게')], 'polite': [edit('닦아 볼게요', '옮길게요')]}
        revision, findings = L.judge(drafts, edits, reading='「닦아 볼게」가 어색하다.', base_tier='casual')
        self.assertIsNone(revision)
        self.assertIn('tier_drift', codes(findings))

    def test_the_predicate_heuristic(self):
        for word in ('주울게', '볼게', '남네요', '접히네', '말했어서', '좋아요', '가라앉네', '기대했는데요', '있어', '해요'):
            with self.subTest(word):
                self.assertTrue(L.looks_like_predicate(word))
        for word in ('문구가', '상자', '상자부터', '의자', '때마다', '끝까지', '그런데', '이쪽부터', '마음이', '{cast:cast.08|이}',
                     '네', '다', '조금'):
            with self.subTest(word):
                self.assertFalse(L.looks_like_predicate(word))
        # What it cannot see: a banmal stem looks like a noun or a particle. The model's statement has to cover it.
        self.assertFalse(L.looks_like_predicate('줘'))

    def test_the_founder_cases_still_fail_on_the_syntactic_budget_alone(self):
        # #3 (action change over four places), #5 (reordered, new sentence) and #12 (question flattened) with every
        # statement true: the budget rejects them, the statement is not what saves them.
        for label, draft, revision in (N3, N5, N12):
            with self.subTest(label):
                self.assertTrue(L.check_tier(draft, revision))


if __name__ == '__main__':
    unittest.main()

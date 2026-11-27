#!/usr/bin/env python3
"""Speech tiers and wording variants (F20, design 17) and result labels (F21)."""
import copy, json, unittest
import save_lib as L
from save_lib import core
import p2_presentation as presentation
from test_event_flow import build, run, step, until, completed, flag, present, PROLOGUE, PRACTICAL

JULY = '2024-07-19'


def tiers(casual_min=40, casual_date='2024-07-01', after_introduced=False, polite_in_class=False):
    return {'casual': {'minAffection': casual_min, 'notBefore': casual_date, 'afterIntroduced': after_introduced},
            'close': {'minAffection': 80, 'notBefore': None, 'afterIntroduced': False}, 'politeInClass': polite_in_class}


def with_tiers(spec, lines=False, class_scene=False):
    """cast.02 gets speech tiers; optionally a spoken reaction line with variants."""
    def put(raw):
        raw['relationshipFlags'] += ['tier.casual', 'tier.close']
        next(c for c in raw['casts'] if c['gameCastID'] == 'cast.02')['speechTiers'] = spec
        if lines:
            raw['rules']['reactionSpeakers'] = 2
            pro = next(e for e in raw['events'] if e['id'] == PROLOGUE)
            practical = pro['choice']['options'][0]
            practical['effects'] = [dict(kind='affection', gameCastID='cast.02', amount=5, when=present('cast.02'))]
            practical['response'] = practical['response'] + [
                {'id': 'test.tier.react', 'speaker': 'sp2', 'text': '고마워요.', 'textKey': 'test.tier.react',
                 'textVariants': {'casual': '고마워.'}, 'classScene': class_scene,
                 'reactionOf': {'option': PRACTICAL, 'gameCastID': 'cast.02'}}]
            pro['after'] = [{'id': 'test.tier.next', 'speaker': 'sp2', 'text': '가요.', 'textKey': 'test.tier.next',
                             'textVariants': {'casual': '가자앙.'}}] + pro['after']
    return put


def no_departures(extra):
    """F16 runtime: walking to July with 새얀 at 0 would end the year at the May checkpoint (cut).
    This test is about the speech tier, so departure rules are off here (conclusions stay)."""
    def apply(raw):
        extra(raw)
        raw['rules'].pop('dropout', None)
        for event in raw['events']:
            event.pop('checkpoint', None)
    return apply


def tier(state, cid='cast.02'):
    return core.speech_tier_now(state, cid)


def first_on(date):
    return lambda s: s['mode'] == 'calendar' and core.date_for(s, s['_cat']) >= date


class TierRise(unittest.TestCase):
    def test_senior_needs_affection_and_july_and_never_drops(self):
        cat = build(start={'cast.01': 0, 'cast.02': 45, 'cast.03': 10}, farewell=(), extra=no_departures(with_tiers(tiers())))
        s = step(run(cat), cat, 'begin')
        self.assertEqual(tier(s), 'polite')                       # 45 but February
        s = until(s, cat, lambda x: core.date_for(x, cat) >= JULY and x['mode'] == 'story')
        self.assertEqual(tier(s), 'casual')                       # July reached on a later commit
        probe = copy.deepcopy(s)
        probe['relationships']['cast.02']['affection'] = 30
        core._raise_speech_tiers(probe, cat)
        self.assertEqual(tier(probe), 'casual')                   # one-way

    def test_close_at_80_and_both_in_one_commit(self):
        cat = build(start={'cast.01': 0, 'cast.02': 80, 'cast.03': 10}, extra=with_tiers(tiers(casual_date=None)))
        s = step(run(cat), cat, 'begin')
        self.assertEqual(tier(s), 'close')

    def test_peer_waits_for_introduction(self):
        cat = build(start={'cast.01': 0, 'cast.02': 30, 'cast.03': 10}, extra=with_tiers(tiers(20, None, True)))
        s = step(run(cat), cat, 'begin')
        self.assertEqual(tier(s), 'polite')                       # not introduced yet
        s = until(s, cat, completed(PROLOGUE), {'p3.common.prologue.decision': PRACTICAL})
        self.assertEqual(tier(s), 'casual')                       # prologue completion introduces her

    def test_content_cannot_write_tier_flags(self):
        def bad(raw):
            with_tiers(tiers())(raw)
            next(e for e in raw['events'] if e['id'] == PROLOGUE)['onComplete'].append(flag('cast.02', 'tier.casual'))
        with self.assertRaises(core.RuleError):
            build(extra=bad)


class Variants(unittest.TestCase):
    def test_reaction_keeps_previous_tier_then_switches(self):
        def extra(raw):
            with_tiers(tiers(casual_date=None), lines=True)(raw)
            raw['rules'].pop('affectionCap', None)   # F83 would hold 75 -> 80 until September; this test is about tiers
        cat = build(start={'cast.01': 0, 'cast.02': 75, 'cast.03': 10}, max_present=3, extra=extra)
        s = until(run(cat), cat, lambda x: x['mode'] == 'story' and x['cursor']['nodeID'] == 'test.tier.react',
                  {'p3.common.prologue.decision': PRACTICAL})
        self.assertEqual(tier(s), 'close')                        # 80 reached by this choice
        node = core.current_node(s, cat)
        self.assertEqual(core.speech_tier_for(s, cat, node), 'casual')
        self.assertEqual(presentation.line_text(node, 'casual', cat), '고마워.')
        s = step(s, cat)
        node = core.current_node(s, cat)
        self.assertEqual(node['id'], 'test.tier.next')
        self.assertEqual(core.speech_tier_for(s, cat, node), 'close')
        self.assertEqual(presentation.line_text(node, 'close', cat), '가자앙.')   # F22: close shows the casual wording
        row = next(r for r in s['transcript'] if r['id'] == 'test.tier.react')
        self.assertEqual(row['tier'], 'casual')
        self.assertEqual(presentation.current_text(row, cat), '고마워.')   # history keeps what was seen

    def test_class_scene_keeps_ta_polite(self):
        cat = build(start={'cast.01': 0, 'cast.02': 75, 'cast.03': 10}, max_present=3,
                    extra=with_tiers(tiers(casual_date=None, polite_in_class=True), lines=True, class_scene=True))
        s = until(run(cat), cat, lambda x: x['mode'] == 'story' and x['cursor']['nodeID'] == 'test.tier.react',
                  {'p3.common.prologue.decision': PRACTICAL})
        self.assertEqual(core.speech_tier_for(s, cat, core.current_node(s, cat)), 'polite')

    def test_no_separate_close_variant(self):
        def bad(raw):
            with_tiers(tiers(), lines=True)(raw)
            next(e for e in raw['events'] if e['id'] == PROLOGUE)['after'][0]['textVariants']['close'] = '애교 변형'
        with self.assertRaises(core.RuleError):
            build(extra=bad)

    def test_variants_need_heroine_speaker_with_tiers(self):
        def bad(raw):
            with_tiers(tiers())(raw)
            line = next(e for e in raw['events'] if e['id'] == PROLOGUE)['lines'][0]
            line['textVariants'] = {'casual': '야.'}                # narrator line
        with self.assertRaises(core.RuleError):
            build(extra=bad)

    def test_variant_only_patch_keeps_saves(self):
        base = build(start={'cast.01': 0, 'cast.02': 75, 'cast.03': 10}, max_present=3, extra=with_tiers(tiers(casual_date=None), lines=True))
        def changed(raw):
            with_tiers(tiers(casual_date=None), lines=True)(raw)
            pro = next(e for e in raw['events'] if e['id'] == PROLOGUE)
            pro['after'][0]['textVariants']['casual'] = '같이 가자앙~'
        patched = build(start={'cast.01': 0, 'cast.02': 75, 'cast.03': 10}, max_present=3, extra=changed)
        self.assertEqual(patched['structureFingerprint'], base['structureFingerprint'])
        self.assertNotEqual(patched['textFingerprint'], base['textFingerprint'])
        s = until(run(base), base, lambda x: x['mode'] == 'story' and x['cursor']['nodeID'] == 'test.tier.next',
                  {'p3.common.prologue.decision': PRACTICAL})
        status, loaded, reason = core.prepare_load(json.loads(json.dumps(s)), patched)
        self.assertEqual(status, 'ready', reason)
        node = core.current_node(loaded, patched)
        self.assertEqual(presentation.line_text(node, core.speech_tier_for(loaded, patched, node), patched), '같이 가자앙~')


class Labels(unittest.TestCase):
    def test_outcome_labels(self):
        self.assertEqual([presentation.outcome_label(o) for o in core.OUTCOMES], ['좋음', '보통', '나쁨'])


if __name__ == '__main__':
    unittest.main(verbosity=1)

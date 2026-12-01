#!/usr/bin/env python3
"""Generation frame PR 6 in the game: variant lines (F157), emotion shift (F149/F150), EV35 export, save 7.

Real exported format-5 files with TEST variant lines added in memory (no manuscript line is invented):
- the emotion shift is looked up from the option's exported table: 새얀 carrying `flutter` into July b5 is given 0
  instead of -5 for option b (negativeToNeutral), and her reaction record keeps given = 0;
- variant_for picks the most specific keyed line (stage before the choice, score actually given), else the base line;
  the history row keeps the key and shows the same text;
- every present heroine's reaction line is a reactionOf node and in reactionCasts; at most two speak (EV35);
- save 6 -> 7 is additive (converted, nothing filled; the base line for the `given` axis), and the structure without
  the EV35 switch is additive_compatible with the main-branch structure; the EV35 switch is a reviewed mapped step.
"""
import copy, json, unittest, uuid
import save_lib as L
from save_lib import core, save_contract
import content_loader
import p2_presentation as presentation

STORY = L.load(L.GAME / 'data/story.json')
TEXTS = L.load(L.GAME / 'data/text.ko.json')
EVENT = 'p3.common.m07'
B5B = 'p3.common.m07.b5.choice.b'
SAEYAN = 'cast.01'
MAIN_SAEYAN = 'f1095099ff8e5b80682ec730c6bf541bd6c7eeeecc1f6bb898556c643f1bdf3f'   # main before this PR
PR59_SAEYAN = 'f24b964aed268cc77c6e099c684dc5627040912c7596b646d0c7b0df28d3fc47'
PR6_SAEYAN = 'e6b2f600be680ff712a9a3e93e1500725d730731387409ceeb5ed10d2e490e38'    # the structure PR 6's step reaches
TEST_VARIANTS = (('stage=40', '[시험] 40 단계 줄'), ('given=0', '[시험] 실제 0 줄'),
                 ('stage=40|given=0', '[시험] 40 단계 · 실제 0 줄'))


def with_test_variants(story=STORY, texts=TEXTS, node_option=B5B, cast=SAEYAN, rows=TEST_VARIANTS):
    """Copies of the exported files with keyed TEST lines on one reaction node (fixture text, not content)."""
    story, texts = copy.deepcopy(story), copy.deepcopy(texts)
    node = next(n for e in story['events'] for n in e['nodes']
                if n.get('reactionOf') == {'option': node_option, 'gameCastID': cast})
    node['variants'] = []
    for key, text in rows:
        text_key = 'test.%s.%s' % (node['id'], key)
        texts['text'][text_key] = {'base': text}
        node['variants'].append({'key': key, 'textKey': text_key})
    return story, texts, node['id']


def enter(catalog, event_id, affection):
    """A run standing at the start of `event_id` with these affections (the dev scene preview's entry)."""
    state = core.new_run(catalog, '검토자', str(uuid.uuid4()), 'ENFP', profile_id='qa.initial.0', comparison='gt')
    for cid, value in affection.items():
        state['relationships'][cid]['affection'] = value
        state['relationships'][cid]['flags']['introduced'] = True
    entry_id = next(k for k, entry in catalog['calendar'].items() if event_id in entry['mandatoryEvents'])
    index = catalog['calendar'][entry_id]['mandatoryEvents'].index(event_id)
    state['calendar'] = {'entryID': entry_id, 'activitySpent': 0, 'completedOccurrencesToday': [],
                         'mandatoryIndex': index}
    state['mode'] = 'calendar'
    state['cursor'] = {'eventID': None, 'nodeID': None, 'occurrenceID': None, 'gameCastID': None,
                       'returnPoint': None}
    core._enter(state, catalog, event_id, {'mode': 'mandatory', 'index': index})
    state['token'] = core.token(state)
    return state


def step(catalog, state, kind='advance', item=None):
    after, status = core.execute(state, catalog, core.command_for(state, kind, item))
    assert status == 'Committed', status
    return after


def play(catalog, state, picks, until):
    """Advance; at a choice take picks[beat suffix] (default first option); stop when until(state, node)."""
    for _ in range(400):
        node = core.current_node(catalog=catalog, state=state)
        if until(state, node):
            return state
        if node['kind'] == 'choice':
            suffix = node['beat'].rsplit('.', 1)[1]
            state = step(catalog, state, 'choose', node['beat'] + '.choice.' + picks.get(suffix, 'c'))
        else:
            state = step(catalog, state)
    raise AssertionError('not reached')


def at_reaction(option, cast):
    return lambda state, node: (node or {}).get('reactionOf') == {'option': option, 'gameCastID': cast}


CAT = L.format5()
TEST_STORY, TEST_TEXTS, B5B_SAEYAN = with_test_variants()
TEST = L.with_compat(content_loader.build_catalog(TEST_STORY, TEST_TEXTS))


def at_b5_choice(state, node):
    return node['kind'] == 'choice' and node['beat'].endswith('.b5')


def flutter_path(catalog, affection):
    """July up to the b5 choice with 새얀's emotion found by playing (b1..b4), and the beat where she got it."""
    for picks in ({'b1': x, 'b2': y, 'b3': z, 'b4': w} for x in 'abc' for y in 'abc' for z in 'abc' for w in 'abc'):
        state = enter(catalog, EVENT, {'cast.01': affection, 'cast.04': 45, 'cast.08': 45})
        state = play(catalog, state, picks, at_b5_choice)
        if core._live_occurrence(state)['track'][SAEYAN].get('emotion') == 'flutter':
            return state, picks
    raise AssertionError('no July path gives 새얀 flutter before b5')


class EmotionShift(unittest.TestCase):
    def test_flutter_from_play_turns_minus_five_into_zero(self):
        shift = CAT['optionsByID'][B5B]['emotionShift'][SAEYAN]['rows']
        self.assertIn({'base': -5, 'emotion': 'flutter', 'from': 'flutter', 'given': 0}, shift)
        state, picks = flutter_path(CAT, 45)   # the active emotion comes from an earlier choice, not from the test
        before = state['relationships'][SAEYAN]['affection']
        after = step(CAT, state, 'choose', B5B)
        self.assertEqual(core._live_occurrence(after)['reaction']['given'][SAEYAN], 0, picks)
        self.assertEqual(after['relationships'][SAEYAN]['affection'], before)
        # without an active emotion the same choice gives the base score
        state = enter(CAT, EVENT, {'cast.01': 45, 'cast.04': 45, 'cast.08': 45})
        state = play(CAT, state, {'b1': 'c', 'b2': 'b', 'b3': 'c', 'b4': 'c'}, at_b5_choice)
        self.assertIsNone(core._live_occurrence(state)['track'][SAEYAN].get('emotion'))
        after = step(CAT, state, 'choose', B5B)
        self.assertEqual(core._live_occurrence(after)['reaction']['given'][SAEYAN], -5)

    def test_emotions_reset_per_event_and_track_validates(self):
        state, _picks = flutter_path(CAT, 45)
        occ = core._live_occurrence(state)
        occ['track'][SAEYAN]['emotion'] = ''
        state['token'] = core.token(state)
        with self.assertRaises(core.RuleError):
            core.validate_state(state, CAT)

    def test_table_is_the_rule(self):
        """For every fixture cell, incoming emotion, base score and affection, the exported lookup (a row, or no row =
        nothing changes) is exactly rules.score: the game and the calculator agree (F149)."""
        import sys
        sys.path.insert(0, str(L.ROOT.parents[1]))
        from db.tools.eventsys import model, rules, score_table
        # F178 (2026-12-01): only an emotion that is on (emotion.enabled) can be active, so only those come in
        emotions = [None] + sorted(rules.enabled_emotions())
        checked = 0
        for ev in model.registered_events():
            casts = model.cast_data(ev)
            for beat in ev['beats']:
                if beat.get('kind', 'decision') != 'decision' or not beat.get('options'):
                    continue
                slots = score_table.SLOTS if beat['slots'] == ['@focus'] else beat['slots']
                scored_of = lambda slot: '@focus' if beat['slots'] == ['@focus'] else slot
                for option in beat['options']:
                    memory_states = ([], list(option['recall'])) if option.get('family') == 'memory' and option.get('recall') else ([],)
                    for slot in slots:
                        cid = casts['slots'].get(slot)
                        cell = {'rows': score_table.shift_rows(beat, option, slot, casts['mbti'][cid])}
                        for memories in memory_states:
                            state = {'affection': 50, 'emotion': None, 'memories': memories, 'driftSlot': slot}
                            base = rules.score(option, beat, scored_of(slot), casts['mbti'][cid], state)['given']
                            for emotion in emotions:
                                for affection in range(0, 101, 5):
                                    hit = core._shift_row(cell, emotion, base, affection)
                                    got = (hit['given'], hit.get('emotion')) if hit else (base, emotion)
                                    found = rules.score(option, beat, scored_of(slot), casts['mbti'][cid],
                                                        dict(state, affection=affection, emotion=emotion))
                                    self.assertEqual(got, (found['given'], found['emotion']),
                                                     (beat['beatID'], option['key'], cid, emotion, base, affection))
                                    checked += 1
        self.assertGreater(checked, 10000)


class Variants(unittest.TestCase):
    def reach_b5(self, affection, shifted):
        if shifted:
            state, _picks = flutter_path(TEST, 45)
        else:
            state = enter(TEST, EVENT, {'cast.01': 45, 'cast.04': 45, 'cast.08': 45})
            state = play(TEST, state, {'b1': 'c', 'b2': 'b', 'b3': 'c', 'b4': 'c'}, at_b5_choice)
        state['relationships'][SAEYAN]['affection'] = affection   # her score right before the b5 choice
        state['token'] = core.token(state)
        state = step(TEST, state, 'choose', B5B)
        return play(TEST, state, {}, at_reaction(B5B, SAEYAN))

    def test_most_specific_key_wins(self):
        cases = {(45, True): 'stage=40|given=0', (45, False): 'stage=40', (65, True): 'given=0', (65, False): None}
        for (affection, shifted), key in cases.items():
            state = self.reach_b5(affection, shifted)
            before = core._live_occurrence(state)['reaction']['before'][SAEYAN]
            self.assertEqual(core.stage_of(before), 40 if affection == 45 else 60, (affection, shifted, before))
            node = core.current_node(state, TEST)
            picked = core.variant_for(state, TEST, node)
            self.assertEqual(picked and picked['key'], key, (affection, shifted))
            shown = core.line_view(state, TEST, node)
            self.assertEqual(shown['text'], picked['text'] if picked else node['text'])
            after = step(TEST, state)
            row = after['transcript'][-1]
            self.assertEqual(row.get('variant'), key)
            self.assertEqual(presentation.current_text(row, TEST), shown['text'])

    def test_redraw_and_reload_pick_the_same_line(self):
        state = self.reach_b5(45, True)
        node = core.current_node(state, TEST)
        first = core.variant_for(state, TEST, node)
        status, loaded, reason = core.prepare_load(json.loads(json.dumps(state)), TEST)
        self.assertEqual(status, save_contract.READY, reason)
        self.assertEqual(core.variant_for(loaded, TEST, core.current_node(loaded, TEST)), first)
        self.assertEqual(core.variant_for(state, TEST, node), first)

    def test_compile_refuses_bad_keys(self):
        for rows in ((('memory=1', 'x'),), (('given=0|stage=40', 'x'),), (('stage=40', 'x'), ('stage=40', 'y'))):
            story, texts, _nid = with_test_variants(rows=rows)
            with self.assertRaises(core.RuleError, msg=rows):
                content_loader.build_catalog(story, texts)


class SpeakersAndSaves(unittest.TestCase):
    def test_every_reaction_line_is_a_reaction_node(self):
        self.assertEqual(CAT['rules']['reactionSpeakers'], 2)
        year = L.YEAR
        lines = [l for e in year['events'] for b in e.get('beatChain', []) for o in (b.get('choice') or {}).get('options', [])
                 for l in o['response'] if 'reactionOf' in l]
        self.assertGreater(len(lines), 100)
        for line in lines:
            ref = line['reactionOf']
            self.assertIn(ref['gameCastID'], CAT['reactionCasts'][ref['option']])
            # F87: an absent heroine's line is hidden by her presence guard; only a single-heroine meeting event
            # (she is always on stage) has none.
            event = next(e for e in year['events'] if line['id'].startswith(e['id'] + '.'))
            if 'presence' in event:
                self.assertIn('"present"', json.dumps(line['condition']), line['id'])

    def test_schema_6_save_loads_as_7(self):
        state = enter(CAT, EVENT, {'cast.01': 45, 'cast.04': 45, 'cast.08': 45})
        state = play(CAT, state, {'b1': 'b'}, lambda s, n: n['kind'] == 'choice' and n['beat'].endswith('.b2'))
        old = json.loads(json.dumps(state))
        old['schemaVersion'] = 6
        occ = old['occurrences'][old['cursor']['occurrenceID']]
        for row in occ['track'].values():
            row.pop('emotion', None)
        occ.get('reaction', {}).pop('given', None)
        status, loaded, reason = core.prepare_load(old, CAT)
        self.assertEqual(status, save_contract.CONVERTED, reason)
        self.assertEqual(loaded['schemaVersion'], save_contract.SAVE_SCHEMA_VERSION)
        self.assertEqual(save_contract.SAVE_SCHEMA_VERSION, 7)
        # nothing was filled in: no active emotion, no given scores
        self.assertNotIn('given', loaded['occurrences'][loaded['cursor']['occurrenceID']].get('reaction', {}))

    def test_variant_and_shift_part_is_additive(self):
        """Without the EV35 switch (reactionOf + rules.reactionSpeakers) the new structure only adds to main."""
        story = copy.deepcopy(STORY)
        story['rules'].pop('reactionSpeakers')
        for event in story['events']:
            for node in event['nodes']:
                node.pop('reactionOf', None)
        stripped = content_loader.build_catalog(story, TEXTS)
        main = L.INVENTORIES[MAIN_SAEYAN]
        self.assertTrue(save_contract.additive_compatible(main, stripped['inventory']))
        self.assertTrue(any(o.get('emotionShift') for o in stripped['optionsByID'].values()))
        # The EV35 switch changes the rules fingerprint: a reviewed mapped step (applyForward) carries old saves.
        self.assertFalse(save_contract.additive_compatible(main, CAT['inventory']))
        steps = {(s['from'], s['to']): s for s in L.COMPAT['migrations']}
        for old in (MAIN_SAEYAN, PR59_SAEYAN):
            step_row = steps[(old, PR6_SAEYAN)]
            self.assertEqual((step_row['kind'], step_row['rulesPolicy'], step_row['idMap'], step_row['castChanges']),
                             ('mapped', 'applyForward', {}, {}))
        # F178 (2026-12-01): the emotion switch only drops emotionShift rows; PR 6's structure is contained in the
        # current one, so saves that reached it load without a new step.
        self.assertTrue(save_contract.additive_compatible(L.INVENTORIES[PR6_SAEYAN], CAT['inventory']))


if __name__ == '__main__':
    unittest.main()

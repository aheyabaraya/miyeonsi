import copy
import importlib.util
import json
import subprocess
import sys
import unittest
from unittest.mock import patch

from db.tools.eventsys import ranges, scene_seed, simulate
from db.tools.eventsys.model import cast_data, events

FLOORS = {'2024-03': 0, '2024-05': 20, '2024-07': 40, '2024-10': 75}


class HeroineRows(unittest.TestCase):
    def test_heroine_rows_follow_the_event_table(self):
        from db.tools.eventsys import event_table
        rows = [row for row in ranges.calculate()['rows'] if row['event_id'] in
                {r['eventID'] for r in event_table.entries('heroine_short')}]
        self.assertTrue(rows)
        for row in rows:
            table_row = event_table.entry(row['event_id'])
            self.assertEqual(row['game_event_id'], table_row['gameEventID'])
            self.assertEqual(row['game_cast_id'], table_row['castID'])
            self.assertFalse(row['stage_split'])
            self.assertRegex(row['input_hash'], r'^sha256:[0-9a-f]{64}$')
            self.assertEqual(row['speech_tiers'], ['polite'])   # first meeting: polite only until the event ends


class StageRangeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = ranges.calculate()
        # The calculator's own rows (the four common events). The heroine_short rows of the event table have their
        # own start values and digest and are checked in HeroineRows below.
        common = {event['eventID'] for event in events()}
        cls.all_rows = cls.result['rows']
        cls.rows = [row for row in cls.all_rows if row['event_id'] in common]

    def test_stage_of_value(self):
        self.assertEqual([ranges.stage(v) for v in (0, 19, 20, 59, 60, 79, 80, 100)], [0, 0, 20, 40, 60, 60, 80, 80])
        self.assertEqual(ranges.stages_between(15, 85), [0, 20, 40, 60, 80])

    def test_row_shape_and_invariants(self):
        keys = ['event_id', 'beat_id', 'game_cast_id', 'game_event_id', 'game_beat_id', 'scene_kind',
                'min_affection', 'max_affection', 'stages', 'stage_split', 'cells', 'event_month',
                'speech_tiers', 'relation', 'input_hash', 'calc_version']
        for row in self.rows:
            with self.subTest(row=(row['beat_id'], row['game_cast_id'])):
                # Entry rows also carry what the heroine brings in from her previous event (generation-frame PR 2).
                self.assertEqual(list(row), keys + (['carry_in'] if row['scene_kind'] == 'entry' else []))
                self.assertTrue(0 <= row['min_affection'] <= row['max_affection'] <= 100)
                self.assertEqual(row['stages'], ranges.stages_between(row['min_affection'], row['max_affection']))
                per_stage = len(row['stages']) if row['stage_split'] else 1
                self.assertEqual(row['cells'], (3 if row['scene_kind'] == 'beat' else 1) * per_stage)
                self.assertEqual(row['calc_version'], 'eventsys.ranges.v1')
                self.assertRegex(row['input_hash'], r'^sha256:[0-9a-f]{64}$')
                # F16 runtime: one game event per month, one game beat per scene.
                suffix = 'entry' if row['scene_kind'] == 'entry' else row['beat_id'].split('.')[1]
                self.assertEqual(row['game_event_id'], f"p3.common.m{row['event_month'][5:]}")
                self.assertEqual(row['game_beat_id'], row['game_event_id'] + '.' + suffix)
                if row['relation'] is None:
                    self.assertEqual(row['speech_tiers'], ['polite', 'casual'])

    def test_entry_and_stage_beats(self):
        kinds = {(row['event_id'], row['scene_kind']) for row in self.rows}
        self.assertEqual({kind for _, kind in kinds}, {'entry', 'beat'})
        self.assertEqual(len({event for event, kind in kinds if kind == 'entry'}), 4)
        split = sorted({row['beat_id'] for row in self.rows if row['stage_split']})
        self.assertEqual(split, ['m03.b5', 'm05.b5', 'm07.b5', 'm10.b6'])

    def test_seed_stage_split_matches_fixture(self):
        self.assertEqual(self.result['summary']['seedStageSplitMismatch'], [])
        self.assertFalse(any(p.startswith('E_STAGE_SPLIT') for p in ranges.check(self.result)))
        seeded = sorted(row['beat_id'] for row in ranges.jsonl('template_beat') if row['stage_split'])
        self.assertEqual(seeded, ['p3.common.m03.b5', 'p3.common.m05.b5', 'p3.common.m07.b5', 'p3.common.m10.b6'])

    def test_stage_beat_left_at_zero_fails_check(self):
        original = ranges.jsonl
        def jsonl(name):
            rows = original(name)
            if name == 'template_beat':
                rows = [dict(row, stage_split=0) if row['beat_id'] == 'p3.common.m05.b5' else row for row in rows]
            return rows
        with patch.object(ranges, 'jsonl', jsonl):
            result = ranges.calculate()
        self.assertEqual(result['summary']['seedStageSplitMismatch'], ['p3.common.m05.b5'])
        self.assertTrue(any(p.startswith('E_STAGE_SPLIT') and 'p3.common.m05.b5' in p for p in ranges.check(result)))

    def test_natsu_introduced_at_march_wrap_up(self):
        rows = [row for row in ranges.jsonl('effect')
                if row['kind'] == 'flag' and row['relationship_flag_id'] == 'introduced' and row['value'] == 1]
        by_cast = {}
        for row in rows:
            by_cast.setdefault(row['cast_id'], set()).add(row['on_complete_event_id'])
        self.assertEqual(by_cast['cast.08'], {'p3.common.m03'})  # F16: the merged March event
        self.assertNotIn('p3.common.m03', by_cast['cast.01'] | by_cast['cast.04'])

    def test_speech_rule_seam(self):
        seen = []
        def fake(cid, mbti, relation, stages, month, game_event):
            seen.append((cid, mbti, relation, tuple(stages), month, game_event))
            return ['casual']
        result = ranges.calculate(tier_rule=fake)
        self.assertEqual(len(seen), len(result['rows']))
        self.assertTrue(all(row['speech_tiers'] == ['casual'] for row in result['rows']))
        # One call per row (several rows share one game event since F16): compare as multisets.
        called = sorted((cid, game_event, tuple(stages), month) for cid, _, _relation, stages, month, game_event in seen)
        rows = sorted((r['game_cast_id'], r['game_event_id'], tuple(r['stages']), r['event_month']) for r in result['rows'])
        self.assertEqual(called, rows)
        rule = ranges.speech_rule({'cast.01': None, 'cast.04': None})
        self.assertEqual(rule('cast.01', 'ENFP', None, [0], '2024-03', 'x'), ['polite', 'casual'])

    @unittest.skipIf(importlib.util.find_spec('db.tools.voice') is not None, 'voice checker installed')
    def test_set_relation_without_voice_checker_fails_loudly(self):
        with self.assertRaisesRegex(ValueError, 'E_SPEECH_RULES'):
            ranges.speech_rule({'cast.04': 'senior'})

    def test_sorted_and_deterministic(self):
        order = [(r['event_id'], r['beat_id'], r['game_cast_id']) for r in self.rows]
        self.assertEqual(order, sorted(order))
        self.assertEqual(len(order), len(set(order)))
        self.assertEqual(ranges.render_jsonl(self.all_rows), ranges.render_jsonl(ranges.calculate()['rows']))

    def test_presence_floor_and_slots(self):
        firsts = {}
        for row in self.rows:
            firsts.setdefault((row['event_id'], row['game_cast_id']), row)
        for row in firsts.values():
            self.assertGreaterEqual(row['min_affection'], FLOORS[row['event_month']])
        m03_b1 = [row['game_cast_id'] for row in self.rows if row['beat_id'] == 'm03.b1']
        self.assertEqual(m03_b1, [cast_data()['slots']['@main']])
        self.assertEqual({row['event_month'] for row in self.rows}, set(FLOORS))

    def test_entry_ends_come_from_calendar_runs(self):
        entry = self.result['summary']['entry']
        firsts = {}
        for row in self.rows:
            firsts.setdefault((row['event_id'], row['game_cast_id']), row)
        for (event_id, cid), row in firsts.items():
            run = entry[cid]['events'][event_id]
            self.assertEqual(row['max_affection'], run['high']['affection'])
            low = run['low']['affection'] if run['low'] else 0
            self.assertEqual(row['min_affection'], max(FLOORS[row['event_month']], low))

    def test_beat_deltas_use_score_rule(self):
        beat = {'beatID': 'synthetic', 'slots': ['@main'],
                'options': [{'key': 'a', 'family': 'personality', 'appeal': 'E'},
                            {'key': 'b', 'family': 'personality', 'appeal': 'I'},
                            {'key': 'c', 'family': 'personality', 'appeal': None}]}
        self.assertEqual(ranges.beat_deltas(beat, '@main', 'ENFP', set()), (-5, 5))
        gaps = set()
        undecided = {'beatID': 'synthetic.null', 'slots': ['@main'],
                     'options': [{'key': k, 'family': 'authored', 'authored': {'@main': None}} for k in 'abc']}
        self.assertEqual(ranges.beat_deltas(undecided, '@main', 'ENFP', gaps), (-5, 5))
        self.assertTrue(gaps)

    def test_heroine_absent_in_upper_run_has_no_rows(self):
        original = ranges._entries
        natsu = cast_data()['slots']['@b']
        def entries(policy, target, band, bound, event_data):
            seen = original(policy, target, band, bound, event_data)
            if target == natsu and policy == 'opt':
                seen['ev.2024-07.summer'] = dict(seen['ev.2024-07.summer'], present=False)
            return seen
        with patch.object(ranges, '_entries', entries):
            result = ranges.calculate()
        before = {row['event_month'] for row in self.rows if row['game_cast_id'] == natsu}
        after = {row['event_month'] for row in result['rows'] if row['game_cast_id'] == natsu}
        self.assertEqual(after, before - {'2024-07'})
        self.assertIn('2024-03', after)

    def test_input_hash_tracks_inputs(self):
        data = events()
        changed = copy.deepcopy(data)
        changed[1]['beats'][0]['options'][0]['appeal'] = 'N' if changed[1]['beats'][0]['options'][0].get('appeal') == 'S' else 'S'
        self.assertNotEqual(ranges.input_hash(data), ranges.input_hash(changed))
        self.assertEqual(ranges.input_hash(data), ranges.input_hash(copy.deepcopy(data)))

    def test_scene_seed_copies_are_not_counted_twice(self):
        self.assertTrue(scene_seed.owned_event('p3.common.m05'))
        self.assertTrue(scene_seed.owned_event('p3.common.m05.b1'))  # pre-F16 per-scene ID, still owned
        self.assertFalse(scene_seed.owned_event('p3.saeyan.meet'))
        seen = []
        main = cast_data()['slots']['@main']
        simulate.run_between_events('opt', main, 40, 'optimistic',
                                    observe=lambda event, date, affection, present: seen.append(event['eventID']))
        self.assertEqual(seen, [event['eventID'] for event in events()])

    def test_committed_csv_is_current(self):
        self.assertEqual([p for p in ranges.check(self.result) if 'stage_ranges_prototype.csv' in p], [])

    def test_cli_json_matches_rows(self):
        output = subprocess.check_output([sys.executable, '-m', 'db.tools.eventsys', 'ranges', '--json'])
        lines = [json.loads(line) for line in output.decode('utf-8').splitlines()]
        self.assertEqual(lines, self.all_rows)


if __name__ == '__main__':
    unittest.main()

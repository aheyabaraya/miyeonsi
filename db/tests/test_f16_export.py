#!/usr/bin/env python3
"""F16 §4/§5/§7: export checks F160–F168, T002/T003, pending IDs, K1 flags."""
import json, pathlib, sys, tempfile, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import change_fixture as fx  # noqa: E402
import yeardb  # noqa: E402

PENDING_NINE = [
    'p3.saeyan.a01', 'p3.saeyan.a02', 'p3.saeyan.a03', 'p3.saeyan.a05',
    'p3.saeyan.a07', 'p3.saeyan.a08', 'p3.saeyan.a10', 'p3.saeyan.a12',
    'p3.saeyan.project',
]


def _flag(flag_id, sort_order, ready):
    return {'flag_id': flag_id, 'sort_order': sort_order, 'runtime_ready': ready}


def _effect_flag(effect_id, option_id, flag_id, value, cast_id=fx.CAST):
    return {
        'effect_id': effect_id, 'option_id': option_id, 'on_complete_event_id': None,
        'seq': 0, 'kind': 'flag', 'scope': 'relationship', 'cast_id': cast_id,
        'amount': None, 'world_flag_id': None, 'relationship_flag_id': flag_id,
        'clue_id': None, 'value': value, 'when_condition_id': None,
    }


def _beat(event_id, beat_id, order_key, stage_split=0):
    return {
        'beat_id': beat_id, 'event_id': event_id, 'order_key': order_key, 'title': None,
        'stage_split': stage_split, 'location_id': None, 'season': None, 'weather': None,
        'time_of_day': None, 'situation_tag_id': None, 'note': None, 'source': None,
    }


def _option(option_id, event_id, beat_id, display_order, text='Synthetic A', flow='end_event'):
    return {
        'option_id': option_id, 'event_id': event_id, 'beat_id': beat_id,
        'display_order': display_order, 'appeal': None, 'intent_id': None, 'favors_slot': None,
        'soothe_for_emotion': None, 'flow': flow, 'text': text, 'text_key': None,
        'requires_condition_id': None, 'visible_when_condition_id': None,
        'enabled_when_condition_id': None, 'response_contract': None, 'extra_json': {},
    }


def _mem(option_id, flag_id, mode):
    return {'option_id': option_id, 'relationship_flag_id': flag_id, 'mode': mode}


class F16ExportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.cat = fx.Catalog(self.tmp.name)

    def _err(self):
        with self.assertRaises(yeardb.CliError) as cm:
            self.cat.bundle()
        return cm.exception

    def test_pending_nine_ids_unchanged(self):
        pending = json.loads(fx.PENDING.read_text(encoding='utf-8'))
        self.assertEqual(pending['v_check_affection_choice_three']['eventIDs'], PENDING_NINE)

    def test_k1_four_files_after_migrate(self):
        root = pathlib.Path(self.tmp.name) / 'k1'
        seed = root / 'seed'
        migrations = root / 'migrations'
        highlight = root / 'highlight'
        highlight.mkdir(parents=True)
        fx.copy_repo_seed(seed)
        fx.copy_migrations(migrations)
        with fx.highlight_env(highlight):
            code, stdout, err = fx.run_migrate([
                '--seed-dir', str(seed), '--migrations-dir', str(migrations),
                '--runtime-root', str(fx.RUNTIME), '--repo-root', str(fx.REPO),
                '--year', str(fx.YEAR),
            ])
        self.assertEqual(code, 0, err)
        fx.assert_k1(self, seed, highlight)
        year_text, actor_texts, _w = fx.k1_export(seed, highlight)
        obj = json.loads(year_text)
        self.assertNotIn('dropped', obj['relationshipFlags'])
        self.assertNotIn('cut', obj['relationshipFlags'])
        self.assertNotIn('contender', obj['relationshipFlags'])
        for flag_id in ('emo.sulk', 'met', 'present', 'trend.down1', 'reached20'):
            self.assertNotIn(flag_id, obj['relationshipFlags'])

    def test_f160_then_f165(self):
        self.cat.rows['relationship_flag'] = [_flag('dropped', 0, 0)]
        self.cat.rows['effect'] = [_effect_flag(1, fx.OPTIONS[0], 'dropped', 1)]
        self.cat.rewrite()
        err = self._err()
        self.assertEqual(err.code, 'F160')
        self.assertEqual(err.message, 'not-ready relationship flag referenced by effect 1: dropped')

        self.cat.rows['effect'][0]['value'] = 0
        self.cat.rewrite()
        err = self._err()
        self.assertEqual(err.code, 'F160')
        self.assertEqual(err.message, 'not-ready relationship flag referenced by effect 1: dropped')

        self.cat.rows['relationship_flag'][0]['runtime_ready'] = 1
        self.cat.rewrite()
        err = self._err()
        self.assertEqual(err.code, 'F165')
        self.assertEqual(err.message, 'irreversible flag cannot be cleared: effect 1 dropped')

    def test_f161_new_beat_two_options(self):
        self.cat.rows['template_beat'].append(_beat(fx.EVENT, 'ev.synthetic.b1', 100))
        self.cat.rows['choice'].append({
            'event_id': fx.EVENT, 'beat_id': 'ev.synthetic.b1',
            'choice_id': 'ev.synthetic.choice.b1', 'prompt': 'Synthetic B',
            'choice_family': 'authored',
        })
        self.cat.rows['choice_option'].extend([
            _option('ev.synthetic.b1.a', fx.EVENT, 'ev.synthetic.b1', 0, 'Synthetic A'),
            _option('ev.synthetic.b1.b', fx.EVENT, 'ev.synthetic.b1', 1, 'Synthetic B'),
        ])
        self.cat.rewrite()
        err = self._err()
        self.assertEqual(err.code, 'F161')
        self.assertEqual(err.message, 'beat ev.synthetic.b1 has 2 options (expected 3)')

    def test_f162_three_memory_reads(self):
        self.cat.rows['relationship_flag'] = [
            _flag('mem.s1', 0, 0), _flag('mem.s2', 1, 0), _flag('mem.s3', 2, 0),
        ]
        self.cat.rows['beat_option_memory'] = [
            _mem(fx.OPTIONS[0], 'mem.s1', 'read'),
            _mem(fx.OPTIONS[0], 'mem.s2', 'read'),
            _mem(fx.OPTIONS[1], 'mem.s3', 'read'),
        ]
        self.cat.rewrite()
        err = self._err()
        self.assertEqual(err.code, 'F162')
        self.assertEqual(err.message, f'beat {fx.BEAT} reads 3 memories (maximum 2)')

    def test_f163_four_memory_writes(self):
        self.cat.rows['relationship_flag'] = [
            _flag('mem.w1', 0, 0), _flag('mem.w2', 1, 0),
            _flag('mem.w3', 2, 0), _flag('mem.w4', 3, 0),
        ]
        self.cat.rows['beat_option_memory'] = [
            _mem(fx.OPTIONS[0], 'mem.w1', 'write'),
            _mem(fx.OPTIONS[0], 'mem.w2', 'write'),
            _mem(fx.OPTIONS[1], 'mem.w3', 'write'),
            _mem(fx.OPTIONS[2], 'mem.w4', 'write'),
        ]
        self.cat.rewrite()
        err = self._err()
        self.assertEqual(err.code, 'F163')
        self.assertEqual(err.message, f'event {fx.EVENT} writes 4 memories (maximum 3)')

    def test_f164_next_if_positive_without_focus(self):
        self.cat.rows['choice_option'][0]['flow'] = 'next_if_positive'
        self.cat.rewrite()
        year_text, _a, _w = self.cat.bundle()
        self.assertIn('Synthetic title', year_text)

        self.cat.rows['event_presence_rule'] = [{
            'event_id': fx.EVENT, 'min_affection': 0, 'max_present': 5,
            'rank_by': 'affection', 'note': None, 'source': None,
        }]
        self.cat.rewrite()
        err = self._err()
        self.assertEqual(err.code, 'F164')
        self.assertEqual(
            err.message,
            f'next_if_positive requires one @focus cast: {fx.EVENT}/{fx.BEAT}/{fx.OPTIONS[0]}',
        )

        self.cat.rows['event_slot_candidate'] = [
            {
                'event_id': fx.EVENT, 'slot': '@focus', 'priority': 0,
                'cast_id': fx.CAST, 'condition_id': None,
            },
            {
                'event_id': fx.EVENT, 'slot': '@focus', 'priority': 1,
                'cast_id': 'cast.missing', 'condition_id': None,
            },
        ]
        # a second, fully valid cast so the only failure is the ambiguous @focus (two candidates)
        self.cat.rows['speaker'].append({
            'speaker_id': 'speaker.missing', 'name': 'Synthetic M', 'actor_id': 'actor.missing', 'sort_order': 99,
        })
        self.cat.rows['cast'].append({
            'cast_id': 'cast.missing', 'role_mbti': None, 'speaker_id': 'speaker.missing',
            'actor_id': 'actor.missing', 'assignment_kind': None,
            'assignment_status': 'unassigned', 'display_order': 99,
        })
        self.cat.rewrite()
        err = self._err()
        self.assertEqual(err.code, 'F164')

    def test_second_beat_exports_beat_chain(self):
        """F16 runtime: F166 is gone; an event with two beats exports `beatChain` in beat order."""
        self.cat.rows['template_beat'].append(_beat(fx.EVENT, 'ev.synthetic.b1', 100))
        self.cat.rows['choice'].append({
            'event_id': fx.EVENT, 'beat_id': 'ev.synthetic.b1',
            'choice_id': 'ev.synthetic.choice.b1', 'prompt': 'Synthetic B',
            'choice_family': 'authored',
        })
        self.cat.rows['choice_option'].extend([
            _option('ev.synthetic.b1.a', fx.EVENT, 'ev.synthetic.b1', 0, 'Synthetic A'),
            _option('ev.synthetic.b1.b', fx.EVENT, 'ev.synthetic.b1', 1, 'Synthetic B'),
            _option('ev.synthetic.b1.c', fx.EVENT, 'ev.synthetic.b1', 2, 'Synthetic C'),
        ])
        self.cat.rewrite()
        event = next(e for e in self.cat.year_obj()['events'] if e['id'] == fx.EVENT)
        chain = event['beatChain']
        self.assertEqual([b['order'] for b in chain], sorted(b['order'] for b in chain))
        self.assertEqual(chain[-1]['id'], 'ev.synthetic.b1')
        self.assertEqual([o['id'] for o in chain[-1]['choice']['options']],
                         ['ev.synthetic.b1.a', 'ev.synthetic.b1.b', 'ev.synthetic.b1.c'])

    def test_f167_memory_flag_not_mem(self):
        self.cat.rows['relationship_flag'] = [_flag('introduced', 0, 1)]
        self.cat.rows['beat_option_memory'] = [_mem(fx.OPTIONS[0], 'introduced', 'read')]
        self.cat.rewrite()
        err = self._err()
        self.assertEqual(err.code, 'F167')
        self.assertEqual(err.message, 'memory flag is not mem.*: introduced')

    def test_f168_missing_interior_stage(self):
        self.cat.rows['template_beat'][0]['stage_split'] = 1
        self.cat.rows['event_line'].extend([
            {
                'line_id': 'line.s20', 'event_id': fx.EVENT, 'section': 'response',
                'option_id': fx.OPTIONS[0], 'reason_variant': None, 'seq': 0,
                'speaker_id': fx.SPEAKER, 'text': 'Synthetic 20', 'emotion_tag': None,
                'stage': 20, 'text_key': None, 'condition_id': None,
            },
            {
                'line_id': 'line.s60', 'event_id': fx.EVENT, 'section': 'response',
                'option_id': fx.OPTIONS[0], 'reason_variant': None, 'seq': 1,
                'speaker_id': fx.SPEAKER, 'text': 'Synthetic 60', 'emotion_tag': None,
                'stage': 60, 'text_key': None, 'condition_id': None,
            },
        ])
        self.cat.rewrite()
        err = self._err()
        self.assertEqual(err.code, 'F168')
        self.assertEqual(err.message, f'split response missing interior 20-step stage: {fx.BEAT}')

    def test_not_ready_flag_excluded_from_year(self):
        self.cat.rows['relationship_flag'] = [
            _flag('introduced', 0, 1),
            _flag('trend.down1', 1, 0),
        ]
        self.cat.rewrite()
        year_text, _a, _w = self.cat.bundle()
        obj = json.loads(year_text)
        self.assertEqual(obj['relationshipFlags'], ['introduced'])
        self.assertNotIn('trend.down1', obj['relationshipFlags'])

    def test_t002_unexpanded_slot(self):
        self.cat.rows['event_line'].append({
            'line_id': 'line.synthetic', 'event_id': fx.EVENT, 'section': 'body',
            'option_id': None, 'reason_variant': None, 'seq': 1,
            'speaker_id': fx.SPEAKER, 'text': 'Synthetic {slot:@a|은}',
            'emotion_tag': None, 'stage': None, 'text_key': None, 'condition_id': None,
        })
        self.cat.rewrite()
        err = self._err()
        self.assertEqual(err.code, 'T002')
        self.assertEqual(
            err.message,
            'unexpanded slot token at event_line:line.synthetic:text:10: {slot:@a|은}',
        )
        code, stdout, stderr = fx.run_yeardb([
            'build', '--seed-dir', str(self.cat.seed),
            '--db', str(pathlib.Path(self.tmp.name) / 't002.db'),
        ])
        self.assertEqual(code, 1)
        self.assertEqual(
            stderr,
            'ERROR T002: unexpanded slot token at event_line:line.synthetic:text:10: {slot:@a|은}\n',
        )

        self.cat.rows['event_line'][-1]['text'] = 'Synthetic {{slot:@a|은}'
        self.cat.rewrite()
        yeardb.build(':memory:', self.cat.seed).close()

        self.cat.rows['event_line'][-1]['text'] = 'Synthetic {slot:@a'
        self.cat.rewrite()
        err = self._err()
        self.assertEqual(err.code, 'T002')
        self.assertEqual(
            err.message,
            'unexpanded slot token at event_line:line.synthetic:text:10: {slot:@a',
        )

    def test_t003_leftover_cast_token(self):
        with self.assertRaises(yeardb.CliError) as cm:
            yeardb.check_export_tokens('{"x":"{cast:x}"}\n', {})
        self.assertEqual(cm.exception.code, 'T003')
        self.assertEqual(cm.exception.message, 'token left in exported file year.json: {cast:x}')


if __name__ == '__main__':
    unittest.main()

import copy
import unittest
from unittest.mock import patch

from db.tools.eventsys import count, simulate
from db.tools.eventsys.model import ModelError, cast_data, events, prototype_data, validate


class ModelCountTests(unittest.TestCase):
    def test_fixed_counts(self):
        result = count.calculate()
        self.assertEqual((result['base_cells'], result['heroine_runs'], result['total_runs'], result['beat_present']),
                         (360, 79, 90, 64))
        self.assertEqual(result['with_body_drafts'], 127)
        self.assertEqual(list(result['per_event_beat_present'].values()), [16, 15, 15, 18])

    def test_ladder_count_uses_fixture_parameters(self):
        fixture = prototype_data()
        fixture['ladder'] = {'thresholds': [20, 40], 'beatsPerRung': 1}
        with patch.object(count, 'prototype_data', return_value=fixture):
            result = count.calculate()
        self.assertEqual(result['blocks']['ladder'], 16)
        self.assertEqual(result['heroine_runs'], 71)

    def test_cast_mbti_from_seed_and_fixture(self):
        cast = cast_data()
        self.assertEqual(cast['mbti'][cast['slots']['@main']], 'ENFP')
        self.assertEqual(cast['mbti'][cast['slots']['@b']], 'ISTP')

    def test_paths(self):
        paths = simulate.all_paths()
        self.assertEqual([r['decision_sequences'] for r in paths.values()], [729, 243, 243, 729])
        self.assertEqual([r['distinct_played_paths'] for r in paths.values()], [729, 243, 243, 729])

    def test_early_flow_has_fewer_played_paths(self):
        event = copy.deepcopy(events()[0])
        for index in (7, 8):
            beat = copy.deepcopy(event['beats'][1])
            beat['beatID'] = f'm03.b{index}'
            beat['order'] = index * 100
            event['beats'].append(beat)
        paths = simulate.event_paths(event)
        self.assertEqual(paths['decision_sequences'], 6561)
        self.assertEqual(paths['distinct_played_paths'], 5103)

    def test_bad_options(self):
        fixture = copy.deepcopy(events())
        fixture[0]['beats'][1]['options'].pop()
        with self.assertRaisesRegex(ModelError, 'E_OPTIONS'):
            validate(fixture)

    def test_bad_memory_reads(self):
        fixture = copy.deepcopy(events())
        fixture[0]['beats'][1]['options'][0]['recall'] = ['a', 'b', 'c']
        with self.assertRaisesRegex(ModelError, 'E_MEMORY_READ'):
            validate(fixture)

    def test_six_present(self):
        fixture = copy.deepcopy(events())
        fixture[0]['slotCandidates']['@a'].extend({'cast': f'cast.{n}'} for n in range(10, 13))
        with self.assertRaisesRegex(ModelError, 'E_PRESENT'):
            validate(fixture)

    def test_trap_caps(self):
        fixture = copy.deepcopy(events())
        fixture[0]['beats'][1]['trapBeat'] = True
        fixture[0]['beats'][1]['trapSlots'] = ['@main']
        with self.assertRaisesRegex(ModelError, 'E_TRAP_EVENT'):
            validate(fixture)

    def test_open_direct_choice(self):
        fixture = copy.deepcopy(events())
        fixture[0]['opens'] = [{'kind': 'choiceMade', 'event': 'other'}]
        with self.assertRaisesRegex(ModelError, 'E_OPEN_CHOICE'):
            validate(fixture)

    def test_memory_writes_and_trap_boundary(self):
        fixture = copy.deepcopy(events())
        fixture[0]['beats'][1]['options'][0]['writes'] = ['x', 'y', 'z', 'w']
        with self.assertRaisesRegex(ModelError, 'E_MEMORY_WRITE'):
            validate(fixture)
        fixture = copy.deepcopy(events())
        for event in fixture[1:3]:
            event['beats'][0]['trapBeat'] = True
            event['beats'][0]['trapSlots'] = ['@main']
        with self.assertRaisesRegex(ModelError, 'E_TRAP_BOUNDARY'):
            validate(fixture)

    def test_personality_set_and_slot(self):
        fixture = copy.deepcopy(events())
        fixture[0]['beats'][1]['options'][1]['appeal'] = 'I'
        with self.assertRaisesRegex(ModelError, 'E_PERSONALITY'):
            validate(fixture)

    def test_between_event_probes_complete_bounds(self):
        probes = simulate.between_event_probes()
        self.assertEqual(set(probes), {'opt', 'letter', 'min', 'slip1'})
        self.assertEqual(probes['letter']['cast.04']['0']['pessimistic']['status'], 'COMPLETE')
        self.assertEqual(probes['letter']['cast.01']['10']['pessimistic']['status'], 'UNRESOLVED')
        self.assertIn('reconcile: authored value undecided', probes['slip1']['cast.04']['0']['pessimistic']['gaps'])
        fixture = copy.deepcopy(events())
        fixture[0]['beats'][1]['slots'].append('@alien')
        with self.assertRaisesRegex(ModelError, 'E_SLOT'):
            validate(fixture)

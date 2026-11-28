"""Pure Python presentation and native-adapter contract checks.

The Ren'Py adapter is evaluated with a fake host to check call ordering and
read-only boundaries. These checks are NOT native save/load/rollback evidence.
"""
import copy
import json
import sys
import textwrap
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'game'))
import p2_core as core
import p2_presentation as presentation


def catalog():
    return core.compile_catalog(json.loads((ROOT / 'game/data/year.json').read_text()))


class Store:
    def __init__(self, namespace):
        object.__setattr__(self, 'namespace', namespace)

    def __getattr__(self, key):
        return self.namespace[key]

    def __setattr__(self, key, value):
        self.namespace[key] = value


class FakeMusic:
    """Records renpy.music calls in its own log, so host.calls ordering checks stay unchanged.
    The init block registers the 'ambience' channel (PR #37) and plays or stops event audio
    (PR #37; per-beat audio, PR #47). No real audio runs."""

    def __init__(self):
        self.calls = []

    def register_channel(self, name, **kwargs):
        self.calls.append(('music.register_channel', name, kwargs))

    def play(self, path, **kwargs):
        self.calls.append(('music.play', path, kwargs))

    def stop(self, **kwargs):
        self.calls.append(('music.stop', kwargs))

    def set_volume(self, volume, **kwargs):
        self.calls.append(('music.set_volume', volume, kwargs))


class FakeRenpy:
    Displayable = object

    def __init__(self):
        self.config = types.SimpleNamespace(save_json_callbacks=[], after_load_callbacks=[])
        self.slots = {}
        self.calls = []
        self.music = FakeMusic()
        self.save_error = None
        self.load_error = None
        self.store = None

    def file(self, name):
        return (ROOT / 'game' / name).open('rb')

    def slot_json(self, slot):
        return copy.deepcopy(self.slots.get(slot))

    def can_load(self, slot):
        return slot in self.slots

    def save(self, slot, **kwargs):
        self.calls.append(('save', slot))
        if self.save_error:
            raise IOError(self.save_error)
        metadata = {}
        for callback in self.config.save_json_callbacks:
            callback(metadata)
        self.slots[slot] = metadata

    def load(self, slot):
        self.calls.append(('load', slot))
        if self.load_error:
            raise IOError(self.load_error)

    def show_screen(self, name, **kwargs):
        self.calls.append(('show', name, kwargs))

    def notify(self, message):
        self.calls.append(('notify', message))

    def hide_screen(self, name, **kwargs):
        self.calls.append(('hide', name))

    def take_screenshot(self):
        self.calls.append(('screenshot',))

    def save_persistent(self):
        self.calls.append(('save_persistent',))


def adapter():
    host = FakeRenpy()
    namespace = {'renpy': host, 'config': host.config}
    namespace['store'] = Store(namespace)
    host.store = namespace['store']
    source = (ROOT / 'game/script.rpy').read_text()
    block = source.split('init -10 python:\n', 1)[1].split('\ndefault run_state', 1)[0]
    exec(compile(textwrap.dedent(block), 'script-init-contract', 'exec'), namespace)
    namespace.update(run_state=core.new_run(namespace['catalog'], '검수', 'presentation-check'),
                     gallery_replay=False, replay_record={}, command_result=None,
                     persistent=types.SimpleNamespace(year_profile=core.new_profile()))
    presentation.clear_load_recovery()
    return namespace, host


class PresentationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cat = catalog()

    def test_saeyan_route_and_lua_guest_enabled(self):
        # castMappingVersion phase3.provisional.3: Lua (PR 8) and Natsu (scene-fill) are guest casts (no route).
        # PR #59 added the 13 generated casts (no route, no events): all 16 heroines are in the catalog.
        self.assertEqual(set(self.cat['casts']), {'cast.%02d' % n for n in range(1, 17)})
        self.assertEqual({r['gameCastID'] for r in self.cat['routes'].values()}, {'cast.01'})
        self.assertEqual(presentation.actors_for_casts(['cast.01'], self.cat), ['actor.saeyan'])
        self.assertEqual(presentation.actors_for_casts(['cast.01', 'cast.04'], self.cat), ['actor.saeyan', 'actor.lua'])
        self.assertEqual(presentation.actors_for_casts(['cast.01', 'cast.04', 'cast.08'], self.cat),
                         ['actor.saeyan', 'actor.lua', 'actor.natsu'])
        self.assertEqual(presentation.actors_for_casts(['cast.02'], self.cat), ['actor.m02'])   # a PR #59 cast
        with self.assertRaises(ValueError):
            presentation.actors_for_casts(['cast.99'], self.cat)

    def test_supporting_speakers_have_no_actor(self):
        for speaker in ('narrator', 'player', 'intruder', 'naingi'):
            self.assertIsNone(presentation.actor_for_speaker(speaker, self.cat))
        self.assertEqual(presentation.actor_for_speaker('saeyan', self.cat), 'actor.saeyan')

    def test_intruder_name_is_independent(self):
        state = core.new_run(self.cat, '검수', 'names')
        self.assertEqual(presentation.speaker_name('saeyan', state, self.cat), '새얀')
        self.assertEqual(presentation.speaker_name('naingi', state, self.cat), '나인기')
        self.assertNotEqual(presentation.speaker_name('intruder', state, self.cat), '새얀')
        self.assertEqual(presentation.speaker_name('player', state, self.cat), '검수')

    def test_all_setup_profiles_and_comparators(self):
        self.assertEqual(presentation.QA_INITIAL_PROFILES,
                         (('qa.initial.0', 0), ('qa.initial.30', 30), ('qa.initial.40', 40)))
        self.assertEqual([value for value, _ in presentation.QA_COMPARISONS], ['gt', 'gte'])
        for profile_id, amount in presentation.QA_INITIAL_PROFILES:
            for comparison in ('gt', 'gte'):
                state = core.new_run(self.cat, '검수', profile_id + comparison,
                                     profile_id=profile_id, comparison=comparison)
                self.assertIn(str(amount), presentation.initial_profile_text(self.cat, state=state))
                self.assertEqual(presentation.candidate_rule_text(self.cat, state),
                                 '호감 80 ' + ('초과' if comparison == 'gt' else '이상'))

    def test_default_profile_is_zero_strict(self):
        state = core.new_run(self.cat, '검수', 'default')
        self.assertEqual(state['initialStateProfile'], 'qa.initial.0')
        self.assertEqual(state['candidateComparison'], 'gt')
        self.assertIn('DEVELOPMENT QA', presentation.qa_run_text(self.cat, state))

    def test_display_does_not_apply_mbti_lookup(self):
        for mbti in presentation.MBTI_TYPES:
            state = core.new_run(self.cat, '검수', 'mbti' + mbti, mbti,
                                 profile_id='qa.initial.30', comparison='gte')
            self.assertEqual(state['relationships']['cast.01']['affection'], 30)

    def test_ending_titles_are_distinct_drafts(self):
        titles = [presentation.ending_title(value, self.cat) for value in self.cat['endings'].values()]
        self.assertEqual(len(titles), len(set(titles)))
        self.assertTrue(all('초안' in title and '(QA)' in title for title in titles))

    def test_gap_is_authored_read_only(self):
        entry = self.cat['calendar'][self.cat['calendarOrder'][1]]
        before = copy.deepcopy(entry)
        self.assertEqual(presentation.calendar_gap_text(entry), entry['gapFromPrevious']['textDraft'])
        self.assertEqual(entry, before)
        self.assertEqual(presentation.calendar_gap_text({}), '')
        self.assertEqual(presentation.calendar_gap_text({'gapFromPrevious': None}), '')
        self.assertEqual(presentation.calendar_gap_text(self.cat['calendar'][self.cat['calendarOrder'][0]]), '')

    def test_presentation_does_not_mutate_snapshot(self):
        state = core.new_run(self.cat, '검수', 'immutable', profile_id='qa.initial.40', comparison='gte')
        original = copy.deepcopy(state)
        for _ in range(3):
            presentation.qa_run_text(self.cat, state)
            presentation.initial_profile_text(self.cat, state=state)
            presentation.relationship_rows(state, self.cat)
            core.guidance(state, self.cat)
        self.assertEqual(state, original)

    def test_reduced_motion_is_stable(self):
        for time in (0, 3.1, 8.15, 99):
            sample = presentation.sample_animation(time, talking=True, reduced=True)
            self.assertFalse(sample['talk'])
            self.assertFalse(sample['blink'])
            self.assertEqual(sample['breath'], 0)


class AdapterContractTests(unittest.TestCase):
    def setUp(self):
        self.ns, self.host = adapter()

    def tearDown(self):
        presentation.clear_load_recovery()

    def test_event_audio_uses_registered_channels_and_beat_replaces_event(self):
        # Synthetic audio data on a catalog copy: the shipped catalog has no audio yet.
        music = self.host.music.calls
        self.assertEqual(music[0], ('music.register_channel', 'ambience', {'mixer': 'sfx', 'loop': True}))
        cat = self.ns['catalog']
        event_id = next(key for key, event in cat['events'].items() if event.get('beats'))
        event = cat['events'][event_id]
        beat = event['beats'][0]
        node = {'eventID': event_id, 'beat': beat['id']}
        event['audio'] = {'bgm': {'path': 'audio/event.ogg', 'volume': 0.5, 'fadeInMs': 2000},
                          'ambience': {'path': 'audio/rain.ogg', 'volume': 0.25}}
        beat['audio'] = {'bgm': None}
        del music[:]
        self.ns['play_event_audio'](event_id, node)
        # The beat's audio replaces the event's audio whole: bgm stops, and with no beat
        # ambience the event's ambience stops too.
        self.assertEqual(music, [('music.stop', {'channel': 'music', 'fadeout': 0.5}),
                                 ('music.stop', {'channel': 'ambience', 'fadeout': 0.5})])
        del music[:]
        beat['audio'] = {'bgm': 'keep', 'ambience': {'path': 'audio/rain.ogg', 'volume': 0.25}}
        self.ns['play_event_audio'](event_id, node)
        self.assertEqual(music, [('music.play', 'audio/rain.ogg', {'channel': 'ambience', 'loop': True, 'if_changed': True}),
                                 ('music.set_volume', 0.25, {'channel': 'ambience'})])
        del music[:]
        del beat['audio']
        self.ns['play_event_audio'](event_id, node)
        self.assertEqual(music[0], ('music.play', 'audio/event.ogg',
                                    {'channel': 'music', 'loop': True, 'if_changed': True, 'fadein': 2.0}))
        del music[:]
        del event['audio']
        self.ns['play_event_audio'](event_id)
        self.assertEqual(music, [('music.stop', {'channel': 'ambience', 'fadeout': 0.5})])

    def test_dismiss_load_toast_clears_last_changes_and_hides_notify(self):
        self.ns['run_state']['lastChanges'] = [
            {'kind': 'affection', 'gameCastID': 'cast.01', 'amount': 5},
            {'kind': 'flag', 'scope': 'relationship', 'gameCastID': 'cast.01', 'id': 'first_lake_walk', 'value': True},
        ]
        before_aff = core.affection(self.ns['run_state'], 'cast.01')
        self.ns['dismiss_load_toast']()
        self.assertEqual(self.ns['run_state']['lastChanges'], [])
        self.assertEqual(core.affection(self.ns['run_state'], 'cast.01'), before_aff)
        self.assertIn(('hide', 'notify'), self.host.calls)
        self.assertIn(self.ns['dismiss_load_toast'], self.host.config.after_load_callbacks)

    def test_metadata_namespace_and_preflight(self):
        metadata = {}
        self.ns['save_metadata'](metadata)
        self.assertEqual(metadata['saeyan_year_candidate'], 'private-development-050')
        self.assertNotIn('two_route_slice', metadata)
        self.assertEqual(metadata['year_versions'], dict(core.VERSIONS, schemaVersion=core.SAVE_SCHEMA_VERSION))
        self.assertEqual(metadata['year_state_preflight'], self.ns['run_state'])
        self.assertIsNot(metadata['year_state_preflight'], self.ns['run_state'])
        self.host.slots['valid'] = metadata
        self.assertEqual(self.ns['slot_status']('valid'), 'ready')
        self.assertEqual(self.ns['slot_status']('absent'), 'empty')

    def test_incompatible_metadata_is_rejected_before_load(self):
        self.host.slots['old'] = {'two_route_slice': 'private-040'}
        self.assertEqual(self.ns['slot_status']('old'), 'incompatible')
        self.ns['load_native']('old')
        self.assertFalse(any(call[0] == 'load' for call in self.host.calls))

    def test_damaged_snapshot_is_rejected_before_load(self):
        self.host.save('bad')
        self.host.slots['bad']['year_state_preflight']['token'] = 'tampered'
        self.assertEqual(self.ns['slot_status']('bad'), 'damaged')
        self.ns['load_native']('bad')
        self.assertFalse(any(call[0] == 'load' for call in self.host.calls))

    def test_load_checkpoint_precedes_native_load(self):
        self.host.save('valid')
        self.host.calls.clear()
        before = copy.deepcopy(self.ns['run_state'])
        self.ns['load_native']('valid')
        self.assertEqual(self.host.calls[:2], [('save', presentation.RECOVERY_SLOT), ('load', 'valid')])
        self.assertTrue(presentation.LOAD_RECOVERY['armed'])
        self.assertEqual(self.ns['run_state'], before)

    def test_failed_recovery_checkpoint_aborts_load(self):
        self.host.save('valid')
        self.host.calls.clear()
        self.host.save_error = 'disk full'
        before = copy.deepcopy(self.ns['run_state'])
        self.ns['load_native']('valid')
        self.assertFalse(any(call[0] == 'load' for call in self.host.calls))
        self.assertFalse(presentation.LOAD_RECOVERY['armed'])
        self.assertEqual(self.ns['run_state'], before)

    def test_save_failure_preserves_state_and_prior_slot(self):
        self.host.save('valid')
        before_slot = copy.deepcopy(self.host.slots['valid'])
        before_state = copy.deepcopy(self.ns['run_state'])
        self.host.save_error = 'read only'
        self.assertFalse(self.ns['save_native']('valid', capture=False))
        self.assertEqual(self.host.slots['valid'], before_slot)
        self.assertEqual(self.ns['run_state'], before_state)

    def test_gallery_cannot_save_current_run(self):
        self.ns['gallery_replay'] = True
        self.assertFalse(self.ns['save_native']('not-created'))
        self.assertNotIn('not-created', self.host.slots)

    def test_failed_postload_validation_uses_native_recovery(self):
        presentation.LOAD_RECOVERY.update(armed=True, recovering=False, message='')
        self.ns['recover_failed_load']('invalid state')
        self.assertEqual(self.host.calls[0], ('load', presentation.RECOVERY_SLOT))

    def test_replay_filters_against_saved_snapshot(self):
        snapshot = copy.deepcopy(self.ns['run_state'])
        snapshot['flags']['identity_revealed'] = True
        self.ns['run_state']['flags']['identity_revealed'] = False
        event = {'activeCastIDs': [], 'lines': [
            {'id': 'visible', 'speaker': 'player', 'text': '{player}',
             'condition': {'kind': 'flag', 'scope': 'world', 'id': 'identity_revealed', 'value': True}},
            {'id': 'hidden', 'speaker': 'player', 'text': 'other',
             'condition': {'kind': 'flag', 'scope': 'world', 'id': 'identity_revealed', 'value': False}}]}
        before = copy.deepcopy((event, snapshot, self.ns['run_state']))
        lines = self.ns['prepare_replay_lines'](event, snapshot)
        self.assertEqual([line['id'] for line in lines], ['visible'])
        self.assertEqual((event, snapshot, self.ns['run_state']), before)

    def test_replay_selected_actor_comes_from_snapshot(self):
        snapshot = copy.deepcopy(self.ns['run_state'])
        snapshot['route']['chosenGameCastID'] = 'cast.01'
        self.ns['run_state']['route']['chosenGameCastID'] = None
        event = {'stageBinding': 'selectedGameCastID', 'lines': [{'id': 'line', 'text': 'saved cast'}]}
        self.assertEqual(self.ns['prepare_replay_lines'](event, snapshot)[0]['activeCastIDs'], ['cast.01'])
        self.assertEqual(self.ns['run_state']['route']['chosenGameCastID'], None)

    def test_motion_registry_only_loads_enabled_actor(self):
        source = (ROOT / 'game/motion.rpy').read_text()
        block = source.split('init -9 python:\n', 1)[1].split('\ninit -8 python:', 1)[0]
        exec(compile(textwrap.dedent(block), 'motion-init-contract', 'exec'), self.ns)
        # PR #59 (2026-11-28) registered the actors of the 13 generated casts (actor.m02 ... actor.m16): 16 manifests.
        self.assertEqual(set(self.ns['ACTOR_MANIFESTS']), {'actor.saeyan', 'actor.lua', 'actor.natsu'} | {'actor.m%02d' % n for n in (2, 3, 5, 6, 7, 9, 10, 11, 12, 13, 14, 15, 16)})
        self.ns['active_cast_ids'] = ['cast.01']
        self.ns['active_speaker_id'] = 'saeyan'
        self.ns['actor_speech_callback']('begin')
        self.assertEqual(self.ns['speaking_actor_id'], 'actor.saeyan')
        for speaker in ('intruder', 'naingi', 'player', 'narrator'):
            self.ns['active_speaker_id'] = speaker
            self.ns['actor_speech_callback']('begin')
            self.assertIsNone(self.ns['speaking_actor_id'])
        self.ns['active_speaker_id'] = 'saeyan'
        self.ns['active_cast_ids'] = []
        self.ns['actor_speech_callback']('begin')
        self.assertIsNone(self.ns['speaking_actor_id'])

    def test_speech_release_and_skip_contract(self):
        source = (ROOT / 'game/motion.rpy').read_text()
        block = source.split('init -9 python:\n', 1)[1].split('\ninit -8 python:', 1)[0]
        exec(compile(textwrap.dedent(block), 'motion-release-contract', 'exec'), self.ns)
        self.ns['active_cast_ids'] = ['cast.01']
        self.ns['active_speaker_id'] = 'saeyan'
        callback = self.ns['actor_speech_callback']
        for end_event in ('slow_done', 'end', 'interact_done'):
            callback('show')
            self.assertEqual(self.ns['speaking_actor_id'], 'actor.saeyan')
            callback(end_event)
            self.assertIsNone(self.ns['speaking_actor_id'])
            callback(end_event)  # idempotent fast-forward/release
            self.assertIsNone(self.ns['speaking_actor_id'])
        callback('show', interact=False)
        self.assertIsNone(self.ns['speaking_actor_id'])

    def test_restrained_independent_mouth_timing(self):
        samples = [presentation.sample_animation(i / 1000., talking=True) for i in range(12110)]
        self.assertLess(sum(row['talk'] for row in samples) / len(samples), .20)
        overlap = presentation.sample_animation(3.15, talking=True)
        self.assertTrue(overlap['blink'] and overlap['talk'])
        self.assertEqual(overlap['frame'], 'blink_talk')
        starts = [i for i in range(1, len(samples)) if samples[i]['talk'] and not samples[i-1]['talk']]
        self.assertGreater(len(set(b-a for a,b in zip(starts, starts[1:]))), 5)
        for i in range(0, 12110, 7):
            self.assertFalse(presentation.sample_animation(i/1000., talking=False)['talk'])
            quiet = presentation.sample_animation(i/1000., talking=True, reduced=True)
            self.assertFalse(quiet['talk'] or quiet['blink'])
            self.assertEqual(quiet['breath'], 0.)
        self.assertEqual(samples[3150], presentation.sample_animation(3.15, talking=True))

    def test_static_native_rollback_and_namespace_contract(self):
        options = (ROOT / 'game/options.rpy').read_text()
        script = (ROOT / 'game/script.rpy').read_text()
        screens = (ROOT / 'game/screens.rpy').read_text()
        self.assertIn('config.rollback_enabled = True', options)
        self.assertIn('MiyeonsiSaeyanYear-050-private-development', options)
        self.assertIn('default persistent.year_profile = narrative_core.new_profile()', script)
        self.assertIn('store.run_state = copy.deepcopy(next_state)', script)
        self.assertIn('label after_load:', script)
        self.assertIn("narrative_core.validate_state(run_state, catalog)", script)
        after_load = script.split("label after_load:", 1)[1].split("label ", 1)[0]
        self.assertIn('Hide("notify")', after_load)
        self.assertIn("hide screen notify", after_load)
        self.assertIn("dismiss_load_toast()", after_load)
        self.assertIn('run_state["lastChanges"] = []', after_load)
        self.assertIn("config.after_load_callbacks.append(dismiss_load_toast)", script)
        self.assertIn('setup_profile_id = "approved.mbti"', script)
        self.assertIn('setup_comparison = "gte"', script)
        self.assertIn('candidate[\'snapshot\']', screens)
        self.assertIn('narrative_core.guidance(snapshot, catalog)', screens)
        for obsolete in ('TWO ROUTES', '두 갈래의 짧은', '짧은 시험 이야기', '0.4.0'):
            self.assertNotIn(obsolete, screens)


if __name__ == '__main__':
    unittest.main(verbosity=2)

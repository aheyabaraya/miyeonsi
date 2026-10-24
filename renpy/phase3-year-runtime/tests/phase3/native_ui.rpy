# PRIVATE DEVELOPMENT QA instrumentation. Never ship in runtime builds.
# Motion fixtures set presentation variables only; they are not legal-story proof.
# Replay cases require a trusted profile completed by the separate legal UI paths.
init 110 python:
    import os as p3_ui_os
    import sys as p3_ui_sys
    import types as p3_ui_types
    import hashlib as p3_ui_hashlib
    p3_ui_state = p3_ui_types.ModuleType('p3_native_ui_state')
    p3_ui_state.data = {}
    p3_ui_sys.modules['p3_native_ui_state'] = p3_ui_state

    def p3_ui_write(name, data):
        directory = p3_ui_os.path.join(config.basedir, 'evidence', 'native-ui')
        p3_ui_os.makedirs(directory, exist_ok=True)
        with open(p3_ui_os.path.join(directory, name + '.json'), 'w') as stream:
            json.dump(data, stream, ensure_ascii=False, indent=2, sort_keys=True)

    def p3_ui_checkpoint(name):
        p3_ui_state.data[name] = copy.deepcopy(run_state)
        p3_ui_state.data[name + '.profile'] = copy.deepcopy(persistent.year_profile)

    def p3_ui_same(name):
        return run_state == p3_ui_state.data[name] and persistent.year_profile == p3_ui_state.data[name + '.profile']

    def p3_ui_slot_hash(slot):
        with open(config.savedir + '/' + slot + renpy.savegame_suffix, 'rb') as stream:
            return p3_ui_hashlib.sha256(stream.read()).hexdigest()

    def p3_ui_save_failure():
        before = copy.deepcopy(run_state)
        prior = p3_ui_slot_hash('manual-6')
        original = renpy.save
        try:
            def fail(*args, **kwargs):
                raise IOError('Isolated annual QA save failure')
            renpy.save = fail
            assert save_native('manual-6', capture=False) is False
        finally:
            renpy.save = original
        assert run_state == before and p3_ui_slot_hash('manual-6') == prior
        p3_ui_write('save-write-failure', {'status': 'PASS', 'stateUnchanged': True, 'slotSHA256': prior})

    p3_ui_original_render = AnimatedActor.render
    p3_ui_original_sample = visual_presentation.sample_animation

    def p3_ui_actor_render(self, width, height, st, at):
        p3_ui_state.data['renderActor'] = self.actor_id
        return p3_ui_original_render(self, width, height, st, at)

    def p3_ui_animation_sample(*args, **kwargs):
        result = p3_ui_original_sample(*args, **kwargs)
        if p3_ui_state.data.get('recordMotion'):
            p3_ui_state.data.setdefault('motionFrames', []).append({
                'actor': p3_ui_state.data.get('renderActor'), 'speakerID': active_speaker_id,
                'displayName': active_speaker, 'activeActors': active_actor_ids(),
                'frame': result['frame'], 'talk': result['talk'], 'blink': result['blink'],
                'reduced': persistent.reduced_motion, 'breath': result['breath'],
                'sway': result['sway'], 'seconds': args[0],
                'wallSeconds': __import__('time').monotonic(), 'speakingActor': store.speaking_actor_id})
        return result

    AnimatedActor.render = p3_ui_actor_render
    visual_presentation.sample_animation = p3_ui_animation_sample

    def p3_ui_motion_start(name):
        p3_ui_state.data.update(motionName=name, motionFrames=[], recordMotion=True)
        renpy.restart_interaction()

    def p3_ui_motion_finish(actor=None, reduced=False):
        p3_ui_state.data['recordMotion'] = False
        frames = p3_ui_state.data['motionFrames']
        assert len(frames) >= (1 if reduced else 5), 'No measured native actor frames'
        assert all(not row['talk'] or row['actor'] == actor for row in frames)
        if actor and not reduced:
            assert any(row['talk'] and row['actor'] == actor for row in frames)
        if reduced:
            assert all(not row['talk'] and not row['blink'] and row['breath'] == 0 and row['sway'] == 0 for row in frames)
        p3_ui_write('motion-' + p3_ui_state.data['motionName'], {
            'status': 'PASS', 'evidenceType': 'native-presentation-fixture-not-reachability',
            'talkingActor': actor, 'reducedMotion': reduced, 'sampleCount': len(frames), 'frames': frames})

    def p3_ui_text_metrics():
        rows = []
        for node in catalog['nodes'].values():
            if node['kind'] != 'dialogue':
                continue
            content = node['text'].replace('{player}', '가나다라마바사아자차카타')
            for size in (28, 31, 36):
                item = Text(content, font='fonts/NotoSansCJKkr-Regular.otf', size=size,
                    xmaximum=1320, line_spacing=8, language='korean-with-spaces', substitute=False)
                rendered = renpy.render(item, 1320, 400, 0, 0)
                width, height = rendered.get_size()
                rows.append({'nodeID': node['id'], 'fontSize': size, 'width': width, 'height': height})
                assert width <= 1320 and height <= 188, (node['id'], size, width, height)
        longest = max(rows, key=lambda row: row['height'])
        p3_ui_state.data['max-text'] = catalog['nodes'][longest['nodeID']]['text'].replace('{player}', '가나다라마바사아자차카타')
        p3_ui_write('korean-text-metrics', {'status': 'PASS', 'maximumNameLength': 12,
            'dialogueNodes': len(rows) // 3, 'measurementCount': len(rows),
            'maximumHeight': max(row['height'] for row in rows), 'limitHeight': 188,
            'fontSizes': [28, 31, 36], 'rows': rows})

    def p3_ui_replay_check():
        assert gallery_replay
        saved = p3_ui_state.data['replay-snapshot']
        assert replay_record == saved
        assert replay_record['route']['chosenGameCastID'] == 'cast.01'
        assert 'actor.saeyan' in active_actor_ids()
        assert persistent.year_profile == p3_ui_state.data['replay-before.profile']
        # Ren'Py replay owns a clean store; the active run returns on exit.
        assert run_state is None
        assert replay_record is not persistent.year_profile['records']['draft.route.01.happy']['snapshot']
        p3_ui_state.data['replay-first-line'] = active_line

    def p3_ui_verify_replay_unchanged():
        assert not gallery_replay and p3_ui_same('replay-before')
        assert persistent.year_profile['records']['draft.route.01.happy']['snapshot'] == p3_ui_state.data['replay-snapshot']
        p3_ui_write('replay-first-unlock-snapshot', {'status': 'PASS',
            'source': 'trusted legally completed native profile; no final-state injection',
            'endingID': 'draft.route.01.happy', 'runUnchanged': True, 'profileUnchanged': True,
            'savedRunID': p3_ui_state.data['replay-snapshot']['runID'],
            'currentRunID': run_state['runID'], 'firstReplayLine': p3_ui_state.data['replay-first-line']})


testcase p3_native_ui_motion:
    run Hide('main_menu')
    $ active_scene = 'campus_day'
    $ active_cast_ids = ['cast.01']
    $ active_pose = 'neutral'
    $ persistent.reduced_motion = False
    $ active_speaker_id = 'saeyan'
    $ active_speaker = '나인기라는 표시명을 붙인 검수'
    $ actor_speech_callback('show', interact=True)
    run Show('story_stage')
    $ p3_ui_motion_start('saeyan-own-id')
    pause 1.2
    screenshot "p3-motion-saeyan-speaking.png"
    $ p3_ui_motion_finish('actor.saeyan')
    $ active_speaker_id = 'intruder'
    $ active_speaker = '새얀이라는 표시명을 붙인 검수'
    $ actor_speech_callback('show', interact=True)
    $ p3_ui_motion_start('intruder-not-saeyan')
    pause 1.2
    screenshot "p3-motion-intruder-text-only.png"
    $ p3_ui_motion_finish()
    $ active_speaker_id = 'naingi'
    $ actor_speech_callback('show', interact=True)
    $ p3_ui_motion_start('naingi-text-only')
    pause 1.2
    screenshot "p3-motion-naingi-text-only.png"
    $ p3_ui_motion_finish()
    $ persistent.reduced_motion = True
    $ active_speaker_id = 'saeyan'
    $ actor_speech_callback('show', interact=True)
    $ p3_ui_motion_start('reduced-motion')
    pause 0.6
    screenshot "p3-motion-reduced-1.png"
    pause 0.6
    screenshot "p3-motion-reduced-2.png"
    $ p3_ui_motion_finish(None, True)
    $ persistent.reduced_motion = False
    $ active_cast_ids = []
    $ actor_speech_callback('show', interact=True)
    assert eval speaking_actor_id is None and active_actor_ids() == []
    screenshot "p3-motion-no-portrait.png"
    $ p3_ui_write('motion-empty-stage', {'status': 'PASS', 'actorRegistry': list(ACTOR_MANIFESTS), 'noSupportingPortrait': True})


testcase p3_native_ui_text_metrics:
    $ p3_ui_text_metrics()
    run Hide('main_menu')
    $ active_scene = 'campus_day'
    $ active_cast_ids = []
    $ persistent.text_size = 36
    $ persistent.high_contrast = True
    run Show('story_stage')
    run Show('say', who='가나다라마바사아자차카타', what=p3_ui_state.data['max-text'])
    screenshot "p3-maximum-korean-dialogue-high-contrast.png"
    $ persistent.high_contrast = False
    screenshot "p3-maximum-korean-dialogue-normal.png"


testcase p3_native_ui_keyboard_guidance_cancel:
    click id "start_game"
    assert eval setup_profile_id == 'approved.mbti' and setup_comparison == 'gte'
    click id 'setup_advanced'
    click id "setup_qa.initial.30"
    assert eval setup_profile_id == 'qa.initial.30'
    click id "setup_qa.initial.40"
    $ renpy.get_widget('player_setup', 'setup_options_scroll').yadjustment.change(500)
    pause 0.1
    click id "setup_comparison_gte"
    assert eval setup_profile_id == 'qa.initial.40' and setup_comparison == 'gte'
    screenshot "p3-setup-qa40-gte.png"
    $ renpy.get_widget('player_setup', 'setup_options_scroll').yadjustment.change(0)
    pause 0.1
    click id "setup_qa.initial.0"
    $ renpy.get_widget('player_setup', 'setup_options_scroll').yadjustment.change(500)
    pause 0.1
    click id "setup_comparison_gt"
    $ renpy.get_widget('player_setup', 'setup_options_scroll').yadjustment.change(0)
    pause 0.1
    click id "name_edit"
    keysym "K_BACKSPACE" repeat 12
    type "QAPlayer1234"
    assert eval setup_name == 'QAPlayer1234'
    click id "name_done"
    run SetVariable('setup_name', '가나다라마바사아자차카타')
    $ persistent.text_size = 36
    screenshot "p3-setup-maximum-korean-name.png"
    click id "setup_begin"
    assert eval run_state['initialStateProfile'] == 'qa.initial.0' and run_state['candidateComparison'] == 'gt'
    click id "calendar_begin"
    advance until screen "route_choice"
    $ p3_ui_checkpoint('keyboard-before')
    pause .3
    keysym "K_2"
    assert eval run_state['buddy']['bond'] == 10
    assert eval run_state['revision'] == p3_ui_state.data['keyboard-before']['revision'] + 1
    screenshot "p3-keyboard-second-choice.png"
    keysym "K_ESCAPE"
    assert screen "pause_menu"
    keysym "K_ESCAPE"
    assert screen "say"
    advance until screen "agenda"
    $ p3_ui_checkpoint('guide-before')
    click id "open_guidance"
    assert screen "development_guidance"
    screenshot "p3-guidance-readonly.png"
    click id "guidance_close"
    assert screen "agenda"
    assert eval p3_ui_same('guide-before')
    click id "open_guidance"
    keysym "K_ESCAPE"
    assert screen "agenda"
    assert eval p3_ui_same('guide-before')
    scroll amount 10 id "agenda_scroll"
    scroll amount -10 id "agenda_scroll"
    assert eval p3_ui_same('guide-before')
    run Function(save_native, 'manual-6', capture=False)
    $ p3_ui_state.data['slot-original'] = p3_ui_slot_hash('manual-6')
    click "저장"
    click id "save_manual-6"
    assert screen "confirm"
    click id "confirm_no"
    assert eval p3_ui_slot_hash('manual-6') == p3_ui_state.data['slot-original']
    assert eval p3_ui_same('guide-before')
    screenshot "p3-overwrite-cancel.png"
    click id "menu_return"
    scroll amount 20 id "agenda_scroll"
    click id "agenda_rest"
    assert eval run_state['calendar']['activitySpent'] == 1
    $ p3_ui_checkpoint('after-rest')
    click "불러오기"
    click id "load_manual-6"
    assert screen "confirm"
    click id "confirm_no"
    assert eval p3_ui_same('after-rest')
    click id "menu_return"
    run Function(p3_ui_save_failure)
    assert screen "operation_error"
    screenshot "p3-save-failure-return.png"
    click id "error_return"
    assert screen "agenda"
    assert eval p3_ui_same('after-rest')
    keysym "K_ESCAPE"
    assert screen "pause_menu"
    click "종료"
    assert screen "confirm"
    click id "confirm_no"
    assert screen "pause_menu"
    assert eval p3_ui_same('after-rest')
    click id "pause_preferences"
    click id "font_28"
    assert eval persistent.text_size == 28
    click id "font_31"
    assert eval persistent.text_size == 31
    click id "font_36"
    $ persistent.reduced_motion = False
    $ renpy.restart_interaction()
    pause .1
    click id "setting_reduced_motion"
    assert eval persistent.reduced_motion
    click id "setting_high_contrast"
    click id "setting_numeric_outcomes"
    screenshot "p3-accessibility-settings.png"
    click id "setting_reduced_motion"
    assert eval not persistent.reduced_motion
    click id "menu_return"
    $ p3_ui_write('keyboard-guidance-cancels', {'status': 'PASS', 'nameInput': True, 'maxKoreanName': 12, 'numericChoice2': True, 'mouseProfileSelectors': True, 'guidanceReadOnlyAndDismissed': True, 'viewportScrollReadOnly': True, 'overwriteCancelled': True, 'loadCancelled': True, 'quitCancelled': True, 'failedSaveReturnedToAgenda': True, 'settingsControls': True})


testcase p3_native_ui_touch_controls:
    assert eval p3_ui_os.environ.get('RENPY_EMULATOR') == 'touch'
    click "설정"
    click id "font_36"
    click id "setting_reduced_motion"
    click id "setting_high_contrast"
    screenshot "p3-touch-emulator-settings.png"
    click id "menu_return"
    click id "start_game"
    click id 'setup_advanced'
    click id "setup_qa.initial.30"
    $ renpy.get_widget('player_setup', 'setup_options_scroll').yadjustment.change(500)
    pause 0.1
    click id "setup_comparison_gte"
    assert eval setup_profile_id == 'qa.initial.30' and setup_comparison == 'gte'
    assert eval not renpy.display.interface.text_rect
    screenshot "p3-touch-emulator-setup.png"
    click id "setup_begin"
    assert screen "calendar_card"
    assert eval run_state['initialStateProfile'] == 'qa.initial.30' and run_state['candidateComparison'] == 'gte'
    $ p3_ui_write('touch-emulator-controls', {'status': 'PASS', 'environment': 'RenPy touch emulator, not physical touch hardware', 'tapSettings': True, 'tapProfileAndComparator': True, 'tapStart': True})


testcase p3_native_ui_first_unlock_replay:
    assert eval 'draft.route.01.happy' in persistent.year_profile.get('records', {})
    $ p3_ui_state.data['replay-snapshot'] = copy.deepcopy(persistent.year_profile['records']['draft.route.01.happy']['snapshot'])
    click id "start_game"
    click id 'setup_advanced'
    click id "setup_qa.initial.30"
    $ renpy.get_widget('player_setup', 'setup_options_scroll').yadjustment.change(500)
    pause 0.1
    click id "setup_comparison_gte"
    click id "setup_begin"
    assert screen "calendar_card"
    assert eval run_state['runID'] != p3_ui_state.data['replay-snapshot']['runID']
    assert eval run_state['route']['chosenGameCastID'] is None
    assert eval not run_state['flags'].get('identity_revealed')
    $ p3_ui_checkpoint('replay-before')
    run ShowMenu('gallery')
    screenshot "p3-gallery-trusted-legal-unlock.png"
    click id "replay_draft.route.01.happy"
    $ p3_ui_replay_check()
    screenshot "p3-replay-saved-saeyan-actor.png"
    click id "replay_exit"
    click id "confirm_no"
    assert eval gallery_replay
    click id "replay_exit"
    click id "confirm_yes"
    assert screen "gallery"
    $ p3_ui_verify_replay_unchanged()
    click id "replay_draft.route.01.happy"
    advance until screen "gallery"
    $ p3_ui_verify_replay_unchanged()
    click id "menu_return"
    assert screen "calendar_card"
    assert eval p3_ui_same('replay-before')

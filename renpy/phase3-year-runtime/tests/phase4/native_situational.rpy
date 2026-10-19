# PRIVATE QA ONLY. Copied into an isolated runtime snapshot by run_native.py.
# Two-character showcase is a presentation fixture, never authored story proof.
init 120 python:
    p4_qa_original_view = situational_view

    def p4_qa_fixture_view():
        return p4_composition.compose(['actor.saeyan', 'actor.lua'], active_speaker_id,
            ['saeyan', 'lua'], False, active_scene,
            lambda sid: {'saeyan': '새얀', 'lua': '루아'}[sid])

    def p4_qa_showcase_begin():
        assert run_state is None, 'Showcase must not run inside a narrative run'
        with renpy.file('data/lua_actor.json') as stream:
            manifest = json.load(stream)
        ACTOR_MANIFESTS.update(visual_presentation.actor_manifest({'actor.lua': manifest}))
        store.situational_view = p4_qa_fixture_view
        store.active_scene = 'campus_day'
        store.active_pose = 'neutral'
        store.active_speaker_id = 'saeyan'
        store.speaking_actor_id = 'actor.saeyan'
        renpy.restart_interaction()

    def p4_qa_showcase_end():
        store.situational_view = p4_qa_original_view
        ACTOR_MANIFESTS.pop('actor.lua', None)
        store.speaking_actor_id = None

    def p4_qa_metrics():
        rows = []
        for node in catalog['nodes'].values():
            if node['kind'] != 'dialogue':
                continue
            content = node['text'].replace('{player}', '가나다라마바사아자차카타')
            for size in (28, 31, 36):
                rendered = renpy.render(Text(content, font='fonts/NotoSansCJKkr-Regular.otf',
                    size=size, xmaximum=1330, line_spacing=9, language='korean-with-spaces', substitute=False), 1330, 10000, 0, 0)
                width, height = rendered.get_size()
                assert width <= 1330 and height > 0
                rows.append({'nodeID': node['id'], 'size': size, 'width': width,
                    'height': height, 'requiresScroll': height > 141})
        choice_rows = []
        for node in catalog['nodes'].values():
            if node['kind'] != 'choice':
                continue
            for label, content, width_limit in [('prompt', node['prompt'], 600)] + [('option', option['text'], 493) for option in node['options']]:
                for size in (28, 31, 36):
                    rendered = renpy.render(Text(content.replace('{player}', '가나다라마바사아자차카타'),
                        font='fonts/NotoSansCJKkr-Regular.otf', size=size, xmaximum=width_limit,
                        line_spacing=8, language='korean-with-spaces', substitute=False), width_limit, 10000, 0, 0)
                    width, height = rendered.get_size()
                    assert width <= width_limit and height > 0
                    choice_rows.append({'nodeID': node['id'], 'kind': label, 'size': size,
                        'width': width, 'height': height, 'widthLimit': width_limit})
        p3_ui_write('p4-choice-metrics', {'status': 'PASS', 'verticalScrollAllowed': True, 'rows': choice_rows})
        p3_ui_state.data['p4-max-text'] = catalog['nodes'][max(rows, key=lambda row: row['height'])['nodeID']]['text'].replace('{player}', '가나다라마바사아자차카타')
        p3_ui_write('p4-dialogue-metrics', {'status': 'PASS', 'viewport': [1330, 141],
            'overflowPolicy': 'vertical scrolling, not clipping', 'rows': rows})

    def p4_qa_choice_retry():
        original = qa_module.data['p4-choice-command']
        before = copy.deepcopy(run_state)
        retried, status = narrative_core.execute(copy.deepcopy(run_state), catalog, original)
        assert retried == before, 'Repeated choice must not grant effects twice'
        assert status != 'Committed'
        p3_ui_write('p4-repeat-choice', {'status': 'PASS', 'retryResult': status,
            'revision': run_state['revision'], 'activeRunUnchanged': run_state == before})

screen p4_qa_showcase_label():
    zorder 300
    frame:
        xpos 75 ypos 540 xsize 1450 background Solid('#101521ee') padding (18, 12)
        text 'QA PRESENTATION FIXTURE · 새얀 + 루아 배치 검수 · 정식 연간 장면 아님' size 24 color '#fff4ca'


testcase p4_native_title:
    assert screen 'main_menu'
    screenshot 'p4-title.png'


testcase p4_native_compositions:
    run Hide('main_menu')
    $ active_scene = 'campus_day'
    $ active_cast_ids = ['cast.01']
    $ active_pose = 'neutral'
    $ active_speaker_id = 'saeyan'
    $ active_speaker = '새얀'
    $ persistent.text_size = 31
    run Show('story_stage')
    run Show('say', who='새얀', what='QA 화면 검수: 한 인물의 표정과 대화를 가까이 보여 주는 구도입니다.')
    assert eval situational_view()['composition'] == 'closeup'
    screenshot 'p4-closeup-fixture.png'
    $ active_speaker_id = 'naingi'
    $ actor_speech_callback('show', interact=True)
    assert eval speaking_actor_id is None
    assert eval any(row['speakerID'] == 'naingi' and row['active'] for row in situational_view()['participants'])
    run Show('say', who='나인기', what='QA 화면 검수: 보조 화자의 목소리는 이름으로 구분하며 다른 인물의 입을 움직이지 않습니다.')
    screenshot 'p4-supporting-voice-fixture.png'
    $ p4_qa_showcase_begin()
    run Show('p4_qa_showcase_label')
    run Show('say', who='새얀 · QA 배치 검수', what='기존 두 인물 자산을 나란히 배치한 화면 검수용 예시입니다. 정식 이야기나 관계를 추가하지 않습니다.')
    assert eval situational_view()['composition'] == 'two_shot'
    screenshot 'p4-two-shot-QA-fixture-not-canonical.png'
    $ p4_qa_showcase_end()
    run Hide('p4_qa_showcase_label')
    $ p3_ui_write('p4-compositions', {'status': 'PASS', 'evidenceType': 'presentation-only fixtures', 'canonicalTwoCharacterScene': False, 'productionLuaManifestAdded': False})


testcase p4_native_text_scroll:
    $ p4_qa_metrics()
    run Hide('main_menu')
    $ active_scene = 'campus_day'
    $ active_cast_ids = ['cast.01']
    $ persistent.text_size = 36
    $ persistent.high_contrast = True
    run Show('story_stage')
    run Show('say', who='가나다라마바사아자차카타', what=p3_ui_state.data['p4-max-text'])
    screenshot 'p4-dialogue-max-text-top.png'
    scroll amount 20 id 'dialogue_text_scroll'
    screenshot 'p4-dialogue-max-text-scrolled.png'


testcase p4_native_choice_agenda_save:
    click id 'start_game'
    click id 'setup_begin'
    click id 'calendar_begin'
    advance until screen 'route_choice'
    pause .3
    assert eval situational_view()['choice']
    screenshot 'p4-right-choice-legal.png'
    $ qa_checkpoint('p4-before-choice')
    $ qa_module.data['p4-choice-command'] = copy.deepcopy(pending_choices[1]['command'])
    run Function(save_native, 'qa-p4-choice', capture=False)
    keysym 'K_2'
    assert eval run_state['revision'] == qa_module.data['p4-before-choice']['revision'] + 1
    $ p4_qa_choice_retry()
    keysym 'K_ESCAPE'
    assert screen 'pause_menu'
    keysym 'K_ESCAPE'
    assert screen 'say'
    run Function(load_native, 'qa-p4-choice')
    assert screen 'route_choice'
    assert eval qa_same('p4-before-choice')
    pause .3
    keysym 'K_2'
    run Rollback()
    assert screen 'route_choice'
    assert eval qa_same('p4-before-choice')
    pause .3
    keysym 'K_2'
    advance until screen 'agenda'
    screenshot 'p4-activity-agenda-legal.png'
    $ qa_checkpoint('p4-agenda')
    click id 'open_guidance'
    assert screen 'development_guidance'
    keysym 'K_ESCAPE'
    assert screen 'agenda'
    assert eval qa_same('p4-agenda')
    $ p3_ui_write('p4-choice-save-rollback', {'status': 'PASS', 'freshNativeStart': True,
        'keyboardChoice': True, 'pauseCancelled': True, 'saveLoadExact': True,
        'rollbackExact': True, 'guidanceReadOnly': True})

init 130 python:
    def p4_gate_probe():
        import pygame_sdl2 as pygame
        original_key = pygame.key.get_pressed
        original_mouse = pygame.mouse.get_pressed
        try:
            for kind in ('keyboard', 'mouse'):
                renpy.set_screen_variable('choice_ready', False, screen='route_choice')
                pygame.key.get_pressed = lambda: {pygame.K_RETURN: kind == 'keyboard', pygame.K_KP_ENTER: False, pygame.K_SPACE: False}
                pygame.mouse.get_pressed = lambda: (kind == 'mouse', False, False)
                p4_arm_choice()
                assert not renpy.get_screen('route_choice').scope['choice_ready'], kind
            pygame.key.get_pressed = lambda: {pygame.K_RETURN: False, pygame.K_KP_ENTER: False, pygame.K_SPACE: False}
            pygame.mouse.get_pressed = lambda: (False, False, False)
            p4_arm_choice()
            assert renpy.get_screen('route_choice').scope['choice_ready']
        finally:
            pygame.key.get_pressed = original_key
            pygame.mouse.get_pressed = original_mouse
        p3_ui_write('p4-held-input-gate', {'status': 'PASS', 'method': 'native gate with simulated SDL held keyboard/mouse state; physical devices NOT_RUN'})

testcase p4_native_input_gate:
    click id 'start_game'
    click id 'setup_begin'
    click id 'calendar_begin'
    advance until screen 'route_choice'
    $ qa_checkpoint('p4-gate')
    $ p4_gate_probe()
    assert eval qa_same('p4-gate')
    click id 'p3.common.prologue.choice.together'
    assert eval run_state['revision'] == qa_module.data['p4-gate']['revision'] + 1

init 130 python:
    import time as p4_time
    def p4_capture_frame():
        folder = p3_ui_os.path.join(config.basedir, 'evidence', 'motion-frames-reduced' if persistent.reduced_motion else 'motion-frames')
        p3_ui_os.makedirs(folder, exist_ok=True)
        frames = p3_ui_state.data.setdefault('captureFrames', [])
        filename = 'frame-%04d.png' % len(frames)
        import pygame_sdl2 as pygame
        surface = renpy.display.draw.screenshot(renpy.game.interface.surftree)
        surface = pygame.transform.smoothscale(surface, (960, 540))
        pygame.image.save(surface, p3_ui_os.path.join(folder, filename), 0)
        frames.append({'file': filename, 'seconds': p4_time.monotonic()})

screen p4_capture_timer():
    timer .0666667 repeat True action Function(p4_capture_frame, _update_screens=False)

init 131 python:
    def p5_capture_callback(event, interact=True, **kwargs):
        p3_ui_state.data.setdefault('sayEvents', []).append({'event': event,
            'seconds': p4_time.monotonic(), 'speakingActor': store.speaking_actor_id})
    config.all_character_callbacks.append(p5_capture_callback)

    def p5_capture_finish():
        p3_ui_motion_finish('actor.saeyan')
        rows = p3_ui_state.data['motionFrames']
        events = p3_ui_state.data['sayEvents']
        done = [x['seconds'] for x in events if x['event'] == 'slow_done']
        assert done, 'Real Character callback never completed text reveal'
        idle = [x for x in rows if x['wallSeconds'] > done[-1] + .3]
        assert idle and all(not x['talk'] for x in idle), 'Mouth did not stop after text reveal'
        assert any(x['blink'] for x in rows), 'No blink captured'
        p3_ui_write('p5-real-say-capture', {'status': 'PASS', 'callbacks': events,
            'idleSamples': len(idle), 'samples': len(rows),
            'blinkTalkOverlap': sum(bool(x['blink'] and x['talk']) for x in rows),
            'frames': p3_ui_state.data['captureFrames'],
            'source': 'Real story_character say statement; text reveal then waiting idle. QA presentation fixture; no phoneme lip sync.'})

screen p4_capture_caption():
    zorder 300
    text '실제 대사 출력 → 읽기 대기 · 2D 표정 검수' xpos 88 ypos 140 size 19 color '#ffffff' outlines [(1, '#222b', 0, 1)]

label p5_real_say_capture:
    $ active_scene = 'campus_day'
    $ active_cast_ids = ['cast.01']
    $ active_pose = 'neutral'
    $ persistent.reduced_motion = p3_ui_state.data.get('captureReduced', False)
    $ active_speaker_id = 'saeyan'
    $ active_speaker = '새얀'
    $ preferences.text_cps = 12
    $ p3_ui_state.data['captureFrames'] = []
    $ p3_ui_state.data['sayEvents'] = []
    show screen story_stage
    show screen p4_capture_caption
    $ p3_ui_motion_start('real-say-reduced' if persistent.reduced_motion else 'real-say-capture')
    show screen p4_capture_timer
    story_character "오늘은 천천히 걸어갈까? 너랑 같이 있으면 익숙한 길도 조금 다르게 보이는 것 같아."
    return

testcase p4_native_motion_capture:
    run Jump('p5_real_say_capture')
    pause 10.0
    run Hide('p4_capture_timer')
    $ p5_capture_finish()
    screenshot 'p5-say-finished-idle.png'

testcase p6_native_real_say_reduced:
    $ p3_ui_state.data['captureReduced'] = True
    run Jump('p5_real_say_capture')
    pause 6.0
    run Hide('p4_capture_timer')
    $ p3_ui_motion_finish(None, True)
    assert eval speaking_actor_id is None
    screenshot 'p6-reduced-motion-idle.png'

testcase p4_native_resize:
    $ renpy.set_physical_size((960, 540))
    pause .5
    $ p3_ui_write('p4-resize-small', {'actual': renpy.get_physical_size(), 'status': 'BLOCKED' if renpy.get_physical_size() == (1600, 900) else 'PASS', 'limit': 'SDL dummy backend may retain fixed surface size; screenshot alone does not prove physical resize'})
    screenshot 'p4-title-960.png'
    click id 'start_game'
    click id 'setup_begin'
    click id 'calendar_begin'
    advance until screen 'route_choice'
    pause .3
    screenshot 'p4-choice-960.png'
    $ renpy.set_physical_size((1280, 720))
    pause .5
    screenshot 'p4-choice-1280.png'
    $ p3_ui_write('p4-resize-large', {'actual': renpy.get_physical_size(), 'status': 'BLOCKED' if renpy.get_physical_size() == (1600, 900) else 'PASS', 'limit': 'SDL dummy backend may retain fixed surface size; screenshot alone does not prove physical resize'})

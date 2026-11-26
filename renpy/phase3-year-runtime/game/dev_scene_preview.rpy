# Development-only adapter. The scene uses the annual catalog, reducer and story screens.
init 20 python:
    import os
    import json
    import uuid

    preview_requested_scene = os.environ.get('MIYEONSI_PREVIEW_SCENE') if config.developer else None
    if preview_requested_scene:
        config.label_overrides['splashscreen'] = 'scene_preview'

    preview_save_original = save_native
    preview_load_original = load_native

    def save_native(slot, quiet=False, capture=True):
        if scene_preview_mode:
            if not quiet:
                renpy.notify('장면 미리보기에서는 저장하지 않습니다.')
            return False
        return preview_save_original(slot, quiet, capture)

    def load_native(slot, checkpoint=True):
        if scene_preview_mode:
            renpy.notify('장면 미리보기에서는 기록을 불러오지 않습니다.')
            return
        return preview_load_original(slot)

    def preview_event_for_scene(scene_id):
        for event in catalog['events'].values():
            if (event.get('sceneInfo') or {}).get('sceneID') == scene_id:
                return event['id']
        raise ValueError('알 수 없는 장면: ' + scene_id)

    def preview_scene_for_event(event_id):
        return (catalog['events'].get(event_id) or {}).get('sceneInfo', {}).get('sceneID')

    def preview_start(scene_id, carry=None):
        event_id = preview_event_for_scene(scene_id)
        state = copy.deepcopy(carry) if carry else narrative_core.new_run(
            catalog, '검토자', str(uuid.uuid4()), 'ENFP', profile_id='qa.initial.0', comparison='gt')
        if carry is None:
            values = json.loads(os.environ.get('MIYEONSI_PREVIEW_AFFECTION', '{}'))
            for cast_id, value in values.items():
                if cast_id in state['relationships']:
                    state['relationships'][cast_id]['affection'] = max(0, min(100, int(value)))
            memory = os.environ.get('MIYEONSI_PREVIEW_MEMORY', '')
            for pair in memory.split(','):
                if '=' not in pair:
                    continue
                key, cast_id = pair.split('=', 1)
                prior = {'mem.m03_walk': 'p3.common.m03.b5',
                         'mem.m05_concert': 'p3.common.m05.b5'}.get(key)
                letter = {'cast.01': 'a', 'cast.04': 'b', 'cast.08': 'c'}.get(cast_id)
                if prior and letter:
                    state['choicesMade'].append(prior + '.choice.' + letter)
        entry_id = next(k for k, entry in catalog['calendar'].items()
                        if event_id in entry['mandatoryEvents'])
        index = catalog['calendar'][entry_id]['mandatoryEvents'].index(event_id)
        state['calendar'] = {'entryID': entry_id, 'activitySpent': 0,
                             'completedOccurrencesToday': [], 'mandatoryIndex': index}
        state['mode'] = 'calendar'
        state['cursor'] = {'eventID': None, 'nodeID': None, 'occurrenceID': None,
                           'gameCastID': None, 'returnPoint': None}
        narrative_core._enter(state, catalog, event_id, {'mode': 'mandatory', 'index': index})
        store.run_state = copy.deepcopy(state)
        store.preview_current_scene = scene_id
        store.scene_preview_mode = True
        store.last_audio_event = None

    def preview_next_scene(scene_id):
        current = preview_event_for_scene(scene_id)
        month = current.split('.')[2]
        if run_state['mode'] != 'story':
            return None
        next_id = run_state['cursor']['eventID']
        if next_id == current or next_id.split('.')[2] != month:
            return None
        return preview_scene_for_event(next_id)

default scene_preview_mode = False
default preview_current_scene = None

screen scene_preview_complete(next_scene):
    modal True
    frame:
        xalign .5 yalign .5 xpadding 35 ypadding 30
        vbox:
            spacing 18
            text '장면 미리보기 · 개발용' size 35
            textbutton '이 장면 다시' action Return('again')
            if next_scene:
                textbutton '다음 장면' action Return('next')
            textbutton '닫기' action Return('close')
    key 'game_menu' action Return('close')

label scene_preview:
    $ preview_start(preview_requested_scene)
    play music 'audio/quiet-pages.ogg' fadein 1.0
    show screen story_stage
    while True:
        $ preview_event_id = preview_event_for_scene(preview_current_scene)
        $ play_event_audio(preview_event_id)
        $ last_cutin_event = None
        $ play_event_cutin(preview_event_id)
        while run_state['mode'] == 'story' and run_state['cursor']['eventID'] == preview_event_id:
            $ scene_node = current_node()
            $ set_node_visuals(scene_node)
            if scene_node['kind'] == 'dialogue':
                $ active_speaker = speaker_name(active_speaker_id)
                $ active_line = display_line(scene_node)
                $ pending_command = captured_command('advance')
                story_character '[active_line]'
                $ commit_captured(pending_command)
            elif scene_node['kind'] == 'choice':
                $ speaking_actor_id = None
                $ active_line = display_text(scene_node['prompt'])
                $ pending_choices = prepare_choices(scene_node)
                call screen route_choice(scene_node, pending_choices)
                $ commit_captured(_return)
            else:
                $ commit_captured(captured_command('advance'))
        $ next_preview_scene = preview_next_scene(preview_current_scene)
        call screen scene_preview_complete(next_preview_scene)
        if _return == 'again':
            $ preview_start(preview_current_scene)
        elif _return == 'next' and next_preview_scene:
            $ preview_current_scene = next_preview_scene
        else:
            $ scene_preview_mode = False
            $ run_state = None
            hide screen story_stage
            $ renpy.quit()

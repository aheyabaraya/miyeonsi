# Development-only adapter. The scene uses the annual catalog, reducer and story screens.
# Active when (developer mode and MIYEONSI_PREVIEW_SCENE) or (web build that contains this file and
# the page URL has ?scene=...). Normal builds exclude this file (options.rpy); without a scene the
# collaboration web build behaves like the normal game.
init 20 python:
    import os
    import json
    import uuid

    PREVIEW_MEMORY_EVENTS = {'mem.m03_walk': 'p3.common.m03.b5', 'mem.m05_concert': 'p3.common.m05.b5'}
    PREVIEW_OPTION_LETTER = {'cast.01': 'a', 'cast.04': 'b', 'cast.08': 'c'}

    def preview_web_query():
        # ?scene=m03.b5&aff=cast.01:40,cast.04:20&mem=mem.m03_walk:cast.04 (collaboration site iframe)
        if not renpy.emscripten:
            return {}
        try:
            import emscripten
            from urllib.parse import parse_qs
            query = emscripten.run_script_string('window.location.search') or ''
            return {key: values[-1] for key, values in parse_qs(query.lstrip('?')).items() if values}
        except Exception as error:
            renpy.log('scene preview query unavailable: %s' % error)
            return {}

    def preview_pairs(text, separator):
        pairs = []
        for item in (text or '').split(','):
            if separator in item:
                key, value = item.split(separator, 1)
                pairs.append((key.strip(), value.strip()))
        return pairs

    def preview_known_scene(scene_id):
        return any((event.get('sceneInfo') or {}).get('sceneID') == scene_id or
                   any((beat.get('sceneInfo') or {}).get('sceneID') == scene_id
                       for beat in event.get('beats', event.get('beatChain', [])))
                   for event in catalog['events'].values())

    preview_requested_scene = None
    preview_affection = {}
    preview_memory = []
    if config.developer and os.environ.get('MIYEONSI_PREVIEW_SCENE'):
        preview_requested_scene = os.environ['MIYEONSI_PREVIEW_SCENE']
        preview_affection = json.loads(os.environ.get('MIYEONSI_PREVIEW_AFFECTION', '{}'))
        preview_memory = preview_pairs(os.environ.get('MIYEONSI_PREVIEW_MEMORY', ''), '=')
    else:
        preview_query = preview_web_query()
        if preview_query.get('scene'):
            preview_requested_scene = preview_query['scene']
            for cast_id, value in preview_pairs(preview_query.get('aff'), ':'):
                try:
                    preview_affection[cast_id] = int(value)
                except ValueError:
                    pass
            preview_memory = preview_pairs(preview_query.get('mem'), ':')
    if preview_requested_scene and not preview_known_scene(preview_requested_scene):
        renpy.log('scene preview: unknown scene %s; starting the normal game' % preview_requested_scene)
        preview_requested_scene = None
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
            for beat in event.get('beats', event.get('beatChain', [])):
                if (beat.get('sceneInfo') or {}).get('sceneID') == scene_id:
                    return event['id']
        raise ValueError('알 수 없는 장면: ' + scene_id)

    def preview_beat_for_scene(scene_id):
        event = catalog['events'][preview_event_for_scene(scene_id)]
        for beat in event.get('beats', event.get('beatChain', [])):
            if (beat.get('sceneInfo') or {}).get('sceneID') == scene_id:
                return beat['id']
        return (event.get('beats') or [{}])[0].get('id')

    def preview_scene_for_event(event_id):
        event = catalog['events'].get(event_id) or {}
        return (event.get('sceneInfo') or {}).get('sceneID')

    def preview_start(scene_id, carry=None):
        event_id = preview_event_for_scene(scene_id)
        state = copy.deepcopy(carry) if carry else narrative_core.new_run(
            catalog, '검토자', str(uuid.uuid4()), 'ENFP', profile_id='qa.initial.0', comparison='gt')
        if carry is None:
            for cast_id, value in preview_affection.items():
                if cast_id in state['relationships']:
                    state['relationships'][cast_id]['affection'] = max(0, min(100, int(value)))
            for key, cast_id in preview_memory:
                prior = PREVIEW_MEMORY_EVENTS.get(key)
                letter = PREVIEW_OPTION_LETTER.get(cast_id)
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
        target_beat = preview_beat_for_scene(scene_id)
        if target_beat:
            node_id = state['cursor']['nodeID']
            seen = set()
            while catalog['nodes'][node_id].get('beat') != target_beat:
                if node_id in seen:
                    raise ValueError('Scene preview graph cycle')
                seen.add(node_id)
                node = catalog['nodes'][node_id]
                if node['kind'] == 'dialogue':
                    node_id = node['next']
                elif node['kind'] == 'choice':
                    node_id = node['options'][0]['next']
                elif node['kind'] == 'branch':
                    node_id = node['otherwise']
                else:
                    raise ValueError('Scene preview beat unreachable')
            state['cursor']['nodeID'] = node_id
            narrative_core.settle(state, catalog)
        # The synthetic pre-scene state must carry the same command token as new_run/execute produce,
        # otherwise the first advance is rejected with 'Token mismatch'.
        state['token'] = narrative_core.token(state)
        narrative_core.validate_state(state, catalog)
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
        if next_id == current:
            beat_id = current_node().get('beat')
            for beat in catalog['events'][current].get('beats', []):
                if beat['id'] == beat_id:
                    return (beat.get('sceneInfo') or {}).get('sceneID')
            return None
        if next_id.split('.')[2] != month:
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
        $ preview_beat_id = preview_beat_for_scene(preview_current_scene)
        $ play_event_audio(preview_event_id, current_node())
        $ last_cutin_event = None
        $ play_event_cutin(preview_event_id, current_node())
        while run_state['mode'] == 'story' and run_state['cursor']['eventID'] == preview_event_id and current_node().get('beat') == preview_beat_id:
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
            if renpy.emscripten:
                # Web page: closing the preview opens the normal title screen instead of quitting.
                $ config.label_overrides.pop('splashscreen', None)
                $ renpy.full_restart()
            $ renpy.quit()

# Presentation only: derived from the current node; no progression writes.
init -5 python:
    import p4_composition
    SCENE_PATHS = dict(SCENE_PATHS)
    SCENE_PATHS["campus_day"] = "images/scenes/bright-campus-courtyard-v1.png"

    def p4_arm_choice():
        import pygame_sdl2 as pygame
        pressed = pygame.key.get_pressed()
        if any(pressed[key] for key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)):
            return
        if any(pygame.mouse.get_pressed()):
            return
        renpy.set_screen_variable("choice_ready", True, screen="route_choice")
        renpy.restart_interaction()

    def situational_view():
        node = current_node() if run_state and not gallery_replay else None
        event_id = node.get('eventID') if node else None
        event = catalog.get('events', {}).get(event_id, {})
        participants = []
        # Only speakers already encountered in this event: never spoil a future voice.
        if event_id:
            for entry in run_state.get('transcript', []):
                line = catalog['nodes'].get(entry['id'], {})
                if line.get('eventID') == event_id and line.get('speaker') not in (None, 'narrator'):
                    sid = line['speaker']
                    if sid not in participants:
                        participants.append(sid)
        elif active_speaker_id != 'narrator':
            participants = [active_speaker_id]
        return p4_composition.compose(active_actor_ids(), active_speaker_id,
            participants, node.get('kind') == 'choice' if node else False,
            active_scene, lambda sid: speaker_name(sid),
            speaker_actor=visual_presentation.actor_for_speaker(active_speaker_id, catalog),
            portrait=portrait_stage(active_actor_ids()))

style p4_title is button:
    background None
    hover_background UI_ROW_FOCUS
    padding (15, 8)
style p4_title_text is button_text:
    color UI_INK
    hover_color UI_ACCENT
    size 26
style p4_choice is button:
    background UI_ROW
    hover_background UI_ROW_FOCUS
    insensitive_background UI_ROW_OFF
    padding (26, 20)
style p4_choice_text is button_text:
    color UI_INK
    hover_color UI_ACCENT

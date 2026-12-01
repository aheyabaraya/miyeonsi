# Native UI adapter for the private annual Saeyan year candidate.
init -10 python:
    import json
    import uuid
    import copy
    import datetime
    import p2_core as narrative_core
    import shell_frame
    import p2_presentation as visual_presentation
    with renpy.file("data/year.json") as f:
        year_raw = json.load(f)
    import content_loader
    with renpy.file("data/story.json") as f:
        story_raw = json.load(f)
    with renpy.file("data/text.ko.json") as f:
        text_raw = json.load(f)
    import save_contract
    with renpy.file("data/save_migrations.json") as f:
        save_compat_raw = json.load(f)
    save_inventories_raw = {}
    for _fp in save_compat_raw.get('inventoryFiles', []):
        with renpy.file("data/save_structures/" + _fp + ".json") as f:
            save_inventories_raw[_fp] = json.load(f)
    catalog = narrative_core.attach_save_compat(content_loader.build_catalog(story_raw, text_raw), save_compat_raw, save_inventories_raw)
    SCENE_PATHS = visual_presentation.SCENE_PATHS
    MBTI_TYPES = visual_presentation.MBTI_TYPES
    QA_INITIAL_PROFILES = visual_presentation.QA_INITIAL_PROFILES
    QA_COMPARISONS = visual_presentation.QA_COMPARISONS
    SAVE_VERSION_KEYS = ('schemaVersion',) + narrative_core.LABEL_KEYS
    # One hidden byte copy per slot, made when a load converts or migrates it,
    # overwritten next time, deleted when the player saves into that slot (RC26).
    BACKUP_PREFIX = "_backup-"

    def dismiss_load_toast():
        if isinstance(run_state, dict):
            run_state["lastChanges"] = []
        store.last_audio_event = None
        renpy.hide_screen("notify", immediately=True)

    def clear_suppress_load_notify():
        dismiss_load_toast()
        store.suppress_load_notify = False

    if hasattr(config, "after_load_callbacks"):
        config.after_load_callbacks.append(dismiss_load_toast)

    def current_node():
        return narrative_core.current_node(run_state, catalog) if run_state else None

    def current_entry(state=None):
        source = state if state is not None else run_state
        return catalog['calendar'][source['calendar']['entryID']]

    def current_date(state=None):
        source = state if state is not None else run_state
        day = datetime.date.fromisoformat(narrative_core.date_for(source, catalog))
        return "%d년 %d월 %d일 · %s요일" % (day.year, day.month, day.day, "월화수목금토일"[day.weekday()])

    def speaker_name(speaker, state=None):
        source = state if state is not None else (replay_record if gallery_replay else run_state)
        return visual_presentation.speaker_name(speaker, source, catalog)

    def display_text(text, state=None):
        source = state if state is not None else (replay_record if gallery_replay else run_state)
        return visual_presentation.safe_text(text, source, catalog)

    def display_line(node, state=None):
        # F157: a reaction line shows its keyed variant (stage before the choice, score actually given) when one
        # matches; then F20: the speaking heroine's speech tier picks the wording.
        source = state if state is not None else run_state
        shown = narrative_core.line_view(source, catalog, node) if source else node
        tier = narrative_core.speech_tier_for(source, catalog, node) if source else None
        return display_text(visual_presentation.line_text(shown, tier, catalog), source)

    renpy.music.register_channel('ambience', mixer='sfx', loop=True)

    def play_event_audio(event_id, node=None):
        audio = narrative_core.beat_meta(catalog, node, 'audio') if node else catalog['events'][event_id].get('audio')
        audio = audio or {}
        bgm = audio.get('bgm', 'keep')
        if bgm is None:
            renpy.music.stop(channel='music', fadeout=0.5)
        elif isinstance(bgm, dict):
            try:
                renpy.music.play(bgm['path'], channel='music', loop=True, if_changed=True,
                                 fadein=bgm.get('fadeInMs', 0) / 1000.0)
                renpy.music.set_volume(bgm.get('volume', 1.0), channel='music')
            except Exception as error:
                renpy.log('scene audio bgm unavailable: %s' % error)
        ambience = audio.get('ambience')
        if isinstance(ambience, dict):
            try:
                renpy.music.play(ambience['path'], channel='ambience', loop=True, if_changed=True)
                renpy.music.set_volume(ambience.get('volume', 1.0), channel='ambience')
            except Exception as error:
                renpy.log('scene audio ambience unavailable: %s' % error)
        else:
            renpy.music.stop(channel='ambience', fadeout=0.5)

    def play_event_cutin(event_id, node=None):
        # A cut-in scene video plays once when its event starts. last_cutin_event is saved,
        # so loading a save inside the event does not replay it.
        video = event_video(event_id)
        marker = narrative_core.beat_marker(node) if node else event_id
        if not video or video['mode'] != 'cutin' or store.last_cutin_event == marker:
            return
        store.last_cutin_event = marker
        renpy.movie_cutscene(video['path'])

    def render_name(text):
        # UI strings that mention a heroine use the same name tokens as dialogue.
        return visual_presentation.render_text(text, None, catalog)

    def clean_name(value):
        return visual_presentation.clean_name(value)

    def captured_command(kind='advance', item_id=None, **payload):
        # Capture state-bound token/revision before entering an interaction.
        return copy.deepcopy(narrative_core.command_for(run_state, kind, item_id, **payload))

    def commit_captured(command):
        if command is None:
            return None
        try:
            # Never mutate a nested saved graph. Assignment is a native rollback boundary.
            next_state, status = narrative_core.execute(copy.deepcopy(run_state), catalog, copy.deepcopy(command))
            store.run_state = copy.deepcopy(next_state)
            store.command_result = status
            return status
        except Exception as error:
            store.command_result = 'rejected'
            renpy.show_screen('operation_error', title="진행을 확정하지 못했어요", message="현재 진행은 유지됩니다. 화면을 다시 확인해 주세요.\n" + str(error))
            return 'rejected'

    def prepare_choices(node):
        return [{'option': copy.deepcopy(option),
                 'enabled': narrative_core.evaluate(option.get('requires'), run_state, catalog),
                 'command': captured_command('choose', option['id'])}
                for option in sorted(node['options'], key=lambda item: item.get('displayOrder', 0))]

    def prepare_activities():
        return [{'event': copy.deepcopy(event), 'command': captured_command('activity', event['id'])}
                for event in narrative_core.available_events(run_state, catalog)]

    def prepare_candidates():
        result = copy.deepcopy(narrative_core.query_route_candidates(run_state, catalog))
        for candidate in result['eligible'] + result['unavailable']:
            candidate['snapshot'] = copy.deepcopy(run_state)
        for candidate in result['eligible']:
            candidate['command'] = captured_command('lock_route', candidate['routeID'], boundaryID=result['boundaryID'], gameCastID=candidate['gameCastID'])
        result['declineCommand'] = captured_command('decline')
        return result

    def change_summary():
        return "  ·  ".join(filter(None, [visual_presentation.effect_text(effect, catalog) for effect in run_state.get('lastChanges', [])]))

    def route_name(state=None):
        source = state if state is not None else run_state
        cast_id = source['route'].get('chosenGameCastID')
        return catalog['casts'][cast_id]['name'] if cast_id else "아직 정하지 않음"

    def ending_definition(state=None):
        source = state if state is not None else run_state
        ending = source.get('ending') or {}
        ending_id = ending.get('endingID', ending.get('id'))
        return catalog['endings'].get(ending_id, ending)

    def ending_title(ending, qa_mark=True):
        return visual_presentation.ending_title(ending, catalog, qa_mark=qa_mark)

    def save_metadata(data):
        data['saeyan_year_candidate'] = 'private-development-050'
        data['year_versions'] = {key: run_state.get(key) for key in SAVE_VERSION_KEYS} if run_state else {}
        data['year_date'] = narrative_core.date_for(run_state, catalog) if run_state else None
        data['year_mode'] = run_state['mode'] if run_state else None
        data['year_node'] = copy.deepcopy(run_state['cursor']) if run_state else None
        data['year_revision'] = run_state['revision'] if run_state else None
        data['year_structure_fingerprint'] = catalog['structureFingerprint']
        data['year_text_fingerprint'] = catalog['textFingerprint']
        data['year_cast_identity'] = save_contract.cast_identity(catalog)
        # JSON preflight validates IDs/state before native pickle loading can
        # replace the current run. Native saves still require trusted provenance.
        data['year_state_preflight'] = copy.deepcopy(run_state)
    config.save_json_callbacks.append(save_metadata)

    def slot_load_status(slot):
        """save_contract status ('ready', 'converted', 'migrated', 'rewound', ...) or empty/damaged."""
        try:
            data = renpy.slot_json(slot)
            if not data:
                return 'empty' if not renpy.can_load(slot) else 'damaged'
            return shell_frame.year_save_status(data, catalog)
        except Exception:
            return 'damaged'

    def slot_status(slot):
        status = slot_load_status(slot)
        if status in save_contract.LOADABLE:
            return 'ready'
        return status if status in ('empty', 'damaged') else 'incompatible'

    def save_compatible(slot):
        return slot_status(slot) == 'ready'

    def safe_slot_info(slot):
        try:
            data = renpy.slot_json(slot) or {}
            if not data:
                return ''
            label = ROUTE_LABELS.get(data.get('narrative_route_key', 'saeyan'), '알 수 없는 이야기')
            return label + ' · ' + (data.get('year_date', '') or '')
        except Exception:
            return '읽을 수 없는 기록'

    def save_native(slot, quiet=False, capture=True):
        if run_state is None or gallery_replay:
            if not quiet:
                renpy.show_screen('operation_error', title="지금은 저장할 수 없어요", message="진행 중인 이야기에서 기록해 주세요. 회상은 별도 진행을 만들지 않습니다.")
            return False
        try:
            narrative_core.validate_state(run_state, catalog)
            dismiss_load_toast()
            if capture:
                renpy.take_screenshot()
            renpy.save(slot, extra_info="%s · %s" % (narrative_core.date_for(run_state, catalog), route_name()))
            if renpy.can_load(BACKUP_PREFIX + slot):
                renpy.unlink_save(BACKUP_PREFIX + slot)
            if not quiet:
                renpy.notify("기록을 저장했어요.")
            return True
        except Exception as error:
            renpy.show_screen('operation_error', title="저장하지 못했어요", message="현재 진행은 유지됩니다. 저장 공간과 권한을 확인한 뒤 다시 시도해 주세요.\n" + str(error))
            return False

    def year_continue_slot():
        newest = None
        newest_mtime = None
        newest_rank = -1
        rank = {'manual': 2, 'quick': 1, 'auto': 0}
        for group in ('manual', 'auto', 'quick'):
            for slot in reading_save_slots(group):
                if slot == shell_frame.SHELL_SLOT:
                    continue
                if slot_status(slot) != 'ready':
                    continue
                try:
                    stamp = renpy.slot_mtime(slot)
                except Exception:
                    continue
                if stamp is None:
                    continue
                slot_rank = rank[group]
                if newest_mtime is None or stamp > newest_mtime or (stamp == newest_mtime and slot_rank > newest_rank):
                    newest, newest_mtime, newest_rank = slot, stamp, slot_rank
        return newest

    def continue_year():
        slot = year_continue_slot()
        if not slot:
            renpy.show_screen('operation_error', title="이어갈 기록이 없어요", message=render_name("{cast:cast.01} 1년을 시작한 뒤 저장하면 이어서 열 수 있어요."))
            return
        load_native(slot)

    LOAD_FAILURE_TEXT = {
        'future': "더 새로운 버전의 게임에서 만든 기록입니다.",
        'incompatible': "업데이트로 옮길 수 없게 바뀐 기록입니다.",
        'damaged': "기록 내용이 손상되었습니다.",
        'empty': "비어 있는 칸입니다.",
    }

    def slot_run_id(slot):
        try:
            return ((renpy.slot_json(slot) or {}).get('year_state_preflight') or {}).get('runID')
        except Exception:
            return None

    def newest_good_slot(run_id, exclude):
        """Newest loadable save of the same run (any slot group, any mode)."""
        best, best_mtime = None, None
        try:
            groups = [reading_save_slots(group) for group in ('manual', 'auto', 'quick')]
        except NameError:  # slot menu not loaded (headless adapter tests)
            return None
        for slots in groups:
            for other in slots:
                if other in exclude or other == shell_frame.SHELL_SLOT or slot_run_id(other) != run_id:
                    continue
                if slot_status(other) != 'ready':
                    continue
                try:
                    stamp = renpy.slot_mtime(other)
                except Exception:
                    continue
                if stamp is not None and (best_mtime is None or stamp > best_mtime):
                    best, best_mtime = other, stamp
        return best

    def fail_over(failed_slot, reason, run_id=None, from_after_load=False):
        """RC27: one failure path. Open the newest good save of the same run and
        say why; originals are never written. Returns False when none exists."""
        fallback = visual_presentation.LOAD_FALLBACK
        fallback['tried'].add(failed_slot)
        run_id = run_id or slot_run_id(failed_slot)
        alternative = newest_good_slot(run_id, fallback['tried']) if run_id and len(fallback['tried']) <= 4 else None
        if alternative is None:
            visual_presentation.clear_load_fallback()
            return False
        fallback['notice'] = ("「" + safe_slot_info(failed_slot) + "」 기록은 열 수 없어 같은 회차의 가장 최근 기록(" + safe_slot_info(alternative) + ")을 열었어요.\n"
                              "이유: " + reason + "\n원본 기록은 그대로 둡니다.")
        load_native(alternative, checkpoint=not from_after_load)
        return True

    def backup_before_migration(slot, status):
        # Loading never rewrites the original slot. A converted or migrated save
        # also keeps one hidden byte copy per slot (RC26), replaced each time.
        if status == 'ready' or slot.startswith(BACKUP_PREFIX):
            return
        try:
            if renpy.can_load(BACKUP_PREFIX + slot):
                renpy.unlink_save(BACKUP_PREFIX + slot)
            renpy.copy_save(slot, BACKUP_PREFIX + slot)
        except Exception:
            pass

    def load_native(slot, checkpoint=True):
        status = slot_load_status(slot)
        if status not in save_contract.LOADABLE:
            if fail_over(slot, LOAD_FAILURE_TEXT.get(status, "기록을 열 수 없습니다.")):
                return
            renpy.show_screen('operation_error', title="기록을 불러올 수 없어요", message=LOAD_FAILURE_TEXT.get(status, "기록을 열 수 없습니다.") + " 같은 회차의 다른 정상 기록도 없습니다. 원본 슬롯은 보존됩니다. 타이틀에서 새 회차를 시작하거나 다른 기록을 선택해 주세요.")
            return
        backup_before_migration(slot, status)
        if checkpoint:
            visual_presentation.clear_load_recovery()
        if checkpoint and run_state is not None and not gallery_replay:
            try:
                narrative_core.validate_state(run_state, catalog)
                # Native interpreter checkpoint, not just a copied state dict.
                # A failed recovery checkpoint aborts loading without replacing
                # the active run. This reserved slot is outside the slot menu.
                renpy.save(visual_presentation.RECOVERY_SLOT, extra_info="불러오기 복구용 임시 기록")
                visual_presentation.LOAD_RECOVERY['armed'] = True
            except Exception as error:
                renpy.show_screen('operation_error', title="현재 진행을 보호할 수 없어 불러오지 않았어요", message="복구 기록을 저장하지 못했습니다. 현재 진행은 유지됩니다.\n" + str(error))
                return
        try:
            visual_presentation.set_pending_load(slot, renpy.slot_json(slot))
            renpy.load(slot)
        except Exception as error:
            visual_presentation.take_pending_load()
            if checkpoint:
                visual_presentation.clear_load_recovery()
            if fail_over(slot, str(error)):
                return
            renpy.show_screen('operation_error', title="불러오지 못했어요", message="원본 슬롯은 바꾸지 않았습니다. 다른 기록을 선택해 주세요.\n" + str(error))

    def year_prepare_loaded_state():
        """After native unpickling: rebind the catalog, then convert/migrate the
        loaded RunState on a copy. Nothing is applied or re-awarded here."""
        store.speaking_actor_id = None
        store.load_validation_error = ""
        # Saves made before beat audio (#47) have no last_audio_event; the
        # year_load_failed path skips the default pass, so set it here (RC2).
        store.last_audio_event = None
        pending = visual_presentation.take_pending_load()
        visual_presentation.LOAD_FALLBACK['last'] = {'slot': pending.get('slot'), 'runID': (pending.get('state') or {}).get('runID')} if pending else {}
        try:
            source = run_state
            if pending:
                # JSON copy written at save time wins over the pickled store
                # (see p2_presentation.PENDING_LOAD).
                source = pending['state']
                store.active_route_key = pending['route']
            restore_route_after_load()
            status, prepared, reason = narrative_core.prepare_load(source, catalog)
            if status not in save_contract.LOADABLE:
                raise narrative_core.RuleError(reason)
            store.run_state = copy.deepcopy(prepared)
            if status != 'ready':
                renpy.block_rollback()
            return status
        except Exception as error:
            store.load_validation_error = "기록 내용이 이 버전의 진행 구조와 맞지 않습니다. 원본 저장은 보존됩니다.\n" + str(error)
            return 'incompatible'

    def recover_failed_load(message):
        recovery = visual_presentation.LOAD_RECOVERY
        if recovery['armed'] and not recovery['recovering']:
            recovery['recovering'] = True
            recovery['message'] = message
            try:
                visual_presentation.set_pending_load(visual_presentation.RECOVERY_SLOT, renpy.slot_json(visual_presentation.RECOVERY_SLOT))
                renpy.load(visual_presentation.RECOVERY_SLOT)
            except Exception as error:
                visual_presentation.clear_load_recovery()
                return message + "\n이전 진행의 네이티브 복구도 실패했습니다: " + str(error)
        visual_presentation.clear_load_recovery()
        return message

    def unlock_ending():
        if run_state and run_state.get('endingSeen'):
            try:
                updated = narrative_core.profile_unlock(copy.deepcopy(persistent.year_profile), copy.deepcopy(run_state), catalog)
                persistent.year_profile = copy.deepcopy(updated)
                renpy.save_persistent()
            except Exception as error:
                renpy.show_screen('operation_error', title="책장 기록을 보관하지 못했어요", message="현재 회차는 남아 있습니다. 저장 공간과 권한을 확인해 주세요.\n" + str(error))

    def replay_payload(ending_id):
        return copy.deepcopy(narrative_core.get_ending_replay(ending_id, copy.deepcopy(persistent.year_profile), catalog))

    def prepare_replay_lines(event, snapshot):
        # Rendering uses only the saved ending snapshot. Current-run flags,
        # setup values, and selected cast must never leak into a memory.
        result = []
        for authored in event.get('lines', []):
            if not narrative_core.evaluate(authored.get('condition'), snapshot, catalog):
                continue
            line = copy.deepcopy(authored)
            binding = line.get('stageBinding', event.get('stageBinding'))
            if binding == 'selectedGameCastID':
                selected = snapshot['route']['chosenGameCastID']
                line['activeCastIDs'] = [selected] if selected else []
            else:
                line['activeCastIDs'] = list(line.get('activeCastIDs', event.get('activeCastIDs', [])))
            result.append(line)
        return result

    def replay_available(ending_id):
        try:
            narrative_core.get_ending_replay(ending_id, persistent.year_profile, catalog)
            return True
        except Exception:
            return False

    def set_node_visuals(node):
        store.speaking_actor_id = None
        store.active_scene = node.get('scene', 'campus_day')
        store.active_cast_ids = list(node.get('activeCastIDs', []))
        store.active_pose = node.get('pose', 'neutral')
        store.active_speaker_id = node.get('speaker', 'narrator')
        # EV36 face values per heroine on stage ({stage, emotion}). Drawing waits
        # for per-stage expression art; until then the screen keeps its two poses.
        store.active_faces = narrative_core.face_for(run_state, catalog) if run_state and not gallery_replay else {}


default run_state = None
default active_speaker = ""
default active_speaker_id = "narrator"
default active_line = ""
default active_scene = "campus_day"
default active_pose = "neutral"
default active_cast_ids = []
default active_faces = {}
default setup_name = "새내기"
default setup_mbti = "ENTJ"
default setup_profile_id = "approved.mbti"
default setup_comparison = "gte"
default command_result = None
default scene_node = None
default pending_command = None
default pending_choices = []
default pending_activities = []
default pending_candidates = {}
default gallery_replay = False
default replay_ending_id = None
default replay_record = {}
default replay_data = {}
default load_validation_error = ""
default persistent.year_profile = narrative_core.new_profile()
default persistent.year_read_line_ids = []
default persistent.text_size = 34
default persistent.high_contrast = False
default persistent.show_numeric_outcomes = False
default suppress_load_notify = False
default year_load_status = 'ready'
default last_audio_event = None
default last_cutin_event = None
define config.load_failed_label = "year_load_failed"

define story_character = Character("[active_speaker]", who_color="#25364a", callback=actor_speech_callback)

label start:
    $ active_flow = "year"
    $ shell_state = None
    $ activate_route(active_route_key)
    $ gallery_replay = False
    $ run_state = None
    $ active_cast_ids = []
    $ speaking_actor_id = None
    $ setup_profile_id = "approved.mbti"
    $ setup_comparison = "gte"
    call screen player_setup
    # Preserve fresh run data when saving before the first dialogue checkpoint.
    $ renpy.retain_after_load()
    $ run_state = copy.deepcopy(narrative_core.new_run(catalog, clean_name(setup_name), str(uuid.uuid4()), setup_mbti, profile_id=setup_profile_id, comparison=setup_comparison))
    play music "audio/quiet-pages.ogg" fadein 1.0
    show screen story_stage
    jump narrative_loop

label narrative_loop:
    while run_state['mode'] != 'ending':
        if dev_route_slice_finished():
            jump dev_lua_slice_end
        if run_state['mode'] == 'calendar':
            $ active_scene = current_entry()['scene']
            $ active_cast_ids = []
            $ pending_command = captured_command('begin')
            call screen calendar_card(pending_command)
            $ commit_captured(_return)
        elif run_state['mode'] == 'boundary':
            $ active_scene = 'campus_day'
            $ active_cast_ids = []
            $ pending_candidates = prepare_candidates()
            call screen route_candidates(pending_candidates)
            $ commit_captured(_return)
        elif run_state['mode'] == 'agenda':
            $ active_cast_ids = []
            $ pending_activities = prepare_activities()
            $ pending_command = captured_command('rest')
            call screen agenda(pending_activities, pending_command)
            $ commit_captured(_return)
        elif run_state['mode'] == 'night':
            $ active_scene = 'dorm_evening'
            $ active_cast_ids = []
            $ pending_command = captured_command('next_day')
            $ save_native('auto-night', quiet=True)
            call screen night_summary(pending_command)
            $ commit_captured(_return)
        elif run_state['mode'] == 'story':
            $ scene_node = current_node()
            if last_audio_event != narrative_core.beat_marker(scene_node):
                $ last_audio_event = narrative_core.beat_marker(scene_node)
                $ play_event_audio(run_state['cursor']['eventID'], scene_node)
                $ play_event_cutin(run_state['cursor']['eventID'], scene_node)
            $ prior_scene = active_scene
            $ set_node_visuals(scene_node)
            if prior_scene != active_scene and not persistent.reduced_motion:
                with Dissolve(.25)
            if scene_node['kind'] == 'dialogue':
                $ active_speaker = speaker_name(active_speaker_id)
                $ active_line = display_line(scene_node)
                $ pending_command = captured_command('advance')
                if scene_node['id'] not in persistent.year_read_line_ids:
                    $ renpy.config.skipping = None
                story_character "[active_line]"
                if scene_node['id'] not in persistent.year_read_line_ids:
                    $ persistent.year_read_line_ids = persistent.year_read_line_ids + [scene_node['id']]
                $ commit_captured(pending_command)
            elif scene_node['kind'] == 'choice':
                $ renpy.config.skipping = None
                $ speaking_actor_id = None
                $ active_line = display_text(scene_node['prompt'])
                $ pending_choices = prepare_choices(scene_node)
                call screen route_choice(scene_node, pending_choices)
                $ choice_commit_status = commit_captured(_return)
                if choice_commit_status == 'Committed' and change_summary():
                    $ renpy.notify(change_summary())
                    $ run_state['lastChanges'] = []
            else:
                $ pending_command = captured_command('advance')
                $ commit_captured(pending_command)
        else:
            call screen fatal_load_error("지원하지 않는 진행 상태입니다. 원본 기록은 변경하지 않습니다.")
    $ speaking_actor_id = None
    $ unlock_ending()
    $ save_native('auto-ending', quiet=True)
    call screen ending_result
    return

label replay_ending:
    $ gallery_replay = True
    $ replay_data = replay_payload(replay_ending_id)
    $ replay_record = copy.deepcopy(replay_data['record'])
    $ replay_event = copy.deepcopy(replay_data['event'])
    $ active_scene = replay_event.get('scene', 'campus_day')
    $ active_cast_ids = list(replay_event.get('activeCastIDs', []))
    $ active_pose = 'neutral'
    play music "audio/quiet-pages.ogg" fadein 1.0
    show screen story_stage
    $ replay_lines = prepare_replay_lines(replay_event, replay_record)
    while replay_lines:
        $ replay_line = replay_lines[0]
        $ replay_lines = replay_lines[1:]
        $ speaking_actor_id = None
        $ active_speaker_id = replay_line.get('speaker', 'narrator')
        $ active_speaker = speaker_name(active_speaker_id, replay_record)
        $ active_line = display_text(replay_line['text'], replay_record)
        $ active_pose = replay_line.get('pose', 'neutral')
        $ active_scene = replay_line.get('scene', replay_event.get('scene', 'campus_day'))
        $ active_cast_ids = list(replay_line.get('activeCastIDs', replay_event.get('activeCastIDs', [])))
        story_character "[active_line]"
    $ speaking_actor_id = None
    $ gallery_replay = False
    $ renpy.end_replay()
    return

label after_load:
    if active_flow == "shell":
        jump shell_after_load
    $ year_load_status = year_prepare_loaded_state()
    python:
        if isinstance(run_state, dict):
            run_state["lastChanges"] = []
    hide screen notify
    $ Hide("notify")()
    $ dismiss_load_toast()
    $ suppress_load_notify = True
    if load_validation_error:
        python:
            _last = visual_presentation.LOAD_FALLBACK.get('last') or {}
            if _last.get('slot') and _last.get('slot') != visual_presentation.RECOVERY_SLOT:
                fail_over(_last['slot'], load_validation_error, _last.get('runID'), from_after_load=True)
        $ load_validation_error = recover_failed_load(load_validation_error)
        call screen fatal_load_error(load_validation_error)
    else:
        python:
            if visual_presentation.LOAD_RECOVERY['recovering']:
                recovery_message = "기록 내용을 검증하지 못해 불러오기 전 진행으로 복구했습니다. 원본 슬롯은 바꾸지 않았습니다.\n" + visual_presentation.LOAD_RECOVERY['message']
                visual_presentation.clear_load_recovery()
                renpy.show_screen('operation_error', title="이전 진행을 복구했어요", message=recovery_message)
            else:
                visual_presentation.clear_load_recovery()
        if run_state is not None and not gallery_replay:
            jump year_resume
    return

# Ren'Py lands here when a save's script position no longer exists (the script
# changed in a patch). Stores are already restored; resume from RunState only.
label year_load_failed:
    if active_flow == "shell":
        $ renpy.full_restart()
    $ year_load_status = year_prepare_loaded_state()
    if load_validation_error or run_state is None:
        python:
            _last = visual_presentation.LOAD_FALLBACK.get('last') or {}
            if _last.get('slot'):
                fail_over(_last['slot'], load_validation_error or "진행 위치를 찾지 못했습니다.", _last.get('runID'), from_after_load=True)
        call screen fatal_load_error(load_validation_error or "기록의 진행 위치를 찾지 못했습니다. 원본 저장은 보존됩니다.")
        $ renpy.full_restart()
    jump year_resume

# Every successful year load re-enters the progression loop from RunState, so the
# screen shows the current build's text and names and captures fresh commands.
# The loop never re-applies effects: commands commit only on new player input.
label year_resume:
    python:
        while renpy.call_stack_depth():
            renpy.pop_call()
        speaking_actor_id = None
        pending_command = None
    show screen story_stage
    python:
        _notice = visual_presentation.LOAD_FALLBACK.get('notice')
        visual_presentation.clear_load_fallback()
    if _notice:
        $ renpy.show_screen('operation_error', title="다른 기록으로 열었어요", message=_notice)
    elif year_load_status == 'rewound':
        $ renpy.show_screen('operation_error', title="장면이 바뀌었어요", message="업데이트로 이 사건의 장면 구성이 바뀌어 사건의 처음부터 이어 갑니다. 이미 받은 호감·단서와 지난 선택은 그대로입니다.")
    $ year_load_status = 'ready'
    jump narrative_loop

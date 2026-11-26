init offset = -1

style default:
    font "fonts/GowunDodum-Regular.ttf"
    size 26
    color "#f5f4f7"
    language "korean-with-spaces"
style serif:
    font "fonts/GowunBatang-Regular.ttf"
style button:
    padding (22, 15)
    background Solid("#252735d9")
    hover_background Solid("#777eabe8")
    selected_background Solid("#515569f0")
    selected_hover_background Solid("#c2c4d1f0")
    insensitive_background Solid("#24263588")
style button_text:
    size 25
    color "#f5f4f7"
    hover_color "#ffffff"
    insensitive_color "#c2c4d1"
style primary_button is button:
    background Solid("#c6c9ed")
    hover_background Solid("#ececff")
style primary_button_text is button_text:
    color "#242635"
    hover_color "#242635"
style title_button is button:
    background None
    hover_background Solid("#ececff20")
    padding (17, 10)
style title_button_text is button_text:
    color "#f5f4f7"
    hover_color "#ffffff"
    outlines [(1, "#24263555", 0, 1)]
style quiet_button is button:
    background None
    hover_background Solid("#f5f4f718")
    padding (12, 7)
style scene_control_button is button:
    background None
    hover_background Solid("#7896d722")
    padding (9, 4)
style scene_control_button_text is button_text:
    size 16
    color "#5a6688"
    hover_color "#28283c"
style quiet_button_text is button_text:
    size 19
    color "#f5f4f7"
    hover_color "#ffffff"
    outlines [(1, "#24263588", 0, 1)]
style small_text:
    size 20
    color "#c2c4d1"
style input:
    size 36
    color "#f5f4f7"
style window:
    background None
style frame:
    padding (27, 25)
    background Solid("#252735d9")
style bar:
    left_bar Solid("#c6c9ed")
    right_bar Solid("#515569")
    ysize 9
    thumb Solid("#ececff")
    thumb_offset 5
style vscrollbar:
    unscrollable "hide"
    base_bar Solid("#515569")
    thumb Solid("#c2c4d1")
    xsize 10
style slider is bar
style slider_bar is bar
style slider_thumb:
    xsize 18
    ysize 25


# PR12: Campus Romance UI. Pure presentation styles; the reducer and saves stay untouched.
style p12_title_primary is button:
    background Solid("#293b51")
    hover_background Solid("#3a5672")
    selected_background Solid("#3a5672")
    insensitive_background Solid("#6e7988")
    padding (25, 15)
style p12_title_primary_text is button_text:
    size 29
    color "#fff9f0"
    hover_color "#ffffff"
style p12_title_link is button:
    background Solid("#ffffff00")
    hover_background Solid("#25394b18")
    insensitive_background Solid("#ffffff00")
    padding (16, 10)
style p12_title_link_text is button_text:
    size 23
    color "#293b51"
    hover_color "#172a3f"
    insensitive_color "#8b929a"
style scene_choice_row is button:
    background Frame("images/ui/scene-choice-row.png", 14, 14)
    hover_background Frame("images/ui/scene-choice-row-focus.png", 14, 14)
    selected_background Frame("images/ui/scene-choice-row-focus.png", 14, 14)
    insensitive_background Frame("images/ui/scene-choice-row-off.png", 14, 14)
    padding (20, 3)
style p12_soft_button is button:
    background Solid("#f7f3e8e8")
    hover_background Solid("#ffffff")
    padding (18, 11)
style p12_soft_button_text is button_text:
    size 23
    color "#233548"
    hover_color "#172333"
style p12_round_tag is frame:
    background Solid("#f6e4d5ee")
    padding (13, 6)

screen main_menu():
    tag menu
    on "show" action Function(module_review_restore)
    add "images/scenes/bright-campus-courtyard-v1.png" xysize (1600, 900)
    add Solid("#14263c45")
    add Solid("#faf5e9ef") xpos 0 ypos 0 xysize (730, 900)
    add Solid("#d6a59b") xpos 101 ypos 89 xysize (6, 49)
    add Solid("#fdfaf3") xpos 79 ypos 429 xysize (590, 2)
    $ title_actors = [actor_id for actor_id in ['actor.saeyan'] if actor_id in ACTOR_MANIFESTS]
    if title_actors:
        add AnimatedActor(title_actors[0], idle_only=True) xpos 1155 ypos 1330 xanchor .5 yanchor 1.0 zoom 1.34
    text "CAMPUS ROMANCE  /  CHAPTER 01" xpos 121 ypos 104 size 21 color "#586a7c" kerning 2
    text "두근두근" xpos 97 ypos 164 style "serif" size 67 color "#26384b"
    text "새내기" xpos 94 ypos 245 style "serif" size 111 color "#26384b"
    text display_text("{cast:cast.01|과} 함께 보내는 첫 번째 계절") substitute False xpos 105 ypos 384 size 23 color "#5f7183"
    vbox:
        xpos 104 ypos 475 spacing 11
        textbutton "이야기 시작" id "start_game" action [Function(activate_route, "saeyan"), Start()] style "p12_title_primary" xsize 510
        textbutton "이어하기" id "continue_game" action Function(continue_year) sensitive year_continue_slot() is not None style "p12_title_link" xsize 510
        textbutton "저장된 이야기" id "title_load" action ShowMenu("load") style "p12_title_link" xsize 510
        if config.developer:
            # Development/test slices only; hidden in release builds (RC30).
            textbutton "이야기 선택" id "route_selector" action Start("route_selection") style "p12_title_link" xsize 510
        hbox:
            spacing 19
            textbutton "설정" action ShowMenu("preferences") style "p12_title_link"
            textbutton "크레딧" action ShowMenu("about") style "p12_title_link"
            textbutton "종료" action Quit(confirm=True) style "p12_title_link"
    text "ESC · 마우스 · 키보드 지원" xpos 106 ypos 829 size 18 color "#718092"
    if config.developer:
        textbutton "개발 도구" id "developer_access" action ShowMenu("developer_access") style "p12_title_link" xpos 1353 ypos 18 text_size 16

screen menu_backdrop(title, subtitle="", show_back=True):
    add "images/scenes/library_day.png" xysize (1600, 900)
    add Solid("#101e30e7")
    add Solid("#d6a59b") xpos 91 ypos 61 xysize (6, 54)
    add Solid("#d6a59b65") xpos 102 ypos 160 xysize (1385, 1)
    text "DUGEUN DUGEUN · CAMPUS NOTES" xpos 105 ypos 35 size 15 color "#d9bcb2" kerning 2
    text title xpos 108 ypos 70 style "serif" size 48 color "#fff9ef"
    if subtitle:
        text subtitle xpos 110 ypos 177 xsize 1380 size 21 color "#cbd5e0"
    if show_back:
        textbutton "돌아가기" id "menu_return" action Return() style "p12_soft_button" xpos 103 ypos 816 xsize 225
    key "game_menu" action Return()

screen player_setup():
    default show_developer_options = False
    default name_value = VariableInputValue("setup_name", default=False)
    modal True
    add "images/scenes/bright-campus-courtyard-v1.png" xysize (1600, 900)
    add Solid("#13253bcf")
    frame:
        background Solid("#192b40f5")
        xpos 74 ypos 48 xsize 1452 ysize 808 padding (43, 31)
        vbox:
            spacing 17
            text "첫 번째 이야기의 시작" style "serif" size 46 color "#fff8ed"
            text "당신의 이름과 성향을 선택해 주세요. 이 설정은 이야기의 첫인상에 반영됩니다." size 22 color "#cad6e3" xsize 1365
            add Solid("#d6a59b") xysize (1365, 2)
            viewport:
                id "setup_options_scroll"
                xsize 1368 ysize 532 mousewheel True draggable True scrollbars "vertical"
                vbox:
                    spacing 20
                    hbox:
                        spacing 37
                        vbox:
                            spacing 20 xsize 510
                            text "01  이름" size 22 color "#e6b9aa"
                            text "어떤 이름으로 만날까요?" style "serif" size 32 color "#ffffff"
                            button:
                                id "name_edit"
                                action name_value.Enable()
                                xsize 495 padding (17, 13) background Solid("#ffffff19")
                                input id "player_name" value name_value length 12 exclude "{}[]\n\r" pixel_width 465 size 29 action DisableAllInputValues()
                            textbutton "입력 완료" id "name_done" action DisableAllInputValues() style "p12_soft_button" xsize 185 text_size 20
                            text "이름은 최대 12자까지 입력할 수 있습니다." size 18 color "#bccbdb" xsize 470
                            text display_text("{cast:cast.01} · 2024년 2월부터 시작되는 캠퍼스 이야기") substitute False size 19 color "#d6bcb5" xsize 495
                        vbox:
                            spacing 13 xsize 818
                            text "02  MBTI" size 22 color "#e6b9aa"
                            text "당신과 가까운 성향을 골라 주세요." style "serif" size 30 color "#ffffff"
                            grid 4 4:
                                spacing 10
                                for personality in MBTI_TYPES:
                                    textbutton personality id ("setup_mbti_" + personality) action SetVariable("setup_mbti", personality) selected setup_mbti == personality text_size 23 xsize 176 padding (18, 10)
                            text "선택한 MBTI로 첫인상이 정해지고, 이후의 관계는 함께 만들어 가요." size 19 color "#cad6e3" xsize 795
                    textbutton ("개발 검수 옵션 접기" if show_developer_options else "개발 검수 옵션 열기") id "setup_advanced" action [DisableAllInputValues(), ToggleScreenVariable("show_developer_options")] style "quiet_button" text_size 19
                    if show_developer_options:
                        frame:
                            background Solid("#0f1c2e")
                            padding (22, 17) xsize 1290
                            vbox:
                                spacing 13
                                text "개발 전용 · 일반 플레이 설정이 아닙니다" color "#e3b6a8" size 21
                                textbutton "승인 MBTI 표로 시작" id "setup_approved_mbti" action SetVariable("setup_profile_id", "approved.mbti") selected setup_profile_id == "approved.mbti" text_size 22
                                hbox:
                                    spacing 9
                                    for profile_id, amount in QA_INITIAL_PROFILES:
                                        textbutton ("검수 초기값 %d" % amount) id ("setup_" + profile_id) action [DisableAllInputValues(), SetVariable("setup_profile_id", profile_id)] selected setup_profile_id == profile_id text_size 20 xsize 370
                                hbox:
                                    spacing 15
                                    for comparison, caption in QA_COMPARISONS:
                                        textbutton caption id ("setup_comparison_" + comparison) action [DisableAllInputValues(), SetVariable("setup_comparison", comparison)] selected setup_comparison == comparison text_size 21 xsize 370
                                text (visual_presentation.initial_profile_text(catalog, profile_id=setup_profile_id, player_mbti=setup_mbti) + " · " + visual_presentation.candidate_rule_text(catalog, comparison=setup_comparison)) size 19 color "#cad6e3" xsize 1200
                    elif setup_profile_id != "approved.mbti" or setup_comparison != "gte":
                        text "개발 검수용 대체값이 선택되어 있습니다." size 20 color "#e3b6a8"
                        textbutton "기본 규칙으로 되돌리기" id "setup_restore_defaults" action [SetVariable("setup_profile_id", "approved.mbti"), SetVariable("setup_comparison", "gte")] text_size 20
            hbox:
                spacing 18
                textbutton "이야기 시작하기" id "setup_begin" action Return() style "p12_soft_button" xsize 344
                textbutton "읽기 도움말" id "setup_help" action Show("reading_help") xsize 222
                textbutton "타이틀로" action MainMenu(confirm=False) xsize 222
    key "game_menu" action MainMenu(confirm=False)

screen story_stage():
    if suppress_load_notify:
        timer 0.01 action Function(clear_suppress_load_notify)
    $ view = situational_view()
    add stage_background() xysize (1600, 900)
    for item in view['actors']:
        add AnimatedActor(item['actorID'], active_pose) xpos item['x'] ypos item['bottom'] xanchor .5 yanchor 1.0 zoom item['zoom']
    # Scene-fill mock: top-right info badge "date · weather · clock · place" from the event's sceneInfo.
    if run_state and not gallery_replay:
        frame:
            id "scene_badge"
            background Frame("images/ui/scene-badge.png", 14, 14)
            xpos 1576 xanchor 1.0 ypos 24 xminimum 536 ysize 46 padding (24, 0)
            text scene_badge_text() size 22 color "#ffffff" xalign .5 yalign .5

screen scene_controls():
    if gallery_replay:
        textbutton "회상 마치기" id "replay_exit" action EndReplay(confirm=True) style "quiet_button" xpos 1310 ypos 844
    elif run_state and not module_review_mode:
        hbox:
            xpos 1496 xanchor 1.0 ypos 832 spacing 0
            textbutton "수첩" action ShowMenu("journal") style "scene_control_button"
            textbutton "대화 기록" id "scene_history" action ShowMenu("history") style "scene_control_button"
            textbutton "저장" id "scene_save" action ShowMenu("save") style "scene_control_button"
            textbutton "불러오기" id "scene_load" action ShowMenu("load") style "scene_control_button"
            textbutton "자동" action Preference("auto-forward", "toggle") style "scene_control_button"
            textbutton "건너뛰기" action Skip() sensitive current_node() is not None and current_node().get('id') in persistent.year_read_line_ids style "scene_control_button"
            textbutton "메뉴" id "scene_menu" action ShowMenu("pause_menu") style "scene_control_button"

screen say(who, what):
    # Scene-fill mock (docs/design/scene-fill/mock/m03-b5.jpg): rounded white box,
    # blue border, blue nameplate above its top-left corner, dark text.
    frame:
        id "dialogue_box"
        background Frame("images/ui/scene-dialogue-box.png", 26, 26)
        xpos 60 ypos 690 xysize (1480, 180)
    if persistent.high_contrast:
        add Solid("#fffffff5") xpos 64 ypos 694 xysize (1472, 172)
    frame:
        id "nameplate"
        background Frame(Transform("images/ui/scene-nameplate.png", matrixcolor=TintMatrix(speaker_color(active_speaker_id))), 18, 18)
        xpos 90 ypos 650 xysize (240, 55) padding (12, 0)
        text (who or "이야기") id "who" size 30 bold True color "#ffffff" xalign .5 yalign .5 xmaximum 216
    window:
        id "window"
        background None
        xpos 110 ypos 728 xsize 1400 ysize 104 padding (0, 0)
        viewport:
            id "dialogue_text_scroll"
            xsize 1390 ysize 104 mousewheel True draggable True scrollbars "vertical" arrowkeys True
            text what id "what" size persistent.text_size xsize 1360 line_spacing 8 color "#28283c"
    text "▼" xpos 1508 ypos 836 size 18 color "#7896d7"
    use scene_controls

screen calendar_card(command):
    modal True
    add stage_background() xysize (1600, 900)
    add Solid("#242635b8")
    frame:
        xpos 130 ypos 120 xsize 1340 ysize 660 padding (48, 30)
        vbox:
            spacing 25
            text selected_route_label() size 22 color "#c6c9ed"
            text current_date() size 28 color "#ececff"
            text current_entry()['title'] style "serif" size 45 xsize 1230
            text ("오늘의 주요 이야기를 읽고, 남은 시간에 함께할 활동을 골라 보세요." if current_entry()['allowActivities'] else "오늘은 주요 이야기를 따라갑니다. 자유 활동은 없는 날입니다.") size 27 xsize 1210 line_spacing 10
            text ("함께할 사람: " + route_name()) size 25 color "#c2c4d1"
            if visual_presentation.calendar_gap_text(current_entry()):
                text visual_presentation.calendar_gap_text(current_entry()) size 23 xsize 1210 line_spacing 8 color "#c6c9ed"
            text "달력은 주요 날짜를 따라갑니다. 생략 구간의 만남·호감·단서는 자동으로 추가되지 않습니다." size 21 xsize 1210 color "#c2c4d1"
            textbutton "오늘의 이야기" id "calendar_begin" action Return(command) style "primary_button" xsize 340
    use scene_controls

screen route_choice(node, choices):
    modal True
    default choice_ready = False
    default focused_choice = None
    # Prevent the preceding advance key from accidentally selecting a new response.
    timer .22 repeat True action If(choice_ready, NullAction(), Function(p4_arm_choice))
    key "repeat_K_RETURN" action NullAction()
    key "repeat_K_KP_ENTER" action NullAction()
    key "repeat_K_SPACE" action NullAction()
    # Scene-fill choice (Founder 2026-11-26): the dialogue box grows upward (same x, width and
    # bottom edge as the say box) and the options are picked inside it; portraits stay as in dialogue.
    $ box = choice_box_layout(node, choices, persistent.text_size)
    $ asker = active_speaker_id not in (None, "narrator")
    frame:
        id "choice_box"
        background (Solid("#fffffff8") if persistent.high_contrast else Frame("images/ui/scene-dialogue-box.png", 26, 26))
        xpos 60 ypos 870 yanchor 1.0 xsize 1480 ysize box['height']
        padding (50, box['top'], 50, 10)
        vbox:
            spacing 6
            viewport:
                id "choice_scroll"
                xsize 1380 ysize box['rows'] mousewheel True draggable True arrowkeys True
                scrollbars ("vertical" if box['scroll'] else None)
                vbox:
                    spacing 4
                    for i, row in enumerate(choices):
                        if row['enabled'] and i < 9 and choice_ready:
                            key str(i + 1) action Return(row['command'])
                        button:
                            id row['option']['id']
                            action Return(row['command'])
                            sensitive row['enabled'] and choice_ready
                            style "scene_choice_row"
                            hovered SetScreenVariable("focused_choice", row['option']['id'])
                            unhovered SetScreenVariable("focused_choice", None)
                            xsize (1356 if box['scroll'] else 1380)
                            hbox:
                                spacing 18
                                text ("%d" % (i + 1)) size persistent.text_size bold True xsize 34 color ("#4a6cc9" if row['enabled'] else "#a3a9b8")
                                vbox:
                                    spacing 2
                                    text display_text(row['option']['text']) substitute False size persistent.text_size xsize (1250 if box['scroll'] else 1274) line_spacing 4 color ("#28283c" if row['enabled'] else "#8a8fa0")
                                    if not row['enabled']:
                                        text "이전 선택에 따라 지금은 고를 수 없습니다." size 18 color "#8a8fa0"
                                    if persistent.show_numeric_outcomes:
                                        for effect in row['option'].get('effects', []):
                                            if visual_presentation.effect_text(effect, catalog):
                                                text visual_presentation.effect_text(effect, catalog) size 18 color "#5a6688"
            # Key hints share the bottom line with the menu buttons (scene_controls, right side).
            text "방향키 / Tab 이동  ·  Enter 선택  ·  숫자 1–9" size 16 color "#6b7590"
    # The prompt sits where the nameplate goes, on one line just above the box.
    hbox:
        xpos 90 ypos (870 - box['height'] + 15) yanchor 1.0 spacing 10
        if asker:
            frame:
                id "choice_nameplate"
                background Frame(Transform("images/ui/scene-nameplate.png", matrixcolor=TintMatrix(speaker_color(active_speaker_id))), 18, 18)
                xysize (240, 55) padding (12, 0)
                text speaker_name(active_speaker_id) size 30 bold True color "#ffffff" xalign .5 yalign .5 xmaximum 216
        frame:
            id "choice_prompt"
            background Frame("images/ui/scene-choice-row-focus.png", 14, 14)
            ysize 55 padding (22, 0) xmaximum (1180 if asker else 1420)
            text display_text(node['prompt']) substitute False size min(persistent.text_size, 32) color "#28283c" yalign .5 layout "nobreak"
    use scene_controls

screen agenda(activities, rest_command):
    modal True
    add stage_background() xysize (1600, 900)
    add "images/ui/p4-choice-ink.png" xpos 660 ypos 0 xysize (940, 900)
    add "images/ui/p4-top-ink.png" xysize (1600, 180)
    text current_date() xpos 88 ypos 45 size 22 color "#f4f4fa"
    text "함께 채우는 시간" xpos 88 ypos 89 style "serif" size 47
    text ("오늘 활동  %d / %d" % (run_state['calendar']['activitySpent'], narrative_core.activity_budget(run_state, catalog))) xpos 860 ypos 150 size 20 color "#d0d4ef"
    viewport:
        id "agenda_scroll"
        xpos 860 ypos 206 xsize 650 ysize 523 mousewheel True draggable True scrollbars "vertical" arrowkeys True
        vbox:
            spacing 14
            for row in activities:
                button:
                    id row['event']['id']
                    action Return(row['command']) style "p4_choice" xsize 620
                    vbox:
                        spacing 8
                        text row['event']['title'] size 28 xsize 572
                        text ("자유 활동 · 시간 %d회" % row['event'].get('activityCost', 1)) size 18 color "#c7cbed"
            textbutton "혼자 쉬기 · 시간 1회" id "agenda_rest" action Return(rest_command) style "p4_choice" xsize 620 text_size 26
    textbutton "현재 가능한 다음 단계" id "open_guidance" action Show("development_guidance", snapshot=copy.deepcopy(run_state)) xpos 860 ypos 751 style "quiet_button" text_size 20
    use scene_controls


screen night_summary(command):
    modal True
    add "images/scenes/dorm_evening_mvp_v1.png" xysize (1600, 900)
    add Solid("#242635bf")
    frame:
        xpos 120 ypos 125 xsize 1360 ysize 635 padding (42, 30)
        vbox:
            spacing 22
            text "하루를 접으며" style "serif" size 49
            text current_date() size 26 color "#c6c9ed"
            for row in visual_presentation.eye_rows(run_state, catalog):
                if row['visible']:
                    vbox:
                        spacing 4
                        hbox:
                            spacing 30
                            text ("%s 호감  %d / 100" % (row['name'], row['affection'])) size 28 xsize 420
                            bar value row['affection'] range 100 xsize 700 yalign .5
                        # one line for stage + MBTI so three heroines fit the frame (followups 2026-11-26)
                        text (visual_presentation.eye_stage_text(row['affectionStage']) + "   ·   MBTI " + (row['mbti'] or "미정")) size 20 color "#c6c9ed"
                        if row['capped']:
                            text "지금은 시간이 더 필요해 보인다" size 20 color "#c6c9ed"
                else:
                    vbox:
                        spacing 4
                        text row['name'] size 28
                        text visual_presentation.eye_lock_text(row['lockReason']) size 20 color "#c6c9ed"
            text ("나인기 유대 %d  ·  기억의 단서 %d" % (run_state['buddy']['bond'], len(run_state['mystery']['clues']))) size 26
            text "오늘의 기록은 자동 저장됩니다. 수첩에서 달력과 선택한 관계를 확인할 수 있어요." size 23 xsize 1250 line_spacing 9 color "#c2c4d1"
            hbox:
                spacing 20
                textbutton "다음 날로" id "night_next" action Return(command) style "primary_button" xsize 300
                textbutton "수첩 펼치기" action ShowMenu("journal")
                textbutton "직접 저장" action ShowMenu("save")
    use scene_controls

screen route_candidates(candidates):
    modal True
    add "images/scenes/bright-campus-courtyard-v1.png" xysize (1600, 900)
    add Solid("#242635dc")
    text "함께할 사람을 선택하는 날" xpos 100 ypos 47 style "serif" size 46
    text (visual_presentation.candidate_rule_text(catalog, run_state) + "은 이번 회차의 비교값입니다. 승인된 정식 기준은 10월 호감 80 이상입니다.") xpos 104 ypos 117 xsize 1390 size 22 color "#c6c9ed"
    if not candidates['eligible']:
        text "아직 약속을 나눌 수 있는 후보가 없습니다." xpos 105 ypos 176 size 29
    elif len(candidates['eligible']) == 1:
        text "한 사람이 기다리고 있어요. 직접 선택하기 전에는 루트가 정해지지 않습니다." xpos 105 ypos 176 size 27
    else:
        text "여러 사람이 기다리고 있어요. 한 사람을 고르거나 이번에는 선택하지 않을 수 있어요." xpos 105 ypos 176 size 26
    viewport:
        xpos 100 ypos 242 xsize 1400 ysize 470 mousewheel True draggable True scrollbars "vertical"
        vbox:
            spacing 17
            for candidate in candidates['eligible']:
                frame:
                    xsize 1350 padding (24, 19)
                    hbox:
                        spacing 25
                        vbox:
                            spacing 9 xsize 550
                            text candidate['name'] style "serif" size 37
                            text ("호감 %d / 100 · 선택 가능" % run_state['relationships'][candidate['gameCastID']]['affection']) size 24 color "#c6c9ed"
                        textbutton "자세히 보기" id ("detail_" + candidate['gameCastID']) action Show("candidate_details", candidate=candidate) xsize 250 yalign .5
                        textbutton "이 사람과 함께한다" id ("lock_" + candidate['gameCastID']) action Return(candidate['command']) style "primary_button" xsize 425 yalign .5
            for candidate in candidates['unavailable']:
                frame:
                    xsize 1350 padding (24, 18)
                    hbox:
                        spacing 25
                        vbox:
                            xsize 940 spacing 8
                            text (candidate['name'] + " · 아직 선택할 수 없음") size 27 color "#c2c4d1"
                            text visual_presentation.candidate_reason(candidate.get('reasonCode')) size 22 color "#c2c4d1"
                        textbutton "자세히 보기" id ("detail_" + candidate['gameCastID']) action Show("candidate_details", candidate=candidate) xsize 310 yalign .5
    textbutton "이번에는 누구도 선택하지 않는다" id "decline_route" action Return(candidates['declineCommand']) xpos 104 ypos 745 xsize 730 text_size 27
    text "이 선택은 직접 확정할 때만 진행에 반영됩니다." xpos 865 ypos 770 xsize 630 size 21 color "#c2c4d1"
    use scene_controls

screen candidate_details(candidate):
    modal True
    zorder 250
    add Solid("#242635e8")
    $ cast = catalog['casts'][candidate['gameCastID']]
    $ snapshot = candidate['snapshot']
    $ actor_id = cast.get('actorID')
    $ eye = narrative_core.casanova_eye(snapshot, catalog, candidate['gameCastID'])
    if actor_id:
        add AnimatedActor(actor_id, idle_only=True) xpos 360 ypos 1030 xanchor .5 yanchor 1.0
    frame:
        xpos 675 ypos 135 xsize 790 ysize 610 padding (40, 32)
        vbox:
            spacing 25
            text cast['name'] style "serif" size 52
            text ("배역 %s · 원본 %s" % (cast['gameCastID'], cast['canonicalMemberID'])) size 22 color "#c6c9ed"
            if eye['visible']:
                vbox:
                    spacing 6
                    text ("호감 %d / 100" % eye['affection']) size 30
                    bar value eye['affection'] range 100 xsize 700
                    text visual_presentation.eye_stage_text(eye['affectionStage']) size 22 color "#c6c9ed"
                text ("MBTI (카사노바의 눈): " + (eye['mbti'] or "미정")) size 25
            else:
                text visual_presentation.eye_lock_text(eye['lockReason']) size 25
            text "인물 확인 화면입니다. 돌아가도 호감, 날짜, 후보 자격이나 선택은 바뀌지 않습니다." size 26 xsize 705 line_spacing 10
            if actor_id and actor_status(actor_id):
                text actor_status(actor_id) size 20 xsize 705 color "#c6c9ed"
            textbutton "선택하지 않고 돌아가기" id "candidate_cancel" action Hide("candidate_details") style "primary_button" xsize 700
    key "game_menu" action Hide("candidate_details")

screen ending_result():
    modal True
    add stage_background() xysize (1600, 900)
    add Solid("#102036e9")
    add Solid("#d9ac9c") xpos 105 ypos 138 xysize (5, 83)
    $ ending = ending_definition()
    vbox:
        xpos 142 ypos 151 spacing 28
        text "OUR STORY  /  한 해의 끝" size 20 color "#e0b5a7" kerning 2
        text ending_title(ending, qa_mark=False) style "serif" size 61 xsize 1260 color "#fff9ee"
        text "우리가 나누었던 말과 선택이 이 결말에 닿았습니다." size 28 xsize 1260 color "#d8e0e9" line_spacing 10
        add Solid("#e0b5a778") xysize (1250, 1)
        text "이야기를 다시 시작하면 다른 만남과 선택이 기다리고 있습니다." size 25 color "#c7d2df" xsize 1240
        hbox:
            spacing 21
            textbutton "타이틀로 돌아가기" action MainMenu(confirm=False) style "p12_soft_button" xsize 340
            textbutton "다시 시작" action Start() xsize 250
            textbutton "기록 저장" action ShowMenu("save") xsize 250
    key "game_menu" action ShowMenu("pause_menu")

screen pause_menu():
    tag menu
    use menu_backdrop("잠시 쉬어 가기", "언제든 지금까지의 이야기로 돌아올 수 있습니다.", show_back=False)
    vbox:
        xpos 427 ypos 229 spacing 13
        textbutton "이야기로 돌아가기" action Return() style "p12_soft_button" xsize 747
        hbox:
            spacing 18
            textbutton "기록 저장" action ShowMenu("save") xsize 364
            textbutton "기록 불러오기" action ShowMenu("load") xsize 364
        hbox:
            spacing 18
            textbutton "나의 수첩" action ShowMenu("journal") xsize 364
            textbutton "대화 기록" action ShowMenu("history") xsize 364
        textbutton "환경 설정" id "pause_preferences" action ShowMenu("preferences") xsize 747
        textbutton "읽기 도움말" id "pause_help" action Show("reading_help") xsize 747
        hbox:
            spacing 18
            textbutton "타이틀로" action MainMenu(confirm=True) xsize 364
            textbutton "게임 종료" action Quit(confirm=True) xsize 364

screen save():
    tag menu
    use file_slots("기록 저장", True)

screen load():
    tag menu
    use file_slots("기록 불러오기", False)

screen file_slots(title, saving):
    default slot_group = 'manual'
    use menu_backdrop(title, "앱 " + config.version + " · 이야기별 진행 기록입니다. 신뢰하는 출처의 기록만 열어 주세요.")
    hbox:
        xpos 100 ypos 180 spacing 18
        textbutton "직접 남긴 기록" id "slots_manual" action SetLocalVariable("slot_group", "manual") selected slot_group == 'manual'
        textbutton "자동 기록" id "slots_auto" action SetLocalVariable("slot_group", "auto") selected slot_group == 'auto'
        textbutton "빠른 기록" id "slots_quick" action SetLocalVariable("slot_group", "quick") selected slot_group == 'quick'
    $ visible_slots = reading_save_slots(slot_group)
    grid 3 2:
        xpos 100 ypos 258 spacing 20
        for slot in visible_slots:
            $ status = slot_status(slot)
            frame:
                xsize 450 ysize 249 padding (18, 12)
                vbox:
                    spacing 7
                    text ({"auto-night": "하루의 끝 · 자동", "auto-ending": render_name("{cast:cast.01} 결과 · 자동"), "auto-lua-complete": "개발용 · 루아 슬라이스 완료 · 자동"}.get(slot, ("기록 " + slot.split('-')[-1]) if slot.startswith('manual') else "빠른 기록 " + slot[-1])) size 24 color "#c6c9ed"
                    text safe_slot_info(slot) size 21 xsize 405
                    if reading_save_timestamp(slot):
                        text reading_save_timestamp(slot) size 17 color "#c2c4d1"
                    text ({'ready': '이 버전에서 이어갈 수 있어요', 'empty': '비어 있는 기록', 'damaged': '기록을 읽지 못했어요', 'incompatible': '다른 버전의 기록'}.get(status)) size 18 color "#c2c4d1"
                    if saving:
                        textbutton "여기에 저장" id ("save_" + slot) action (Confirm("이전 기록을 새 기록으로 바꿀까요?", Function(save_native, slot, capture=False)) if status != 'empty' else Function(save_native, slot, capture=False)) sensitive run_state is not None and not gallery_replay and not slot.startswith('auto') text_size 21 xsize 403 padding (10, 8)
                    elif status == 'ready':
                        textbutton "이 기록에서 계속" id ("load_" + slot) action Confirm("이 기록을 불러올까요?\n저장하지 않은 현재 진행은 바뀝니다.", Function(load_native, slot)) text_size 21 xsize 403 padding (10, 8)
                    elif status != 'empty':
                        textbutton "불러오기 문제 확인" id ("load_" + slot) action Function(load_native, slot) text_size 21 xsize 403 padding (10, 8)
        for unused in range(6 - len(visible_slots)):
            null width 450 height 249

screen history():
    tag menu
    default history_adjustment = ui.adjustment()
    use menu_backdrop("지나온 문장들", "대화와 선택을 다시 읽습니다. 표시만으로 진행이나 보상이 바뀌지 않습니다.")
    textbutton "가장 최근 문장" id "history_latest" action Function(history_jump_latest, history_adjustment) xpos 1110 ypos 168 xsize 350 text_size 23
    viewport:
        id "history_scroll"
        xpos 100 ypos 245 xsize 1400 ysize 535 draggable True mousewheel True arrowkeys True pagekeys True scrollbars "vertical" yadjustment history_adjustment yinitial 1.0
        vbox:
            spacing 17
            if run_state:
                for entry in run_state['transcript']:
                    $ history_is_choice = entry.get('id') in catalog['choiceIDs']
                    frame:
                        xsize 1350 padding (25, 18)
                        background Solid('#41445bee' if history_is_choice else '#252735d9')
                        vbox:
                            spacing 9
                            text ('나의 선택' if history_is_choice else speaker_name(entry.get('speaker', 'narrator'))) style "serif" size 24 color "#c6c9ed"
                            text display_text(visual_presentation.current_text(entry, catalog)) substitute False style "serif" size persistent.text_size xsize 1280 line_spacing 9
            else:
                text "아직 남긴 문장이 없습니다." size 28

screen journal():
    tag menu
    use menu_backdrop("나의 수첩", "배역별 관계와 공통 기록을 따로 확인합니다.")
    if run_state:
        hbox:
            xpos 100 ypos 200 spacing 26
            frame:
                xsize 620 ysize 575 padding (28, 25)
                viewport:
                    ysize 525 mousewheel True draggable True scrollbars "vertical"
                    vbox:
                        spacing 20
                        for row in visual_presentation.eye_rows(run_state, catalog):
                            text row['name'] style "serif" size 35
                            if row['visible']:
                                text ("호감 %d / 100" % row['affection']) size 27 color "#c6c9ed"
                                bar value row['affection'] range 100 xsize 530
                                text (visual_presentation.eye_stage_text(row['affectionStage']) + "   ·   MBTI " + (row['mbti'] or "미정")) size 20 color "#c6c9ed"
                            else:
                                text visual_presentation.eye_lock_text(row['lockReason']) size 20 color "#c6c9ed"
                        text ("함께할 사람: " + route_name()) size 25 xsize 540 color "#c6c9ed"
                        text ("나인기 유대 %d / 100" % run_state['buddy']['bond']) size 26
                        text ("기억의 단서 %d개" % len(run_state['mystery']['clues'])) size 25
                        text ("이번 회차: " + visual_presentation.candidate_rule_text(catalog, run_state) + ". 기본 설정에서는 MBTI 표로 초기 호감을 정하며, 이후 선택과 함께 쌓은 경험에 따라 관계가 달라집니다.") size 22 xsize 525 line_spacing 8 color "#c2c4d1"
            frame:
                xsize 745 ysize 575 padding (28, 25)
                viewport:
                    ysize 525 mousewheel True draggable True scrollbars "vertical"
                    vbox:
                        spacing 19
                        text "현재 가능한 다음 단계" size 30 color "#c6c9ed"
                        for guidance_line in narrative_core.guidance(run_state, catalog):
                            text guidance_line size 23 xsize 665 line_spacing 8
                        text "연간 주요 일정" size 32 color "#c6c9ed"
                        for entry_id, entry in catalog['calendar'].items():
                            text (entry['date'] + " · " + entry['title'] + ("  ← 오늘" if entry_id == run_state['calendar']['entryID'] else "")) size 25 color ("#ececff" if entry_id == run_state['calendar']['entryID'] else "#c2c4d1") xsize 665 line_spacing 8
                        text "모은 단서" size 30 color "#c6c9ed"
                        if run_state['mystery']['clues']:
                            for clue in run_state['mystery']['clues']:
                                text ("기억의 조각 · " + str(clue)) size 23 xsize 660
                        else:
                            text "아직 기록된 단서가 없습니다." size 23
                        text "수첩은 지금 회차의 호감과 단서를 보여 줍니다. 대화창에는 그 숫자를 붙이지 않습니다." size 22 xsize 660 line_spacing 8 color "#c2c4d1"
    else:
        text "새로운 이야기를 시작하면 수첩이 채워집니다." xpos 104 ypos 230 size 29

screen preferences():
    tag menu
    use menu_backdrop("설정", "편한 속도와 편한 빛으로 읽으세요.")
    hbox:
        xpos 105 ypos 202 spacing 65
        vbox:
            spacing 17
            text "읽기" style "serif" size 35 color "#c6c9ed"
            text ("글자 속도 · " + reading_speed_caption()) size 26
            bar value Preference("text speed") xsize 600
            text ("자동 진행 · " + reading_wait_caption()) size 24
            bar value Preference("auto-forward time") xsize 600
            textbutton "현재 속도로 미리 읽기" id "reading_preview_open" action Show("reading_preview") text_size 23
            text "글자 크기" size 26
            hbox:
                spacing 10
                for size, caption in [(28, "보통"), (34, "크게"), (38, "더 크게")]:
                    textbutton caption id ("font_" + str(size)) action SetField(persistent, "text_size", size) selected persistent.text_size == size
            text "음악" size 26
            bar value Preference("music volume") xsize 600
            textbutton "음악 음소거" action Preference("music mute", "toggle")
        vbox:
            spacing 17
            text "화면 · 접근성" style "serif" size 35 color "#c6c9ed"
            hbox:
                spacing 15
                textbutton "창 모드" action Preference("display", "window")
                textbutton "전체 화면" action Preference("display", "fullscreen")
            textbutton ("움직임 줄이기: 켜짐" if persistent.reduced_motion else "움직임 줄이기: 꺼짐") id "setting_reduced_motion" action ToggleField(persistent, "reduced_motion") xsize 620
            textbutton ("대화 배경 진하게: 켜짐" if persistent.high_contrast else "대화 배경 진하게: 꺼짐") id "setting_high_contrast" action ToggleField(persistent, "high_contrast") xsize 620
            textbutton ("선택 수치 미리보기: 켜짐" if persistent.show_numeric_outcomes else "선택 수치 미리보기: 꺼짐") id "setting_numeric_outcomes" action ToggleField(persistent, "show_numeric_outcomes") xsize 620
            text "방향키 · Tab: 항목 이동  /  Enter: 선택\n숫자 1–9: 표시된 순서의 선택지 선택\nSpace: 대화 진행  /  Esc · 우클릭: 메뉴\nPageUp · 휠 위: 네이티브 되돌리기\nH: 대화창 숨기기  /  F: 전체 화면" size 23 line_spacing 10 color "#c2c4d1" xsize 620
            text "설정은 회차와 따로 보관됩니다." size 21 color "#c2c4d1"

screen gallery():
    tag menu
    use menu_backdrop("개발 QA 기록의 책장", "회상은 별도 화면입니다. 현재 회차의 진행, 보상, 관계나 책장 해금을 바꾸지 않습니다.")
    viewport:
        xpos 100 ypos 194 xsize 1400 ysize 585 mousewheel True draggable True scrollbars "vertical"
        vbox:
            spacing 16
            if active_route_key == 'lua':
                text display_text('루아 개발 슬라이스는 정식 엔딩 기록을 만들지 않습니다. {cast:cast.01}의 기록은 {cast:cast.01} 이야기를 선택한 뒤 확인할 수 있어요.') substitute False size 27 xsize 1280
            elif not persistent.year_profile.get('records'):
                text "아직 보관한 개발 QA 결과가 없습니다." size 29
            for ending_id, record in persistent.year_profile.get('records', {}).items():
                if active_route_key == 'saeyan' and ending_id in catalog['endings']:
                    button:
                        id ("replay_" + ending_id)
                        xsize 1350 padding (27, 22)
                        sensitive replay_available(ending_id)
                        action Replay('replay_ending', scope={'replay_ending_id': ending_id}, locked=False)
                        vbox:
                            spacing 9
                            text ending_title(catalog['endings'][ending_id]) size 31
                            text ("연간 개발 QA 기록 · " + ending_id + (" · 회상하기" if replay_available(ending_id) else " · 현재 버전에서 읽을 수 없는 회상")) size 22 color "#c2c4d1"
    text "정식 엔딩 해금과 분리된 연간 DEVELOPMENT QA 프로필입니다." xpos 350 ypos 829 size 21 color "#c6c9ed"

screen development_guidance(snapshot):
    modal True
    zorder 250
    add Solid("#242635e8")
    frame:
        xalign .5 yalign .5 xsize 1270 ysize 660 padding (36, 30)
        vbox:
            spacing 23
            text "현재 가능한 다음 단계" style "serif" size 39
            text (current_date(snapshot) + " · 조회 시점의 기록") size 23 color "#c6c9ed"
            viewport:
                xsize 1180 ysize 405 mousewheel True draggable True scrollbars "vertical"
                vbox:
                    spacing 19
                    for guidance_line in narrative_core.guidance(snapshot, catalog):
                        text guidance_line size 26 xsize 1130 line_spacing 10
            textbutton "돌아가기" id "guidance_close" action Hide("development_guidance") style "primary_button" xsize 340
    key "game_menu" action Hide("development_guidance")

screen about():
    tag menu
    use menu_backdrop("범위 · 제작", render_name("두근두근 새내기 · {cast:cast.01} 한 해의 이야기"))
    viewport:
        xpos 105 ypos 192 xsize 1390 ysize 588 draggable True mousewheel True scrollbars "vertical"
        vbox:
            spacing 21
            text "지금 확인하는 것" style "serif" size 35 color "#c6c9ed"
            text render_name("2024년 2월 23일부터 2025년 2월 14일까지의 주요 일정을 따라 {cast:cast.01} 한 루트의 연간 초안을 플레이합니다. 10월 25일 시험 완료 뒤 후보를 직접 확인하고, 1월 17일 마지막 활동일 뒤 2월 14일 종장으로 이어집니다. 자격 미달이나 선택 거절은 공통 조기 종료로 이어질 수 있습니다.") size 26 xsize 1325 line_spacing 10
            text "미확정 규칙과 QA 선택" style "serif" size 35 color "#c6c9ed"
            text "승인된 판정은 MBTI 행=플레이어·열=상대, 10월 호감 80 이상, B 히든 조건(호감 100·유대 100·정체 미발각)입니다. 초기값과 비교 연산의 대체 입력은 개발 검수용으로 구분합니다. 규칙 승인은 대본·자산 권리·운영체제 검증·Steam 출시 승인을 대신하지 않습니다." size 26 xsize 1325 line_spacing 10
            text "배역과 자산" style "serif" size 35 color "#c6c9ed"
            text ("새얀은 cast.01 / M01로 연결되며 기존에 검토된 새얀 스프라이트만 사용합니다. 나인기는 초상 없이 대사로 표시하고, 낯선 목소리도 새얀 그림이나 입 모양으로 대신 표현하지 않습니다. " + reading_lua_scope() + " 이 후보는 최종 인물 디자인이나 전체 배역 완성을 뜻하지 않습니다.") size 26 xsize 1325 line_spacing 10
            text "기록과 취소" style "serif" size 35 color "#c6c9ed"
            text "수동·자동 저장, 네이티브 되돌리기와 불러오기 검증 경로를 유지합니다. 메뉴와 인물 확인은 진행을 바꾸지 않습니다. 회상은 저장된 별도 스냅샷의 조건과 선택 인물을 사용합니다. 이 후보의 저장 폴더·QA 프로필은 Phase1·2와 분리되어 있으며 이전 기록을 변환하지 않습니다." size 26 xsize 1325 line_spacing 10
            text "완료를 뜻하지 않는 것" style "serif" size 35 color "#c6c9ed"
            text "이것은 비공개 개발 후보입니다. 정식 여섯 엔딩 완성, 모든 배역의 플레이 루트, 신규 자산·음성, 목표 기기 최종 검증이나 Steam 출시·제출·외부 공개 완료를 뜻하지 않습니다. 원본 연간 초안의 제작 상태와 미확정 결정은 별도로 유지합니다." size 26 xsize 1325 line_spacing 10
            text "기획·원본 창작 캐릭터: 사용자 제공 프로젝트\n연간 대사: 비공개 개발용 각색 초안\n인물·배경: 기존 승인 방향의 AI 생성 원본 및 파생 스프라이트\n음악: 프로젝트용 절차적 창작 연주\n엔진: Ren’Py 8.5.3\n글꼴: 고운바탕(대사) / 고운돋움(조작), SIL OFL 1.1" size 24 xsize 1325 line_spacing 9 color "#c2c4d1"

screen developer_access():
    tag menu
    use menu_backdrop("개발 검수", "받은 사람 입구가 아닙니다. 본편은 타이틀의 새얀 1년입니다.")
    vbox:
        xpos 110 ypos 210 spacing 14
        textbutton "서사 모듈 검토 · 개발용" id "module_review_start" action Start("module_review") xsize 980
        textbutton "개발 QA 기록의 책장" id "developer_gallery" action ShowMenu("gallery") xsize 980
        textbutton "자리표시 껍데기 입구" id "developer_shell_entry" action Start("shell_entry") xsize 980

screen confirm(message, yes_action, no_action):
    modal True
    zorder 300
    add Solid("#242635db")
    frame:
        xalign .5 yalign .5 xsize 950 padding (42, 38)
        vbox:
            spacing 30
            text message size 31 xsize 860 line_spacing 9
            hbox:
                spacing 25
                textbutton "확인" id "confirm_yes" action yes_action style "primary_button" xsize 250
                textbutton "취소" id "confirm_no" action no_action xsize 250
    key "game_menu" action no_action

screen operation_error(title, message):
    modal True
    zorder 350
    add Solid("#242635e6")
    frame:
        xalign .5 yalign .5 xsize 1160 padding (38, 32)
        vbox:
            spacing 25
            text title style "serif" size 40 color "#ececff"
            text message size 25 xsize 1070 line_spacing 9
            textbutton "진행으로 돌아가기" id "error_return" action Hide('operation_error') style "primary_button" xsize 430
    key "game_menu" action Hide('operation_error')

screen fatal_load_error(message):
    modal True
    zorder 350
    add Solid("#242635f9")
    frame:
        xalign .5 yalign .5 xsize 1160 padding (38, 32)
        vbox:
            spacing 26
            text "기록 내용을 확인할 수 없어요" style "serif" size 39 color "#ececff"
            text message size 25 xsize 1070 line_spacing 9
            hbox:
                spacing 22
                textbutton "다른 기록 보기" action ShowMenu('load') xsize 370
                textbutton "타이틀로 돌아가기" action MainMenu(confirm=False) style "primary_button" xsize 500

screen notify(message):
    zorder 400
    frame:
        xalign .5 ypos 30 xmaximum 1480 background Solid("#242635f2") padding (25, 15)
        text message size 24 color "#ececff"
    timer 3.5 action Hide("notify")

init python:
    config.game_menu_action = ShowMenu("pause_menu")

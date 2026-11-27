init offset = -1

# UI cleanup (2026-11-27): one design system for every player screen, taken from the
# scene-fill dialogue box (#29, docs/design/scene-fill/mock/m03-b5.jpg). Colours, radius
# and borders come only from these tokens; screens never pick their own panel colours.
init -2 python:
    UI_INK = "#28283c"        # body text on white panels
    UI_SUB = "#5a6688"        # secondary text, captions
    UI_MUTED = "#8a8fa0"      # disabled text
    UI_ACCENT = "#4a6cc9"     # numbers, selected tab, "today"
    UI_LINE = "#7896d7"       # blue border / nameplate blue
    UI_TRACK = "#dfe5f4"      # empty part of bars and scrollbars
    UI_VEIL = "#f4f6fcb8"     # light veil over a menu background
    UI_DIM = "#f4f6fcd9"      # light veil behind a dialog
    UI_PANEL = Frame("images/ui/scene-dialogue-box.png", 26, 26)        # white translucent, blue border
    UI_ROW = Frame("images/ui/scene-choice-row.png", 14, 14)            # list row / button
    UI_ROW_FOCUS = Frame("images/ui/scene-choice-row-focus.png", 14, 14)
    UI_ROW_OFF = Frame("images/ui/scene-choice-row-off.png", 14, 14)
    # The nameplate image is white; it is tinted like the say-screen nameplate (default speaker blue).
    UI_PLATE = Frame(Transform("images/ui/scene-nameplate.png", matrixcolor=TintMatrix(UI_LINE)), 18, 18)          # primary action, menu title
    UI_PLATE_HOVER = Frame(Transform("images/ui/scene-nameplate.png", matrixcolor=TintMatrix(UI_ACCENT)), 18, 18)
    UI_BADGE = Frame("images/ui/scene-badge.png", 14, 14)               # black info badge, toasts

    def ui_message(message):
        # Players read the human sentence; exception text after the first line is for developers.
        return message if config.developer else message.split("\n", 1)[0]

    def current_date_label(entry):
        day = datetime.date.fromisoformat(entry['date'])
        return "%d월 %d일 %s요일" % (day.month, day.day, "월화수목금토일"[day.weekday()])

    def calendar_title(entry):
        # Calendar titles in the content are still placeholders ("<date> · 연간 개발 검증").
        # Players see no placeholder: the date prefix and the placeholder phrase are dropped.
        title = entry.get('title', '')
        prefix = entry.get('date', '') + " · "
        if title.startswith(prefix):
            title = title[len(prefix):]
        return "" if title in ("연간 개발 검증", entry.get('date', '')) else title

    def player_ending_title(ending):
        cast_id = ending.get('gameCastID')
        name = catalog['casts'].get(cast_id, {}).get('name')
        kind = {'happy': '행복한 결말', 'hidden': '숨겨진 결말', 'bad': '엇갈린 결말', 'quick': '짧은 결말'}.get(ending.get('kind'), '이른 작별')
        return (name + " · " + kind) if name else kind

style default:
    font "fonts/GowunDodum-Regular.ttf"
    size 26
    color UI_INK
    language "korean-with-spaces"
style serif:
    font "fonts/GowunBatang-Regular.ttf"
style button:
    padding (22, 13)
    background UI_ROW
    hover_background UI_ROW_FOCUS
    selected_background UI_ROW_FOCUS
    selected_hover_background UI_ROW_FOCUS
    insensitive_background UI_ROW_OFF
style button_text:
    size 25
    color UI_INK
    hover_color UI_ACCENT
    selected_color UI_ACCENT
    insensitive_color UI_MUTED
style primary_button is button:
    background UI_PLATE
    hover_background UI_PLATE_HOVER
    selected_background UI_PLATE_HOVER
    selected_hover_background UI_PLATE_HOVER
    insensitive_background UI_ROW_OFF
style primary_button_text is button_text:
    color "#ffffff"
    hover_color "#ffffff"
    selected_color "#ffffff"
    bold True
style title_button is button:
    background None
    hover_background UI_ROW_FOCUS
    padding (17, 10)
style title_button_text is button_text:
    color UI_INK
    hover_color UI_ACCENT
style quiet_button is button:
    background None
    hover_background UI_ROW_FOCUS
    selected_background None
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
    color UI_SUB
    hover_color UI_ACCENT
style small_text:
    size 20
    color UI_SUB
style input:
    size 36
    color UI_INK
style window:
    background None
style frame:
    padding (30, 26)
    background UI_PANEL
style bar:
    left_bar Solid(UI_ACCENT)
    right_bar Solid(UI_TRACK)
    ysize 9
    thumb None
style vscrollbar:
    unscrollable "hide"
    base_bar Solid(UI_TRACK)
    thumb Solid(UI_LINE)
    xsize 10
style slider is bar:
    left_bar Solid(UI_ACCENT)
    right_bar Solid(UI_TRACK)
    thumb Solid(UI_LINE)
    thumb_offset 5
style slider_bar is bar
style slider_thumb:
    xsize 18
    ysize 25


# Older style names kept for screens that still use them (shell and dev screens);
# they now point at the same tokens.
style p12_title_primary is primary_button:
    padding (25, 15)
style p12_title_primary_text is primary_button_text:
    size 29
style p12_title_link is button:
    background None
    hover_background UI_ROW_FOCUS
    insensitive_background None
    padding (16, 10)
style p12_title_link_text is button_text:
    size 23
    color UI_INK
    hover_color UI_ACCENT
    insensitive_color UI_MUTED
style scene_choice_row is button:
    background Frame("images/ui/scene-choice-row.png", 14, 14)
    hover_background Frame("images/ui/scene-choice-row-focus.png", 14, 14)
    selected_background Frame("images/ui/scene-choice-row-focus.png", 14, 14)
    insensitive_background Frame("images/ui/scene-choice-row-off.png", 14, 14)
    padding (20, 3)
style p12_soft_button is primary_button:
    padding (18, 11)
style p12_soft_button_text is primary_button_text:
    size 23
style p12_round_tag is frame:
    background UI_ROW
    padding (13, 6)

screen main_menu():
    tag menu
    on "show" action Function(module_review_restore)
    add "images/scenes/bright-campus-courtyard-v1.png" xysize (1600, 900)
    add UI_PANEL xpos 56 ypos 52 xysize (668, 796)
    $ title_actors = [actor_id for actor_id in ['actor.saeyan'] if actor_id in ACTOR_MANIFESTS]
    if title_actors:
        add AnimatedActor(title_actors[0], idle_only=True) xpos 1155 ypos 1330 xanchor .5 yanchor 1.0 zoom 1.34
    add Solid(UI_LINE) xpos 101 ypos 99 xysize (5, 38)
    text "CAMPUS ROMANCE" xpos 121 ypos 104 size 21 color UI_LINE kerning 2
    text "두근두근" xpos 97 ypos 164 style "serif" size 67 color UI_INK
    text "새내기" xpos 94 ypos 245 style "serif" size 111 color UI_INK
    text display_text("{cast:cast.01|과} 함께 보내는 첫 번째 계절") substitute False xpos 105 ypos 384 size 23 color UI_SUB
    add Solid(UI_TRACK) xpos 101 ypos 432 xysize (578, 2)
    vbox:
        xpos 101 ypos 470 spacing 10
        textbutton "이야기 시작" id "start_game" action [Function(activate_route, "saeyan"), Start()] style "p12_title_primary" xsize 578
        textbutton "이어하기" id "continue_game" action Function(continue_year) sensitive year_continue_slot() is not None style "p12_title_link" xsize 578
        textbutton "저장된 이야기" id "title_load" action ShowMenu("load") style "p12_title_link" xsize 578
        if config.developer:
            # Development/test slices only; hidden in release builds (RC30).
            textbutton "이야기 선택" id "route_selector" action Start("route_selection") style "p12_title_link" xsize 578
        hbox:
            spacing 12
            textbutton "설정" action ShowMenu("preferences") style "p12_title_link"
            textbutton "크레딧" action ShowMenu("about") style "p12_title_link"
            textbutton "종료" action Quit(confirm=True) style "p12_title_link"
    text "ESC · 마우스 · 키보드 지원" xpos 106 ypos 800 size 18 color UI_SUB
    if config.developer:
        textbutton "개발 도구" id "developer_access" action ShowMenu("developer_access") style "p12_title_link" xpos 1353 ypos 18 text_size 16

screen menu_backdrop(title, subtitle="", show_back=True):
    add Transform("images/scenes/library_day.png", blur=12) xysize (1600, 900)
    add Solid(UI_VEIL)
    frame:
        background UI_PLATE
        xpos 96 ypos 40 ysize 66 xminimum 260 padding (36, 0)
        text title style "serif" size 36 color "#ffffff" yalign .5
    if subtitle:
        text subtitle xpos 110 ypos 124 xsize 980 size 21 color UI_SUB
    if show_back:
        textbutton "돌아가기" id "menu_return" action Return() style "primary_button" xpos 100 ypos 818 xsize 225
    key "game_menu" action Return()

screen player_setup():
    default show_developer_options = False
    default name_value = VariableInputValue("setup_name", default=False)
    modal True
    add Transform("images/scenes/bright-campus-courtyard-v1.png", blur=8) xysize (1600, 900)
    add Solid(UI_VEIL)
    frame:
        xpos 74 ypos 48 xsize 1452 ysize 808 padding (43, 31)
        vbox:
            spacing 17
            text "첫 번째 이야기의 시작" style "serif" size 46 color UI_INK
            text "당신의 이름과 성향을 선택해 주세요. 이 설정은 이야기의 첫인상에 반영됩니다." size 22 color UI_SUB xsize 1365
            add Solid(UI_LINE) xysize (1365, 2)
            viewport:
                id "setup_options_scroll"
                xsize 1368 ysize 532 mousewheel True draggable True scrollbars "vertical"
                vbox:
                    spacing 20
                    hbox:
                        spacing 37
                        vbox:
                            spacing 20 xsize 510
                            text "01  이름" size 22 color UI_ACCENT
                            text "어떤 이름으로 만날까요?" style "serif" size 32 color UI_INK
                            button:
                                id "name_edit"
                                action name_value.Enable()
                                xsize 495 padding (17, 13)
                                input id "player_name" value name_value length 12 exclude "{}[]\n\r" pixel_width 465 size 29 action DisableAllInputValues()
                            textbutton "입력 완료" id "name_done" action DisableAllInputValues() style "p12_soft_button" xsize 185 text_size 20
                            text "이름은 최대 12자까지 입력할 수 있습니다." size 18 color UI_SUB xsize 470
                            text display_text("{cast:cast.01} · 2024년 2월부터 시작되는 캠퍼스 이야기") substitute False size 19 color UI_SUB xsize 495
                        vbox:
                            spacing 13 xsize 818
                            text "02  MBTI" size 22 color UI_ACCENT
                            text "당신과 가까운 성향을 골라 주세요." style "serif" size 30 color UI_INK
                            grid 4 4:
                                spacing 10
                                for personality in MBTI_TYPES:
                                    textbutton personality id ("setup_mbti_" + personality) action SetVariable("setup_mbti", personality) selected setup_mbti == personality text_size 23 xsize 176 padding (18, 10)
                            text "선택한 MBTI로 첫인상이 정해지고, 이후의 관계는 함께 만들어 가요." size 19 color UI_SUB xsize 795
                    if config.developer:
                        # Developer QA inputs; a player build never shows them.
                        textbutton ("개발 검수 옵션 접기" if show_developer_options else "개발 검수 옵션 열기") id "setup_advanced" action [DisableAllInputValues(), ToggleScreenVariable("show_developer_options")] style "quiet_button" text_size 19
                        if show_developer_options:
                            frame:
                                background UI_ROW
                                padding (22, 17) xsize 1290
                                vbox:
                                    spacing 13
                                    text "개발 전용 · 일반 플레이 설정이 아닙니다" color UI_ACCENT size 21
                                    textbutton "승인 MBTI 표로 시작" id "setup_approved_mbti" action SetVariable("setup_profile_id", "approved.mbti") selected setup_profile_id == "approved.mbti" text_size 22
                                    hbox:
                                        spacing 9
                                        for profile_id, amount in QA_INITIAL_PROFILES:
                                            textbutton ("검수 초기값 %d" % amount) id ("setup_" + profile_id) action [DisableAllInputValues(), SetVariable("setup_profile_id", profile_id)] selected setup_profile_id == profile_id text_size 20 xsize 370
                                    hbox:
                                        spacing 15
                                        for comparison, caption in QA_COMPARISONS:
                                            textbutton caption id ("setup_comparison_" + comparison) action [DisableAllInputValues(), SetVariable("setup_comparison", comparison)] selected setup_comparison == comparison text_size 21 xsize 370
                                    text (visual_presentation.initial_profile_text(catalog, profile_id=setup_profile_id, player_mbti=setup_mbti) + " · " + visual_presentation.candidate_rule_text(catalog, comparison=setup_comparison)) size 19 color UI_SUB xsize 1200
                        elif setup_profile_id != "approved.mbti" or setup_comparison != "gte":
                            text "개발 검수용 대체값이 선택되어 있습니다." size 20 color UI_ACCENT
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
    add Solid(UI_VEIL)
    frame:
        xpos 130 ypos 170 xsize 1340 padding (48, 40)
        vbox:
            spacing 24
            text selected_route_label() size 22 color UI_ACCENT
            if calendar_title(current_entry()):
                text current_date() size 28 color UI_SUB
                text calendar_title(current_entry()) style "serif" size 45 xsize 1230
            else:
                text current_date() style "serif" size 45 xsize 1230
            text ("오늘의 주요 이야기를 읽고, 남은 시간에 함께할 활동을 골라 보세요." if current_entry()['allowActivities'] else "오늘은 주요 이야기를 따라갑니다. 자유 활동은 없는 날입니다.") size 27 xsize 1210 line_spacing 10
            text ("함께할 사람: " + route_name()) size 25 color UI_SUB
            if visual_presentation.calendar_gap_text(current_entry()):
                text visual_presentation.calendar_gap_text(current_entry()) size 23 xsize 1210 line_spacing 8 color UI_SUB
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
    frame:
        xpos 820 ypos 60 xsize 720 padding (40, 32)
        vbox:
            spacing 10
            text current_date() size 22 color UI_SUB
            text "함께 채우는 시간" style "serif" size 47
            text ("오늘 활동  %d / %d" % (run_state['calendar']['activitySpent'], narrative_core.activity_budget(run_state, catalog))) size 20 color UI_ACCENT
            null height 8
            viewport:
                id "agenda_scroll"
                xsize 640 ymaximum 560 mousewheel True draggable True scrollbars "vertical" arrowkeys True
                vbox:
                    spacing 12
                    for row in activities:
                        button:
                            id row['event']['id']
                            action Return(row['command']) style "p4_choice" xsize 620
                            vbox:
                                spacing 8
                                text row['event']['title'] size 28 xsize 572
                                text ("자유 활동 · 시간 %d회" % row['event'].get('activityCost', 1)) size 18 color UI_SUB
                    textbutton "혼자 쉬기 · 시간 1회" id "agenda_rest" action Return(rest_command) style "p4_choice" xsize 620 text_size 26
            if config.developer:
                textbutton "현재 가능한 다음 단계" id "open_guidance" action Show("development_guidance", snapshot=copy.deepcopy(run_state)) style "quiet_button" text_size 20
    use scene_controls

screen night_summary(command):
    modal True
    add "images/scenes/dorm_evening_mvp_v1.png" xysize (1600, 900)
    frame:
        id "night_badge"
        background UI_BADGE
        xpos 1576 xanchor 1.0 ypos 24 xminimum 360 ysize 46 padding (24, 0)
        text current_date() size 22 color "#ffffff" xalign .5 yalign .5
    frame:
        xpos 120 ypos 100 xsize 1360 ysize 700 padding (46, 34)
        vbox:
            spacing 20
            text "하루를 접으며" style "serif" size 49
            for row in visual_presentation.eye_rows(run_state, catalog):
                if row['visible']:
                    vbox:
                        spacing 4
                        hbox:
                            spacing 30
                            text ("%s 호감  %d / 100" % (row['name'], row['affection'])) size 28 xsize 420
                            bar value row['affection'] range 100 xsize 700 yalign .5
                        # one line for stage + MBTI so three heroines fit the frame (followups 2026-11-26)
                        text (visual_presentation.eye_stage_text(row['affectionStage']) + "   ·   MBTI " + (row['mbti'] or "미정")) size 20 color UI_SUB
                else:
                    vbox:
                        spacing 4
                        text row['name'] size 28
                        text visual_presentation.eye_lock_text(row['lockReason']) size 20 color UI_SUB
            text ("나인기 유대 %d  ·  기억의 단서 %d" % (run_state['buddy']['bond'], len(run_state['mystery']['clues']))) size 26
            text "오늘의 기록은 자동 저장됩니다. 수첩에서 달력과 선택한 관계를 확인할 수 있어요." size 23 xsize 1250 line_spacing 9 color UI_SUB
            hbox:
                spacing 20
                textbutton "다음 날로" id "night_next" action Return(command) style "primary_button" xsize 300
                textbutton "수첩 펼치기" action ShowMenu("journal")
                textbutton "직접 저장" action ShowMenu("save")
    use scene_controls

screen route_candidates(candidates):
    modal True
    add Transform("images/scenes/bright-campus-courtyard-v1.png", blur=8) xysize (1600, 900)
    add Solid(UI_VEIL)
    frame:
        background UI_PLATE
        xpos 96 ypos 40 ysize 66 padding (36, 0)
        text "함께할 사람을 선택하는 날" style "serif" size 36 color "#ffffff" yalign .5
    text (visual_presentation.candidate_rule_text(catalog, run_state) + "인 사람과 함께할 약속을 나눌 수 있어요.") xpos 104 ypos 124 xsize 1390 size 22 color UI_SUB
    if not candidates['eligible']:
        text "아직 약속을 나눌 수 있는 후보가 없습니다." xpos 105 ypos 172 size 29
    elif len(candidates['eligible']) == 1:
        text "한 사람이 기다리고 있어요. 직접 선택하기 전에는 루트가 정해지지 않습니다." xpos 105 ypos 172 size 27
    else:
        text "여러 사람이 기다리고 있어요. 한 사람을 고르거나 이번에는 선택하지 않을 수 있어요." xpos 105 ypos 172 size 26
    viewport:
        xpos 100 ypos 236 xsize 1400 ysize 476 mousewheel True draggable True scrollbars "vertical"
        vbox:
            spacing 17
            for candidate in candidates['eligible']:
                frame:
                    xsize 1350 padding (28, 20)
                    hbox:
                        spacing 25
                        vbox:
                            spacing 9 xsize 550
                            text candidate['name'] style "serif" size 37
                            text ("호감 %d / 100 · 선택 가능" % run_state['relationships'][candidate['gameCastID']]['affection']) size 24 color UI_ACCENT
                        textbutton "자세히 보기" id ("detail_" + candidate['gameCastID']) action Show("candidate_details", candidate=candidate) xsize 250 yalign .5
                        textbutton "이 사람과 함께한다" id ("lock_" + candidate['gameCastID']) action Return(candidate['command']) style "primary_button" xsize 425 yalign .5
            for candidate in candidates['unavailable']:
                frame:
                    xsize 1350 padding (28, 18)
                    hbox:
                        spacing 25
                        vbox:
                            xsize 940 spacing 8
                            text (candidate['name'] + " · 아직 선택할 수 없음") size 27 color UI_SUB
                            text visual_presentation.candidate_reason(candidate.get('reasonCode')) size 22 color UI_SUB
                        textbutton "자세히 보기" id ("detail_" + candidate['gameCastID']) action Show("candidate_details", candidate=candidate) xsize 310 yalign .5
    textbutton "이번에는 누구도 선택하지 않는다" id "decline_route" action Return(candidates['declineCommand']) xpos 104 ypos 745 xsize 730 text_size 27
    text "이 선택은 직접 확정할 때만 진행에 반영됩니다." xpos 865 ypos 770 xsize 630 size 21 color UI_SUB
    use scene_controls

screen candidate_details(candidate):
    modal True
    zorder 250
    add Solid(UI_DIM)
    $ cast = catalog['casts'][candidate['gameCastID']]
    $ snapshot = candidate['snapshot']
    $ actor_id = cast.get('actorID')
    $ eye = narrative_core.casanova_eye(snapshot, catalog, candidate['gameCastID'])
    if actor_id:
        add AnimatedActor(actor_id, idle_only=True) xpos 360 ypos 1030 xanchor .5 yanchor 1.0
    frame:
        xpos 675 ypos 170 xsize 790 padding (44, 36)
        vbox:
            spacing 25
            frame:
                background Frame(Transform("images/ui/scene-nameplate.png", matrixcolor=TintMatrix(speaker_color(cast.get('speakerID')))), 18, 18)
                ysize 62 xminimum 240 padding (30, 0)
                text cast['name'] style "serif" size 40 color "#ffffff" yalign .5 xalign .5
            if eye['visible']:
                vbox:
                    spacing 6
                    text ("호감 %d / 100" % eye['affection']) size 30
                    bar value eye['affection'] range 100 xsize 700
                    text visual_presentation.eye_stage_text(eye['affectionStage']) size 22 color UI_SUB
                text ("MBTI (카사노바의 눈): " + (eye['mbti'] or "미정")) size 25
            else:
                text visual_presentation.eye_lock_text(eye['lockReason']) size 25
            text "돌아가도 호감이나 선택은 바뀌지 않아요." size 24 xsize 705 line_spacing 10 color UI_SUB
            textbutton "선택하지 않고 돌아가기" id "candidate_cancel" action Hide("candidate_details") style "primary_button" xsize 700
    key "game_menu" action Hide("candidate_details")

screen ending_result():
    modal True
    add stage_background() xysize (1600, 900)
    add Solid(UI_VEIL)
    $ ending = ending_definition()
    frame:
        xpos 100 ypos 150 xsize 1400 padding (56, 48)
        vbox:
            spacing 28
            text "OUR STORY  /  한 해의 끝" size 20 color UI_LINE kerning 2
            text player_ending_title(ending) style "serif" size 61 xsize 1260
            text "우리가 나누었던 말과 선택이 이 결말에 닿았습니다." size 28 xsize 1260 color UI_SUB line_spacing 10
            add Solid(UI_TRACK) xysize (1250, 2)
            text "이야기를 다시 시작하면 다른 만남과 선택이 기다리고 있습니다." size 25 color UI_SUB xsize 1240
            hbox:
                spacing 21
                textbutton "타이틀로 돌아가기" action MainMenu(confirm=False) style "p12_soft_button" xsize 340
                textbutton "다시 시작" action Start() xsize 250
                textbutton "기록 저장" action ShowMenu("save") xsize 250
    key "game_menu" action ShowMenu("pause_menu")

screen pause_menu():
    tag menu
    use menu_backdrop("잠시 쉬어 가기", "언제든 지금까지의 이야기로 돌아올 수 있습니다.", show_back=False)
    frame:
        xpos 380 ypos 190 xsize 840 padding (46, 40)
        vbox:
            spacing 13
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
    use menu_backdrop(title, "직접 남긴 기록, 하루가 끝날 때의 자동 기록, 빠른 기록을 고를 수 있어요.")
    hbox:
        xpos 100 ypos 176 spacing 14
        textbutton "직접 남긴 기록" id "slots_manual" action SetLocalVariable("slot_group", "manual") selected slot_group == 'manual'
        textbutton "자동 기록" id "slots_auto" action SetLocalVariable("slot_group", "auto") selected slot_group == 'auto'
        textbutton "빠른 기록" id "slots_quick" action SetLocalVariable("slot_group", "quick") selected slot_group == 'quick'
    # The Lua dev slice's auto slot is a developer record; players never see it.
    $ visible_slots = [slot for slot in reading_save_slots(slot_group) if config.developer or slot != 'auto-lua-complete']
    grid 3 2:
        xpos 100 ypos 252 spacing 20
        for slot in visible_slots:
            $ status = slot_status(slot)
            frame:
                xsize 450 ysize 256 padding (24, 18)
                vbox:
                    spacing 7
                    text ({"auto-night": "하루의 끝 · 자동", "auto-ending": render_name("{cast:cast.01} 결과 · 자동"), "auto-lua-complete": "개발용 · 루아 슬라이스 완료 · 자동"}.get(slot, ("기록 " + slot.split('-')[-1]) if slot.startswith('manual') else "빠른 기록 " + slot[-1])) size 24 color UI_ACCENT
                    text safe_slot_info(slot) size 21 xsize 400
                    if reading_save_timestamp(slot):
                        text reading_save_timestamp(slot) size 17 color UI_SUB
                    text ({'ready': '이 버전에서 이어갈 수 있어요', 'empty': '비어 있는 기록', 'damaged': '기록을 읽지 못했어요', 'incompatible': '다른 버전의 기록'}.get(status)) size 18 color UI_SUB
                    if saving:
                        textbutton "여기에 저장" id ("save_" + slot) action (Confirm("이전 기록을 새 기록으로 바꿀까요?", Function(save_native, slot, capture=False)) if status != 'empty' else Function(save_native, slot, capture=False)) sensitive run_state is not None and not gallery_replay and not slot.startswith('auto') text_size 21 xsize 400 padding (10, 8)
                    elif status == 'ready':
                        textbutton "이 기록에서 계속" id ("load_" + slot) action Confirm("이 기록을 불러올까요?\n저장하지 않은 현재 진행은 바뀝니다.", Function(load_native, slot)) text_size 21 xsize 400 padding (10, 8)
                    elif status != 'empty':
                        textbutton "불러오기 문제 확인" id ("load_" + slot) action Function(load_native, slot) text_size 21 xsize 400 padding (10, 8)
        for unused in range(6 - len(visible_slots)):
            null width 450 height 256

screen history():
    tag menu
    default history_adjustment = ui.adjustment()
    use menu_backdrop("지나온 문장들", "대화와 선택을 다시 읽어요. 다시 읽어도 진행은 바뀌지 않아요.")
    textbutton "가장 최근 문장" id "history_latest" action Function(history_jump_latest, history_adjustment) xpos 1150 ypos 166 xsize 350 text_size 23
    viewport:
        id "history_scroll"
        xpos 100 ypos 245 xsize 1400 ysize 535 draggable True mousewheel True arrowkeys True pagekeys True scrollbars "vertical" yadjustment history_adjustment yinitial 1.0
        vbox:
            spacing 12
            if run_state:
                for entry in run_state['transcript']:
                    $ history_is_choice = entry.get('id') in catalog['choiceIDs']
                    frame:
                        xsize 1350 padding (28, 18)
                        background (UI_ROW_FOCUS if history_is_choice else UI_PANEL)
                        vbox:
                            spacing 9
                            text ('나의 선택' if history_is_choice else speaker_name(entry.get('speaker', 'narrator'))) style "serif" size 24 color (UI_ACCENT if history_is_choice else speaker_color(entry.get('speaker', 'narrator')))
                            text display_text(visual_presentation.current_text(entry, catalog)) substitute False style "serif" size persistent.text_size xsize 1280 line_spacing 9
            else:
                text "아직 남긴 문장이 없습니다." size 28

screen journal():
    tag menu
    use menu_backdrop("나의 수첩", "만난 사람들과의 관계, 한 해의 일정, 모은 단서를 확인해요.")
    if run_state:
        hbox:
            xpos 100 ypos 176 spacing 26
            frame:
                xsize 620 ysize 610 padding (32, 26)
                viewport:
                    ysize 556 mousewheel True draggable True scrollbars "vertical"
                    vbox:
                        spacing 18
                        for row in visual_presentation.eye_rows(run_state, catalog):
                            text row['name'] style "serif" size 35
                            if row['visible']:
                                text ("호감 %d / 100" % row['affection']) size 27 color UI_ACCENT
                                bar value row['affection'] range 100 xsize 530
                                text (visual_presentation.eye_stage_text(row['affectionStage']) + "   ·   MBTI " + (row['mbti'] or "미정")) size 20 color UI_SUB
                            else:
                                text visual_presentation.eye_lock_text(row['lockReason']) size 20 color UI_SUB
                        add Solid(UI_TRACK) xysize (530, 2)
                        text ("함께할 사람: " + route_name()) size 25 xsize 540 color UI_SUB
                        text ("나인기 유대 %d / 100" % run_state['buddy']['bond']) size 26
                        text ("기억의 단서 %d개" % len(run_state['mystery']['clues'])) size 25
            frame:
                xsize 745 ysize 610 padding (32, 26)
                viewport:
                    ysize 556 mousewheel True draggable True scrollbars "vertical"
                    vbox:
                        spacing 17
                        if config.developer:
                            text "현재 가능한 다음 단계 · 개발용" size 30 color UI_ACCENT
                            for guidance_line in narrative_core.guidance(run_state, catalog):
                                text guidance_line size 23 xsize 665 line_spacing 8
                        text "한 해의 주요 일정" style "serif" size 32
                        for entry_id, entry in catalog['calendar'].items():
                            text (current_date_label(entry) + ((" · " + calendar_title(entry)) if calendar_title(entry) else "") + ("  ← 오늘" if entry_id == run_state['calendar']['entryID'] else "")) size 25 color (UI_ACCENT if entry_id == run_state['calendar']['entryID'] else UI_SUB) xsize 665 line_spacing 8
                        text "모은 단서" style "serif" size 30
                        if run_state['mystery']['clues']:
                            for clue_index, clue in enumerate(run_state['mystery']['clues']):
                                text ("기억의 조각 %d" % (clue_index + 1)) size 23 xsize 660
                        else:
                            text "아직 기록된 단서가 없습니다." size 23 color UI_SUB
    else:
        text "새로운 이야기를 시작하면 수첩이 채워집니다." xpos 104 ypos 230 size 29

screen preferences():
    tag menu
    use menu_backdrop("설정", "편한 속도와 편한 빛으로 읽으세요.")
    hbox:
        xpos 100 ypos 176 spacing 26
        frame:
            xsize 680 ysize 610 padding (36, 28)
            vbox:
                spacing 15
                text "읽기" style "serif" size 35 color UI_ACCENT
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
        frame:
            xsize 694 ysize 610 padding (36, 28)
            vbox:
                spacing 12
                text "화면 · 접근성" style "serif" size 35 color UI_ACCENT
                hbox:
                    spacing 15
                    textbutton "창 모드" action Preference("display", "window")
                    textbutton "전체 화면" action Preference("display", "fullscreen")
                textbutton ("움직임 줄이기: 켜짐" if persistent.reduced_motion else "움직임 줄이기: 꺼짐") id "setting_reduced_motion" action ToggleField(persistent, "reduced_motion") xsize 620
                textbutton ("대화 배경 진하게: 켜짐" if persistent.high_contrast else "대화 배경 진하게: 꺼짐") id "setting_high_contrast" action ToggleField(persistent, "high_contrast") xsize 620
                textbutton ("선택 결과 미리보기: 켜짐" if persistent.show_numeric_outcomes else "선택 결과 미리보기: 꺼짐") id "setting_numeric_outcomes" action ToggleField(persistent, "show_numeric_outcomes") xsize 620
                text "방향키 · Tab: 항목 이동  /  Enter: 선택\n숫자 1–9: 표시된 순서의 선택지 선택\nSpace: 대화 진행  /  Esc · 우클릭: 메뉴\nPageUp · 휠 위: 이전 문장으로 되돌리기\nH: 대화창 숨기기  /  F: 전체 화면\n설정은 회차와 따로 보관됩니다." size 20 line_spacing 6 color UI_SUB xsize 620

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
                            text ("연간 개발 QA 기록 · " + ending_id + (" · 회상하기" if replay_available(ending_id) else " · 현재 버전에서 읽을 수 없는 회상")) size 22 color UI_SUB
    text "정식 엔딩 해금과 분리된 연간 DEVELOPMENT QA 프로필입니다." xpos 350 ypos 829 size 21 color UI_SUB

screen development_guidance(snapshot):
    modal True
    zorder 250
    add Solid(UI_DIM)
    frame:
        xalign .5 yalign .5 xsize 1270 ysize 660 padding (36, 30)
        vbox:
            spacing 23
            text "현재 가능한 다음 단계" style "serif" size 39
            text (current_date(snapshot) + " · 조회 시점의 기록") size 23 color UI_SUB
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
    use menu_backdrop("크레딧", "두근두근 새내기")
    frame:
        xpos 100 ypos 176 xsize 1400 ysize 610 padding (44, 34)
        viewport:
            draggable True mousewheel True scrollbars "vertical"
            vbox:
                spacing 18
                text "기획 원안" style "serif" size 32 color UI_ACCENT
                text "「두근두근 새내기」 창작 게임 기획서" size 25 xsize 1290
                text "인물 · 배경" style "serif" size 32 color UI_ACCENT
                text "프로젝트에서 승인한 방향의 AI 생성 원화" size 25 xsize 1290
                text "음악" style "serif" size 32 color UI_ACCENT
                text "프로젝트용 창작 음악" size 25 xsize 1290
                text "엔진 · 글꼴" style "serif" size 32 color UI_ACCENT
                text "Ren’Py 8.5.3\n고운바탕(대사) / 고운돋움(조작), SIL Open Font License 1.1" size 25 xsize 1290 line_spacing 8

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
    add Solid(UI_DIM)
    frame:
        xalign .5 yalign .5 xsize 950 padding (46, 40)
        vbox:
            spacing 30
            text message size 31 xsize 860 line_spacing 9 substitute False
            hbox:
                spacing 25
                textbutton "확인" id "confirm_yes" action yes_action style "primary_button" xsize 250
                textbutton "취소" id "confirm_no" action no_action xsize 250
    key "game_menu" action no_action

screen operation_error(title, message):
    modal True
    zorder 350
    add Solid(UI_DIM)
    frame:
        xalign .5 yalign .5 xsize 1160 padding (42, 34)
        vbox:
            spacing 25
            text title style "serif" size 40 color UI_ACCENT substitute False
            # substitute False: error text may contain "[" (e.g. "[Errno 28]"), which crashed the dialog.
            text ui_message(message) size 25 xsize 1070 line_spacing 9 substitute False
            textbutton "진행으로 돌아가기" id "error_return" action Hide('operation_error') style "primary_button" xsize 430
    key "game_menu" action Hide('operation_error')

screen fatal_load_error(message):
    modal True
    zorder 350
    add Solid("#f4f6fcf5")
    frame:
        xalign .5 yalign .5 xsize 1160 padding (42, 34)
        vbox:
            spacing 26
            text "기록 내용을 확인할 수 없어요" style "serif" size 39 color UI_ACCENT
            text ui_message(message) size 25 xsize 1070 line_spacing 9 substitute False
            hbox:
                spacing 22
                textbutton "다른 기록 보기" action ShowMenu('load') xsize 370
                textbutton "타이틀로 돌아가기" action MainMenu(confirm=False) style "primary_button" xsize 500

screen notify(message):
    zorder 400
    frame:
        xalign .5 ypos 30 xmaximum 1480 background UI_BADGE padding (28, 12)
        text message size 24 color "#ffffff" substitute False
    timer 3.5 action Hide("notify")

init python:
    config.game_menu_action = ShowMenu("pause_menu")

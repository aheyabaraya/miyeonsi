# Saeyan shell screens. They read RunState and return a choice id.
# Scores are applied by shell_frame.apply_choice, never by this file.
init python:
    import os
    import shell_frame

    def shell_save_metadata(data):
        # Year saves do not receive a shell stamp. The year fingerprint stays on its own callback.
        if active_flow != "shell" or shell_state is None:
            return
        data.update(shell_frame.shell_slot_sidecar(shell_state))

    config.save_json_callbacks.append(shell_save_metadata)

    def shell_save_current():
        shell_frame.shell_slot_sidecar(shell_state)
        shell_frame.save_shell({}, shell_state)
        renpy.save(shell_frame.SHELL_SLOT, extra_info="새얀 메인 룸")
        renpy.notify("메인 룸 기록을 저장했어요.")

default active_flow = "year"
default shell_state = None
default shell_table = None

label splashscreen:
    $ shell_probe = os.environ.get("MIYEONSI_SHELL_PROBE") == "1"
    if shell_probe:
        jump shell_probe
    return

label shell_entry:
    $ active_flow = "shell"
    $ gallery_replay = False
    $ run_state = None
    $ shell_table = shell_frame.load_score_table(shell_frame.TABLE_PATH)
    python:
        shell_slot_present = renpy.can_load(shell_frame.SHELL_SLOT)
        shell_slot_data = renpy.slot_json(shell_frame.SHELL_SLOT) if shell_slot_present else None
        shell_should_resume = shell_frame.shell_slot_resumes_shell(shell_slot_data)
    if shell_should_resume:
        $ renpy.load(shell_frame.SHELL_SLOT)
    if shell_slot_present and not shell_should_resume:
        call screen fatal_load_error("메인 룸 기록을 열지 못했습니다. 저장 칸은 그대로 둡니다.")
        $ active_flow = "year"
        $ shell_state = None
        return
    $ shell_state = shell_frame.new_shell_state()
    jump shell_main

label shell_main:
    $ shell_room = shell_frame.main_room_view(shell_state, shell_table)
    call screen shell_main_room(shell_room)
    if _return == "episode":
        $ shell_state = shell_frame.begin_episode(shell_state, shell_table)
        jump shell_episode
    if _return == "save":
        $ shell_save_current()
        jump shell_main
    $ active_flow = "year"
    $ shell_state = None
    return

label shell_episode:
    # One chosen answer ends the episode. apply_choice returns the main room.
    while shell_state["mode"] == "episode":
        $ shell_question = shell_frame.current_question_view(shell_state, shell_table)
        call screen shell_episode_question(shell_question)
        if _return == "leave":
            $ shell_state = shell_frame.leave_episode(shell_state)
            jump shell_main
        $ shell_state = shell_frame.apply_choice(shell_state, shell_table, _return)
    jump shell_main

label shell_after_load:
    python:
        try:
            shell_table = shell_frame.load_score_table(shell_frame.TABLE_PATH)
            shell_state = shell_frame.resume_shell_from_slot(renpy.slot_json(shell_frame.SHELL_SLOT))
            active_flow = "shell"
            run_state = None
            load_validation_error = ""
        except Exception as error:
            load_validation_error = "메인 룸 기록을 열지 못했습니다. 저장 칸은 그대로 둡니다.\n" + str(error)
    if load_validation_error:
        call screen fatal_load_error(load_validation_error)
    jump shell_main

label shell_probe:
    python:
        table = shell_frame.load_score_table(shell_frame.TABLE_PATH)
        state = shell_frame.new_shell_state()
        state = shell_frame.play_episode(state, table, shell_frame.shipped_choice_ids(table, 5)[0])
        view = shell_frame.main_room_view(state, table)
        line = str(view["affection"])
        print("SHELL_PROBE_AFFECTION " + line)
        out = os.environ.get("MIYEONSI_SHELL_PROBE_OUT")
        if out:
            with open(out, "w", encoding="utf-8") as handle:
                handle.write(line + "\n")
        renpy.quit(relaunch=False)

# Reference reading layout, shared with the year scenes.
# Saeyan stands above the bottom text window. A choice is one of three answers
# on the side panel, the same place the year uses. History lists chosen wording
# and does not apply a score. Gowun Batang is the spoken face. Gowun Dodum is
# the control face. Those are also the year reading faces.

style shell_ui is default:
    font "fonts/GowunDodum-Regular.ttf"
style shell_serif is default:
    font "fonts/GowunBatang-Regular.ttf"
style shell_primary is primary_button
style shell_primary_text is primary_button_text:
    font "fonts/GowunDodum-Regular.ttf"
    size 26
style shell_quiet is quiet_button
style shell_quiet_text is quiet_button_text:
    font "fonts/GowunDodum-Regular.ttf"
    size 22
style shell_choice is p4_choice
style shell_choice_text is p4_choice_text:
    font "fonts/GowunDodum-Regular.ttf"
    size 26

screen shell_portrait(place):
    if "actor.saeyan" in ACTOR_MANIFESTS:
        add AnimatedActor("actor.saeyan", idle_only=True) xpos place ypos 640 xanchor .5 yanchor 1.0 zoom .62

screen shell_history(rows):
    modal True
    zorder 200
    add Solid("#242635ee")
    frame:
        xalign .5 yalign .5 xsize 1080 padding (36, 28)
        background Solid("#2a2e42f4")
        vbox:
            spacing 14
            text "고른 답" style "shell_serif" size 40
            text "다시 읽어도 호감과 이야기는 그대로예요." style "shell_ui" size 20 color "#c2c4d1"
            viewport:
                mousewheel True draggable True scrollbars "vertical" ysize 180 viewport_yfill False
                vbox:
                    spacing 16
                    if not rows:
                        text "아직 고른 답이 없어요." style "shell_ui" size 26
                    for row in rows:
                        frame:
                            xsize 980 padding (18, 14)
                            background Solid("#3c4158ee")
                            vbox:
                                spacing 6
                                text ("이야기 %d" % row["episodeNumber"]) style "shell_ui" size 18 color "#c6c9ed"
                                text row["question"] style "shell_serif" size 24 xsize 930
                                text row["answer"] style "shell_ui" size 24 xsize 930
            textbutton "닫기" id "shell_history_close" action Hide("shell_history") style "shell_primary" xsize 200

screen shell_main_room(room):
    modal True
    add "images/scenes/bright-campus-courtyard-v1.png" xysize (1600, 900)
    use shell_portrait(1280)
    add "images/ui/p4-dialogue-ink.png" xpos 0 ypos 556 xysize (1600, 344)
    vbox:
        xpos 110 ypos 640 spacing 12 xsize 900
        hbox:
            spacing 22
            text room["name"] id "shell_heroine_name" style "shell_serif" size 36 color "#fffdf8" yalign .5
            text ("이야기 %d / %d" % (room["playedCount"], room["episodeCount"])) style "shell_ui" size 20 color "#e7e2d6" yalign .5
        hbox:
            spacing 16 yalign .5
            text "호감" style "shell_ui" size 20 color "#e7e2d6" yalign .5
            bar value room["affection"] range 100 xsize 460 ysize 10 yalign .5
            text ("%d / 100" % room["affection"]) id "shell_affection" style "shell_serif" size 28 color "#fffdf8" yalign .5
        if "episode" in room["actions"]:
            text ("다음은 %d번째 이야기예요." % room["nextEpisodeNumber"]) style "shell_serif" size 28 color "#ffffff"
        else:
            text "이 목록의 이야기는 여기까지예요." style "shell_serif" size 28 color "#ffffff"
    hbox:
        xpos 110 ypos 812 spacing 16
        if "episode" in room["actions"]:
            textbutton "이야기 이어 가기" id "shell_episode_start" action Return("episode") style "shell_primary" xsize 360
        textbutton "저장" id "shell_save" action Return("save") style "shell_quiet" xsize 140
        textbutton "고른 답" id "shell_history" action Show("shell_history", rows=shell_frame.history_view(shell_state, shell_table)) style "shell_quiet" xsize 160
        textbutton "타이틀로" id "shell_title" action Return("title") style "shell_quiet" xsize 180

screen shell_episode_question(question):
    modal True
    add "images/scenes/library_day.png" xysize (1600, 900)
    use shell_portrait(280)
    add "images/ui/p4-dialogue-ink.png" xpos 0 ypos 620 xysize (1600, 280)
    vbox:
        xpos 72 ypos 680 spacing 8 xsize 520
        text "새얀" id "shell_episode_name" style "shell_serif" size 28 color "#e5e7ff"
        text "답을 고르면 이 이야기의 호감이 반영되고 메인 룸으로 돌아와요." style "shell_ui" size 20 color "#f4f1ea" xsize 500
    add "images/ui/p4-choice-ink.png" xpos 768 ypos 0 xysize (832, 900)
    vbox:
        xpos 860 ypos 120 spacing 14
        text "당신의 선택" style "shell_ui" size 18 color "#d1d5f0"
        text ("이야기 %d / %d" % (question["episodeNumber"], question["episodeCount"])) style "shell_ui" size 18 color "#d1d5f0"
        text question["wording"] id "shell_question_wording" style "shell_serif" size 30 color "#ffffff" xsize 600 line_spacing 6
        for i, choice in enumerate(question["choices"]):
            textbutton ("%02d    %s" % (i + 1, choice["wording"])) id ("shell_choice_" + choice["id"].replace(".", "_")) action Return(choice["id"]) style "shell_choice" xsize 620
            key str(i + 1) action Return(choice["id"])
        text "1–3 키로도 고를 수 있어요." style "shell_ui" size 16 color "#bfc4df"
    hbox:
        xpos 72 ypos 830 spacing 12
        textbutton "메인 룸으로" id "shell_episode_leave" action Return("leave") style "shell_quiet" xsize 220
        textbutton "고른 답" id "shell_history_episode" action Show("shell_history", rows=shell_frame.history_view(shell_state, shell_table)) style "shell_quiet" xsize 160

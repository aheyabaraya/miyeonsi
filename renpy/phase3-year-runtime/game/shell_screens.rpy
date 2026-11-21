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

screen shell_main_room(room):
    modal True
    add "images/scenes/bright-campus-courtyard-v1.png" xysize (1600, 900)
    add Solid("#242635c0")
    frame:
        xalign .5 yalign .5 xsize 860 padding (48, 40)
        vbox:
            spacing 22
            text room["name"] id "shell_heroine_name" style "serif" size 64
            text ("호감 %d" % room["affection"]) id "shell_affection" size 36
            textbutton "저장" id "shell_save" action Return("save") style "primary_button" xsize 460
            if "episode" in room["actions"]:
                textbutton "에피소드 시작" id "shell_episode_start" action Return("episode") xsize 460
            textbutton "타이틀로" id "shell_title" action Return("title") style "quiet_button" xsize 460

screen shell_episode_question(question):
    modal True
    add "images/scenes/library_day.png" xysize (1600, 900)
    add Solid("#242635d0")
    frame:
        xalign .5 yalign .5 xsize 1080 padding (42, 36)
        vbox:
            spacing 16
            text "새얀" id "shell_episode_name" style "serif" size 42
            text question["wording"] id "shell_question_wording" size 30 xsize 980
            for choice in question["choices"]:
                textbutton choice["wording"] id ("shell_choice_" + choice["id"].replace(".", "_")) action Return(choice["id"]) xsize 980 text_size 26
            textbutton "메인 룸으로" id "shell_episode_leave" action Return("leave") style "quiet_button" xsize 320

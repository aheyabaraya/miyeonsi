# Engine play of the Saeyan shell. Run with Ren'Py's test command.
# These statements do not run during a normal launch.

testsuite shell_play:
    testcase play_main_room:
        $ _test.timeout = 8.0
        assert screen "main_menu" timeout 8.0
        assert id "start_game" timeout 8.0
        assert id "shell_main_room" timeout 8.0

        # The year door still opens the year setup, not the shell room.
        click id "start_game"
        assert screen "player_setup" timeout 8.0
        python:
            import sys
            sys.stdout.write("SHELL_PLAY_YEAR_DOOR\n")
            sys.stdout.flush()
        run MainMenu(confirm=False)
        assert screen "main_menu" timeout 8.0

        # One question, then the main room, then save, leave, and the same affection.
        click id "shell_main_room"
        assert screen "shell_main_room" timeout 8.0
        assert eval shell_room["name"] == "새얀" timeout 8.0
        assert eval shell_room["heroines"] == ["새얀"] timeout 8.0
        assert eval shell_room["affection"] == 0 timeout 8.0
        python:
            import sys
            sys.stdout.write("SHELL_PLAY_MAIN_ROOM affection=%s\n" % shell_room["affection"])
            sys.stdout.flush()
        click id "shell_episode_start"
        assert screen "shell_episode_question" timeout 8.0
        assert id "shell_choice_shell_ep_01_warm" timeout 8.0
        python:
            import sys
            sys.stdout.write("SHELL_PLAY_QUESTION id=%s\n" % shell_question["questionID"])
            sys.stdout.flush()
        click id "shell_choice_shell_ep_01_warm"
        assert screen "shell_main_room" timeout 8.0
        assert eval shell_room["affection"] == 5 timeout 8.0
        python:
            import sys
            sys.stdout.write("SHELL_PLAY_RETURN affection=%s\n" % shell_room["affection"])
            sys.stdout.flush()
        click id "shell_save"
        assert screen "shell_main_room" timeout 8.0
        assert eval shell_room["affection"] == 5 timeout 8.0
        python:
            import sys
            sys.stdout.write("SHELL_PLAY_SAVE slot=%s affection=%s\n" % (shell_frame.SHELL_SLOT, shell_room["affection"]))
            sys.stdout.flush()
        click id "shell_title"
        assert screen "main_menu" timeout 8.0
        python:
            import sys
            sys.stdout.write("SHELL_PLAY_LEAVE\n")
            sys.stdout.flush()
        click id "shell_main_room"
        assert screen "shell_main_room" timeout 8.0
        assert eval shell_room["affection"] == 5 timeout 8.0
        python:
            import sys
            sys.stdout.write("SHELL_PLAY_REENTRY affection=%s\n" % shell_room["affection"])
            sys.stdout.flush()
        exit

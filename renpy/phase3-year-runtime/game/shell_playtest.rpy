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
        run MainMenu(confirm=False)
        assert screen "main_menu" timeout 8.0

        # A miss from 0 stays 0, and leaving without a save starts again at 0.
        click id "shell_main_room"
        assert screen "shell_main_room" timeout 8.0
        assert eval shell_room["name"] == "새얀" timeout 8.0
        assert eval shell_room["heroines"] == ["새얀"] timeout 8.0
        assert eval shell_room["affection"] == 0 timeout 8.0
        click id "shell_episode_start"
        assert screen "shell_episode_question" timeout 8.0
        click id "shell_choice_shell_q1_pass"
        assert id "shell_choice_shell_q2_other" timeout 8.0
        click id "shell_choice_shell_q2_other"
        assert id "shell_choice_shell_q3_busy" timeout 8.0
        click id "shell_choice_shell_q3_busy"
        assert screen "shell_main_room" timeout 8.0
        assert eval shell_room["affection"] == 0 timeout 8.0
        click id "shell_title"
        assert screen "main_menu" timeout 8.0
        click id "shell_main_room"
        assert screen "shell_main_room" timeout 8.0
        assert eval shell_room["affection"] == 0 timeout 8.0

        # Three hits, save, leave, and the title entry opens that same affection.
        click id "shell_episode_start"
        assert id "shell_choice_shell_q1_warm" timeout 8.0
        click id "shell_choice_shell_q1_warm"
        assert id "shell_choice_shell_q2_beside" timeout 8.0
        click id "shell_choice_shell_q2_beside"
        assert id "shell_choice_shell_q3_again" timeout 8.0
        click id "shell_choice_shell_q3_again"
        assert screen "shell_main_room" timeout 8.0
        assert eval shell_room["affection"] == 15 timeout 8.0
        click id "shell_save"
        assert screen "shell_main_room" timeout 8.0
        assert eval shell_room["affection"] == 15 timeout 8.0
        click id "shell_title"
        assert screen "main_menu" timeout 8.0
        click id "shell_main_room"
        assert screen "shell_main_room" timeout 8.0
        assert eval shell_room["affection"] == 15 timeout 8.0
        exit

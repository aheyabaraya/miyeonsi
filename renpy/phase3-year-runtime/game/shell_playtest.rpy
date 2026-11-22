# Recipient play is the year door. The placeholder main-room playtest is retired.

testsuite shell_play:
    testcase play_main_room:
        $ _test.timeout = 8.0
        assert screen "main_menu" timeout 8.0
        assert id "start_game" timeout 8.0
        python:
            import sys
            sys.stdout.write("SHELL_PLAY_RETIRED year_door=1 shell_absent=%s\n" % (
                renpy.get_widget("main_menu", "shell_main_room") is None,
            ))
            sys.stdout.flush()
            assert renpy.get_widget("main_menu", "shell_main_room") is None
        click id "start_game"
        assert screen "player_setup" timeout 8.0
        run MainMenu(confirm=False)
        assert screen "main_menu" timeout 8.0
        exit

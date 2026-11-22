# Engine play of the Saeyan year door. Run with Ren'Py's test command.
# These statements do not run during a normal launch.

testsuite year_play:
    setup:
        $ _test.timeout = 180.0
        $ _test.transition_timeout = 0.05
        $ _preferences.text_cps = 0
    testcase play_start_choice_save_continue:
        assert screen "main_menu" timeout 8.0
        assert id "start_game" timeout 8.0
        assert id "continue_game" timeout 8.0
        python:
            import sys
            sys.stdout.write("YEAR_PLAY_TITLE start_game=%s shell=%s\n" % (
                renpy.get_widget("main_menu", "start_game") is not None,
                renpy.get_widget("main_menu", "shell_main_room") is None,
            ))
            sys.stdout.flush()
            assert renpy.get_widget("main_menu", "shell_main_room") is None
            assert renpy.get_widget("main_menu", "module_review_start") is None
        screenshot "mac-title.png"
        python:
            activate_route("saeyan")
        run Start()
        pause 0.4
        assert screen "player_setup" timeout 16.0
        click id "name_done"
        pause 0.2
        click id "setup_begin"
        assert screen "calendar_card" timeout 16.0
        click id "calendar_begin"
        pause 0.4
        screenshot "ui-say.png"
        advance until screen "route_choice"
        python:
            import sys
            sys.stdout.write("YEAR_PLAY_FIRST_CHOICE event=%s node=%s aff=%s\n" % (
                run_state["cursor"]["eventID"],
                run_state["cursor"]["nodeID"],
                run_state["relationships"]["cast.01"]["affection"],
            ))
            sys.stdout.flush()
        screenshot "mac-choice-prologue.png"
        click id "p3.common.prologue.choice.practical"
        advance until screen "agenda"
        click id "agenda_rest"
        pause 0.2
        click id "agenda_rest"
        assert screen "night_summary" timeout 8.0
        click id "night_next"
        assert screen "calendar_card" timeout 8.0
        click id "calendar_begin"
        advance until screen "route_choice"
        python:
            import copy
            import sys
            store._year_play_before = run_state["relationships"]["cast.01"]["affection"]
            store._year_play_event = run_state["cursor"]["eventID"]
            sys.stdout.write("YEAR_PLAY_MEET before=%s event=%s node=%s\n" % (
                _year_play_before, _year_play_event, run_state["cursor"]["nodeID"],
            ))
            sys.stdout.flush()
            assert run_state["cursor"]["eventID"] == "p3.saeyan.meet"
        screenshot "ui-choice.png"
        click id "p3.saeyan.meet.choice.lake"
        pause 0.4
        python:
            import copy
            import sys
            store._year_play_aff = run_state["relationships"]["cast.01"]["affection"]
            store._year_play_cursor = copy.deepcopy(run_state["cursor"])
            store._year_play_rev = run_state["revision"]
            sys.stdout.write("YEAR_PLAY_AFTER lake aff=%s cursor=%s rev=%s\n" % (
                _year_play_aff, _year_play_cursor["nodeID"], _year_play_rev,
            ))
            sys.stdout.flush()
            assert _year_play_aff == _year_play_before + 5
            import json
            import os
            expect_path = os.path.join(config.savedir, "year-play-expect.json")
            with open(expect_path, "w", encoding="utf-8") as handle:
                json.dump({
                    "aff": _year_play_aff,
                    "cursor": _year_play_cursor,
                    "rev": _year_play_rev,
                }, handle)
        screenshot "mac-after-choice.png"
        click id "scene_history"
        assert screen "history" timeout 8.0
        pause 0.3
        screenshot "ui-history.png"
        click id "menu_return"
        run ShowMenu("journal")
        pause 0.4
        screenshot "ui-journal.png"
        click id "menu_return"
        click id "scene_save"
        assert screen "save" timeout 8.0
        pause 0.2
        screenshot "mac-save.png"
        $ assert save_native("manual-1", quiet=True, capture=False)
        pause 0.4
        python:
            import sys
            sys.stdout.write("YEAR_PLAY_SAVED can_load=%s aff=%s continue=%s\n" % (
                renpy.can_load("manual-1"),
                run_state["relationships"]["cast.01"]["affection"],
                year_continue_slot(),
            ))
            sys.stdout.flush()
            assert renpy.can_load("manual-1")
        run MainMenu(confirm=False)
        assert screen "main_menu" timeout 8.0
        python:
            import sys
            slot = year_continue_slot()
            sys.stdout.write("YEAR_PLAY_TITLE_RETURN continue=%s can_manual=%s\n" % (
                slot, renpy.can_load("manual-1"),
            ))
            sys.stdout.flush()
            assert renpy.can_load("manual-1")
            assert slot == "manual-1"
        screenshot "ui-title.png"
        click id "continue_game"
        pause 1.0
        python:
            import json
            import os
            import sys
            expect_path = os.path.join(config.savedir, "year-play-expect.json")
            expected = json.loads(open(expect_path, encoding="utf-8").read())
            sys.stdout.write("YEAR_PLAY_CONTINUE aff=%s cursor=%s rev=%s expected_aff=%s expected_cursor=%s\n" % (
                run_state["relationships"]["cast.01"]["affection"],
                run_state["cursor"]["nodeID"],
                run_state["revision"],
                expected["aff"],
                expected["cursor"]["nodeID"],
            ))
            sys.stdout.flush()
            assert run_state["relationships"]["cast.01"]["affection"] == expected["aff"]
            assert run_state["cursor"] == expected["cursor"]
            assert run_state["revision"] == expected["rev"]
            sys.stdout.write("YEAR_PLAY_CONTINUE_TOAST_BEFORE present=%s lastChanges=%s\n" % (
                renpy.get_screen("notify") is not None,
                run_state.get("lastChanges", []),
            ))
            sys.stdout.flush()
            dismiss_load_toast()
            toast = renpy.get_screen("notify")
            sys.stdout.write("YEAR_PLAY_CONTINUE_TOAST present=%s lastChanges=%s\n" % (
                toast is not None,
                run_state.get("lastChanges", []),
            ))
            sys.stdout.flush()
            assert toast is None
            assert run_state.get("lastChanges") == []
        pause 0.8
        screenshot "mac-continue.png"
        exit

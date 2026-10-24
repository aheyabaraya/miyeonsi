# Generated UI traces. No state injection; each writer starts a real new game.

testcase p5_native_annual_photo_capture:
    click id "start_game"
    $ setup_name = "가나다라마바사아자차카타"
    $ persistent.text_size = 36
    click id 'setup_advanced'
    click id "setup_qa.initial.0"
    $ renpy.get_widget('player_setup', 'setup_options_scroll').yadjustment.change(500)
    pause 0.1
    click id "setup_comparison_gt"
    screenshot 'p3_native_full_happy-setup.png'
    click id "setup_begin"
    assert eval run_state["revision"] == 0
    assert screen 'calendar_card'
    click id 'calendar_begin'
    assert eval run_state["revision"] == 1
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.line.001'
    advance until eval run_state["revision"] >= 2
    assert eval run_state["revision"] == 2
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.line.002'
    advance until eval run_state["revision"] >= 3
    assert eval run_state["revision"] == 3
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.line.003'
    advance until eval run_state["revision"] >= 4
    assert eval run_state["revision"] == 4
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.line.004'
    advance until eval run_state["revision"] >= 5
    assert eval run_state["revision"] == 5
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.line.005'
    advance until eval run_state["revision"] >= 6
    assert eval run_state["revision"] == 6
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.line.006'
    advance until eval run_state["revision"] >= 7
    assert eval run_state["revision"] == 7
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.line.007'
    advance until eval run_state["revision"] >= 8
    assert eval run_state["revision"] == 8
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.line.008'
    advance until eval run_state["revision"] >= 9
    assert eval run_state["revision"] == 9
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.line.009'
    advance until eval run_state["revision"] >= 10
    assert eval run_state["revision"] == 10
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.line.010'
    advance until eval run_state["revision"] >= 11
    assert eval run_state["revision"] == 11
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.line.011'
    advance until eval run_state["revision"] >= 12
    assert eval run_state["revision"] == 12
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.line.012'
    advance until eval run_state["revision"] >= 13
    assert eval run_state["revision"] == 13
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.line.013'
    advance until eval run_state["revision"] >= 14
    assert eval run_state["revision"] == 14
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.decision'
    pause .3
    click id 'p3.common.prologue.choice.together'
    assert eval run_state["revision"] == 15
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.choice.together.line.001'
    advance until eval run_state["revision"] >= 16
    assert eval run_state["revision"] == 16
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.choice.together.line.002'
    advance until eval run_state["revision"] >= 17
    assert eval run_state["revision"] == 17
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.after.line.001'
    advance until eval run_state["revision"] >= 18
    assert eval run_state["revision"] == 18
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.after.line.002'
    advance until eval run_state["revision"] >= 19
    assert eval run_state["revision"] == 19
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.after.line.003'
    advance until eval run_state["revision"] >= 20
    assert eval run_state["revision"] == 20
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.after.line.004'
    advance until eval run_state["revision"] >= 22
    assert eval run_state["revision"] == 22
    assert screen 'agenda'
    $ qa_scroll_to('p3.investigate.archive')
    pause 0.05
    click id 'p3.investigate.archive'
    assert eval run_state["revision"] == 23
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.archive.line.001'
    advance until eval run_state["revision"] >= 24
    assert eval run_state["revision"] == 24
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.archive.line.002'
    advance until eval run_state["revision"] >= 25
    assert eval run_state["revision"] == 25
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.archive.line.003'
    advance until eval run_state["revision"] >= 26
    assert eval run_state["revision"] == 26
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.archive.line.004'
    advance until eval run_state["revision"] >= 27
    assert eval run_state["revision"] == 27
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.archive.line.005'
    advance until eval run_state["revision"] >= 28
    assert eval run_state["revision"] == 28
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.archive.line.006'
    advance until eval run_state["revision"] >= 29
    assert eval run_state["revision"] == 29
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.archive.line.010'
    advance until eval run_state["revision"] >= 30
    assert eval run_state["revision"] == 30
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.archive.line.011'
    advance until eval run_state["revision"] >= 31
    assert eval run_state["revision"] == 31
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.archive.line.009'
    advance until eval run_state["revision"] >= 32
    assert eval run_state["revision"] == 32
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.archive.decision'
    pause .3
    click id 'p3.investigate.archive.choice.context'
    assert eval run_state["revision"] == 33
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.archive.choice.context.line.004'
    advance until eval run_state["revision"] >= 34
    assert eval run_state["revision"] == 34
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.archive.choice.context.line.002'
    advance until eval run_state["revision"] >= 35
    assert eval run_state["revision"] == 35
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.archive.choice.context.line.005'
    advance until eval run_state["revision"] >= 36
    assert eval run_state["revision"] == 36
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.archive.after.line.003'
    advance until eval run_state["revision"] >= 37
    assert eval run_state["revision"] == 37
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.archive.after.line.002'
    advance until eval run_state["revision"] >= 39
    assert eval run_state["revision"] == 39
    assert screen 'agenda'
    $ qa_scroll_to('p3.naingi.b01')
    pause 0.05
    click id 'p3.naingi.b01'
    assert eval run_state["revision"] == 40
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b01.line.001'
    advance until eval run_state["revision"] >= 41
    assert eval run_state["revision"] == 41
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b01.line.002'
    advance until eval run_state["revision"] >= 42
    assert eval run_state["revision"] == 42
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b01.line.003'
    advance until eval run_state["revision"] >= 43
    assert eval run_state["revision"] == 43
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b01.line.004'
    advance until eval run_state["revision"] >= 44
    assert eval run_state["revision"] == 44
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b01.line.005'
    advance until eval run_state["revision"] >= 45
    assert eval run_state["revision"] == 45
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b01.decision'
    pause .3
    click id 'p3.naingi.b01.choice.join'
    assert eval run_state["revision"] == 46
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b01.choice.join.line.001'
    advance until eval run_state["revision"] >= 47
    assert eval run_state["revision"] == 47
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b01.choice.join.line.002'
    advance until eval run_state["revision"] >= 48
    assert eval run_state["revision"] == 48
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b01.choice.join.line.003'
    advance until eval run_state["revision"] >= 49
    assert eval run_state["revision"] == 49
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b01.choice.join.line.004'
    advance until eval run_state["revision"] >= 50
    assert eval run_state["revision"] == 50
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b01.after.line.001'
    advance until eval run_state["revision"] >= 51
    assert eval run_state["revision"] == 51
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b01.after.line.002'
    advance until eval run_state["revision"] >= 53
    assert eval run_state["revision"] == 53
    assert screen 'night_summary'
    click id 'night_next'
    assert eval run_state["revision"] == 54
    assert screen 'calendar_card'
    click id 'calendar_begin'
    assert eval run_state["revision"] == 55
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.orientation.line.001'
    advance until eval run_state["revision"] >= 56
    assert eval run_state["revision"] == 56
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.orientation.line.002'
    advance until eval run_state["revision"] >= 57
    assert eval run_state["revision"] == 57
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.orientation.line.003'
    advance until eval run_state["revision"] >= 58
    assert eval run_state["revision"] == 58
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.orientation.line.004'
    advance until eval run_state["revision"] >= 59
    assert eval run_state["revision"] == 59
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.orientation.line.005'
    advance until eval run_state["revision"] >= 60
    assert eval run_state["revision"] == 60
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.orientation.line.006'
    advance until eval run_state["revision"] >= 61
    assert eval run_state["revision"] == 61
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.orientation.line.007'
    advance until eval run_state["revision"] >= 62
    assert eval run_state["revision"] == 62
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.orientation.line.008'
    advance until eval run_state["revision"] >= 63
    assert eval run_state["revision"] == 63
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.orientation.line.009'
    advance until eval run_state["revision"] >= 64
    assert eval run_state["revision"] == 64
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.orientation.line.010'
    advance until eval run_state["revision"] >= 66
    assert eval run_state["revision"] == 66
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.line.001'
    advance until eval run_state["revision"] >= 67
    assert eval run_state["revision"] == 67
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.line.002'
    advance until eval run_state["revision"] >= 68
    assert eval run_state["revision"] == 68
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.line.003'
    advance until eval run_state["revision"] >= 69
    assert eval run_state["revision"] == 69
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.line.004'
    advance until eval run_state["revision"] >= 70
    assert eval run_state["revision"] == 70
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.line.005'
    advance until eval run_state["revision"] >= 71
    assert eval run_state["revision"] == 71
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.line.006'
    advance until eval run_state["revision"] >= 72
    assert eval run_state["revision"] == 72
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.line.007'
    advance until eval run_state["revision"] >= 73
    assert eval run_state["revision"] == 73
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.line.008'
    advance until eval run_state["revision"] >= 74
    assert eval run_state["revision"] == 74
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.decision'
    $ qa_checkpoint('choice_before', persist=True)
    $ assert save_native('qa-choice_before', quiet=True)
    assert eval save_compatible('qa-choice_before')
    screenshot 'save-choice_before.png'
    pause .3
    click id 'p3.saeyan.meet.choice.lake'
    assert eval run_state["revision"] == 75
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.choice.lake.line.001'
    $ qa_checkpoint('choice_after', persist=True)
    $ assert save_native('qa-choice_after', quiet=True)
    assert eval save_compatible('qa-choice_after')
    screenshot 'save-choice_after.png'
    advance until eval run_state["revision"] >= 76
    assert eval run_state["revision"] == 76
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.choice.lake.line.002'
    advance until eval run_state["revision"] >= 77
    assert eval run_state["revision"] == 77
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.choice.lake.line.003'
    advance until eval run_state["revision"] >= 78
    assert eval run_state["revision"] == 78
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.choice.lake.line.004'
    advance until eval run_state["revision"] >= 79
    assert eval run_state["revision"] == 79
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.choice.lake.line.005'
    advance until eval run_state["revision"] >= 80
    assert eval run_state["revision"] == 80
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.choice.lake.line.006'
    advance until eval run_state["revision"] >= 81
    assert eval run_state["revision"] == 81
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.after.001'
    advance until eval run_state["revision"] >= 82
    assert eval run_state["revision"] == 82
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.after.002'
    advance until eval run_state["revision"] >= 84
    assert eval run_state["revision"] == 84
    assert screen 'agenda'
    $ qa_scroll_to('p3.saeyan.a01')
    pause 0.05
    click id 'p3.saeyan.a01'
    assert eval run_state["revision"] == 85
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a01.line.001'
    advance until eval run_state["revision"] >= 86
    assert eval run_state["revision"] == 86
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a01.line.002'
    advance until eval run_state["revision"] >= 87
    assert eval run_state["revision"] == 87
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a01.line.003'
    screenshot 'p5-annual-saeyan-dialogue.png'
    advance until eval run_state["revision"] >= 88
    assert eval run_state["revision"] == 88
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a01.line.004'
    advance until eval run_state["revision"] >= 89
    assert eval run_state["revision"] == 89
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a01.line.005'
    advance until eval run_state["revision"] >= 90
    assert eval run_state["revision"] == 90
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a01.line.006'
    advance until eval run_state["revision"] >= 91
    assert eval run_state["revision"] == 91
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a01.decision'
    pause .3
    screenshot 'p5-annual-modular-photo-choice.png'
    click id 'p3.saeyan.a01.choice.reverse'
    advance until screen 'agenda'
    $ p3_ui_write('p5-annual-photo-played', {'status': 'PASS', 'eventID': 'p3.saeyan.a01', 'completed': 'p3.saeyan.a01' in run_state['completedEvents'], 'evidenceType': 'fresh start native legal inputs; no state injection'})

# Generated UI traces. No state injection; each writer starts a real new game.

testcase p5_native_annual_photo_delivery:
    click id "start_game"
    $ setup_name = "새내기"
    $ persistent.text_size = 31
    click id 'setup_advanced'
    click id "setup_qa.initial.0"
    $ renpy.get_widget('player_setup', 'setup_options_scroll').yadjustment.change(500)
    pause 0.1
    click id "setup_comparison_gt"
    screenshot 'p3_native_full_happy-setup.png'
    click id "setup_begin"
    assert eval run_state["revision"] == 0
    assert screen 'calendar_card'
    click id 'calendar_begin'
    assert eval run_state["revision"] == 1
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.line.001'
    advance until eval run_state["revision"] >= 2
    assert eval run_state["revision"] == 2
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.line.002'
    advance until eval run_state["revision"] >= 3
    assert eval run_state["revision"] == 3
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.line.003'
    advance until eval run_state["revision"] >= 4
    assert eval run_state["revision"] == 4
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.line.004'
    advance until eval run_state["revision"] >= 5
    assert eval run_state["revision"] == 5
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.line.005'
    advance until eval run_state["revision"] >= 6
    assert eval run_state["revision"] == 6
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.line.006'
    advance until eval run_state["revision"] >= 7
    assert eval run_state["revision"] == 7
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.line.007'
    advance until eval run_state["revision"] >= 8
    assert eval run_state["revision"] == 8
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.line.008'
    advance until eval run_state["revision"] >= 9
    assert eval run_state["revision"] == 9
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.line.009'
    advance until eval run_state["revision"] >= 10
    assert eval run_state["revision"] == 10
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.line.010'
    advance until eval run_state["revision"] >= 11
    assert eval run_state["revision"] == 11
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.line.011'
    advance until eval run_state["revision"] >= 12
    assert eval run_state["revision"] == 12
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.line.012'
    advance until eval run_state["revision"] >= 13
    assert eval run_state["revision"] == 13
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.line.013'
    advance until eval run_state["revision"] >= 14
    assert eval run_state["revision"] == 14
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.decision'
    pause .3
    click id 'p3.common.prologue.choice.together'
    assert eval run_state["revision"] == 15
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.choice.together.line.001'
    advance until eval run_state["revision"] >= 16
    assert eval run_state["revision"] == 16
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.choice.together.line.002'
    advance until eval run_state["revision"] >= 17
    assert eval run_state["revision"] == 17
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.after.line.001'
    advance until eval run_state["revision"] >= 18
    assert eval run_state["revision"] == 18
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.after.line.002'
    advance until eval run_state["revision"] >= 19
    assert eval run_state["revision"] == 19
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.after.line.003'
    advance until eval run_state["revision"] >= 20
    assert eval run_state["revision"] == 20
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.after.line.004'
    advance until eval run_state["revision"] >= 22
    assert eval run_state["revision"] == 22
    assert screen 'agenda'
    $ qa_scroll_to('p3.investigate.archive')
    pause 0.05
    click id 'p3.investigate.archive'
    assert eval run_state["revision"] == 23
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.archive.line.001'
    advance until eval run_state["revision"] >= 24
    assert eval run_state["revision"] == 24
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.archive.line.002'
    advance until eval run_state["revision"] >= 25
    assert eval run_state["revision"] == 25
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.archive.line.003'
    advance until eval run_state["revision"] >= 26
    assert eval run_state["revision"] == 26
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.archive.line.004'
    advance until eval run_state["revision"] >= 27
    assert eval run_state["revision"] == 27
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.archive.line.005'
    advance until eval run_state["revision"] >= 28
    assert eval run_state["revision"] == 28
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.archive.line.006'
    advance until eval run_state["revision"] >= 29
    assert eval run_state["revision"] == 29
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.archive.line.010'
    advance until eval run_state["revision"] >= 30
    assert eval run_state["revision"] == 30
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.archive.line.011'
    advance until eval run_state["revision"] >= 31
    assert eval run_state["revision"] == 31
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.archive.line.009'
    advance until eval run_state["revision"] >= 32
    assert eval run_state["revision"] == 32
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.archive.decision'
    pause .3
    click id 'p3.investigate.archive.choice.context'
    assert eval run_state["revision"] == 33
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.archive.choice.context.line.004'
    advance until eval run_state["revision"] >= 34
    assert eval run_state["revision"] == 34
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.archive.choice.context.line.002'
    advance until eval run_state["revision"] >= 35
    assert eval run_state["revision"] == 35
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.archive.choice.context.line.005'
    advance until eval run_state["revision"] >= 36
    assert eval run_state["revision"] == 36
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.archive.after.line.003'
    advance until eval run_state["revision"] >= 37
    assert eval run_state["revision"] == 37
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.archive.after.line.002'
    advance until eval run_state["revision"] >= 39
    assert eval run_state["revision"] == 39
    assert screen 'agenda'
    $ qa_scroll_to('p3.naingi.b01')
    pause 0.05
    click id 'p3.naingi.b01'
    assert eval run_state["revision"] == 40
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b01.line.001'
    advance until eval run_state["revision"] >= 41
    assert eval run_state["revision"] == 41
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b01.line.002'
    advance until eval run_state["revision"] >= 42
    assert eval run_state["revision"] == 42
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b01.line.003'
    advance until eval run_state["revision"] >= 43
    assert eval run_state["revision"] == 43
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b01.line.004'
    advance until eval run_state["revision"] >= 44
    assert eval run_state["revision"] == 44
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b01.line.005'
    advance until eval run_state["revision"] >= 45
    assert eval run_state["revision"] == 45
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b01.decision'
    pause .3
    click id 'p3.naingi.b01.choice.join'
    assert eval run_state["revision"] == 46
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b01.choice.join.line.001'
    advance until eval run_state["revision"] >= 47
    assert eval run_state["revision"] == 47
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b01.choice.join.line.002'
    advance until eval run_state["revision"] >= 48
    assert eval run_state["revision"] == 48
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b01.choice.join.line.003'
    advance until eval run_state["revision"] >= 49
    assert eval run_state["revision"] == 49
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b01.choice.join.line.004'
    advance until eval run_state["revision"] >= 50
    assert eval run_state["revision"] == 50
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b01.after.line.001'
    advance until eval run_state["revision"] >= 51
    assert eval run_state["revision"] == 51
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b01.after.line.002'
    advance until eval run_state["revision"] >= 53
    assert eval run_state["revision"] == 53
    assert screen 'night_summary'
    click id 'night_next'
    assert eval run_state["revision"] == 54
    assert screen 'calendar_card'
    click id 'calendar_begin'
    assert eval run_state["revision"] == 55
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.orientation.line.001'
    advance until eval run_state["revision"] >= 56
    assert eval run_state["revision"] == 56
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.orientation.line.002'
    advance until eval run_state["revision"] >= 57
    assert eval run_state["revision"] == 57
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.orientation.line.003'
    advance until eval run_state["revision"] >= 58
    assert eval run_state["revision"] == 58
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.orientation.line.004'
    advance until eval run_state["revision"] >= 59
    assert eval run_state["revision"] == 59
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.orientation.line.005'
    advance until eval run_state["revision"] >= 60
    assert eval run_state["revision"] == 60
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.orientation.line.006'
    advance until eval run_state["revision"] >= 61
    assert eval run_state["revision"] == 61
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.orientation.line.007'
    advance until eval run_state["revision"] >= 62
    assert eval run_state["revision"] == 62
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.orientation.line.008'
    advance until eval run_state["revision"] >= 63
    assert eval run_state["revision"] == 63
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.orientation.line.009'
    advance until eval run_state["revision"] >= 64
    assert eval run_state["revision"] == 64
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.orientation.line.010'
    advance until eval run_state["revision"] >= 66
    assert eval run_state["revision"] == 66
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.line.001'
    advance until eval run_state["revision"] >= 67
    assert eval run_state["revision"] == 67
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.line.002'
    advance until eval run_state["revision"] >= 68
    assert eval run_state["revision"] == 68
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.line.003'
    advance until eval run_state["revision"] >= 69
    assert eval run_state["revision"] == 69
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.line.004'
    advance until eval run_state["revision"] >= 70
    assert eval run_state["revision"] == 70
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.line.005'
    advance until eval run_state["revision"] >= 71
    assert eval run_state["revision"] == 71
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.line.006'
    advance until eval run_state["revision"] >= 72
    assert eval run_state["revision"] == 72
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.line.007'
    advance until eval run_state["revision"] >= 73
    assert eval run_state["revision"] == 73
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.line.008'
    advance until eval run_state["revision"] >= 74
    assert eval run_state["revision"] == 74
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.decision'
    $ qa_checkpoint('choice_before', persist=True)
    $ assert save_native('qa-choice_before', quiet=True)
    assert eval save_compatible('qa-choice_before')
    screenshot 'save-choice_before.png'
    pause .3
    click id 'p3.saeyan.meet.choice.lake'
    assert eval run_state["revision"] == 75
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.choice.lake.line.001'
    $ qa_checkpoint('choice_after', persist=True)
    $ assert save_native('qa-choice_after', quiet=True)
    assert eval save_compatible('qa-choice_after')
    screenshot 'save-choice_after.png'
    advance until eval run_state["revision"] >= 76
    assert eval run_state["revision"] == 76
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.choice.lake.line.002'
    advance until eval run_state["revision"] >= 77
    assert eval run_state["revision"] == 77
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.choice.lake.line.003'
    advance until eval run_state["revision"] >= 78
    assert eval run_state["revision"] == 78
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.choice.lake.line.004'
    advance until eval run_state["revision"] >= 79
    assert eval run_state["revision"] == 79
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.choice.lake.line.005'
    advance until eval run_state["revision"] >= 80
    assert eval run_state["revision"] == 80
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.choice.lake.line.006'
    advance until eval run_state["revision"] >= 81
    assert eval run_state["revision"] == 81
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.after.001'
    advance until eval run_state["revision"] >= 82
    assert eval run_state["revision"] == 82
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.after.002'
    advance until eval run_state["revision"] >= 84
    assert eval run_state["revision"] == 84
    assert screen 'agenda'
    $ qa_scroll_to('p3.saeyan.a01')
    pause 0.05
    click id 'p3.saeyan.a01'
    assert eval run_state["revision"] == 85
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a01.line.001'
    advance until eval run_state["revision"] >= 86
    assert eval run_state["revision"] == 86
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a01.line.002'
    advance until eval run_state["revision"] >= 87
    assert eval run_state["revision"] == 87
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a01.line.003'
    screenshot 'p5-annual-saeyan-dialogue-delivery.png'
    advance until eval run_state["revision"] >= 88
    assert eval run_state["revision"] == 88
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a01.line.004'
    advance until eval run_state["revision"] >= 89
    assert eval run_state["revision"] == 89
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a01.line.005'
    advance until eval run_state["revision"] >= 90
    assert eval run_state["revision"] == 90
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a01.line.006'
    advance until eval run_state["revision"] >= 91
    assert eval run_state["revision"] == 91
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a01.decision'
    pause .3
    screenshot 'p5-annual-modular-photo-choice-delivery.png'
    click id 'p3.saeyan.a01.choice.reverse'
    advance until screen 'agenda'
    $ p3_ui_write('p5-annual-photo-delivery', {'status': 'PASS', 'eventID': 'p3.saeyan.a01', 'completed': 'p3.saeyan.a01' in run_state['completedEvents'], 'evidenceType': 'fresh start native legal inputs; no state injection'})

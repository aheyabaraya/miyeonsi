# Generated UI traces. No state injection; each writer starts a real new game.

testcase p3_native_full_happy:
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
    click id 'p3.saeyan.a01.choice.reverse'
    assert eval run_state["revision"] == 92
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a01.choice.reverse.line.001'
    advance until eval run_state["revision"] >= 93
    assert eval run_state["revision"] == 93
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a01.choice.reverse.line.002'
    advance until eval run_state["revision"] >= 94
    assert eval run_state["revision"] == 94
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a01.choice.reverse.line.003'
    advance until eval run_state["revision"] >= 95
    assert eval run_state["revision"] == 95
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a01.choice.reverse.line.004'
    advance until eval run_state["revision"] >= 96
    assert eval run_state["revision"] == 96
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a01.after.line.001'
    advance until eval run_state["revision"] >= 98
    assert eval run_state["revision"] == 98
    assert screen 'agenda'
    $ qa_scroll_to('p3.saeyan.a02')
    pause 0.05
    click id 'p3.saeyan.a02'
    assert eval run_state["revision"] == 99
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a02.line.001'
    advance until eval run_state["revision"] >= 100
    assert eval run_state["revision"] == 100
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a02.line.002'
    advance until eval run_state["revision"] >= 101
    assert eval run_state["revision"] == 101
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a02.line.003'
    advance until eval run_state["revision"] >= 102
    assert eval run_state["revision"] == 102
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a02.line.004'
    advance until eval run_state["revision"] >= 103
    assert eval run_state["revision"] == 103
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a02.line.005'
    advance until eval run_state["revision"] >= 104
    assert eval run_state["revision"] == 104
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a02.line.006'
    advance until eval run_state["revision"] >= 105
    assert eval run_state["revision"] == 105
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a02.decision'
    pause .3
    click id 'p3.saeyan.a02.choice.guess'
    assert eval run_state["revision"] == 106
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a02.choice.guess.line.001'
    advance until eval run_state["revision"] >= 107
    assert eval run_state["revision"] == 107
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a02.choice.guess.line.002'
    advance until eval run_state["revision"] >= 108
    assert eval run_state["revision"] == 108
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a02.choice.guess.line.003'
    advance until eval run_state["revision"] >= 109
    assert eval run_state["revision"] == 109
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a02.choice.guess.line.004'
    advance until eval run_state["revision"] >= 110
    assert eval run_state["revision"] == 110
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a02.after.line.001'
    advance until eval run_state["revision"] >= 112
    assert eval run_state["revision"] == 112
    assert screen 'night_summary'
    click id 'night_next'
    assert eval run_state["revision"] == 113
    assert screen 'calendar_card'
    click id 'calendar_begin'
    assert eval run_state["revision"] == 114
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.line.001'
    advance until eval run_state["revision"] >= 115
    assert eval run_state["revision"] == 115
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.line.002'
    advance until eval run_state["revision"] >= 116
    assert eval run_state["revision"] == 116
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.line.003'
    advance until eval run_state["revision"] >= 117
    assert eval run_state["revision"] == 117
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.line.004'
    advance until eval run_state["revision"] >= 118
    assert eval run_state["revision"] == 118
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.line.005'
    advance until eval run_state["revision"] >= 119
    assert eval run_state["revision"] == 119
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.line.006'
    advance until eval run_state["revision"] >= 120
    assert eval run_state["revision"] == 120
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.line.007'
    advance until eval run_state["revision"] >= 121
    assert eval run_state["revision"] == 121
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.line.008'
    advance until eval run_state["revision"] >= 122
    assert eval run_state["revision"] == 122
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.decision'
    pause .3
    click id 'p3.saeyan.project.choice.sound'
    assert eval run_state["revision"] == 123
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.choice.sound.line.001'
    advance until eval run_state["revision"] >= 124
    assert eval run_state["revision"] == 124
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.choice.sound.line.002'
    advance until eval run_state["revision"] >= 125
    assert eval run_state["revision"] == 125
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.choice.sound.line.003'
    advance until eval run_state["revision"] >= 126
    assert eval run_state["revision"] == 126
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.choice.sound.line.004'
    advance until eval run_state["revision"] >= 127
    assert eval run_state["revision"] == 127
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.after.001'
    advance until eval run_state["revision"] >= 128
    assert eval run_state["revision"] == 128
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.after.002'
    advance until eval run_state["revision"] >= 130
    assert eval run_state["revision"] == 130
    assert screen 'agenda'
    $ qa_scroll_to('p3.saeyan.a03')
    pause 0.05
    click id 'p3.saeyan.a03'
    assert eval run_state["revision"] == 131
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a03.line.001'
    advance until eval run_state["revision"] >= 132
    assert eval run_state["revision"] == 132
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a03.line.002'
    advance until eval run_state["revision"] >= 133
    assert eval run_state["revision"] == 133
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a03.line.003'
    advance until eval run_state["revision"] >= 134
    assert eval run_state["revision"] == 134
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a03.line.004'
    advance until eval run_state["revision"] >= 135
    assert eval run_state["revision"] == 135
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a03.line.005'
    advance until eval run_state["revision"] >= 136
    assert eval run_state["revision"] == 136
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a03.line.006'
    advance until eval run_state["revision"] >= 137
    assert eval run_state["revision"] == 137
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a03.decision'
    pause .3
    click id 'p3.saeyan.a03.choice.three'
    assert eval run_state["revision"] == 138
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a03.choice.three.line.001'
    advance until eval run_state["revision"] >= 139
    assert eval run_state["revision"] == 139
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a03.choice.three.line.002'
    advance until eval run_state["revision"] >= 140
    assert eval run_state["revision"] == 140
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a03.choice.three.line.003'
    advance until eval run_state["revision"] >= 141
    assert eval run_state["revision"] == 141
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a03.choice.three.line.004'
    advance until eval run_state["revision"] >= 142
    assert eval run_state["revision"] == 142
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a03.after.line.001'
    advance until eval run_state["revision"] >= 144
    assert eval run_state["revision"] == 144
    assert screen 'agenda'
    $ qa_scroll_to('p3.saeyan.a04')
    pause 0.05
    click id 'p3.saeyan.a04'
    assert eval run_state["revision"] == 145
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a04.line.001'
    advance until eval run_state["revision"] >= 146
    assert eval run_state["revision"] == 146
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a04.line.002'
    advance until eval run_state["revision"] >= 147
    assert eval run_state["revision"] == 147
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a04.line.003'
    advance until eval run_state["revision"] >= 148
    assert eval run_state["revision"] == 148
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a04.line.004'
    advance until eval run_state["revision"] >= 149
    assert eval run_state["revision"] == 149
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a04.line.005'
    advance until eval run_state["revision"] >= 150
    assert eval run_state["revision"] == 150
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a04.line.006'
    advance until eval run_state["revision"] >= 151
    assert eval run_state["revision"] == 151
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a04.decision'
    pause .3
    click id 'p3.saeyan.a04.choice.search'
    assert eval run_state["revision"] == 152
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a04.choice.search.line.001'
    advance until eval run_state["revision"] >= 153
    assert eval run_state["revision"] == 153
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a04.choice.search.line.002'
    advance until eval run_state["revision"] >= 154
    assert eval run_state["revision"] == 154
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a04.choice.search.line.003'
    advance until eval run_state["revision"] >= 155
    assert eval run_state["revision"] == 155
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a04.choice.search.line.004'
    advance until eval run_state["revision"] >= 156
    assert eval run_state["revision"] == 156
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a04.after.line.001'
    advance until eval run_state["revision"] >= 158
    assert eval run_state["revision"] == 158
    assert screen 'night_summary'
    click id 'night_next'
    assert eval run_state["revision"] == 159
    assert screen 'calendar_card'
    click id 'calendar_begin'
    assert eval run_state["revision"] == 160
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.spring_exam.line.001'
    advance until eval run_state["revision"] >= 161
    assert eval run_state["revision"] == 161
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.spring_exam.line.002'
    advance until eval run_state["revision"] >= 162
    assert eval run_state["revision"] == 162
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.spring_exam.line.003'
    advance until eval run_state["revision"] >= 163
    assert eval run_state["revision"] == 163
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.spring_exam.line.004'
    advance until eval run_state["revision"] >= 164
    assert eval run_state["revision"] == 164
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.spring_exam.line.005'
    advance until eval run_state["revision"] >= 165
    assert eval run_state["revision"] == 165
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.spring_exam.line.006'
    advance until eval run_state["revision"] >= 166
    assert eval run_state["revision"] == 166
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.spring_exam.line.007'
    advance until eval run_state["revision"] >= 167
    assert eval run_state["revision"] == 167
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.spring_exam.line.008'
    advance until eval run_state["revision"] >= 168
    assert eval run_state["revision"] == 168
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.spring_exam.line.009'
    advance until eval run_state["revision"] >= 170
    assert eval run_state["revision"] == 170
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.line.001'
    advance until eval run_state["revision"] >= 171
    assert eval run_state["revision"] == 171
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.line.002'
    advance until eval run_state["revision"] >= 172
    assert eval run_state["revision"] == 172
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.line.003'
    advance until eval run_state["revision"] >= 173
    assert eval run_state["revision"] == 173
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.line.004'
    advance until eval run_state["revision"] >= 174
    assert eval run_state["revision"] == 174
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.line.005'
    advance until eval run_state["revision"] >= 175
    assert eval run_state["revision"] == 175
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.line.006'
    advance until eval run_state["revision"] >= 176
    assert eval run_state["revision"] == 176
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.line.007'
    advance until eval run_state["revision"] >= 177
    assert eval run_state["revision"] == 177
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.line.008'
    advance until eval run_state["revision"] >= 178
    assert eval run_state["revision"] == 178
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.decision'
    pause .3
    click id 'p3.saeyan.overbook.choice.scope'
    assert eval run_state["revision"] == 179
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.choice.scope.line.001'
    advance until eval run_state["revision"] >= 180
    assert eval run_state["revision"] == 180
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.choice.scope.line.002'
    advance until eval run_state["revision"] >= 181
    assert eval run_state["revision"] == 181
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.choice.scope.line.003'
    advance until eval run_state["revision"] >= 182
    assert eval run_state["revision"] == 182
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.choice.scope.line.004'
    advance until eval run_state["revision"] >= 183
    assert eval run_state["revision"] == 183
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.choice.scope.line.005'
    advance until eval run_state["revision"] >= 184
    assert eval run_state["revision"] == 184
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.choice.scope.line.006'
    advance until eval run_state["revision"] >= 185
    assert eval run_state["revision"] == 185
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.after.001'
    advance until eval run_state["revision"] >= 186
    assert eval run_state["revision"] == 186
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.after.002'
    advance until eval run_state["revision"] >= 188
    assert eval run_state["revision"] == 188
    assert screen 'agenda'
    $ qa_scroll_to('p3.saeyan.a05')
    pause 0.05
    click id 'p3.saeyan.a05'
    assert eval run_state["revision"] == 189
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a05.line.001'
    advance until eval run_state["revision"] >= 190
    assert eval run_state["revision"] == 190
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a05.line.002'
    advance until eval run_state["revision"] >= 191
    assert eval run_state["revision"] == 191
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a05.line.003'
    advance until eval run_state["revision"] >= 192
    assert eval run_state["revision"] == 192
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a05.line.004'
    advance until eval run_state["revision"] >= 193
    assert eval run_state["revision"] == 193
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a05.line.005'
    advance until eval run_state["revision"] >= 194
    assert eval run_state["revision"] == 194
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a05.line.006'
    advance until eval run_state["revision"] >= 195
    assert eval run_state["revision"] == 195
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a05.decision'
    pause .3
    click id 'p3.saeyan.a05.choice.reuse'
    assert eval run_state["revision"] == 196
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a05.choice.reuse.line.001'
    advance until eval run_state["revision"] >= 197
    assert eval run_state["revision"] == 197
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a05.choice.reuse.line.002'
    advance until eval run_state["revision"] >= 198
    assert eval run_state["revision"] == 198
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a05.choice.reuse.line.003'
    advance until eval run_state["revision"] >= 199
    assert eval run_state["revision"] == 199
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a05.choice.reuse.line.004'
    advance until eval run_state["revision"] >= 200
    assert eval run_state["revision"] == 200
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a05.after.line.001'
    advance until eval run_state["revision"] >= 202
    assert eval run_state["revision"] == 202
    assert screen 'agenda'
    $ qa_scroll_to('p3.naingi.b02')
    pause 0.05
    click id 'p3.naingi.b02'
    assert eval run_state["revision"] == 203
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b02.line.001'
    advance until eval run_state["revision"] >= 204
    assert eval run_state["revision"] == 204
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b02.line.002'
    advance until eval run_state["revision"] >= 205
    assert eval run_state["revision"] == 205
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b02.line.003'
    advance until eval run_state["revision"] >= 206
    assert eval run_state["revision"] == 206
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b02.line.004'
    advance until eval run_state["revision"] >= 207
    assert eval run_state["revision"] == 207
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b02.line.005'
    advance until eval run_state["revision"] >= 208
    assert eval run_state["revision"] == 208
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b02.line.006'
    advance until eval run_state["revision"] >= 209
    assert eval run_state["revision"] == 209
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b02.decision'
    pause .3
    click id 'p3.naingi.b02.choice.join'
    assert eval run_state["revision"] == 210
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b02.choice.join.line.001'
    advance until eval run_state["revision"] >= 211
    assert eval run_state["revision"] == 211
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b02.choice.join.line.002'
    advance until eval run_state["revision"] >= 212
    assert eval run_state["revision"] == 212
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b02.choice.join.line.003'
    advance until eval run_state["revision"] >= 213
    assert eval run_state["revision"] == 213
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b02.after.line.001'
    advance until eval run_state["revision"] >= 214
    assert eval run_state["revision"] == 214
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b02.after.line.002'
    advance until eval run_state["revision"] >= 216
    assert eval run_state["revision"] == 216
    assert screen 'night_summary'
    click id 'night_next'
    assert eval run_state["revision"] == 217
    assert screen 'calendar_card'
    click id 'calendar_begin'
    assert eval run_state["revision"] == 218
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.line.001'
    advance until eval run_state["revision"] >= 219
    assert eval run_state["revision"] == 219
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.line.002'
    advance until eval run_state["revision"] >= 220
    assert eval run_state["revision"] == 220
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.line.003'
    advance until eval run_state["revision"] >= 221
    assert eval run_state["revision"] == 221
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.line.004'
    advance until eval run_state["revision"] >= 222
    assert eval run_state["revision"] == 222
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.line.005'
    advance until eval run_state["revision"] >= 223
    assert eval run_state["revision"] == 223
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.line.006'
    advance until eval run_state["revision"] >= 224
    assert eval run_state["revision"] == 224
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.line.007'
    advance until eval run_state["revision"] >= 225
    assert eval run_state["revision"] == 225
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.line.008'
    advance until eval run_state["revision"] >= 226
    assert eval run_state["revision"] == 226
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.decision'
    pause .3
    click id 'p3.saeyan.showing.choice.rescue'
    assert eval run_state["revision"] == 227
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.choice.rescue.line.001'
    advance until eval run_state["revision"] >= 228
    assert eval run_state["revision"] == 228
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.choice.rescue.line.002'
    advance until eval run_state["revision"] >= 229
    assert eval run_state["revision"] == 229
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.choice.rescue.line.003'
    advance until eval run_state["revision"] >= 230
    assert eval run_state["revision"] == 230
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.choice.rescue.line.004'
    advance until eval run_state["revision"] >= 231
    assert eval run_state["revision"] == 231
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.choice.rescue.line.005'
    advance until eval run_state["revision"] >= 232
    assert eval run_state["revision"] == 232
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.choice.rescue.line.006'
    advance until eval run_state["revision"] >= 233
    assert eval run_state["revision"] == 233
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.after.001'
    advance until eval run_state["revision"] >= 234
    assert eval run_state["revision"] == 234
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.after.002'
    advance until eval run_state["revision"] >= 236
    assert eval run_state["revision"] == 236
    assert screen 'agenda'
    $ qa_scroll_to('p3.saeyan.a06')
    pause 0.05
    click id 'p3.saeyan.a06'
    assert eval run_state["revision"] == 237
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a06.line.001'
    advance until eval run_state["revision"] >= 238
    assert eval run_state["revision"] == 238
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a06.line.002'
    advance until eval run_state["revision"] >= 239
    assert eval run_state["revision"] == 239
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a06.line.003'
    advance until eval run_state["revision"] >= 240
    assert eval run_state["revision"] == 240
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a06.line.004'
    advance until eval run_state["revision"] >= 241
    assert eval run_state["revision"] == 241
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a06.line.005'
    advance until eval run_state["revision"] >= 242
    assert eval run_state["revision"] == 242
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a06.line.006'
    advance until eval run_state["revision"] >= 243
    assert eval run_state["revision"] == 243
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a06.decision'
    pause .3
    click id 'p3.saeyan.a06.choice.trade'
    assert eval run_state["revision"] == 244
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a06.choice.trade.line.001'
    advance until eval run_state["revision"] >= 245
    assert eval run_state["revision"] == 245
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a06.choice.trade.line.002'
    advance until eval run_state["revision"] >= 246
    assert eval run_state["revision"] == 246
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a06.choice.trade.line.003'
    advance until eval run_state["revision"] >= 247
    assert eval run_state["revision"] == 247
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a06.choice.trade.line.004'
    advance until eval run_state["revision"] >= 248
    assert eval run_state["revision"] == 248
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a06.after.line.001'
    advance until eval run_state["revision"] >= 250
    assert eval run_state["revision"] == 250
    assert screen 'agenda'
    $ qa_scroll_to('p3.investigate.recording')
    pause 0.05
    click id 'p3.investigate.recording'
    assert eval run_state["revision"] == 251
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.recording.line.001'
    advance until eval run_state["revision"] >= 252
    assert eval run_state["revision"] == 252
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.recording.line.002'
    advance until eval run_state["revision"] >= 253
    assert eval run_state["revision"] == 253
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.recording.line.003'
    advance until eval run_state["revision"] >= 254
    assert eval run_state["revision"] == 254
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.recording.line.004'
    advance until eval run_state["revision"] >= 255
    assert eval run_state["revision"] == 255
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.recording.line.005'
    advance until eval run_state["revision"] >= 256
    assert eval run_state["revision"] == 256
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.recording.line.006'
    advance until eval run_state["revision"] >= 257
    assert eval run_state["revision"] == 257
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.recording.line.007'
    advance until eval run_state["revision"] >= 258
    assert eval run_state["revision"] == 258
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.recording.line.008'
    advance until eval run_state["revision"] >= 259
    assert eval run_state["revision"] == 259
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.recording.line.011'
    advance until eval run_state["revision"] >= 260
    assert eval run_state["revision"] == 260
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.recording.line.010'
    advance until eval run_state["revision"] >= 261
    assert eval run_state["revision"] == 261
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.recording.decision'
    pause .3
    click id 'p3.investigate.recording.choice.context'
    assert eval run_state["revision"] == 262
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.recording.choice.context.line.004'
    advance until eval run_state["revision"] >= 263
    assert eval run_state["revision"] == 263
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.recording.choice.context.line.002'
    advance until eval run_state["revision"] >= 264
    assert eval run_state["revision"] == 264
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.recording.choice.context.line.003'
    advance until eval run_state["revision"] >= 265
    assert eval run_state["revision"] == 265
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.recording.after.line.003'
    advance until eval run_state["revision"] >= 266
    assert eval run_state["revision"] == 266
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.recording.after.line.002'
    advance until eval run_state["revision"] >= 268
    assert eval run_state["revision"] == 268
    assert screen 'night_summary'
    click id 'night_next'
    assert eval run_state["revision"] == 269
    assert screen 'calendar_card'
    click id 'calendar_begin'
    assert eval run_state["revision"] == 270
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.line.001'
    advance until eval run_state["revision"] >= 271
    assert eval run_state["revision"] == 271
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.line.002'
    advance until eval run_state["revision"] >= 272
    assert eval run_state["revision"] == 272
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.line.003'
    advance until eval run_state["revision"] >= 273
    assert eval run_state["revision"] == 273
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.line.004'
    advance until eval run_state["revision"] >= 274
    assert eval run_state["revision"] == 274
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.line.005'
    advance until eval run_state["revision"] >= 275
    assert eval run_state["revision"] == 275
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.line.006'
    advance until eval run_state["revision"] >= 276
    assert eval run_state["revision"] == 276
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.line.007'
    advance until eval run_state["revision"] >= 277
    assert eval run_state["revision"] == 277
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.line.008'
    advance until eval run_state["revision"] >= 278
    assert eval run_state["revision"] == 278
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.decision'
    pause .3
    click id 'p3.common.echo.choice.together'
    assert eval run_state["revision"] == 279
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.choice.together.line.001'
    advance until eval run_state["revision"] >= 280
    assert eval run_state["revision"] == 280
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.choice.together.line.002'
    advance until eval run_state["revision"] >= 281
    assert eval run_state["revision"] == 281
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.choice.together.line.003'
    advance until eval run_state["revision"] >= 282
    assert eval run_state["revision"] == 282
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.after.line.001'
    advance until eval run_state["revision"] >= 283
    assert eval run_state["revision"] == 283
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.after.line.002'
    advance until eval run_state["revision"] >= 285
    assert eval run_state["revision"] == 285
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.line.001'
    advance until eval run_state["revision"] >= 286
    assert eval run_state["revision"] == 286
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.line.002'
    advance until eval run_state["revision"] >= 287
    assert eval run_state["revision"] == 287
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.line.003'
    advance until eval run_state["revision"] >= 288
    assert eval run_state["revision"] == 288
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.line.004'
    advance until eval run_state["revision"] >= 289
    assert eval run_state["revision"] == 289
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.line.005'
    advance until eval run_state["revision"] >= 290
    assert eval run_state["revision"] == 290
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.line.006'
    advance until eval run_state["revision"] >= 291
    assert eval run_state["revision"] == 291
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.line.007'
    advance until eval run_state["revision"] >= 292
    assert eval run_state["revision"] == 292
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.line.008'
    advance until eval run_state["revision"] >= 293
    assert eval run_state["revision"] == 293
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.decision'
    pause .3
    click id 'p3.saeyan.rain.choice.move'
    assert eval run_state["revision"] == 294
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.choice.move.line.001'
    advance until eval run_state["revision"] >= 295
    assert eval run_state["revision"] == 295
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.choice.move.line.002'
    advance until eval run_state["revision"] >= 296
    assert eval run_state["revision"] == 296
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.choice.move.line.003'
    advance until eval run_state["revision"] >= 297
    assert eval run_state["revision"] == 297
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.choice.move.line.004'
    advance until eval run_state["revision"] >= 298
    assert eval run_state["revision"] == 298
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.choice.move.line.005'
    advance until eval run_state["revision"] >= 299
    assert eval run_state["revision"] == 299
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.after.001'
    advance until eval run_state["revision"] >= 300
    assert eval run_state["revision"] == 300
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.after.002'
    advance until eval run_state["revision"] >= 302
    assert eval run_state["revision"] == 302
    assert screen 'agenda'
    $ qa_scroll_to('p3.saeyan.a07')
    pause 0.05
    click id 'p3.saeyan.a07'
    assert eval run_state["revision"] == 303
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a07.line.001'
    advance until eval run_state["revision"] >= 304
    assert eval run_state["revision"] == 304
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a07.line.002'
    advance until eval run_state["revision"] >= 305
    assert eval run_state["revision"] == 305
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a07.line.004'
    advance until eval run_state["revision"] >= 306
    assert eval run_state["revision"] == 306
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a07.line.005'
    advance until eval run_state["revision"] >= 307
    assert eval run_state["revision"] == 307
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a07.line.006'
    advance until eval run_state["revision"] >= 308
    assert eval run_state["revision"] == 308
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a07.line.007'
    advance until eval run_state["revision"] >= 309
    assert eval run_state["revision"] == 309
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a07.line.008'
    advance until eval run_state["revision"] >= 310
    assert eval run_state["revision"] == 310
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a07.decision'
    pause .3
    click id 'p3.saeyan.a07.choice.parallel'
    assert eval run_state["revision"] == 311
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a07.choice.parallel.line.001'
    advance until eval run_state["revision"] >= 312
    assert eval run_state["revision"] == 312
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a07.choice.parallel.line.002'
    advance until eval run_state["revision"] >= 313
    assert eval run_state["revision"] == 313
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a07.choice.parallel.line.003'
    advance until eval run_state["revision"] >= 314
    assert eval run_state["revision"] == 314
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a07.choice.parallel.line.004'
    advance until eval run_state["revision"] >= 315
    assert eval run_state["revision"] == 315
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a07.after.line.001'
    advance until eval run_state["revision"] >= 317
    assert eval run_state["revision"] == 317
    assert screen 'agenda'
    $ qa_scroll_to('p3.naingi.b03')
    pause 0.05
    click id 'p3.naingi.b03'
    assert eval run_state["revision"] == 318
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b03.line.001'
    advance until eval run_state["revision"] >= 319
    assert eval run_state["revision"] == 319
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b03.line.002'
    advance until eval run_state["revision"] >= 320
    assert eval run_state["revision"] == 320
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b03.line.003'
    advance until eval run_state["revision"] >= 321
    assert eval run_state["revision"] == 321
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b03.line.004'
    advance until eval run_state["revision"] >= 322
    assert eval run_state["revision"] == 322
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b03.line.005'
    advance until eval run_state["revision"] >= 323
    assert eval run_state["revision"] == 323
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b03.line.006'
    advance until eval run_state["revision"] >= 324
    assert eval run_state["revision"] == 324
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b03.decision'
    pause .3
    click id 'p3.naingi.b03.choice.join'
    assert eval run_state["revision"] == 325
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b03.choice.join.line.001'
    advance until eval run_state["revision"] >= 326
    assert eval run_state["revision"] == 326
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b03.choice.join.line.002'
    advance until eval run_state["revision"] >= 327
    assert eval run_state["revision"] == 327
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b03.choice.join.line.003'
    advance until eval run_state["revision"] >= 328
    assert eval run_state["revision"] == 328
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b03.choice.join.line.004'
    advance until eval run_state["revision"] >= 329
    assert eval run_state["revision"] == 329
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b03.after.line.001'
    advance until eval run_state["revision"] >= 331
    assert eval run_state["revision"] == 331
    assert screen 'night_summary'
    click id 'night_next'
    assert eval run_state["revision"] == 332
    assert screen 'calendar_card'
    click id 'calendar_begin'
    assert eval run_state["revision"] == 333
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.memory_review.line.001'
    advance until eval run_state["revision"] >= 334
    assert eval run_state["revision"] == 334
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.memory_review.line.002'
    advance until eval run_state["revision"] >= 335
    assert eval run_state["revision"] == 335
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.memory_review.line.003'
    advance until eval run_state["revision"] >= 336
    assert eval run_state["revision"] == 336
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.memory_review.line.004'
    advance until eval run_state["revision"] >= 337
    assert eval run_state["revision"] == 337
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.memory_review.line.005'
    advance until eval run_state["revision"] >= 338
    assert eval run_state["revision"] == 338
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.memory_review.line.007'
    advance until eval run_state["revision"] >= 339
    assert eval run_state["revision"] == 339
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.memory_review.line.008'
    advance until eval run_state["revision"] >= 340
    assert eval run_state["revision"] == 340
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.memory_review.decision'
    pause .3
    click id 'p3.common.memory_review.choice.together'
    assert eval run_state["revision"] == 341
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.memory_review.choice.together.line.001'
    advance until eval run_state["revision"] >= 342
    assert eval run_state["revision"] == 342
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.memory_review.choice.together.line.002'
    advance until eval run_state["revision"] >= 343
    assert eval run_state["revision"] == 343
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.memory_review.choice.together.line.003'
    advance until eval run_state["revision"] >= 344
    assert eval run_state["revision"] == 344
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.memory_review.after.line.001'
    advance until eval run_state["revision"] >= 346
    assert eval run_state["revision"] == 346
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.line.001'
    advance until eval run_state["revision"] >= 347
    assert eval run_state["revision"] == 347
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.line.002'
    advance until eval run_state["revision"] >= 348
    assert eval run_state["revision"] == 348
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.line.003'
    advance until eval run_state["revision"] >= 349
    assert eval run_state["revision"] == 349
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.line.004'
    advance until eval run_state["revision"] >= 350
    assert eval run_state["revision"] == 350
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.line.005'
    advance until eval run_state["revision"] >= 351
    assert eval run_state["revision"] == 351
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.line.006'
    advance until eval run_state["revision"] >= 352
    assert eval run_state["revision"] == 352
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.line.007'
    advance until eval run_state["revision"] >= 353
    assert eval run_state["revision"] == 353
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.line.008'
    advance until eval run_state["revision"] >= 354
    assert eval run_state["revision"] == 354
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.decision'
    pause .3
    click id 'p3.saeyan.summer.choice.duel'
    assert eval run_state["revision"] == 355
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.choice.duel.line.001'
    advance until eval run_state["revision"] >= 356
    assert eval run_state["revision"] == 356
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.choice.duel.line.002'
    advance until eval run_state["revision"] >= 357
    assert eval run_state["revision"] == 357
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.choice.duel.line.003'
    advance until eval run_state["revision"] >= 358
    assert eval run_state["revision"] == 358
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.choice.duel.line.004'
    advance until eval run_state["revision"] >= 359
    assert eval run_state["revision"] == 359
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.choice.duel.line.005'
    advance until eval run_state["revision"] >= 360
    assert eval run_state["revision"] == 360
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.choice.duel.line.006'
    advance until eval run_state["revision"] >= 361
    assert eval run_state["revision"] == 361
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.after.001'
    advance until eval run_state["revision"] >= 362
    assert eval run_state["revision"] == 362
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.after.002'
    advance until eval run_state["revision"] >= 364
    assert eval run_state["revision"] == 364
    assert screen 'agenda'
    $ qa_scroll_to('p3.saeyan.a08')
    pause 0.05
    click id 'p3.saeyan.a08'
    assert eval run_state["revision"] == 365
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a08.line.001'
    advance until eval run_state["revision"] >= 366
    assert eval run_state["revision"] == 366
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a08.line.002'
    advance until eval run_state["revision"] >= 367
    assert eval run_state["revision"] == 367
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a08.line.003'
    advance until eval run_state["revision"] >= 368
    assert eval run_state["revision"] == 368
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a08.line.004'
    advance until eval run_state["revision"] >= 369
    assert eval run_state["revision"] == 369
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a08.line.005'
    advance until eval run_state["revision"] >= 370
    assert eval run_state["revision"] == 370
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a08.line.006'
    advance until eval run_state["revision"] >= 371
    assert eval run_state["revision"] == 371
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a08.decision'
    pause .3
    click id 'p3.saeyan.a08.choice.mime'
    assert eval run_state["revision"] == 372
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a08.choice.mime.line.001'
    advance until eval run_state["revision"] >= 373
    assert eval run_state["revision"] == 373
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a08.choice.mime.line.002'
    advance until eval run_state["revision"] >= 374
    assert eval run_state["revision"] == 374
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a08.choice.mime.line.003'
    advance until eval run_state["revision"] >= 375
    assert eval run_state["revision"] == 375
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a08.choice.mime.line.004'
    advance until eval run_state["revision"] >= 376
    assert eval run_state["revision"] == 376
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a08.after.line.001'
    advance until eval run_state["revision"] >= 378
    assert eval run_state["revision"] == 378
    assert screen 'agenda'
    $ qa_scroll_to('p3.saeyan.a09')
    pause 0.05
    click id 'p3.saeyan.a09'
    assert eval run_state["revision"] == 379
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a09.line.001'
    advance until eval run_state["revision"] >= 380
    assert eval run_state["revision"] == 380
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a09.line.002'
    advance until eval run_state["revision"] >= 381
    assert eval run_state["revision"] == 381
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a09.line.003'
    advance until eval run_state["revision"] >= 382
    assert eval run_state["revision"] == 382
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a09.line.004'
    advance until eval run_state["revision"] >= 383
    assert eval run_state["revision"] == 383
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a09.line.005'
    advance until eval run_state["revision"] >= 384
    assert eval run_state["revision"] == 384
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a09.line.006'
    advance until eval run_state["revision"] >= 385
    assert eval run_state["revision"] == 385
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a09.decision'
    pause .3
    click id 'p3.saeyan.a09.choice.detour'
    assert eval run_state["revision"] == 386
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a09.choice.detour.line.001'
    advance until eval run_state["revision"] >= 387
    assert eval run_state["revision"] == 387
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a09.choice.detour.line.002'
    advance until eval run_state["revision"] >= 388
    assert eval run_state["revision"] == 388
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a09.choice.detour.line.003'
    advance until eval run_state["revision"] >= 389
    assert eval run_state["revision"] == 389
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a09.choice.detour.line.004'
    advance until eval run_state["revision"] >= 390
    assert eval run_state["revision"] == 390
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a09.after.line.001'
    advance until eval run_state["revision"] >= 392
    assert eval run_state["revision"] == 392
    assert screen 'night_summary'
    click id 'night_next'
    assert eval run_state["revision"] == 393
    assert screen 'calendar_card'
    click id 'calendar_begin'
    assert eval run_state["revision"] == 394
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.archive_context.line.001'
    advance until eval run_state["revision"] >= 395
    assert eval run_state["revision"] == 395
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.archive_context.line.002'
    advance until eval run_state["revision"] >= 396
    assert eval run_state["revision"] == 396
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.archive_context.line.004'
    advance until eval run_state["revision"] >= 397
    assert eval run_state["revision"] == 397
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.archive_context.line.006'
    advance until eval run_state["revision"] >= 398
    assert eval run_state["revision"] == 398
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.archive_context.line.007'
    advance until eval run_state["revision"] >= 399
    assert eval run_state["revision"] == 399
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.archive_context.line.008'
    advance until eval run_state["revision"] >= 400
    assert eval run_state["revision"] == 400
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.archive_context.line.009'
    advance until eval run_state["revision"] >= 401
    assert eval run_state["revision"] == 401
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.archive_context.decision'
    pause .3
    click id 'p3.common.archive_context.choice.together'
    assert eval run_state["revision"] == 402
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.archive_context.choice.together.line.001'
    advance until eval run_state["revision"] >= 403
    assert eval run_state["revision"] == 403
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.archive_context.choice.together.line.002'
    advance until eval run_state["revision"] >= 404
    assert eval run_state["revision"] == 404
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.archive_context.choice.together.line.003'
    advance until eval run_state["revision"] >= 405
    assert eval run_state["revision"] == 405
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.archive_context.after.line.001'
    advance until eval run_state["revision"] >= 407
    assert eval run_state["revision"] == 407
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.line.001'
    advance until eval run_state["revision"] >= 408
    assert eval run_state["revision"] == 408
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.line.002'
    advance until eval run_state["revision"] >= 409
    assert eval run_state["revision"] == 409
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.line.003'
    advance until eval run_state["revision"] >= 410
    assert eval run_state["revision"] == 410
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.line.005'
    advance until eval run_state["revision"] >= 411
    assert eval run_state["revision"] == 411
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.line.006'
    advance until eval run_state["revision"] >= 412
    assert eval run_state["revision"] == 412
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.line.007'
    advance until eval run_state["revision"] >= 413
    assert eval run_state["revision"] == 413
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.line.008'
    advance until eval run_state["revision"] >= 414
    assert eval run_state["revision"] == 414
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.line.009'
    advance until eval run_state["revision"] >= 415
    assert eval run_state["revision"] == 415
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.decision'
    pause .3
    click id 'p3.saeyan.edit.choice.restore'
    assert eval run_state["revision"] == 416
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.choice.restore.line.001'
    advance until eval run_state["revision"] >= 417
    assert eval run_state["revision"] == 417
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.choice.restore.line.002'
    advance until eval run_state["revision"] >= 418
    assert eval run_state["revision"] == 418
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.choice.restore.line.003'
    advance until eval run_state["revision"] >= 419
    assert eval run_state["revision"] == 419
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.choice.restore.line.004'
    advance until eval run_state["revision"] >= 420
    assert eval run_state["revision"] == 420
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.choice.restore.line.005'
    advance until eval run_state["revision"] >= 421
    assert eval run_state["revision"] == 421
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.choice.restore.line.006'
    advance until eval run_state["revision"] >= 422
    assert eval run_state["revision"] == 422
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.after.001'
    advance until eval run_state["revision"] >= 423
    assert eval run_state["revision"] == 423
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.after.002'
    advance until eval run_state["revision"] >= 425
    assert eval run_state["revision"] == 425
    assert screen 'agenda'
    $ qa_scroll_to('p3.naingi.b04')
    pause 0.05
    click id 'p3.naingi.b04'
    assert eval run_state["revision"] == 426
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b04.line.001'
    advance until eval run_state["revision"] >= 427
    assert eval run_state["revision"] == 427
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b04.line.002'
    advance until eval run_state["revision"] >= 428
    assert eval run_state["revision"] == 428
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b04.line.003'
    advance until eval run_state["revision"] >= 429
    assert eval run_state["revision"] == 429
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b04.line.004'
    advance until eval run_state["revision"] >= 430
    assert eval run_state["revision"] == 430
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b04.line.005'
    advance until eval run_state["revision"] >= 431
    assert eval run_state["revision"] == 431
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b04.line.006'
    advance until eval run_state["revision"] >= 432
    assert eval run_state["revision"] == 432
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b04.decision'
    pause .3
    click id 'p3.naingi.b04.choice.join'
    assert eval run_state["revision"] == 433
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b04.choice.join.line.001'
    advance until eval run_state["revision"] >= 434
    assert eval run_state["revision"] == 434
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b04.choice.join.line.002'
    advance until eval run_state["revision"] >= 435
    assert eval run_state["revision"] == 435
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b04.choice.join.line.003'
    advance until eval run_state["revision"] >= 436
    assert eval run_state["revision"] == 436
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b04.choice.join.line.004'
    advance until eval run_state["revision"] >= 437
    assert eval run_state["revision"] == 437
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b04.after.line.001'
    advance until eval run_state["revision"] >= 439
    assert eval run_state["revision"] == 439
    assert screen 'agenda'
    $ qa_scroll_to('p3.naingi.b05')
    pause 0.05
    click id 'p3.naingi.b05'
    assert eval run_state["revision"] == 440
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b05.line.001'
    advance until eval run_state["revision"] >= 441
    assert eval run_state["revision"] == 441
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b05.line.002'
    advance until eval run_state["revision"] >= 442
    assert eval run_state["revision"] == 442
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b05.line.003'
    advance until eval run_state["revision"] >= 443
    assert eval run_state["revision"] == 443
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b05.line.004'
    advance until eval run_state["revision"] >= 444
    assert eval run_state["revision"] == 444
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b05.line.005'
    advance until eval run_state["revision"] >= 445
    assert eval run_state["revision"] == 445
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b05.decision'
    pause .3
    click id 'p3.naingi.b05.choice.join'
    assert eval run_state["revision"] == 446
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b05.choice.join.line.001'
    advance until eval run_state["revision"] >= 447
    assert eval run_state["revision"] == 447
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b05.choice.join.line.002'
    advance until eval run_state["revision"] >= 448
    assert eval run_state["revision"] == 448
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b05.choice.join.line.003'
    advance until eval run_state["revision"] >= 449
    assert eval run_state["revision"] == 449
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b05.choice.join.line.004'
    advance until eval run_state["revision"] >= 450
    assert eval run_state["revision"] == 450
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b05.after.line.001'
    advance until eval run_state["revision"] >= 451
    assert eval run_state["revision"] == 451
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b05.after.line.002'
    advance until eval run_state["revision"] >= 453
    assert eval run_state["revision"] == 453
    assert screen 'night_summary'
    click id 'night_next'
    assert eval run_state["revision"] == 454
    assert screen 'calendar_card'
    click id 'calendar_begin'
    assert eval run_state["revision"] == 455
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.deadline.line.001'
    advance until eval run_state["revision"] >= 456
    assert eval run_state["revision"] == 456
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.deadline.line.002'
    advance until eval run_state["revision"] >= 457
    assert eval run_state["revision"] == 457
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.deadline.line.003'
    advance until eval run_state["revision"] >= 458
    assert eval run_state["revision"] == 458
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.deadline.line.004'
    advance until eval run_state["revision"] >= 459
    assert eval run_state["revision"] == 459
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.deadline.line.005'
    advance until eval run_state["revision"] >= 460
    assert eval run_state["revision"] == 460
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.deadline.line.006'
    advance until eval run_state["revision"] >= 461
    assert eval run_state["revision"] == 461
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.deadline.line.007'
    advance until eval run_state["revision"] >= 462
    assert eval run_state["revision"] == 462
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.deadline.line.008'
    advance until eval run_state["revision"] >= 463
    assert eval run_state["revision"] == 463
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.deadline.line.009'
    advance until eval run_state["revision"] >= 464
    assert eval run_state["revision"] == 464
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.deadline.line.010'
    advance until eval run_state["revision"] >= 465
    assert eval run_state["revision"] == 465
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.deadline.line.011'
    advance until eval run_state["revision"] >= 466
    assert eval run_state["revision"] == 466
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.deadline.line.012'
    advance until eval run_state["revision"] >= 468
    assert eval run_state["revision"] == 468
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.line.001'
    advance until eval run_state["revision"] >= 469
    assert eval run_state["revision"] == 469
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.line.002'
    advance until eval run_state["revision"] >= 470
    assert eval run_state["revision"] == 470
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.line.003'
    advance until eval run_state["revision"] >= 471
    assert eval run_state["revision"] == 471
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.line.004'
    advance until eval run_state["revision"] >= 472
    assert eval run_state["revision"] == 472
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.line.005'
    advance until eval run_state["revision"] >= 473
    assert eval run_state["revision"] == 473
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.line.006'
    advance until eval run_state["revision"] >= 474
    assert eval run_state["revision"] == 474
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.line.007'
    advance until eval run_state["revision"] >= 475
    assert eval run_state["revision"] == 475
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.line.008'
    advance until eval run_state["revision"] >= 476
    assert eval run_state["revision"] == 476
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.line.009'
    advance until eval run_state["revision"] >= 477
    assert eval run_state["revision"] == 477
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.decision'
    pause .3
    click id 'p3.saeyan.intent.choice.slow'
    assert eval run_state["revision"] == 478
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.choice.slow.line.001'
    advance until eval run_state["revision"] >= 479
    assert eval run_state["revision"] == 479
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.choice.slow.line.002'
    advance until eval run_state["revision"] >= 480
    assert eval run_state["revision"] == 480
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.choice.slow.line.003'
    advance until eval run_state["revision"] >= 481
    assert eval run_state["revision"] == 481
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.choice.slow.line.004'
    advance until eval run_state["revision"] >= 482
    assert eval run_state["revision"] == 482
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.after.001'
    advance until eval run_state["revision"] >= 483
    assert eval run_state["revision"] == 483
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.after.002'
    advance until eval run_state["revision"] >= 485
    assert eval run_state["revision"] == 485
    assert screen 'agenda'
    $ qa_scroll_to('agenda_rest')
    pause 0.05
    click id 'agenda_rest'
    assert eval run_state["revision"] == 486
    assert screen 'agenda'
    $ qa_scroll_to('agenda_rest')
    pause 0.05
    click id 'agenda_rest'
    assert eval run_state["revision"] == 487
    assert screen 'night_summary'
    click id 'night_next'
    assert eval run_state["revision"] == 488
    assert screen 'calendar_card'
    click id 'calendar_begin'
    assert eval run_state["revision"] == 489
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.exam.line.001'
    advance until eval run_state["revision"] >= 490
    assert eval run_state["revision"] == 490
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.exam.line.002'
    advance until eval run_state["revision"] >= 491
    assert eval run_state["revision"] == 491
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.exam.line.003'
    advance until eval run_state["revision"] >= 492
    assert eval run_state["revision"] == 492
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.exam.line.004'
    advance until eval run_state["revision"] >= 493
    assert eval run_state["revision"] == 493
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.exam.line.005'
    advance until eval run_state["revision"] >= 494
    assert eval run_state["revision"] == 494
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.exam.line.006'
    advance until eval run_state["revision"] >= 495
    assert eval run_state["revision"] == 495
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.exam.line.007'
    advance until eval run_state["revision"] >= 496
    assert eval run_state["revision"] == 496
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.exam.line.008'
    advance until eval run_state["revision"] >= 497
    assert eval run_state["revision"] == 497
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.exam.line.009'
    advance until eval run_state["revision"] >= 499
    assert eval run_state["revision"] == 499
    assert screen 'route_candidates'
    $ qa_checkpoint('prelock', persist=True)
    $ assert save_native('qa-prelock', quiet=True)
    assert eval save_compatible('qa-prelock')
    screenshot 'save-prelock.png'
    $ qa_checkpoint("candidate-before")
    click id "detail_cast.01"
    assert screen "candidate_details"
    click id "candidate_cancel"
    assert eval qa_same("candidate-before")
    screenshot 'p3_native_full_happy-gate.png'
    click id 'lock_cast.01'
    assert eval run_state["revision"] == 500
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.entry.line.001'
    $ qa_checkpoint('postlock', persist=True)
    $ assert save_native('qa-postlock', quiet=True)
    assert eval save_compatible('qa-postlock')
    screenshot 'save-postlock.png'
    advance until eval run_state["revision"] >= 501
    assert eval run_state["revision"] == 501
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.entry.line.002'
    advance until eval run_state["revision"] >= 502
    assert eval run_state["revision"] == 502
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.entry.line.003'
    advance until eval run_state["revision"] >= 503
    assert eval run_state["revision"] == 503
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.entry.line.006'
    advance until eval run_state["revision"] >= 504
    assert eval run_state["revision"] == 504
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.entry.line.007'
    advance until eval run_state["revision"] >= 505
    assert eval run_state["revision"] == 505
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.entry.line.008'
    advance until eval run_state["revision"] >= 506
    assert eval run_state["revision"] == 506
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.entry.line.009'
    advance until eval run_state["revision"] >= 507
    assert eval run_state["revision"] == 507
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.entry.decision'
    pause .3
    click id 'p3.saeyan.entry.choice.plan'
    assert eval run_state["revision"] == 508
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.entry.choice.plan.line.001'
    advance until eval run_state["revision"] >= 509
    assert eval run_state["revision"] == 509
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.entry.choice.plan.line.002'
    advance until eval run_state["revision"] >= 510
    assert eval run_state["revision"] == 510
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.entry.choice.plan.line.003'
    advance until eval run_state["revision"] >= 511
    assert eval run_state["revision"] == 511
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.entry.choice.plan.line.004'
    advance until eval run_state["revision"] >= 512
    assert eval run_state["revision"] == 512
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.entry.choice.plan.line.005'
    advance until eval run_state["revision"] >= 513
    assert eval run_state["revision"] == 513
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.entry.after.001'
    advance until eval run_state["revision"] >= 514
    assert eval run_state["revision"] == 514
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.entry.after.002'
    advance until eval run_state["revision"] >= 516
    assert eval run_state["revision"] == 516
    assert screen 'agenda'
    $ qa_scroll_to('agenda_rest')
    pause 0.05
    click id 'agenda_rest'
    assert eval run_state["revision"] == 517
    assert screen 'agenda'
    $ qa_scroll_to('agenda_rest')
    pause 0.05
    click id 'agenda_rest'
    assert eval run_state["revision"] == 518
    assert screen 'night_summary'
    click id 'night_next'
    assert eval run_state["revision"] == 519
    assert screen 'calendar_card'
    click id 'calendar_begin'
    assert eval run_state["revision"] == 520
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.possession.line.001'
    advance until eval run_state["revision"] >= 521
    assert eval run_state["revision"] == 521
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.possession.line.002'
    advance until eval run_state["revision"] >= 522
    assert eval run_state["revision"] == 522
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.possession.line.003'
    $ qa_checkpoint('intruder', persist=True)
    $ assert save_native('qa-intruder', quiet=True)
    assert eval save_compatible('qa-intruder')
    screenshot 'save-intruder.png'
    advance until eval run_state["revision"] >= 523
    assert eval run_state["revision"] == 523
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.possession.line.004'
    advance until eval run_state["revision"] >= 524
    assert eval run_state["revision"] == 524
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.possession.line.005'
    advance until eval run_state["revision"] >= 525
    assert eval run_state["revision"] == 525
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.possession.line.006'
    advance until eval run_state["revision"] >= 526
    assert eval run_state["revision"] == 526
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.possession.line.007'
    advance until eval run_state["revision"] >= 527
    assert eval run_state["revision"] == 527
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.possession.line.008'
    advance until eval run_state["revision"] >= 528
    assert eval run_state["revision"] == 528
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.possession.line.009'
    advance until eval run_state["revision"] >= 529
    assert eval run_state["revision"] == 529
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.possession.line.010'
    advance until eval run_state["revision"] >= 530
    assert eval run_state["revision"] == 530
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.possession.line.011'
    advance until eval run_state["revision"] >= 531
    assert eval run_state["revision"] == 531
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.possession.line.012'
    advance until eval run_state["revision"] >= 532
    assert eval run_state["revision"] == 532
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.possession.line.013'
    advance until eval run_state["revision"] >= 533
    assert eval run_state["revision"] == 533
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.possession.line.014'
    advance until eval run_state["revision"] >= 534
    assert eval run_state["revision"] == 534
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.possession.line.015'
    advance until eval run_state["revision"] >= 535
    assert eval run_state["revision"] == 535
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.possession.line.016'
    advance until eval run_state["revision"] >= 536
    assert eval run_state["revision"] == 536
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.possession.line.017'
    advance until eval run_state["revision"] >= 537
    assert eval run_state["revision"] == 537
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.possession.line.018'
    advance until eval run_state["revision"] >= 538
    assert eval run_state["revision"] == 538
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.possession.line.019'
    advance until eval run_state["revision"] >= 539
    assert eval run_state["revision"] == 539
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.possession.line.020'
    advance until eval run_state["revision"] >= 541
    assert eval run_state["revision"] == 541
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.aftermath.line.001'
    advance until eval run_state["revision"] >= 542
    assert eval run_state["revision"] == 542
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.aftermath.line.002'
    advance until eval run_state["revision"] >= 543
    assert eval run_state["revision"] == 543
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.aftermath.line.003'
    advance until eval run_state["revision"] >= 544
    assert eval run_state["revision"] == 544
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.aftermath.line.004'
    advance until eval run_state["revision"] >= 545
    assert eval run_state["revision"] == 545
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.aftermath.line.005'
    advance until eval run_state["revision"] >= 546
    assert eval run_state["revision"] == 546
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.aftermath.line.006'
    advance until eval run_state["revision"] >= 547
    assert eval run_state["revision"] == 547
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.aftermath.line.007'
    advance until eval run_state["revision"] >= 548
    assert eval run_state["revision"] == 548
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.aftermath.line.008'
    advance until eval run_state["revision"] >= 549
    assert eval run_state["revision"] == 549
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.aftermath.line.009'
    advance until eval run_state["revision"] >= 550
    assert eval run_state["revision"] == 550
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.aftermath.decision'
    pause .3
    click id 'p3.saeyan.aftermath.choice.listen'
    assert eval run_state["revision"] == 551
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.aftermath.choice.listen.line.001'
    advance until eval run_state["revision"] >= 552
    assert eval run_state["revision"] == 552
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.aftermath.choice.listen.line.002'
    advance until eval run_state["revision"] >= 553
    assert eval run_state["revision"] == 553
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.aftermath.choice.listen.line.003'
    advance until eval run_state["revision"] >= 554
    assert eval run_state["revision"] == 554
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.aftermath.choice.listen.line.004'
    advance until eval run_state["revision"] >= 555
    assert eval run_state["revision"] == 555
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.aftermath.choice.listen.line.005'
    advance until eval run_state["revision"] >= 556
    assert eval run_state["revision"] == 556
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.aftermath.after.001'
    advance until eval run_state["revision"] >= 557
    assert eval run_state["revision"] == 557
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.aftermath.after.002'
    advance until eval run_state["revision"] >= 559
    assert eval run_state["revision"] == 559
    assert screen 'agenda'
    $ qa_scroll_to('p3.investigate.current')
    pause 0.05
    click id 'p3.investigate.current'
    assert eval run_state["revision"] == 560
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.current.line.001'
    advance until eval run_state["revision"] >= 561
    assert eval run_state["revision"] == 561
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.current.line.002'
    advance until eval run_state["revision"] >= 562
    assert eval run_state["revision"] == 562
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.current.line.003'
    advance until eval run_state["revision"] >= 563
    assert eval run_state["revision"] == 563
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.current.line.004'
    advance until eval run_state["revision"] >= 564
    assert eval run_state["revision"] == 564
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.current.line.005'
    advance until eval run_state["revision"] >= 565
    assert eval run_state["revision"] == 565
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.current.line.006'
    advance until eval run_state["revision"] >= 566
    assert eval run_state["revision"] == 566
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.current.line.007'
    advance until eval run_state["revision"] >= 567
    assert eval run_state["revision"] == 567
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.current.line.008'
    advance until eval run_state["revision"] >= 568
    assert eval run_state["revision"] == 568
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.current.line.009'
    advance until eval run_state["revision"] >= 569
    assert eval run_state["revision"] == 569
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.current.line.010'
    advance until eval run_state["revision"] >= 570
    assert eval run_state["revision"] == 570
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.current.line.011'
    advance until eval run_state["revision"] >= 571
    assert eval run_state["revision"] == 571
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.current.line.012'
    advance until eval run_state["revision"] >= 572
    assert eval run_state["revision"] == 572
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.current.decision'
    pause .3
    click id 'p3.investigate.current.choice.context'
    assert eval run_state["revision"] == 573
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.current.choice.context.line.001'
    advance until eval run_state["revision"] >= 574
    assert eval run_state["revision"] == 574
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.current.choice.context.line.002'
    advance until eval run_state["revision"] >= 575
    assert eval run_state["revision"] == 575
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.current.choice.context.line.003'
    advance until eval run_state["revision"] >= 576
    assert eval run_state["revision"] == 576
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.current.after.line.001'
    advance until eval run_state["revision"] >= 577
    assert eval run_state["revision"] == 577
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.current.after.line.002'
    advance until eval run_state["revision"] >= 578
    assert eval run_state["revision"] == 578
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.current.after.line.003'
    advance until eval run_state["revision"] >= 580
    assert eval run_state["revision"] == 580
    assert screen 'agenda'
    $ qa_scroll_to('agenda_rest')
    pause 0.05
    click id 'agenda_rest'
    assert eval run_state["revision"] == 581
    assert screen 'night_summary'
    click id 'night_next'
    assert eval run_state["revision"] == 582
    assert screen 'calendar_card'
    click id 'calendar_begin'
    assert eval run_state["revision"] == 583
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.evidence_review.line.001'
    advance until eval run_state["revision"] >= 584
    assert eval run_state["revision"] == 584
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.evidence_review.line.002'
    advance until eval run_state["revision"] >= 585
    assert eval run_state["revision"] == 585
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.evidence_review.line.004'
    advance until eval run_state["revision"] >= 586
    assert eval run_state["revision"] == 586
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.evidence_review.line.006'
    advance until eval run_state["revision"] >= 587
    assert eval run_state["revision"] == 587
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.evidence_review.line.007'
    advance until eval run_state["revision"] >= 588
    assert eval run_state["revision"] == 588
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.evidence_review.line.010'
    advance until eval run_state["revision"] >= 589
    assert eval run_state["revision"] == 589
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.evidence_review.line.012'
    advance until eval run_state["revision"] >= 590
    assert eval run_state["revision"] == 590
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.evidence_review.line.013'
    advance until eval run_state["revision"] >= 591
    assert eval run_state["revision"] == 591
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.evidence_review.line.014'
    advance until eval run_state["revision"] >= 592
    assert eval run_state["revision"] == 592
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.evidence_review.line.015'
    advance until eval run_state["revision"] >= 594
    assert eval run_state["revision"] == 594
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.line.001'
    advance until eval run_state["revision"] >= 595
    assert eval run_state["revision"] == 595
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.line.002'
    advance until eval run_state["revision"] >= 596
    assert eval run_state["revision"] == 596
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.line.003'
    advance until eval run_state["revision"] >= 597
    assert eval run_state["revision"] == 597
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.line.004'
    advance until eval run_state["revision"] >= 598
    assert eval run_state["revision"] == 598
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.line.005'
    advance until eval run_state["revision"] >= 599
    assert eval run_state["revision"] == 599
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.line.006'
    advance until eval run_state["revision"] >= 600
    assert eval run_state["revision"] == 600
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.line.007'
    advance until eval run_state["revision"] >= 601
    assert eval run_state["revision"] == 601
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.line.008'
    advance until eval run_state["revision"] >= 602
    assert eval run_state["revision"] == 602
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.line.009'
    advance until eval run_state["revision"] >= 603
    assert eval run_state["revision"] == 603
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.decision'
    $ qa_checkpoint('repair_before', persist=True)
    $ assert save_native('qa-repair_before', quiet=True)
    assert eval save_compatible('qa-repair_before')
    screenshot 'save-repair_before.png'
    pause .3
    click id 'p3.saeyan.repair.choice.one_task'
    assert eval run_state["revision"] == 604
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.choice.one_task.line.001'
    advance until eval run_state["revision"] >= 605
    assert eval run_state["revision"] == 605
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.choice.one_task.line.002'
    advance until eval run_state["revision"] >= 606
    assert eval run_state["revision"] == 606
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.choice.one_task.line.003'
    advance until eval run_state["revision"] >= 607
    assert eval run_state["revision"] == 607
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.choice.one_task.line.004'
    advance until eval run_state["revision"] >= 608
    assert eval run_state["revision"] == 608
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.choice.one_task.line.005'
    advance until eval run_state["revision"] >= 609
    assert eval run_state["revision"] == 609
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.choice.one_task.line.006'
    advance until eval run_state["revision"] >= 610
    assert eval run_state["revision"] == 610
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.choice.one_task.line.007'
    advance until eval run_state["revision"] >= 611
    assert eval run_state["revision"] == 611
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.after.001'
    advance until eval run_state["revision"] >= 612
    assert eval run_state["revision"] == 612
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.after.002'
    advance until eval run_state["revision"] >= 613
    assert eval run_state["revision"] == 613
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.after.004'
    advance until eval run_state["revision"] >= 614
    assert eval run_state["revision"] == 614
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.after.005'
    advance until eval run_state["revision"] >= 615
    assert eval run_state["revision"] == 615
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.after.006'
    advance until eval run_state["revision"] >= 616
    assert eval run_state["revision"] == 616
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.after.007'
    advance until eval run_state["revision"] >= 618
    assert eval run_state["revision"] == 618
    assert screen 'agenda'
    $ qa_checkpoint('repair_after', persist=True)
    $ assert save_native('qa-repair_after', quiet=True)
    assert eval save_compatible('qa-repair_after')
    screenshot 'save-repair_after.png'
    $ qa_scroll_to('agenda_rest')
    pause 0.05
    click id 'agenda_rest'
    assert eval run_state["revision"] == 619
    assert screen 'agenda'
    $ qa_scroll_to('agenda_rest')
    pause 0.05
    click id 'agenda_rest'
    assert eval run_state["revision"] == 620
    assert screen 'night_summary'
    click id 'night_next'
    assert eval run_state["revision"] == 621
    assert screen 'calendar_card'
    click id 'calendar_begin'
    assert eval run_state["revision"] == 622
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.identity_check.line.001'
    advance until eval run_state["revision"] >= 623
    assert eval run_state["revision"] == 623
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.identity_check.line.002'
    advance until eval run_state["revision"] >= 624
    assert eval run_state["revision"] == 624
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.identity_check.line.003'
    advance until eval run_state["revision"] >= 625
    assert eval run_state["revision"] == 625
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.identity_check.line.010'
    advance until eval run_state["revision"] >= 626
    assert eval run_state["revision"] == 626
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.identity_check.line.011'
    advance until eval run_state["revision"] >= 627
    assert eval run_state["revision"] == 627
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.identity_check.decision'
    pause .3
    click id 'p3.common.identity_check.choice.together'
    assert eval run_state["revision"] == 628
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.identity_check.choice.together.line.001'
    advance until eval run_state["revision"] >= 629
    assert eval run_state["revision"] == 629
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.identity_check.choice.together.line.002'
    advance until eval run_state["revision"] >= 630
    assert eval run_state["revision"] == 630
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.identity_check.choice.together.line.003'
    advance until eval run_state["revision"] >= 631
    assert eval run_state["revision"] == 631
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.identity_check.choice.together.line.004'
    advance until eval run_state["revision"] >= 632
    assert eval run_state["revision"] == 632
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.identity_check.after.line.001'
    advance until eval run_state["revision"] >= 634
    assert eval run_state["revision"] == 634
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.future.line.001'
    advance until eval run_state["revision"] >= 635
    assert eval run_state["revision"] == 635
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.future.line.002'
    advance until eval run_state["revision"] >= 636
    assert eval run_state["revision"] == 636
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.future.line.003'
    advance until eval run_state["revision"] >= 637
    assert eval run_state["revision"] == 637
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.future.line.004'
    advance until eval run_state["revision"] >= 638
    assert eval run_state["revision"] == 638
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.future.line.005'
    advance until eval run_state["revision"] >= 639
    assert eval run_state["revision"] == 639
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.future.line.006'
    advance until eval run_state["revision"] >= 640
    assert eval run_state["revision"] == 640
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.future.line.007'
    advance until eval run_state["revision"] >= 641
    assert eval run_state["revision"] == 641
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.future.line.008'
    advance until eval run_state["revision"] >= 642
    assert eval run_state["revision"] == 642
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.future.line.009'
    advance until eval run_state["revision"] >= 643
    assert eval run_state["revision"] == 643
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.future.decision'
    pause .3
    click id 'p3.saeyan.future.choice.unfinished'
    assert eval run_state["revision"] == 644
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.future.choice.unfinished.line.001'
    advance until eval run_state["revision"] >= 645
    assert eval run_state["revision"] == 645
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.future.choice.unfinished.line.002'
    advance until eval run_state["revision"] >= 646
    assert eval run_state["revision"] == 646
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.future.choice.unfinished.line.003'
    advance until eval run_state["revision"] >= 647
    assert eval run_state["revision"] == 647
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.future.choice.unfinished.line.004'
    advance until eval run_state["revision"] >= 648
    assert eval run_state["revision"] == 648
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.future.choice.unfinished.line.005'
    advance until eval run_state["revision"] >= 649
    assert eval run_state["revision"] == 649
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.future.after.001'
    advance until eval run_state["revision"] >= 650
    assert eval run_state["revision"] == 650
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.future.after.002'
    advance until eval run_state["revision"] >= 652
    assert eval run_state["revision"] == 652
    assert screen 'agenda'
    $ qa_checkpoint('last_activity', persist=True)
    $ assert save_native('qa-last_activity', quiet=True)
    assert eval save_compatible('qa-last_activity')
    screenshot 'save-last_activity.png'
    $ qa_scroll_to('agenda_rest')
    pause 0.05
    click id 'agenda_rest'
    assert eval run_state["revision"] == 653
    assert screen 'agenda'
    $ qa_scroll_to('agenda_rest')
    pause 0.05
    click id 'agenda_rest'
    assert eval run_state["revision"] == 654
    assert screen 'night_summary'
    click id 'night_next'
    assert eval run_state["revision"] == 655
    assert screen 'calendar_card'
    click id 'calendar_begin'
    assert eval run_state["revision"] == 656
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.departure.line.001'
    advance until eval run_state["revision"] >= 657
    assert eval run_state["revision"] == 657
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.departure.line.002'
    advance until eval run_state["revision"] >= 658
    assert eval run_state["revision"] == 658
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.departure.line.003'
    advance until eval run_state["revision"] >= 659
    assert eval run_state["revision"] == 659
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.departure.line.004'
    advance until eval run_state["revision"] >= 660
    assert eval run_state["revision"] == 660
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.departure.line.005'
    advance until eval run_state["revision"] >= 661
    assert eval run_state["revision"] == 661
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.departure.line.006'
    advance until eval run_state["revision"] >= 662
    assert eval run_state["revision"] == 662
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.departure.line.007'
    advance until eval run_state["revision"] >= 663
    assert eval run_state["revision"] == 663
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.departure.line.008'
    advance until eval run_state["revision"] >= 664
    assert eval run_state["revision"] == 664
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.departure.line.009'
    advance until eval run_state["revision"] >= 666
    assert eval run_state["revision"] == 666
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.finale.line.001'
    advance until eval run_state["revision"] >= 667
    assert eval run_state["revision"] == 667
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.finale.line.002'
    advance until eval run_state["revision"] >= 668
    assert eval run_state["revision"] == 668
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.finale.line.003'
    advance until eval run_state["revision"] >= 669
    assert eval run_state["revision"] == 669
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.finale.line.004'
    advance until eval run_state["revision"] >= 670
    assert eval run_state["revision"] == 670
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.finale.line.005'
    advance until eval run_state["revision"] >= 671
    assert eval run_state["revision"] == 671
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.finale.line.006'
    advance until eval run_state["revision"] >= 672
    assert eval run_state["revision"] == 672
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.finale.line.008'
    advance until eval run_state["revision"] >= 673
    assert eval run_state["revision"] == 673
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.finale.line.009'
    advance until eval run_state["revision"] >= 674
    assert eval run_state["revision"] == 674
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.finale.line.010'
    advance until eval run_state["revision"] >= 675
    assert eval run_state["revision"] == 675
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.finale.line.011'
    advance until eval run_state["revision"] >= 676
    assert eval run_state["revision"] == 676
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.finale.line.012'
    advance until eval run_state["revision"] >= 677
    assert eval run_state["revision"] == 677
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.finale.decision'
    $ qa_checkpoint('prefinale', persist=True)
    $ assert save_native('qa-prefinale', quiet=True)
    assert eval save_compatible('qa-prefinale')
    screenshot 'save-prefinale.png'
    pause .3
    click id 'p3.saeyan.finale.choice.identify'
    assert eval run_state["revision"] == 678
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.finale.choice.identify.line.001'
    advance until eval run_state["revision"] >= 679
    assert eval run_state["revision"] == 679
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.finale.choice.identify.line.002'
    advance until eval run_state["revision"] >= 680
    assert eval run_state["revision"] == 680
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.finale.choice.identify.line.003'
    advance until eval run_state["revision"] >= 681
    assert eval run_state["revision"] == 681
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.finale.choice.identify.line.004'
    advance until eval run_state["revision"] >= 682
    assert eval run_state["revision"] == 682
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.finale.choice.identify.line.005'
    advance until eval run_state["revision"] >= 683
    assert eval run_state["revision"] == 683
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.finale.choice.identify.line.006'
    advance until eval run_state["revision"] >= 684
    assert eval run_state["revision"] == 684
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.finale.choice.identify.line.007'
    advance until eval run_state["revision"] >= 685
    assert eval run_state["revision"] == 685
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.finale.after.001'
    advance until eval run_state["revision"] >= 686
    assert eval run_state["revision"] == 686
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.finale.after.002'
    advance until eval run_state["revision"] >= 688
    assert eval run_state["revision"] == 688
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.happy.line.001'
    advance until eval run_state["revision"] >= 689
    assert eval run_state["revision"] == 689
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.happy.line.002'
    advance until eval run_state["revision"] >= 690
    assert eval run_state["revision"] == 690
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.happy.line.003'
    advance until eval run_state["revision"] >= 691
    assert eval run_state["revision"] == 691
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.happy.line.004'
    advance until eval run_state["revision"] >= 692
    assert eval run_state["revision"] == 692
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.happy.line.005'
    advance until eval run_state["revision"] >= 693
    assert eval run_state["revision"] == 693
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.happy.line.006'
    advance until eval run_state["revision"] >= 694
    assert eval run_state["revision"] == 694
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.happy.line.009'
    advance until eval run_state["revision"] >= 695
    assert eval run_state["revision"] == 695
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.happy.line.010'
    advance until eval run_state["revision"] >= 696
    assert eval run_state["revision"] == 696
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.happy.line.011'
    advance until eval run_state["revision"] >= 697
    assert eval run_state["revision"] == 697
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.happy.line.012'
    advance until eval run_state["revision"] >= 698
    assert eval run_state["revision"] == 698
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.happy.line.013'
    advance until eval run_state["revision"] >= 699
    assert eval run_state["revision"] == 699
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.happy.line.014'
    advance until eval run_state["revision"] >= 700
    assert eval run_state["revision"] == 700
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.happy.line.015'
    advance until eval run_state["revision"] >= 701
    assert eval run_state["revision"] == 701
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.happy.line.016'
    advance until eval run_state["revision"] >= 702
    assert eval run_state["revision"] == 702
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.happy.line.017'
    advance until eval run_state["revision"] >= 703
    assert eval run_state["revision"] == 703
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.happy.line.018'
    advance until eval run_state["revision"] >= 704
    assert eval run_state["revision"] == 704
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.happy.line.019'
    advance until eval run_state["revision"] >= 705
    assert eval run_state["revision"] == 705
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.happy.line.020'
    advance until eval run_state["revision"] >= 706
    assert eval run_state["revision"] == 706
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.happy.line.023'
    advance until eval run_state["revision"] >= 707
    assert eval run_state["revision"] == 707
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.happy.line.024'
    advance until eval run_state["revision"] >= 708
    assert eval run_state["revision"] == 708
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.happy.line.026'
    advance until eval run_state["revision"] >= 709
    assert eval run_state["revision"] == 709
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.happy.line.027'
    advance until eval run_state["revision"] >= 710
    assert eval run_state["revision"] == 710
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.happy.line.028'
    advance until eval run_state["revision"] >= 711
    assert eval run_state["revision"] == 711
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.happy.line.029'
    advance until eval run_state["revision"] >= 712
    assert eval run_state["revision"] == 712
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.happy.line.030'
    advance until eval run_state["revision"] >= 713
    assert eval run_state["revision"] == 713
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.happy.line.031'
    advance until eval run_state["revision"] >= 714
    assert eval run_state["revision"] == 714
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.happy.line.032'
    advance until eval run_state["revision"] >= 716
    assert eval run_state["revision"] == 716
    assert screen 'ending_result'
    $ qa_checkpoint('result', persist=True)
    $ assert save_native('qa-result', quiet=True)
    assert eval save_compatible('qa-result')
    screenshot 'save-result.png'
    $ qa_verify_trace([{'kind': 'begin', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.common.prologue.choice.together'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'activity', 'itemID': 'p3.investigate.archive'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.investigate.archive.choice.context'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'activity', 'itemID': 'p3.naingi.b01'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.naingi.b01.choice.join'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'next_day', 'itemID': None}, {'kind': 'begin', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.meet.choice.lake'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'activity', 'itemID': 'p3.saeyan.a01'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.a01.choice.reverse'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'activity', 'itemID': 'p3.saeyan.a02'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.a02.choice.guess'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'next_day', 'itemID': None}, {'kind': 'begin', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.project.choice.sound'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'activity', 'itemID': 'p3.saeyan.a03'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.a03.choice.three'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'activity', 'itemID': 'p3.saeyan.a04'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.a04.choice.search'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'next_day', 'itemID': None}, {'kind': 'begin', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.overbook.choice.scope'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'activity', 'itemID': 'p3.saeyan.a05'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.a05.choice.reuse'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'activity', 'itemID': 'p3.naingi.b02'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.naingi.b02.choice.join'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'next_day', 'itemID': None}, {'kind': 'begin', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.showing.choice.rescue'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'activity', 'itemID': 'p3.saeyan.a06'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.a06.choice.trade'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'activity', 'itemID': 'p3.investigate.recording'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.investigate.recording.choice.context'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'next_day', 'itemID': None}, {'kind': 'begin', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.common.echo.choice.together'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.rain.choice.move'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'activity', 'itemID': 'p3.saeyan.a07'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.a07.choice.parallel'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'activity', 'itemID': 'p3.naingi.b03'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.naingi.b03.choice.join'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'next_day', 'itemID': None}, {'kind': 'begin', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.common.memory_review.choice.together'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.summer.choice.duel'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'activity', 'itemID': 'p3.saeyan.a08'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.a08.choice.mime'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'activity', 'itemID': 'p3.saeyan.a09'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.a09.choice.detour'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'next_day', 'itemID': None}, {'kind': 'begin', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.common.archive_context.choice.together'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.edit.choice.restore'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'activity', 'itemID': 'p3.naingi.b04'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.naingi.b04.choice.join'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'activity', 'itemID': 'p3.naingi.b05'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.naingi.b05.choice.join'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'next_day', 'itemID': None}, {'kind': 'begin', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.intent.choice.slow'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'rest', 'itemID': None}, {'kind': 'rest', 'itemID': None}, {'kind': 'next_day', 'itemID': None}, {'kind': 'begin', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'lock_route', 'itemID': 'route.01', 'boundaryID': 'p3.boundary.exam.completed', 'gameCastID': 'cast.01'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.entry.choice.plan'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'rest', 'itemID': None}, {'kind': 'rest', 'itemID': None}, {'kind': 'next_day', 'itemID': None}, {'kind': 'begin', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.aftermath.choice.listen'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'activity', 'itemID': 'p3.investigate.current'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.investigate.current.choice.context'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'rest', 'itemID': None}, {'kind': 'next_day', 'itemID': None}, {'kind': 'begin', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.repair.choice.one_task'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'rest', 'itemID': None}, {'kind': 'rest', 'itemID': None}, {'kind': 'next_day', 'itemID': None}, {'kind': 'begin', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.common.identity_check.choice.together'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.future.choice.unfinished'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'rest', 'itemID': None}, {'kind': 'rest', 'itemID': None}, {'kind': 'next_day', 'itemID': None}, {'kind': 'begin', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.finale.choice.identify'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}],'p3_native_full_happy')
    screenshot 'p3_native_full_happy-result.png'

testcase p3_native_romance100_bad:
    click id "start_game"
    $ setup_name = "가나다라마바사아자차카타"
    $ persistent.text_size = 36
    click id 'setup_advanced'
    click id "setup_qa.initial.0"
    $ renpy.get_widget('player_setup', 'setup_options_scroll').yadjustment.change(500)
    pause 0.1
    click id "setup_comparison_gt"
    screenshot 'p3_native_romance100_bad-setup.png'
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
    click id 'p3.common.prologue.choice.practical'
    assert eval run_state["revision"] == 15
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.choice.practical.line.001'
    advance until eval run_state["revision"] >= 16
    assert eval run_state["revision"] == 16
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.prologue.choice.practical.line.002'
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
    click id 'p3.naingi.b01.choice.practical'
    assert eval run_state["revision"] == 46
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b01.choice.practical.line.001'
    advance until eval run_state["revision"] >= 47
    assert eval run_state["revision"] == 47
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b01.choice.practical.line.002'
    advance until eval run_state["revision"] >= 48
    assert eval run_state["revision"] == 48
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b01.choice.practical.line.003'
    advance until eval run_state["revision"] >= 49
    assert eval run_state["revision"] == 49
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b01.after.line.001'
    advance until eval run_state["revision"] >= 50
    assert eval run_state["revision"] == 50
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b01.after.line.002'
    advance until eval run_state["revision"] >= 52
    assert eval run_state["revision"] == 52
    assert screen 'night_summary'
    click id 'night_next'
    assert eval run_state["revision"] == 53
    assert screen 'calendar_card'
    click id 'calendar_begin'
    assert eval run_state["revision"] == 54
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.orientation.line.001'
    advance until eval run_state["revision"] >= 55
    assert eval run_state["revision"] == 55
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.orientation.line.002'
    advance until eval run_state["revision"] >= 56
    assert eval run_state["revision"] == 56
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.orientation.line.003'
    advance until eval run_state["revision"] >= 57
    assert eval run_state["revision"] == 57
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.orientation.line.004'
    advance until eval run_state["revision"] >= 58
    assert eval run_state["revision"] == 58
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.orientation.line.005'
    advance until eval run_state["revision"] >= 59
    assert eval run_state["revision"] == 59
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.orientation.line.006'
    advance until eval run_state["revision"] >= 60
    assert eval run_state["revision"] == 60
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.orientation.line.007'
    advance until eval run_state["revision"] >= 61
    assert eval run_state["revision"] == 61
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.orientation.line.008'
    advance until eval run_state["revision"] >= 62
    assert eval run_state["revision"] == 62
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.orientation.line.009'
    advance until eval run_state["revision"] >= 63
    assert eval run_state["revision"] == 63
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.orientation.line.010'
    advance until eval run_state["revision"] >= 65
    assert eval run_state["revision"] == 65
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.line.001'
    advance until eval run_state["revision"] >= 66
    assert eval run_state["revision"] == 66
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.line.002'
    advance until eval run_state["revision"] >= 67
    assert eval run_state["revision"] == 67
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.line.003'
    advance until eval run_state["revision"] >= 68
    assert eval run_state["revision"] == 68
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.line.004'
    advance until eval run_state["revision"] >= 69
    assert eval run_state["revision"] == 69
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.line.005'
    advance until eval run_state["revision"] >= 70
    assert eval run_state["revision"] == 70
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.line.006'
    advance until eval run_state["revision"] >= 71
    assert eval run_state["revision"] == 71
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.line.007'
    advance until eval run_state["revision"] >= 72
    assert eval run_state["revision"] == 72
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.line.008'
    advance until eval run_state["revision"] >= 73
    assert eval run_state["revision"] == 73
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.decision'
    pause .3
    click id 'p3.saeyan.meet.choice.lake'
    assert eval run_state["revision"] == 74
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.choice.lake.line.001'
    advance until eval run_state["revision"] >= 75
    assert eval run_state["revision"] == 75
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.choice.lake.line.002'
    advance until eval run_state["revision"] >= 76
    assert eval run_state["revision"] == 76
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.choice.lake.line.003'
    advance until eval run_state["revision"] >= 77
    assert eval run_state["revision"] == 77
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.choice.lake.line.004'
    advance until eval run_state["revision"] >= 78
    assert eval run_state["revision"] == 78
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.choice.lake.line.005'
    advance until eval run_state["revision"] >= 79
    assert eval run_state["revision"] == 79
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.choice.lake.line.006'
    advance until eval run_state["revision"] >= 80
    assert eval run_state["revision"] == 80
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.after.001'
    advance until eval run_state["revision"] >= 81
    assert eval run_state["revision"] == 81
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.after.002'
    advance until eval run_state["revision"] >= 83
    assert eval run_state["revision"] == 83
    assert screen 'agenda'
    $ qa_scroll_to('p3.saeyan.a01')
    pause 0.05
    click id 'p3.saeyan.a01'
    assert eval run_state["revision"] == 84
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a01.line.001'
    advance until eval run_state["revision"] >= 85
    assert eval run_state["revision"] == 85
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a01.line.002'
    advance until eval run_state["revision"] >= 86
    assert eval run_state["revision"] == 86
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a01.line.003'
    advance until eval run_state["revision"] >= 87
    assert eval run_state["revision"] == 87
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a01.line.004'
    advance until eval run_state["revision"] >= 88
    assert eval run_state["revision"] == 88
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a01.line.005'
    advance until eval run_state["revision"] >= 89
    assert eval run_state["revision"] == 89
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a01.line.006'
    advance until eval run_state["revision"] >= 90
    assert eval run_state["revision"] == 90
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a01.decision'
    pause .3
    click id 'p3.saeyan.a01.choice.reverse'
    assert eval run_state["revision"] == 91
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a01.choice.reverse.line.001'
    advance until eval run_state["revision"] >= 92
    assert eval run_state["revision"] == 92
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a01.choice.reverse.line.002'
    advance until eval run_state["revision"] >= 93
    assert eval run_state["revision"] == 93
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a01.choice.reverse.line.003'
    advance until eval run_state["revision"] >= 94
    assert eval run_state["revision"] == 94
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a01.choice.reverse.line.004'
    advance until eval run_state["revision"] >= 95
    assert eval run_state["revision"] == 95
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a01.after.line.001'
    advance until eval run_state["revision"] >= 97
    assert eval run_state["revision"] == 97
    assert screen 'agenda'
    $ qa_scroll_to('p3.saeyan.a02')
    pause 0.05
    click id 'p3.saeyan.a02'
    assert eval run_state["revision"] == 98
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a02.line.001'
    advance until eval run_state["revision"] >= 99
    assert eval run_state["revision"] == 99
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a02.line.002'
    advance until eval run_state["revision"] >= 100
    assert eval run_state["revision"] == 100
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a02.line.003'
    advance until eval run_state["revision"] >= 101
    assert eval run_state["revision"] == 101
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a02.line.004'
    advance until eval run_state["revision"] >= 102
    assert eval run_state["revision"] == 102
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a02.line.005'
    advance until eval run_state["revision"] >= 103
    assert eval run_state["revision"] == 103
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a02.line.006'
    advance until eval run_state["revision"] >= 104
    assert eval run_state["revision"] == 104
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a02.decision'
    pause .3
    click id 'p3.saeyan.a02.choice.guess'
    assert eval run_state["revision"] == 105
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a02.choice.guess.line.001'
    advance until eval run_state["revision"] >= 106
    assert eval run_state["revision"] == 106
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a02.choice.guess.line.002'
    advance until eval run_state["revision"] >= 107
    assert eval run_state["revision"] == 107
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a02.choice.guess.line.003'
    advance until eval run_state["revision"] >= 108
    assert eval run_state["revision"] == 108
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a02.choice.guess.line.004'
    advance until eval run_state["revision"] >= 109
    assert eval run_state["revision"] == 109
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a02.after.line.001'
    advance until eval run_state["revision"] >= 111
    assert eval run_state["revision"] == 111
    assert screen 'night_summary'
    click id 'night_next'
    assert eval run_state["revision"] == 112
    assert screen 'calendar_card'
    click id 'calendar_begin'
    assert eval run_state["revision"] == 113
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.line.001'
    advance until eval run_state["revision"] >= 114
    assert eval run_state["revision"] == 114
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.line.002'
    advance until eval run_state["revision"] >= 115
    assert eval run_state["revision"] == 115
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.line.003'
    advance until eval run_state["revision"] >= 116
    assert eval run_state["revision"] == 116
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.line.004'
    advance until eval run_state["revision"] >= 117
    assert eval run_state["revision"] == 117
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.line.005'
    advance until eval run_state["revision"] >= 118
    assert eval run_state["revision"] == 118
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.line.006'
    advance until eval run_state["revision"] >= 119
    assert eval run_state["revision"] == 119
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.line.007'
    advance until eval run_state["revision"] >= 120
    assert eval run_state["revision"] == 120
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.line.008'
    advance until eval run_state["revision"] >= 121
    assert eval run_state["revision"] == 121
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.decision'
    pause .3
    click id 'p3.saeyan.project.choice.sound'
    assert eval run_state["revision"] == 122
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.choice.sound.line.001'
    advance until eval run_state["revision"] >= 123
    assert eval run_state["revision"] == 123
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.choice.sound.line.002'
    advance until eval run_state["revision"] >= 124
    assert eval run_state["revision"] == 124
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.choice.sound.line.003'
    advance until eval run_state["revision"] >= 125
    assert eval run_state["revision"] == 125
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.choice.sound.line.004'
    advance until eval run_state["revision"] >= 126
    assert eval run_state["revision"] == 126
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.after.001'
    advance until eval run_state["revision"] >= 127
    assert eval run_state["revision"] == 127
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.after.002'
    advance until eval run_state["revision"] >= 129
    assert eval run_state["revision"] == 129
    assert screen 'agenda'
    $ qa_scroll_to('p3.saeyan.a03')
    pause 0.05
    click id 'p3.saeyan.a03'
    assert eval run_state["revision"] == 130
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a03.line.001'
    advance until eval run_state["revision"] >= 131
    assert eval run_state["revision"] == 131
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a03.line.002'
    advance until eval run_state["revision"] >= 132
    assert eval run_state["revision"] == 132
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a03.line.003'
    advance until eval run_state["revision"] >= 133
    assert eval run_state["revision"] == 133
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a03.line.004'
    advance until eval run_state["revision"] >= 134
    assert eval run_state["revision"] == 134
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a03.line.005'
    advance until eval run_state["revision"] >= 135
    assert eval run_state["revision"] == 135
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a03.line.006'
    advance until eval run_state["revision"] >= 136
    assert eval run_state["revision"] == 136
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a03.decision'
    pause .3
    click id 'p3.saeyan.a03.choice.three'
    assert eval run_state["revision"] == 137
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a03.choice.three.line.001'
    advance until eval run_state["revision"] >= 138
    assert eval run_state["revision"] == 138
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a03.choice.three.line.002'
    advance until eval run_state["revision"] >= 139
    assert eval run_state["revision"] == 139
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a03.choice.three.line.003'
    advance until eval run_state["revision"] >= 140
    assert eval run_state["revision"] == 140
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a03.choice.three.line.004'
    advance until eval run_state["revision"] >= 141
    assert eval run_state["revision"] == 141
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a03.after.line.001'
    advance until eval run_state["revision"] >= 143
    assert eval run_state["revision"] == 143
    assert screen 'agenda'
    $ qa_scroll_to('p3.saeyan.a04')
    pause 0.05
    click id 'p3.saeyan.a04'
    assert eval run_state["revision"] == 144
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a04.line.001'
    advance until eval run_state["revision"] >= 145
    assert eval run_state["revision"] == 145
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a04.line.002'
    advance until eval run_state["revision"] >= 146
    assert eval run_state["revision"] == 146
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a04.line.003'
    advance until eval run_state["revision"] >= 147
    assert eval run_state["revision"] == 147
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a04.line.004'
    advance until eval run_state["revision"] >= 148
    assert eval run_state["revision"] == 148
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a04.line.005'
    advance until eval run_state["revision"] >= 149
    assert eval run_state["revision"] == 149
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a04.line.006'
    advance until eval run_state["revision"] >= 150
    assert eval run_state["revision"] == 150
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a04.decision'
    pause .3
    click id 'p3.saeyan.a04.choice.search'
    assert eval run_state["revision"] == 151
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a04.choice.search.line.001'
    advance until eval run_state["revision"] >= 152
    assert eval run_state["revision"] == 152
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a04.choice.search.line.002'
    advance until eval run_state["revision"] >= 153
    assert eval run_state["revision"] == 153
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a04.choice.search.line.003'
    advance until eval run_state["revision"] >= 154
    assert eval run_state["revision"] == 154
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a04.choice.search.line.004'
    advance until eval run_state["revision"] >= 155
    assert eval run_state["revision"] == 155
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a04.after.line.001'
    advance until eval run_state["revision"] >= 157
    assert eval run_state["revision"] == 157
    assert screen 'night_summary'
    click id 'night_next'
    assert eval run_state["revision"] == 158
    assert screen 'calendar_card'
    click id 'calendar_begin'
    assert eval run_state["revision"] == 159
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.spring_exam.line.001'
    advance until eval run_state["revision"] >= 160
    assert eval run_state["revision"] == 160
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.spring_exam.line.002'
    advance until eval run_state["revision"] >= 161
    assert eval run_state["revision"] == 161
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.spring_exam.line.003'
    advance until eval run_state["revision"] >= 162
    assert eval run_state["revision"] == 162
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.spring_exam.line.004'
    advance until eval run_state["revision"] >= 163
    assert eval run_state["revision"] == 163
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.spring_exam.line.005'
    advance until eval run_state["revision"] >= 164
    assert eval run_state["revision"] == 164
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.spring_exam.line.006'
    advance until eval run_state["revision"] >= 165
    assert eval run_state["revision"] == 165
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.spring_exam.line.007'
    advance until eval run_state["revision"] >= 166
    assert eval run_state["revision"] == 166
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.spring_exam.line.008'
    advance until eval run_state["revision"] >= 167
    assert eval run_state["revision"] == 167
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.spring_exam.line.009'
    advance until eval run_state["revision"] >= 169
    assert eval run_state["revision"] == 169
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.line.001'
    advance until eval run_state["revision"] >= 170
    assert eval run_state["revision"] == 170
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.line.002'
    advance until eval run_state["revision"] >= 171
    assert eval run_state["revision"] == 171
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.line.003'
    advance until eval run_state["revision"] >= 172
    assert eval run_state["revision"] == 172
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.line.004'
    advance until eval run_state["revision"] >= 173
    assert eval run_state["revision"] == 173
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.line.005'
    advance until eval run_state["revision"] >= 174
    assert eval run_state["revision"] == 174
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.line.006'
    advance until eval run_state["revision"] >= 175
    assert eval run_state["revision"] == 175
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.line.007'
    advance until eval run_state["revision"] >= 176
    assert eval run_state["revision"] == 176
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.line.008'
    advance until eval run_state["revision"] >= 177
    assert eval run_state["revision"] == 177
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.decision'
    pause .3
    click id 'p3.saeyan.overbook.choice.scope'
    assert eval run_state["revision"] == 178
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.choice.scope.line.001'
    advance until eval run_state["revision"] >= 179
    assert eval run_state["revision"] == 179
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.choice.scope.line.002'
    advance until eval run_state["revision"] >= 180
    assert eval run_state["revision"] == 180
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.choice.scope.line.003'
    advance until eval run_state["revision"] >= 181
    assert eval run_state["revision"] == 181
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.choice.scope.line.004'
    advance until eval run_state["revision"] >= 182
    assert eval run_state["revision"] == 182
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.choice.scope.line.005'
    advance until eval run_state["revision"] >= 183
    assert eval run_state["revision"] == 183
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.choice.scope.line.006'
    advance until eval run_state["revision"] >= 184
    assert eval run_state["revision"] == 184
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.after.001'
    advance until eval run_state["revision"] >= 185
    assert eval run_state["revision"] == 185
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.after.002'
    advance until eval run_state["revision"] >= 187
    assert eval run_state["revision"] == 187
    assert screen 'agenda'
    $ qa_scroll_to('p3.saeyan.a05')
    pause 0.05
    click id 'p3.saeyan.a05'
    assert eval run_state["revision"] == 188
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a05.line.001'
    advance until eval run_state["revision"] >= 189
    assert eval run_state["revision"] == 189
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a05.line.002'
    advance until eval run_state["revision"] >= 190
    assert eval run_state["revision"] == 190
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a05.line.003'
    advance until eval run_state["revision"] >= 191
    assert eval run_state["revision"] == 191
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a05.line.004'
    advance until eval run_state["revision"] >= 192
    assert eval run_state["revision"] == 192
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a05.line.005'
    advance until eval run_state["revision"] >= 193
    assert eval run_state["revision"] == 193
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a05.line.006'
    advance until eval run_state["revision"] >= 194
    assert eval run_state["revision"] == 194
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a05.decision'
    pause .3
    click id 'p3.saeyan.a05.choice.reuse'
    assert eval run_state["revision"] == 195
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a05.choice.reuse.line.001'
    advance until eval run_state["revision"] >= 196
    assert eval run_state["revision"] == 196
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a05.choice.reuse.line.002'
    advance until eval run_state["revision"] >= 197
    assert eval run_state["revision"] == 197
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a05.choice.reuse.line.003'
    advance until eval run_state["revision"] >= 198
    assert eval run_state["revision"] == 198
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a05.choice.reuse.line.004'
    advance until eval run_state["revision"] >= 199
    assert eval run_state["revision"] == 199
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a05.after.line.001'
    advance until eval run_state["revision"] >= 201
    assert eval run_state["revision"] == 201
    assert screen 'agenda'
    $ qa_scroll_to('p3.naingi.b02')
    pause 0.05
    click id 'p3.naingi.b02'
    assert eval run_state["revision"] == 202
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b02.line.001'
    advance until eval run_state["revision"] >= 203
    assert eval run_state["revision"] == 203
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b02.line.002'
    advance until eval run_state["revision"] >= 204
    assert eval run_state["revision"] == 204
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b02.line.003'
    advance until eval run_state["revision"] >= 205
    assert eval run_state["revision"] == 205
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b02.line.004'
    advance until eval run_state["revision"] >= 206
    assert eval run_state["revision"] == 206
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b02.line.005'
    advance until eval run_state["revision"] >= 207
    assert eval run_state["revision"] == 207
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b02.line.006'
    advance until eval run_state["revision"] >= 208
    assert eval run_state["revision"] == 208
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b02.decision'
    pause .3
    click id 'p3.naingi.b02.choice.practical'
    assert eval run_state["revision"] == 209
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b02.choice.practical.line.001'
    advance until eval run_state["revision"] >= 210
    assert eval run_state["revision"] == 210
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b02.choice.practical.line.002'
    advance until eval run_state["revision"] >= 211
    assert eval run_state["revision"] == 211
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b02.choice.practical.line.003'
    advance until eval run_state["revision"] >= 212
    assert eval run_state["revision"] == 212
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b02.after.line.001'
    advance until eval run_state["revision"] >= 213
    assert eval run_state["revision"] == 213
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b02.after.line.002'
    advance until eval run_state["revision"] >= 215
    assert eval run_state["revision"] == 215
    assert screen 'night_summary'
    click id 'night_next'
    assert eval run_state["revision"] == 216
    assert screen 'calendar_card'
    click id 'calendar_begin'
    assert eval run_state["revision"] == 217
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.line.001'
    advance until eval run_state["revision"] >= 218
    assert eval run_state["revision"] == 218
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.line.002'
    advance until eval run_state["revision"] >= 219
    assert eval run_state["revision"] == 219
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.line.003'
    advance until eval run_state["revision"] >= 220
    assert eval run_state["revision"] == 220
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.line.004'
    advance until eval run_state["revision"] >= 221
    assert eval run_state["revision"] == 221
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.line.005'
    advance until eval run_state["revision"] >= 222
    assert eval run_state["revision"] == 222
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.line.006'
    advance until eval run_state["revision"] >= 223
    assert eval run_state["revision"] == 223
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.line.007'
    advance until eval run_state["revision"] >= 224
    assert eval run_state["revision"] == 224
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.line.008'
    advance until eval run_state["revision"] >= 225
    assert eval run_state["revision"] == 225
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.decision'
    pause .3
    click id 'p3.saeyan.showing.choice.rescue'
    assert eval run_state["revision"] == 226
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.choice.rescue.line.001'
    advance until eval run_state["revision"] >= 227
    assert eval run_state["revision"] == 227
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.choice.rescue.line.002'
    advance until eval run_state["revision"] >= 228
    assert eval run_state["revision"] == 228
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.choice.rescue.line.003'
    advance until eval run_state["revision"] >= 229
    assert eval run_state["revision"] == 229
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.choice.rescue.line.004'
    advance until eval run_state["revision"] >= 230
    assert eval run_state["revision"] == 230
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.choice.rescue.line.005'
    advance until eval run_state["revision"] >= 231
    assert eval run_state["revision"] == 231
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.choice.rescue.line.006'
    advance until eval run_state["revision"] >= 232
    assert eval run_state["revision"] == 232
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.after.001'
    advance until eval run_state["revision"] >= 233
    assert eval run_state["revision"] == 233
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.after.002'
    advance until eval run_state["revision"] >= 235
    assert eval run_state["revision"] == 235
    assert screen 'agenda'
    $ qa_scroll_to('p3.saeyan.a06')
    pause 0.05
    click id 'p3.saeyan.a06'
    assert eval run_state["revision"] == 236
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a06.line.001'
    advance until eval run_state["revision"] >= 237
    assert eval run_state["revision"] == 237
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a06.line.002'
    advance until eval run_state["revision"] >= 238
    assert eval run_state["revision"] == 238
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a06.line.003'
    advance until eval run_state["revision"] >= 239
    assert eval run_state["revision"] == 239
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a06.line.004'
    advance until eval run_state["revision"] >= 240
    assert eval run_state["revision"] == 240
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a06.line.005'
    advance until eval run_state["revision"] >= 241
    assert eval run_state["revision"] == 241
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a06.line.006'
    advance until eval run_state["revision"] >= 242
    assert eval run_state["revision"] == 242
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a06.decision'
    pause .3
    click id 'p3.saeyan.a06.choice.trade'
    assert eval run_state["revision"] == 243
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a06.choice.trade.line.001'
    advance until eval run_state["revision"] >= 244
    assert eval run_state["revision"] == 244
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a06.choice.trade.line.002'
    advance until eval run_state["revision"] >= 245
    assert eval run_state["revision"] == 245
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a06.choice.trade.line.003'
    advance until eval run_state["revision"] >= 246
    assert eval run_state["revision"] == 246
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a06.choice.trade.line.004'
    advance until eval run_state["revision"] >= 247
    assert eval run_state["revision"] == 247
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a06.after.line.001'
    advance until eval run_state["revision"] >= 249
    assert eval run_state["revision"] == 249
    assert screen 'agenda'
    $ qa_scroll_to('p3.investigate.recording')
    pause 0.05
    click id 'p3.investigate.recording'
    assert eval run_state["revision"] == 250
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.recording.line.001'
    advance until eval run_state["revision"] >= 251
    assert eval run_state["revision"] == 251
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.recording.line.002'
    advance until eval run_state["revision"] >= 252
    assert eval run_state["revision"] == 252
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.recording.line.003'
    advance until eval run_state["revision"] >= 253
    assert eval run_state["revision"] == 253
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.recording.line.004'
    advance until eval run_state["revision"] >= 254
    assert eval run_state["revision"] == 254
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.recording.line.005'
    advance until eval run_state["revision"] >= 255
    assert eval run_state["revision"] == 255
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.recording.line.006'
    advance until eval run_state["revision"] >= 256
    assert eval run_state["revision"] == 256
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.recording.line.007'
    advance until eval run_state["revision"] >= 257
    assert eval run_state["revision"] == 257
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.recording.line.008'
    advance until eval run_state["revision"] >= 258
    assert eval run_state["revision"] == 258
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.recording.line.011'
    advance until eval run_state["revision"] >= 259
    assert eval run_state["revision"] == 259
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.recording.line.010'
    advance until eval run_state["revision"] >= 260
    assert eval run_state["revision"] == 260
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.recording.decision'
    pause .3
    click id 'p3.investigate.recording.choice.context'
    assert eval run_state["revision"] == 261
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.recording.choice.context.line.004'
    advance until eval run_state["revision"] >= 262
    assert eval run_state["revision"] == 262
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.recording.choice.context.line.002'
    advance until eval run_state["revision"] >= 263
    assert eval run_state["revision"] == 263
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.recording.choice.context.line.003'
    advance until eval run_state["revision"] >= 264
    assert eval run_state["revision"] == 264
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.recording.after.line.003'
    advance until eval run_state["revision"] >= 265
    assert eval run_state["revision"] == 265
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.recording.after.line.002'
    advance until eval run_state["revision"] >= 267
    assert eval run_state["revision"] == 267
    assert screen 'night_summary'
    click id 'night_next'
    assert eval run_state["revision"] == 268
    assert screen 'calendar_card'
    click id 'calendar_begin'
    assert eval run_state["revision"] == 269
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.line.001'
    advance until eval run_state["revision"] >= 270
    assert eval run_state["revision"] == 270
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.line.002'
    advance until eval run_state["revision"] >= 271
    assert eval run_state["revision"] == 271
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.line.003'
    advance until eval run_state["revision"] >= 272
    assert eval run_state["revision"] == 272
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.line.004'
    advance until eval run_state["revision"] >= 273
    assert eval run_state["revision"] == 273
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.line.005'
    advance until eval run_state["revision"] >= 274
    assert eval run_state["revision"] == 274
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.line.006'
    advance until eval run_state["revision"] >= 275
    assert eval run_state["revision"] == 275
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.line.007'
    advance until eval run_state["revision"] >= 276
    assert eval run_state["revision"] == 276
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.line.008'
    advance until eval run_state["revision"] >= 277
    assert eval run_state["revision"] == 277
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.decision'
    pause .3
    click id 'p3.common.echo.choice.practical'
    assert eval run_state["revision"] == 278
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.choice.practical.line.001'
    advance until eval run_state["revision"] >= 279
    assert eval run_state["revision"] == 279
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.choice.practical.line.002'
    advance until eval run_state["revision"] >= 280
    assert eval run_state["revision"] == 280
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.choice.practical.line.003'
    advance until eval run_state["revision"] >= 281
    assert eval run_state["revision"] == 281
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.after.line.001'
    advance until eval run_state["revision"] >= 282
    assert eval run_state["revision"] == 282
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.after.line.002'
    advance until eval run_state["revision"] >= 284
    assert eval run_state["revision"] == 284
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.line.001'
    advance until eval run_state["revision"] >= 285
    assert eval run_state["revision"] == 285
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.line.002'
    advance until eval run_state["revision"] >= 286
    assert eval run_state["revision"] == 286
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.line.003'
    advance until eval run_state["revision"] >= 287
    assert eval run_state["revision"] == 287
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.line.004'
    advance until eval run_state["revision"] >= 288
    assert eval run_state["revision"] == 288
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.line.005'
    advance until eval run_state["revision"] >= 289
    assert eval run_state["revision"] == 289
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.line.006'
    advance until eval run_state["revision"] >= 290
    assert eval run_state["revision"] == 290
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.line.007'
    advance until eval run_state["revision"] >= 291
    assert eval run_state["revision"] == 291
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.line.008'
    advance until eval run_state["revision"] >= 292
    assert eval run_state["revision"] == 292
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.decision'
    pause .3
    click id 'p3.saeyan.rain.choice.move'
    assert eval run_state["revision"] == 293
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.choice.move.line.001'
    advance until eval run_state["revision"] >= 294
    assert eval run_state["revision"] == 294
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.choice.move.line.002'
    advance until eval run_state["revision"] >= 295
    assert eval run_state["revision"] == 295
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.choice.move.line.003'
    advance until eval run_state["revision"] >= 296
    assert eval run_state["revision"] == 296
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.choice.move.line.004'
    advance until eval run_state["revision"] >= 297
    assert eval run_state["revision"] == 297
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.choice.move.line.005'
    advance until eval run_state["revision"] >= 298
    assert eval run_state["revision"] == 298
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.after.001'
    advance until eval run_state["revision"] >= 299
    assert eval run_state["revision"] == 299
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.after.002'
    advance until eval run_state["revision"] >= 301
    assert eval run_state["revision"] == 301
    assert screen 'agenda'
    $ qa_scroll_to('p3.saeyan.a07')
    pause 0.05
    click id 'p3.saeyan.a07'
    assert eval run_state["revision"] == 302
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a07.line.001'
    advance until eval run_state["revision"] >= 303
    assert eval run_state["revision"] == 303
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a07.line.002'
    advance until eval run_state["revision"] >= 304
    assert eval run_state["revision"] == 304
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a07.line.004'
    advance until eval run_state["revision"] >= 305
    assert eval run_state["revision"] == 305
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a07.line.005'
    advance until eval run_state["revision"] >= 306
    assert eval run_state["revision"] == 306
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a07.line.006'
    advance until eval run_state["revision"] >= 307
    assert eval run_state["revision"] == 307
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a07.line.007'
    advance until eval run_state["revision"] >= 308
    assert eval run_state["revision"] == 308
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a07.line.008'
    advance until eval run_state["revision"] >= 309
    assert eval run_state["revision"] == 309
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a07.decision'
    pause .3
    click id 'p3.saeyan.a07.choice.parallel'
    assert eval run_state["revision"] == 310
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a07.choice.parallel.line.001'
    advance until eval run_state["revision"] >= 311
    assert eval run_state["revision"] == 311
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a07.choice.parallel.line.002'
    advance until eval run_state["revision"] >= 312
    assert eval run_state["revision"] == 312
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a07.choice.parallel.line.003'
    advance until eval run_state["revision"] >= 313
    assert eval run_state["revision"] == 313
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a07.choice.parallel.line.004'
    advance until eval run_state["revision"] >= 314
    assert eval run_state["revision"] == 314
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a07.after.line.001'
    advance until eval run_state["revision"] >= 316
    assert eval run_state["revision"] == 316
    assert screen 'agenda'
    $ qa_scroll_to('p3.naingi.b03')
    pause 0.05
    click id 'p3.naingi.b03'
    assert eval run_state["revision"] == 317
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b03.line.001'
    advance until eval run_state["revision"] >= 318
    assert eval run_state["revision"] == 318
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b03.line.002'
    advance until eval run_state["revision"] >= 319
    assert eval run_state["revision"] == 319
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b03.line.003'
    advance until eval run_state["revision"] >= 320
    assert eval run_state["revision"] == 320
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b03.line.004'
    advance until eval run_state["revision"] >= 321
    assert eval run_state["revision"] == 321
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b03.line.005'
    advance until eval run_state["revision"] >= 322
    assert eval run_state["revision"] == 322
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b03.line.006'
    advance until eval run_state["revision"] >= 323
    assert eval run_state["revision"] == 323
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b03.decision'
    pause .3
    click id 'p3.naingi.b03.choice.practical'
    assert eval run_state["revision"] == 324
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b03.choice.practical.line.001'
    advance until eval run_state["revision"] >= 325
    assert eval run_state["revision"] == 325
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b03.choice.practical.line.002'
    advance until eval run_state["revision"] >= 326
    assert eval run_state["revision"] == 326
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b03.choice.practical.line.003'
    advance until eval run_state["revision"] >= 327
    assert eval run_state["revision"] == 327
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b03.after.line.001'
    advance until eval run_state["revision"] >= 329
    assert eval run_state["revision"] == 329
    assert screen 'night_summary'
    click id 'night_next'
    assert eval run_state["revision"] == 330
    assert screen 'calendar_card'
    click id 'calendar_begin'
    assert eval run_state["revision"] == 331
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.memory_review.line.001'
    advance until eval run_state["revision"] >= 332
    assert eval run_state["revision"] == 332
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.memory_review.line.002'
    advance until eval run_state["revision"] >= 333
    assert eval run_state["revision"] == 333
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.memory_review.line.003'
    advance until eval run_state["revision"] >= 334
    assert eval run_state["revision"] == 334
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.memory_review.line.004'
    advance until eval run_state["revision"] >= 335
    assert eval run_state["revision"] == 335
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.memory_review.line.005'
    advance until eval run_state["revision"] >= 336
    assert eval run_state["revision"] == 336
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.memory_review.line.007'
    advance until eval run_state["revision"] >= 337
    assert eval run_state["revision"] == 337
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.memory_review.line.008'
    advance until eval run_state["revision"] >= 338
    assert eval run_state["revision"] == 338
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.memory_review.decision'
    pause .3
    click id 'p3.common.memory_review.choice.practical'
    assert eval run_state["revision"] == 339
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.memory_review.choice.practical.line.001'
    advance until eval run_state["revision"] >= 340
    assert eval run_state["revision"] == 340
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.memory_review.choice.practical.line.002'
    advance until eval run_state["revision"] >= 341
    assert eval run_state["revision"] == 341
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.memory_review.choice.practical.line.003'
    advance until eval run_state["revision"] >= 342
    assert eval run_state["revision"] == 342
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.memory_review.after.line.001'
    advance until eval run_state["revision"] >= 344
    assert eval run_state["revision"] == 344
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.line.001'
    advance until eval run_state["revision"] >= 345
    assert eval run_state["revision"] == 345
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.line.002'
    advance until eval run_state["revision"] >= 346
    assert eval run_state["revision"] == 346
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.line.003'
    advance until eval run_state["revision"] >= 347
    assert eval run_state["revision"] == 347
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.line.004'
    advance until eval run_state["revision"] >= 348
    assert eval run_state["revision"] == 348
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.line.005'
    advance until eval run_state["revision"] >= 349
    assert eval run_state["revision"] == 349
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.line.006'
    advance until eval run_state["revision"] >= 350
    assert eval run_state["revision"] == 350
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.line.007'
    advance until eval run_state["revision"] >= 351
    assert eval run_state["revision"] == 351
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.line.008'
    advance until eval run_state["revision"] >= 352
    assert eval run_state["revision"] == 352
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.decision'
    pause .3
    click id 'p3.saeyan.summer.choice.duel'
    assert eval run_state["revision"] == 353
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.choice.duel.line.001'
    advance until eval run_state["revision"] >= 354
    assert eval run_state["revision"] == 354
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.choice.duel.line.002'
    advance until eval run_state["revision"] >= 355
    assert eval run_state["revision"] == 355
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.choice.duel.line.003'
    advance until eval run_state["revision"] >= 356
    assert eval run_state["revision"] == 356
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.choice.duel.line.004'
    advance until eval run_state["revision"] >= 357
    assert eval run_state["revision"] == 357
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.choice.duel.line.005'
    advance until eval run_state["revision"] >= 358
    assert eval run_state["revision"] == 358
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.choice.duel.line.006'
    advance until eval run_state["revision"] >= 359
    assert eval run_state["revision"] == 359
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.after.001'
    advance until eval run_state["revision"] >= 360
    assert eval run_state["revision"] == 360
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.after.002'
    advance until eval run_state["revision"] >= 362
    assert eval run_state["revision"] == 362
    assert screen 'agenda'
    $ qa_scroll_to('p3.saeyan.a08')
    pause 0.05
    click id 'p3.saeyan.a08'
    assert eval run_state["revision"] == 363
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a08.line.001'
    advance until eval run_state["revision"] >= 364
    assert eval run_state["revision"] == 364
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a08.line.002'
    advance until eval run_state["revision"] >= 365
    assert eval run_state["revision"] == 365
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a08.line.003'
    advance until eval run_state["revision"] >= 366
    assert eval run_state["revision"] == 366
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a08.line.004'
    advance until eval run_state["revision"] >= 367
    assert eval run_state["revision"] == 367
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a08.line.005'
    advance until eval run_state["revision"] >= 368
    assert eval run_state["revision"] == 368
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a08.line.006'
    advance until eval run_state["revision"] >= 369
    assert eval run_state["revision"] == 369
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a08.decision'
    pause .3
    click id 'p3.saeyan.a08.choice.mime'
    assert eval run_state["revision"] == 370
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a08.choice.mime.line.001'
    advance until eval run_state["revision"] >= 371
    assert eval run_state["revision"] == 371
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a08.choice.mime.line.002'
    advance until eval run_state["revision"] >= 372
    assert eval run_state["revision"] == 372
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a08.choice.mime.line.003'
    advance until eval run_state["revision"] >= 373
    assert eval run_state["revision"] == 373
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a08.choice.mime.line.004'
    advance until eval run_state["revision"] >= 374
    assert eval run_state["revision"] == 374
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a08.after.line.001'
    advance until eval run_state["revision"] >= 376
    assert eval run_state["revision"] == 376
    assert screen 'agenda'
    $ qa_scroll_to('p3.saeyan.a09')
    pause 0.05
    click id 'p3.saeyan.a09'
    assert eval run_state["revision"] == 377
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a09.line.001'
    advance until eval run_state["revision"] >= 378
    assert eval run_state["revision"] == 378
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a09.line.002'
    advance until eval run_state["revision"] >= 379
    assert eval run_state["revision"] == 379
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a09.line.003'
    advance until eval run_state["revision"] >= 380
    assert eval run_state["revision"] == 380
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a09.line.004'
    advance until eval run_state["revision"] >= 381
    assert eval run_state["revision"] == 381
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a09.line.005'
    advance until eval run_state["revision"] >= 382
    assert eval run_state["revision"] == 382
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a09.line.006'
    advance until eval run_state["revision"] >= 383
    assert eval run_state["revision"] == 383
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a09.decision'
    pause .3
    click id 'p3.saeyan.a09.choice.detour'
    assert eval run_state["revision"] == 384
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a09.choice.detour.line.001'
    advance until eval run_state["revision"] >= 385
    assert eval run_state["revision"] == 385
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a09.choice.detour.line.002'
    advance until eval run_state["revision"] >= 386
    assert eval run_state["revision"] == 386
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a09.choice.detour.line.003'
    advance until eval run_state["revision"] >= 387
    assert eval run_state["revision"] == 387
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a09.choice.detour.line.004'
    advance until eval run_state["revision"] >= 388
    assert eval run_state["revision"] == 388
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.a09.after.line.001'
    advance until eval run_state["revision"] >= 390
    assert eval run_state["revision"] == 390
    assert screen 'night_summary'
    click id 'night_next'
    assert eval run_state["revision"] == 391
    assert screen 'calendar_card'
    click id 'calendar_begin'
    assert eval run_state["revision"] == 392
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.archive_context.line.001'
    advance until eval run_state["revision"] >= 393
    assert eval run_state["revision"] == 393
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.archive_context.line.002'
    advance until eval run_state["revision"] >= 394
    assert eval run_state["revision"] == 394
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.archive_context.line.004'
    advance until eval run_state["revision"] >= 395
    assert eval run_state["revision"] == 395
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.archive_context.line.006'
    advance until eval run_state["revision"] >= 396
    assert eval run_state["revision"] == 396
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.archive_context.line.007'
    advance until eval run_state["revision"] >= 397
    assert eval run_state["revision"] == 397
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.archive_context.line.008'
    advance until eval run_state["revision"] >= 398
    assert eval run_state["revision"] == 398
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.archive_context.line.009'
    advance until eval run_state["revision"] >= 399
    assert eval run_state["revision"] == 399
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.archive_context.decision'
    pause .3
    click id 'p3.common.archive_context.choice.practical'
    assert eval run_state["revision"] == 400
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.archive_context.choice.practical.line.001'
    advance until eval run_state["revision"] >= 401
    assert eval run_state["revision"] == 401
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.archive_context.choice.practical.line.002'
    advance until eval run_state["revision"] >= 402
    assert eval run_state["revision"] == 402
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.archive_context.choice.practical.line.003'
    advance until eval run_state["revision"] >= 403
    assert eval run_state["revision"] == 403
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.archive_context.after.line.001'
    advance until eval run_state["revision"] >= 405
    assert eval run_state["revision"] == 405
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.line.001'
    advance until eval run_state["revision"] >= 406
    assert eval run_state["revision"] == 406
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.line.002'
    advance until eval run_state["revision"] >= 407
    assert eval run_state["revision"] == 407
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.line.003'
    advance until eval run_state["revision"] >= 408
    assert eval run_state["revision"] == 408
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.line.005'
    advance until eval run_state["revision"] >= 409
    assert eval run_state["revision"] == 409
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.line.006'
    advance until eval run_state["revision"] >= 410
    assert eval run_state["revision"] == 410
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.line.007'
    advance until eval run_state["revision"] >= 411
    assert eval run_state["revision"] == 411
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.line.008'
    advance until eval run_state["revision"] >= 412
    assert eval run_state["revision"] == 412
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.line.009'
    advance until eval run_state["revision"] >= 413
    assert eval run_state["revision"] == 413
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.decision'
    pause .3
    click id 'p3.saeyan.edit.choice.restore'
    assert eval run_state["revision"] == 414
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.choice.restore.line.001'
    advance until eval run_state["revision"] >= 415
    assert eval run_state["revision"] == 415
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.choice.restore.line.002'
    advance until eval run_state["revision"] >= 416
    assert eval run_state["revision"] == 416
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.choice.restore.line.003'
    advance until eval run_state["revision"] >= 417
    assert eval run_state["revision"] == 417
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.choice.restore.line.004'
    advance until eval run_state["revision"] >= 418
    assert eval run_state["revision"] == 418
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.choice.restore.line.005'
    advance until eval run_state["revision"] >= 419
    assert eval run_state["revision"] == 419
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.choice.restore.line.006'
    advance until eval run_state["revision"] >= 420
    assert eval run_state["revision"] == 420
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.after.001'
    advance until eval run_state["revision"] >= 421
    assert eval run_state["revision"] == 421
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.after.002'
    advance until eval run_state["revision"] >= 423
    assert eval run_state["revision"] == 423
    assert screen 'agenda'
    $ qa_scroll_to('p3.naingi.b04')
    pause 0.05
    click id 'p3.naingi.b04'
    assert eval run_state["revision"] == 424
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b04.line.001'
    advance until eval run_state["revision"] >= 425
    assert eval run_state["revision"] == 425
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b04.line.002'
    advance until eval run_state["revision"] >= 426
    assert eval run_state["revision"] == 426
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b04.line.003'
    advance until eval run_state["revision"] >= 427
    assert eval run_state["revision"] == 427
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b04.line.004'
    advance until eval run_state["revision"] >= 428
    assert eval run_state["revision"] == 428
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b04.line.005'
    advance until eval run_state["revision"] >= 429
    assert eval run_state["revision"] == 429
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b04.line.006'
    advance until eval run_state["revision"] >= 430
    assert eval run_state["revision"] == 430
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b04.decision'
    pause .3
    click id 'p3.naingi.b04.choice.practical'
    assert eval run_state["revision"] == 431
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b04.choice.practical.line.001'
    advance until eval run_state["revision"] >= 432
    assert eval run_state["revision"] == 432
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b04.choice.practical.line.002'
    advance until eval run_state["revision"] >= 433
    assert eval run_state["revision"] == 433
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b04.choice.practical.line.003'
    advance until eval run_state["revision"] >= 434
    assert eval run_state["revision"] == 434
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b04.after.line.001'
    advance until eval run_state["revision"] >= 436
    assert eval run_state["revision"] == 436
    assert screen 'agenda'
    $ qa_scroll_to('p3.naingi.b05')
    pause 0.05
    click id 'p3.naingi.b05'
    assert eval run_state["revision"] == 437
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b05.line.001'
    advance until eval run_state["revision"] >= 438
    assert eval run_state["revision"] == 438
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b05.line.002'
    advance until eval run_state["revision"] >= 439
    assert eval run_state["revision"] == 439
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b05.line.003'
    advance until eval run_state["revision"] >= 440
    assert eval run_state["revision"] == 440
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b05.line.004'
    advance until eval run_state["revision"] >= 441
    assert eval run_state["revision"] == 441
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b05.line.005'
    advance until eval run_state["revision"] >= 442
    assert eval run_state["revision"] == 442
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b05.decision'
    pause .3
    click id 'p3.naingi.b05.choice.practical'
    assert eval run_state["revision"] == 443
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b05.choice.practical.line.001'
    advance until eval run_state["revision"] >= 444
    assert eval run_state["revision"] == 444
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b05.choice.practical.line.002'
    advance until eval run_state["revision"] >= 445
    assert eval run_state["revision"] == 445
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b05.choice.practical.line.003'
    advance until eval run_state["revision"] >= 446
    assert eval run_state["revision"] == 446
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b05.after.line.001'
    advance until eval run_state["revision"] >= 447
    assert eval run_state["revision"] == 447
    assert eval run_state["cursor"]["nodeID"] == 'p3.naingi.b05.after.line.002'
    advance until eval run_state["revision"] >= 449
    assert eval run_state["revision"] == 449
    assert screen 'night_summary'
    click id 'night_next'
    assert eval run_state["revision"] == 450
    assert screen 'calendar_card'
    click id 'calendar_begin'
    assert eval run_state["revision"] == 451
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.deadline.line.001'
    advance until eval run_state["revision"] >= 452
    assert eval run_state["revision"] == 452
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.deadline.line.002'
    advance until eval run_state["revision"] >= 453
    assert eval run_state["revision"] == 453
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.deadline.line.003'
    advance until eval run_state["revision"] >= 454
    assert eval run_state["revision"] == 454
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.deadline.line.004'
    advance until eval run_state["revision"] >= 455
    assert eval run_state["revision"] == 455
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.deadline.line.005'
    advance until eval run_state["revision"] >= 456
    assert eval run_state["revision"] == 456
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.deadline.line.006'
    advance until eval run_state["revision"] >= 457
    assert eval run_state["revision"] == 457
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.deadline.line.007'
    advance until eval run_state["revision"] >= 458
    assert eval run_state["revision"] == 458
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.deadline.line.008'
    advance until eval run_state["revision"] >= 459
    assert eval run_state["revision"] == 459
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.deadline.line.009'
    advance until eval run_state["revision"] >= 460
    assert eval run_state["revision"] == 460
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.deadline.line.010'
    advance until eval run_state["revision"] >= 461
    assert eval run_state["revision"] == 461
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.deadline.line.011'
    advance until eval run_state["revision"] >= 462
    assert eval run_state["revision"] == 462
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.deadline.line.012'
    advance until eval run_state["revision"] >= 464
    assert eval run_state["revision"] == 464
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.line.001'
    advance until eval run_state["revision"] >= 465
    assert eval run_state["revision"] == 465
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.line.002'
    advance until eval run_state["revision"] >= 466
    assert eval run_state["revision"] == 466
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.line.003'
    advance until eval run_state["revision"] >= 467
    assert eval run_state["revision"] == 467
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.line.004'
    advance until eval run_state["revision"] >= 468
    assert eval run_state["revision"] == 468
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.line.005'
    advance until eval run_state["revision"] >= 469
    assert eval run_state["revision"] == 469
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.line.006'
    advance until eval run_state["revision"] >= 470
    assert eval run_state["revision"] == 470
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.line.007'
    advance until eval run_state["revision"] >= 471
    assert eval run_state["revision"] == 471
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.line.008'
    advance until eval run_state["revision"] >= 472
    assert eval run_state["revision"] == 472
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.line.009'
    advance until eval run_state["revision"] >= 473
    assert eval run_state["revision"] == 473
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.decision'
    pause .3
    click id 'p3.saeyan.intent.choice.slow'
    assert eval run_state["revision"] == 474
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.choice.slow.line.001'
    advance until eval run_state["revision"] >= 475
    assert eval run_state["revision"] == 475
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.choice.slow.line.002'
    advance until eval run_state["revision"] >= 476
    assert eval run_state["revision"] == 476
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.choice.slow.line.003'
    advance until eval run_state["revision"] >= 477
    assert eval run_state["revision"] == 477
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.choice.slow.line.004'
    advance until eval run_state["revision"] >= 478
    assert eval run_state["revision"] == 478
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.after.001'
    advance until eval run_state["revision"] >= 479
    assert eval run_state["revision"] == 479
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.after.002'
    advance until eval run_state["revision"] >= 481
    assert eval run_state["revision"] == 481
    assert screen 'agenda'
    $ qa_scroll_to('agenda_rest')
    pause 0.05
    click id 'agenda_rest'
    assert eval run_state["revision"] == 482
    assert screen 'agenda'
    $ qa_scroll_to('agenda_rest')
    pause 0.05
    click id 'agenda_rest'
    assert eval run_state["revision"] == 483
    assert screen 'night_summary'
    click id 'night_next'
    assert eval run_state["revision"] == 484
    assert screen 'calendar_card'
    click id 'calendar_begin'
    assert eval run_state["revision"] == 485
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.exam.line.001'
    advance until eval run_state["revision"] >= 486
    assert eval run_state["revision"] == 486
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.exam.line.002'
    advance until eval run_state["revision"] >= 487
    assert eval run_state["revision"] == 487
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.exam.line.003'
    advance until eval run_state["revision"] >= 488
    assert eval run_state["revision"] == 488
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.exam.line.004'
    advance until eval run_state["revision"] >= 489
    assert eval run_state["revision"] == 489
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.exam.line.005'
    advance until eval run_state["revision"] >= 490
    assert eval run_state["revision"] == 490
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.exam.line.006'
    advance until eval run_state["revision"] >= 491
    assert eval run_state["revision"] == 491
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.exam.line.007'
    advance until eval run_state["revision"] >= 492
    assert eval run_state["revision"] == 492
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.exam.line.008'
    advance until eval run_state["revision"] >= 493
    assert eval run_state["revision"] == 493
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.exam.line.009'
    advance until eval run_state["revision"] >= 495
    assert eval run_state["revision"] == 495
    assert screen 'route_candidates'
    $ qa_checkpoint("candidate-before")
    click id "detail_cast.01"
    assert screen "candidate_details"
    click id "candidate_cancel"
    assert eval qa_same("candidate-before")
    screenshot 'p3_native_romance100_bad-gate.png'
    click id 'lock_cast.01'
    assert eval run_state["revision"] == 496
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.entry.line.001'
    advance until eval run_state["revision"] >= 497
    assert eval run_state["revision"] == 497
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.entry.line.002'
    advance until eval run_state["revision"] >= 498
    assert eval run_state["revision"] == 498
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.entry.line.003'
    advance until eval run_state["revision"] >= 499
    assert eval run_state["revision"] == 499
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.entry.line.006'
    advance until eval run_state["revision"] >= 500
    assert eval run_state["revision"] == 500
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.entry.line.007'
    advance until eval run_state["revision"] >= 501
    assert eval run_state["revision"] == 501
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.entry.line.008'
    advance until eval run_state["revision"] >= 502
    assert eval run_state["revision"] == 502
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.entry.line.009'
    advance until eval run_state["revision"] >= 503
    assert eval run_state["revision"] == 503
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.entry.decision'
    pause .3
    click id 'p3.saeyan.entry.choice.plan'
    assert eval run_state["revision"] == 504
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.entry.choice.plan.line.001'
    advance until eval run_state["revision"] >= 505
    assert eval run_state["revision"] == 505
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.entry.choice.plan.line.002'
    advance until eval run_state["revision"] >= 506
    assert eval run_state["revision"] == 506
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.entry.choice.plan.line.003'
    advance until eval run_state["revision"] >= 507
    assert eval run_state["revision"] == 507
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.entry.choice.plan.line.004'
    advance until eval run_state["revision"] >= 508
    assert eval run_state["revision"] == 508
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.entry.choice.plan.line.005'
    advance until eval run_state["revision"] >= 509
    assert eval run_state["revision"] == 509
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.entry.after.001'
    advance until eval run_state["revision"] >= 510
    assert eval run_state["revision"] == 510
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.entry.after.002'
    advance until eval run_state["revision"] >= 512
    assert eval run_state["revision"] == 512
    assert screen 'agenda'
    $ qa_scroll_to('agenda_rest')
    pause 0.05
    click id 'agenda_rest'
    assert eval run_state["revision"] == 513
    assert screen 'agenda'
    $ qa_scroll_to('agenda_rest')
    pause 0.05
    click id 'agenda_rest'
    assert eval run_state["revision"] == 514
    assert screen 'night_summary'
    click id 'night_next'
    assert eval run_state["revision"] == 515
    assert screen 'calendar_card'
    click id 'calendar_begin'
    assert eval run_state["revision"] == 516
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.possession.line.001'
    advance until eval run_state["revision"] >= 517
    assert eval run_state["revision"] == 517
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.possession.line.002'
    advance until eval run_state["revision"] >= 518
    assert eval run_state["revision"] == 518
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.possession.line.003'
    advance until eval run_state["revision"] >= 519
    assert eval run_state["revision"] == 519
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.possession.line.004'
    advance until eval run_state["revision"] >= 520
    assert eval run_state["revision"] == 520
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.possession.line.005'
    advance until eval run_state["revision"] >= 521
    assert eval run_state["revision"] == 521
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.possession.line.006'
    advance until eval run_state["revision"] >= 522
    assert eval run_state["revision"] == 522
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.possession.line.007'
    advance until eval run_state["revision"] >= 523
    assert eval run_state["revision"] == 523
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.possession.line.008'
    advance until eval run_state["revision"] >= 524
    assert eval run_state["revision"] == 524
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.possession.line.009'
    advance until eval run_state["revision"] >= 525
    assert eval run_state["revision"] == 525
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.possession.line.010'
    advance until eval run_state["revision"] >= 526
    assert eval run_state["revision"] == 526
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.possession.line.011'
    advance until eval run_state["revision"] >= 527
    assert eval run_state["revision"] == 527
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.possession.line.012'
    advance until eval run_state["revision"] >= 528
    assert eval run_state["revision"] == 528
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.possession.line.013'
    advance until eval run_state["revision"] >= 529
    assert eval run_state["revision"] == 529
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.possession.line.014'
    advance until eval run_state["revision"] >= 530
    assert eval run_state["revision"] == 530
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.possession.line.015'
    advance until eval run_state["revision"] >= 531
    assert eval run_state["revision"] == 531
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.possession.line.016'
    advance until eval run_state["revision"] >= 532
    assert eval run_state["revision"] == 532
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.possession.line.017'
    advance until eval run_state["revision"] >= 533
    assert eval run_state["revision"] == 533
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.possession.line.018'
    advance until eval run_state["revision"] >= 534
    assert eval run_state["revision"] == 534
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.possession.line.019'
    advance until eval run_state["revision"] >= 535
    assert eval run_state["revision"] == 535
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.possession.line.020'
    advance until eval run_state["revision"] >= 537
    assert eval run_state["revision"] == 537
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.aftermath.line.001'
    advance until eval run_state["revision"] >= 538
    assert eval run_state["revision"] == 538
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.aftermath.line.002'
    advance until eval run_state["revision"] >= 539
    assert eval run_state["revision"] == 539
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.aftermath.line.003'
    advance until eval run_state["revision"] >= 540
    assert eval run_state["revision"] == 540
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.aftermath.line.004'
    advance until eval run_state["revision"] >= 541
    assert eval run_state["revision"] == 541
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.aftermath.line.005'
    advance until eval run_state["revision"] >= 542
    assert eval run_state["revision"] == 542
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.aftermath.line.006'
    advance until eval run_state["revision"] >= 543
    assert eval run_state["revision"] == 543
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.aftermath.line.007'
    advance until eval run_state["revision"] >= 544
    assert eval run_state["revision"] == 544
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.aftermath.line.008'
    advance until eval run_state["revision"] >= 545
    assert eval run_state["revision"] == 545
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.aftermath.line.009'
    advance until eval run_state["revision"] >= 546
    assert eval run_state["revision"] == 546
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.aftermath.decision'
    pause .3
    click id 'p3.saeyan.aftermath.choice.listen'
    assert eval run_state["revision"] == 547
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.aftermath.choice.listen.line.001'
    advance until eval run_state["revision"] >= 548
    assert eval run_state["revision"] == 548
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.aftermath.choice.listen.line.002'
    advance until eval run_state["revision"] >= 549
    assert eval run_state["revision"] == 549
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.aftermath.choice.listen.line.003'
    advance until eval run_state["revision"] >= 550
    assert eval run_state["revision"] == 550
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.aftermath.choice.listen.line.004'
    advance until eval run_state["revision"] >= 551
    assert eval run_state["revision"] == 551
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.aftermath.choice.listen.line.005'
    advance until eval run_state["revision"] >= 552
    assert eval run_state["revision"] == 552
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.aftermath.after.001'
    advance until eval run_state["revision"] >= 553
    assert eval run_state["revision"] == 553
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.aftermath.after.002'
    advance until eval run_state["revision"] >= 555
    assert eval run_state["revision"] == 555
    assert screen 'agenda'
    $ qa_scroll_to('p3.investigate.current')
    pause 0.05
    click id 'p3.investigate.current'
    assert eval run_state["revision"] == 556
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.current.line.001'
    advance until eval run_state["revision"] >= 557
    assert eval run_state["revision"] == 557
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.current.line.002'
    advance until eval run_state["revision"] >= 558
    assert eval run_state["revision"] == 558
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.current.line.003'
    advance until eval run_state["revision"] >= 559
    assert eval run_state["revision"] == 559
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.current.line.004'
    advance until eval run_state["revision"] >= 560
    assert eval run_state["revision"] == 560
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.current.line.005'
    advance until eval run_state["revision"] >= 561
    assert eval run_state["revision"] == 561
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.current.line.006'
    advance until eval run_state["revision"] >= 562
    assert eval run_state["revision"] == 562
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.current.line.007'
    advance until eval run_state["revision"] >= 563
    assert eval run_state["revision"] == 563
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.current.line.008'
    advance until eval run_state["revision"] >= 564
    assert eval run_state["revision"] == 564
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.current.line.009'
    advance until eval run_state["revision"] >= 565
    assert eval run_state["revision"] == 565
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.current.line.010'
    advance until eval run_state["revision"] >= 566
    assert eval run_state["revision"] == 566
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.current.line.011'
    advance until eval run_state["revision"] >= 567
    assert eval run_state["revision"] == 567
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.current.line.012'
    advance until eval run_state["revision"] >= 568
    assert eval run_state["revision"] == 568
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.current.decision'
    pause .3
    click id 'p3.investigate.current.choice.context'
    assert eval run_state["revision"] == 569
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.current.choice.context.line.001'
    advance until eval run_state["revision"] >= 570
    assert eval run_state["revision"] == 570
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.current.choice.context.line.002'
    advance until eval run_state["revision"] >= 571
    assert eval run_state["revision"] == 571
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.current.choice.context.line.003'
    advance until eval run_state["revision"] >= 572
    assert eval run_state["revision"] == 572
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.current.after.line.001'
    advance until eval run_state["revision"] >= 573
    assert eval run_state["revision"] == 573
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.current.after.line.002'
    advance until eval run_state["revision"] >= 574
    assert eval run_state["revision"] == 574
    assert eval run_state["cursor"]["nodeID"] == 'p3.investigate.current.after.line.003'
    advance until eval run_state["revision"] >= 576
    assert eval run_state["revision"] == 576
    assert screen 'agenda'
    $ qa_scroll_to('agenda_rest')
    pause 0.05
    click id 'agenda_rest'
    assert eval run_state["revision"] == 577
    assert screen 'night_summary'
    click id 'night_next'
    assert eval run_state["revision"] == 578
    assert screen 'calendar_card'
    click id 'calendar_begin'
    assert eval run_state["revision"] == 579
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.evidence_review.line.001'
    advance until eval run_state["revision"] >= 580
    assert eval run_state["revision"] == 580
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.evidence_review.line.002'
    advance until eval run_state["revision"] >= 581
    assert eval run_state["revision"] == 581
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.evidence_review.line.004'
    advance until eval run_state["revision"] >= 582
    assert eval run_state["revision"] == 582
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.evidence_review.line.006'
    advance until eval run_state["revision"] >= 583
    assert eval run_state["revision"] == 583
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.evidence_review.line.007'
    advance until eval run_state["revision"] >= 584
    assert eval run_state["revision"] == 584
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.evidence_review.line.010'
    advance until eval run_state["revision"] >= 585
    assert eval run_state["revision"] == 585
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.evidence_review.line.012'
    advance until eval run_state["revision"] >= 586
    assert eval run_state["revision"] == 586
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.evidence_review.line.013'
    advance until eval run_state["revision"] >= 587
    assert eval run_state["revision"] == 587
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.evidence_review.line.014'
    advance until eval run_state["revision"] >= 588
    assert eval run_state["revision"] == 588
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.evidence_review.line.015'
    advance until eval run_state["revision"] >= 590
    assert eval run_state["revision"] == 590
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.line.001'
    advance until eval run_state["revision"] >= 591
    assert eval run_state["revision"] == 591
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.line.002'
    advance until eval run_state["revision"] >= 592
    assert eval run_state["revision"] == 592
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.line.003'
    advance until eval run_state["revision"] >= 593
    assert eval run_state["revision"] == 593
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.line.004'
    advance until eval run_state["revision"] >= 594
    assert eval run_state["revision"] == 594
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.line.005'
    advance until eval run_state["revision"] >= 595
    assert eval run_state["revision"] == 595
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.line.006'
    advance until eval run_state["revision"] >= 596
    assert eval run_state["revision"] == 596
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.line.007'
    advance until eval run_state["revision"] >= 597
    assert eval run_state["revision"] == 597
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.line.008'
    advance until eval run_state["revision"] >= 598
    assert eval run_state["revision"] == 598
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.line.009'
    advance until eval run_state["revision"] >= 599
    assert eval run_state["revision"] == 599
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.decision'
    pause .3
    click id 'p3.saeyan.repair.choice.one_task'
    assert eval run_state["revision"] == 600
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.choice.one_task.line.001'
    advance until eval run_state["revision"] >= 601
    assert eval run_state["revision"] == 601
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.choice.one_task.line.002'
    advance until eval run_state["revision"] >= 602
    assert eval run_state["revision"] == 602
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.choice.one_task.line.003'
    advance until eval run_state["revision"] >= 603
    assert eval run_state["revision"] == 603
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.choice.one_task.line.004'
    advance until eval run_state["revision"] >= 604
    assert eval run_state["revision"] == 604
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.choice.one_task.line.005'
    advance until eval run_state["revision"] >= 605
    assert eval run_state["revision"] == 605
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.choice.one_task.line.006'
    advance until eval run_state["revision"] >= 606
    assert eval run_state["revision"] == 606
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.choice.one_task.line.007'
    advance until eval run_state["revision"] >= 607
    assert eval run_state["revision"] == 607
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.after.001'
    advance until eval run_state["revision"] >= 608
    assert eval run_state["revision"] == 608
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.after.002'
    advance until eval run_state["revision"] >= 609
    assert eval run_state["revision"] == 609
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.after.004'
    advance until eval run_state["revision"] >= 610
    assert eval run_state["revision"] == 610
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.after.005'
    advance until eval run_state["revision"] >= 611
    assert eval run_state["revision"] == 611
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.after.006'
    advance until eval run_state["revision"] >= 612
    assert eval run_state["revision"] == 612
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.repair.after.007'
    advance until eval run_state["revision"] >= 614
    assert eval run_state["revision"] == 614
    assert screen 'agenda'
    $ qa_scroll_to('agenda_rest')
    pause 0.05
    click id 'agenda_rest'
    assert eval run_state["revision"] == 615
    assert screen 'agenda'
    $ qa_scroll_to('agenda_rest')
    pause 0.05
    click id 'agenda_rest'
    assert eval run_state["revision"] == 616
    assert screen 'night_summary'
    click id 'night_next'
    assert eval run_state["revision"] == 617
    assert screen 'calendar_card'
    click id 'calendar_begin'
    assert eval run_state["revision"] == 618
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.identity_check.line.001'
    advance until eval run_state["revision"] >= 619
    assert eval run_state["revision"] == 619
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.identity_check.line.002'
    advance until eval run_state["revision"] >= 620
    assert eval run_state["revision"] == 620
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.identity_check.line.003'
    advance until eval run_state["revision"] >= 621
    assert eval run_state["revision"] == 621
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.identity_check.line.010'
    advance until eval run_state["revision"] >= 622
    assert eval run_state["revision"] == 622
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.identity_check.line.011'
    advance until eval run_state["revision"] >= 623
    assert eval run_state["revision"] == 623
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.identity_check.decision'
    pause .3
    click id 'p3.common.identity_check.choice.practical'
    assert eval run_state["revision"] == 624
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.identity_check.choice.practical.line.001'
    advance until eval run_state["revision"] >= 625
    assert eval run_state["revision"] == 625
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.identity_check.choice.practical.line.002'
    advance until eval run_state["revision"] >= 626
    assert eval run_state["revision"] == 626
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.identity_check.choice.practical.line.003'
    advance until eval run_state["revision"] >= 627
    assert eval run_state["revision"] == 627
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.identity_check.after.line.001'
    advance until eval run_state["revision"] >= 629
    assert eval run_state["revision"] == 629
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.future.line.001'
    advance until eval run_state["revision"] >= 630
    assert eval run_state["revision"] == 630
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.future.line.002'
    advance until eval run_state["revision"] >= 631
    assert eval run_state["revision"] == 631
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.future.line.003'
    advance until eval run_state["revision"] >= 632
    assert eval run_state["revision"] == 632
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.future.line.004'
    advance until eval run_state["revision"] >= 633
    assert eval run_state["revision"] == 633
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.future.line.005'
    advance until eval run_state["revision"] >= 634
    assert eval run_state["revision"] == 634
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.future.line.006'
    advance until eval run_state["revision"] >= 635
    assert eval run_state["revision"] == 635
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.future.line.007'
    advance until eval run_state["revision"] >= 636
    assert eval run_state["revision"] == 636
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.future.line.008'
    advance until eval run_state["revision"] >= 637
    assert eval run_state["revision"] == 637
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.future.line.009'
    advance until eval run_state["revision"] >= 638
    assert eval run_state["revision"] == 638
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.future.decision'
    pause .3
    click id 'p3.saeyan.future.choice.unfinished'
    assert eval run_state["revision"] == 639
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.future.choice.unfinished.line.001'
    advance until eval run_state["revision"] >= 640
    assert eval run_state["revision"] == 640
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.future.choice.unfinished.line.002'
    advance until eval run_state["revision"] >= 641
    assert eval run_state["revision"] == 641
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.future.choice.unfinished.line.003'
    advance until eval run_state["revision"] >= 642
    assert eval run_state["revision"] == 642
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.future.choice.unfinished.line.004'
    advance until eval run_state["revision"] >= 643
    assert eval run_state["revision"] == 643
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.future.choice.unfinished.line.005'
    advance until eval run_state["revision"] >= 644
    assert eval run_state["revision"] == 644
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.future.after.001'
    advance until eval run_state["revision"] >= 645
    assert eval run_state["revision"] == 645
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.future.after.002'
    advance until eval run_state["revision"] >= 647
    assert eval run_state["revision"] == 647
    assert screen 'agenda'
    $ qa_scroll_to('agenda_rest')
    pause 0.05
    click id 'agenda_rest'
    assert eval run_state["revision"] == 648
    assert screen 'agenda'
    $ qa_scroll_to('agenda_rest')
    pause 0.05
    click id 'agenda_rest'
    assert eval run_state["revision"] == 649
    assert screen 'night_summary'
    click id 'night_next'
    assert eval run_state["revision"] == 650
    assert screen 'calendar_card'
    click id 'calendar_begin'
    assert eval run_state["revision"] == 651
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.departure.line.001'
    advance until eval run_state["revision"] >= 652
    assert eval run_state["revision"] == 652
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.departure.line.002'
    advance until eval run_state["revision"] >= 653
    assert eval run_state["revision"] == 653
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.departure.line.003'
    advance until eval run_state["revision"] >= 654
    assert eval run_state["revision"] == 654
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.departure.line.004'
    advance until eval run_state["revision"] >= 655
    assert eval run_state["revision"] == 655
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.departure.line.005'
    advance until eval run_state["revision"] >= 656
    assert eval run_state["revision"] == 656
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.departure.line.006'
    advance until eval run_state["revision"] >= 657
    assert eval run_state["revision"] == 657
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.departure.line.007'
    advance until eval run_state["revision"] >= 658
    assert eval run_state["revision"] == 658
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.departure.line.008'
    advance until eval run_state["revision"] >= 659
    assert eval run_state["revision"] == 659
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.departure.line.009'
    advance until eval run_state["revision"] >= 661
    assert eval run_state["revision"] == 661
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.finale.line.001'
    advance until eval run_state["revision"] >= 662
    assert eval run_state["revision"] == 662
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.finale.line.002'
    advance until eval run_state["revision"] >= 663
    assert eval run_state["revision"] == 663
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.finale.line.003'
    advance until eval run_state["revision"] >= 664
    assert eval run_state["revision"] == 664
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.finale.line.004'
    advance until eval run_state["revision"] >= 665
    assert eval run_state["revision"] == 665
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.finale.line.005'
    advance until eval run_state["revision"] >= 666
    assert eval run_state["revision"] == 666
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.finale.line.006'
    advance until eval run_state["revision"] >= 667
    assert eval run_state["revision"] == 667
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.finale.line.008'
    advance until eval run_state["revision"] >= 668
    assert eval run_state["revision"] == 668
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.finale.line.009'
    advance until eval run_state["revision"] >= 669
    assert eval run_state["revision"] == 669
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.finale.line.010'
    advance until eval run_state["revision"] >= 670
    assert eval run_state["revision"] == 670
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.finale.line.011'
    advance until eval run_state["revision"] >= 671
    assert eval run_state["revision"] == 671
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.finale.line.012'
    advance until eval run_state["revision"] >= 672
    assert eval run_state["revision"] == 672
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.finale.decision'
    pause .3
    click id 'p3.saeyan.finale.choice.unresolved'
    assert eval run_state["revision"] == 673
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.finale.choice.unresolved.line.001'
    advance until eval run_state["revision"] >= 674
    assert eval run_state["revision"] == 674
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.finale.choice.unresolved.line.002'
    advance until eval run_state["revision"] >= 675
    assert eval run_state["revision"] == 675
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.finale.choice.unresolved.line.003'
    advance until eval run_state["revision"] >= 676
    assert eval run_state["revision"] == 676
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.finale.choice.unresolved.line.004'
    advance until eval run_state["revision"] >= 677
    assert eval run_state["revision"] == 677
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.finale.choice.unresolved.line.005'
    advance until eval run_state["revision"] >= 678
    assert eval run_state["revision"] == 678
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.finale.after.001'
    advance until eval run_state["revision"] >= 679
    assert eval run_state["revision"] == 679
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.finale.after.002'
    advance until eval run_state["revision"] >= 681
    assert eval run_state["revision"] == 681
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.bad.line.001'
    advance until eval run_state["revision"] >= 682
    assert eval run_state["revision"] == 682
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.bad.line.003'
    advance until eval run_state["revision"] >= 683
    assert eval run_state["revision"] == 683
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.bad.line.004'
    advance until eval run_state["revision"] >= 684
    assert eval run_state["revision"] == 684
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.bad.line.021'
    advance until eval run_state["revision"] >= 685
    assert eval run_state["revision"] == 685
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.bad.line.022'
    advance until eval run_state["revision"] >= 686
    assert eval run_state["revision"] == 686
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.bad.line.023'
    advance until eval run_state["revision"] >= 687
    assert eval run_state["revision"] == 687
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.bad.line.025'
    advance until eval run_state["revision"] >= 688
    assert eval run_state["revision"] == 688
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.bad.high_relationship.001'
    advance until eval run_state["revision"] >= 689
    assert eval run_state["revision"] == 689
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.bad.high_relationship.002'
    advance until eval run_state["revision"] >= 690
    assert eval run_state["revision"] == 690
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.bad.high_relationship.003'
    advance until eval run_state["revision"] >= 691
    assert eval run_state["revision"] == 691
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.bad.high_relationship.004'
    advance until eval run_state["revision"] >= 692
    assert eval run_state["revision"] == 692
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.bad.high_relationship.005'
    advance until eval run_state["revision"] >= 693
    assert eval run_state["revision"] == 693
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.bad.high_relationship.007'
    advance until eval run_state["revision"] >= 694
    assert eval run_state["revision"] == 694
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.bad.high_relationship.008'
    advance until eval run_state["revision"] >= 695
    assert eval run_state["revision"] == 695
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.bad.high_relationship.009'
    advance until eval run_state["revision"] >= 696
    assert eval run_state["revision"] == 696
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.bad.high_relationship.010'
    advance until eval run_state["revision"] >= 697
    assert eval run_state["revision"] == 697
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.bad.high_relationship.011'
    advance until eval run_state["revision"] >= 698
    assert eval run_state["revision"] == 698
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.bad.high_relationship.012'
    advance until eval run_state["revision"] >= 699
    assert eval run_state["revision"] == 699
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.bad.high_relationship.013'
    advance until eval run_state["revision"] >= 700
    assert eval run_state["revision"] == 700
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.bad.high_relationship.014'
    advance until eval run_state["revision"] >= 701
    assert eval run_state["revision"] == 701
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.ending.bad.high_relationship.015'
    advance until eval run_state["revision"] >= 703
    assert eval run_state["revision"] == 703
    assert screen 'ending_result'
    $ qa_verify_trace([{'kind': 'begin', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.common.prologue.choice.practical'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'activity', 'itemID': 'p3.investigate.archive'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.investigate.archive.choice.context'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'activity', 'itemID': 'p3.naingi.b01'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.naingi.b01.choice.practical'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'next_day', 'itemID': None}, {'kind': 'begin', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.meet.choice.lake'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'activity', 'itemID': 'p3.saeyan.a01'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.a01.choice.reverse'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'activity', 'itemID': 'p3.saeyan.a02'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.a02.choice.guess'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'next_day', 'itemID': None}, {'kind': 'begin', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.project.choice.sound'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'activity', 'itemID': 'p3.saeyan.a03'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.a03.choice.three'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'activity', 'itemID': 'p3.saeyan.a04'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.a04.choice.search'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'next_day', 'itemID': None}, {'kind': 'begin', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.overbook.choice.scope'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'activity', 'itemID': 'p3.saeyan.a05'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.a05.choice.reuse'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'activity', 'itemID': 'p3.naingi.b02'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.naingi.b02.choice.practical'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'next_day', 'itemID': None}, {'kind': 'begin', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.showing.choice.rescue'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'activity', 'itemID': 'p3.saeyan.a06'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.a06.choice.trade'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'activity', 'itemID': 'p3.investigate.recording'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.investigate.recording.choice.context'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'next_day', 'itemID': None}, {'kind': 'begin', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.common.echo.choice.practical'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.rain.choice.move'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'activity', 'itemID': 'p3.saeyan.a07'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.a07.choice.parallel'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'activity', 'itemID': 'p3.naingi.b03'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.naingi.b03.choice.practical'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'next_day', 'itemID': None}, {'kind': 'begin', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.common.memory_review.choice.practical'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.summer.choice.duel'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'activity', 'itemID': 'p3.saeyan.a08'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.a08.choice.mime'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'activity', 'itemID': 'p3.saeyan.a09'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.a09.choice.detour'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'next_day', 'itemID': None}, {'kind': 'begin', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.common.archive_context.choice.practical'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.edit.choice.restore'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'activity', 'itemID': 'p3.naingi.b04'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.naingi.b04.choice.practical'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'activity', 'itemID': 'p3.naingi.b05'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.naingi.b05.choice.practical'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'next_day', 'itemID': None}, {'kind': 'begin', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.intent.choice.slow'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'rest', 'itemID': None}, {'kind': 'rest', 'itemID': None}, {'kind': 'next_day', 'itemID': None}, {'kind': 'begin', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'lock_route', 'itemID': 'route.01', 'boundaryID': 'p3.boundary.exam.completed', 'gameCastID': 'cast.01'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.entry.choice.plan'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'rest', 'itemID': None}, {'kind': 'rest', 'itemID': None}, {'kind': 'next_day', 'itemID': None}, {'kind': 'begin', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.aftermath.choice.listen'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'activity', 'itemID': 'p3.investigate.current'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.investigate.current.choice.context'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'rest', 'itemID': None}, {'kind': 'next_day', 'itemID': None}, {'kind': 'begin', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.repair.choice.one_task'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'rest', 'itemID': None}, {'kind': 'rest', 'itemID': None}, {'kind': 'next_day', 'itemID': None}, {'kind': 'begin', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.common.identity_check.choice.practical'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.future.choice.unfinished'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'rest', 'itemID': None}, {'kind': 'rest', 'itemID': None}, {'kind': 'next_day', 'itemID': None}, {'kind': 'begin', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.finale.choice.unresolved'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}],'p3_native_romance100_bad')
    screenshot 'p3_native_romance100_bad-result.png'

testcase p3_native_early_close:
    click id "start_game"
    $ setup_name = "가나다라마바사아자차카타"
    $ persistent.text_size = 36
    click id 'setup_advanced'
    click id "setup_qa.initial.0"
    $ renpy.get_widget('player_setup', 'setup_options_scroll').yadjustment.change(500)
    pause 0.1
    click id "setup_comparison_gt"
    screenshot 'p3_native_early_close-setup.png'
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
    $ qa_scroll_to('agenda_rest')
    pause 0.05
    click id 'agenda_rest'
    assert eval run_state["revision"] == 23
    assert screen 'agenda'
    $ qa_scroll_to('agenda_rest')
    pause 0.05
    click id 'agenda_rest'
    assert eval run_state["revision"] == 24
    assert screen 'night_summary'
    click id 'night_next'
    assert eval run_state["revision"] == 25
    assert screen 'calendar_card'
    click id 'calendar_begin'
    assert eval run_state["revision"] == 26
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.orientation.line.001'
    advance until eval run_state["revision"] >= 27
    assert eval run_state["revision"] == 27
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.orientation.line.002'
    advance until eval run_state["revision"] >= 28
    assert eval run_state["revision"] == 28
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.orientation.line.003'
    advance until eval run_state["revision"] >= 29
    assert eval run_state["revision"] == 29
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.orientation.line.004'
    advance until eval run_state["revision"] >= 30
    assert eval run_state["revision"] == 30
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.orientation.line.005'
    advance until eval run_state["revision"] >= 31
    assert eval run_state["revision"] == 31
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.orientation.line.006'
    advance until eval run_state["revision"] >= 32
    assert eval run_state["revision"] == 32
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.orientation.line.007'
    advance until eval run_state["revision"] >= 33
    assert eval run_state["revision"] == 33
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.orientation.line.008'
    advance until eval run_state["revision"] >= 34
    assert eval run_state["revision"] == 34
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.orientation.line.009'
    advance until eval run_state["revision"] >= 35
    assert eval run_state["revision"] == 35
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.orientation.line.010'
    advance until eval run_state["revision"] >= 37
    assert eval run_state["revision"] == 37
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.line.001'
    advance until eval run_state["revision"] >= 38
    assert eval run_state["revision"] == 38
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.line.002'
    advance until eval run_state["revision"] >= 39
    assert eval run_state["revision"] == 39
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.line.003'
    advance until eval run_state["revision"] >= 40
    assert eval run_state["revision"] == 40
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.line.004'
    advance until eval run_state["revision"] >= 41
    assert eval run_state["revision"] == 41
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.line.005'
    advance until eval run_state["revision"] >= 42
    assert eval run_state["revision"] == 42
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.line.006'
    advance until eval run_state["revision"] >= 43
    assert eval run_state["revision"] == 43
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.line.007'
    advance until eval run_state["revision"] >= 44
    assert eval run_state["revision"] == 44
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.line.008'
    advance until eval run_state["revision"] >= 45
    assert eval run_state["revision"] == 45
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.decision'
    pause .3
    click id 'p3.saeyan.meet.choice.later'
    assert eval run_state["revision"] == 46
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.choice.later.line.001'
    advance until eval run_state["revision"] >= 47
    assert eval run_state["revision"] == 47
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.choice.later.line.002'
    advance until eval run_state["revision"] >= 48
    assert eval run_state["revision"] == 48
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.choice.later.line.003'
    advance until eval run_state["revision"] >= 49
    assert eval run_state["revision"] == 49
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.after.001'
    advance until eval run_state["revision"] >= 50
    assert eval run_state["revision"] == 50
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.meet.after.002'
    advance until eval run_state["revision"] >= 52
    assert eval run_state["revision"] == 52
    assert screen 'agenda'
    $ qa_scroll_to('agenda_rest')
    pause 0.05
    click id 'agenda_rest'
    assert eval run_state["revision"] == 53
    assert screen 'agenda'
    $ qa_scroll_to('agenda_rest')
    pause 0.05
    click id 'agenda_rest'
    assert eval run_state["revision"] == 54
    assert screen 'night_summary'
    click id 'night_next'
    assert eval run_state["revision"] == 55
    assert screen 'calendar_card'
    click id 'calendar_begin'
    assert eval run_state["revision"] == 56
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.line.001'
    advance until eval run_state["revision"] >= 57
    assert eval run_state["revision"] == 57
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.line.002'
    advance until eval run_state["revision"] >= 58
    assert eval run_state["revision"] == 58
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.line.003'
    advance until eval run_state["revision"] >= 59
    assert eval run_state["revision"] == 59
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.line.004'
    advance until eval run_state["revision"] >= 60
    assert eval run_state["revision"] == 60
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.line.005'
    advance until eval run_state["revision"] >= 61
    assert eval run_state["revision"] == 61
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.line.006'
    advance until eval run_state["revision"] >= 62
    assert eval run_state["revision"] == 62
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.line.007'
    advance until eval run_state["revision"] >= 63
    assert eval run_state["revision"] == 63
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.line.008'
    advance until eval run_state["revision"] >= 64
    assert eval run_state["revision"] == 64
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.decision'
    pause .3
    click id 'p3.saeyan.project.choice.one'
    assert eval run_state["revision"] == 65
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.choice.one.line.001'
    advance until eval run_state["revision"] >= 66
    assert eval run_state["revision"] == 66
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.choice.one.line.002'
    advance until eval run_state["revision"] >= 67
    assert eval run_state["revision"] == 67
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.choice.one.line.003'
    advance until eval run_state["revision"] >= 68
    assert eval run_state["revision"] == 68
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.choice.one.line.004'
    advance until eval run_state["revision"] >= 69
    assert eval run_state["revision"] == 69
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.choice.one.line.005'
    advance until eval run_state["revision"] >= 70
    assert eval run_state["revision"] == 70
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.after.001'
    advance until eval run_state["revision"] >= 71
    assert eval run_state["revision"] == 71
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.project.after.002'
    advance until eval run_state["revision"] >= 73
    assert eval run_state["revision"] == 73
    assert screen 'agenda'
    $ qa_scroll_to('agenda_rest')
    pause 0.05
    click id 'agenda_rest'
    assert eval run_state["revision"] == 74
    assert screen 'agenda'
    $ qa_scroll_to('agenda_rest')
    pause 0.05
    click id 'agenda_rest'
    assert eval run_state["revision"] == 75
    assert screen 'night_summary'
    click id 'night_next'
    assert eval run_state["revision"] == 76
    assert screen 'calendar_card'
    click id 'calendar_begin'
    assert eval run_state["revision"] == 77
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.spring_exam.line.001'
    advance until eval run_state["revision"] >= 78
    assert eval run_state["revision"] == 78
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.spring_exam.line.002'
    advance until eval run_state["revision"] >= 79
    assert eval run_state["revision"] == 79
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.spring_exam.line.003'
    advance until eval run_state["revision"] >= 80
    assert eval run_state["revision"] == 80
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.spring_exam.line.004'
    advance until eval run_state["revision"] >= 81
    assert eval run_state["revision"] == 81
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.spring_exam.line.005'
    advance until eval run_state["revision"] >= 82
    assert eval run_state["revision"] == 82
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.spring_exam.line.006'
    advance until eval run_state["revision"] >= 83
    assert eval run_state["revision"] == 83
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.spring_exam.line.007'
    advance until eval run_state["revision"] >= 84
    assert eval run_state["revision"] == 84
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.spring_exam.line.008'
    advance until eval run_state["revision"] >= 85
    assert eval run_state["revision"] == 85
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.spring_exam.line.009'
    advance until eval run_state["revision"] >= 87
    assert eval run_state["revision"] == 87
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.line.001'
    advance until eval run_state["revision"] >= 88
    assert eval run_state["revision"] == 88
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.line.002'
    advance until eval run_state["revision"] >= 89
    assert eval run_state["revision"] == 89
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.line.003'
    advance until eval run_state["revision"] >= 90
    assert eval run_state["revision"] == 90
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.line.004'
    advance until eval run_state["revision"] >= 91
    assert eval run_state["revision"] == 91
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.line.005'
    advance until eval run_state["revision"] >= 92
    assert eval run_state["revision"] == 92
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.line.006'
    advance until eval run_state["revision"] >= 93
    assert eval run_state["revision"] == 93
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.line.007'
    advance until eval run_state["revision"] >= 94
    assert eval run_state["revision"] == 94
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.line.008'
    advance until eval run_state["revision"] >= 95
    assert eval run_state["revision"] == 95
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.decision'
    pause .3
    click id 'p3.saeyan.overbook.choice.cover'
    assert eval run_state["revision"] == 96
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.choice.cover.line.001'
    advance until eval run_state["revision"] >= 97
    assert eval run_state["revision"] == 97
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.choice.cover.line.002'
    advance until eval run_state["revision"] >= 98
    assert eval run_state["revision"] == 98
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.choice.cover.line.003'
    advance until eval run_state["revision"] >= 99
    assert eval run_state["revision"] == 99
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.after.001'
    advance until eval run_state["revision"] >= 100
    assert eval run_state["revision"] == 100
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.overbook.after.002'
    advance until eval run_state["revision"] >= 102
    assert eval run_state["revision"] == 102
    assert screen 'agenda'
    $ qa_scroll_to('agenda_rest')
    pause 0.05
    click id 'agenda_rest'
    assert eval run_state["revision"] == 103
    assert screen 'agenda'
    $ qa_scroll_to('agenda_rest')
    pause 0.05
    click id 'agenda_rest'
    assert eval run_state["revision"] == 104
    assert screen 'night_summary'
    click id 'night_next'
    assert eval run_state["revision"] == 105
    assert screen 'calendar_card'
    click id 'calendar_begin'
    assert eval run_state["revision"] == 106
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.line.001'
    advance until eval run_state["revision"] >= 107
    assert eval run_state["revision"] == 107
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.line.002'
    advance until eval run_state["revision"] >= 108
    assert eval run_state["revision"] == 108
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.line.003'
    advance until eval run_state["revision"] >= 109
    assert eval run_state["revision"] == 109
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.line.004'
    advance until eval run_state["revision"] >= 110
    assert eval run_state["revision"] == 110
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.line.005'
    advance until eval run_state["revision"] >= 111
    assert eval run_state["revision"] == 111
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.line.006'
    advance until eval run_state["revision"] >= 112
    assert eval run_state["revision"] == 112
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.line.007'
    advance until eval run_state["revision"] >= 113
    assert eval run_state["revision"] == 113
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.line.008'
    advance until eval run_state["revision"] >= 114
    assert eval run_state["revision"] == 114
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.decision'
    pause .3
    click id 'p3.saeyan.showing.choice.record'
    assert eval run_state["revision"] == 115
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.choice.record.line.001'
    advance until eval run_state["revision"] >= 116
    assert eval run_state["revision"] == 116
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.choice.record.line.002'
    advance until eval run_state["revision"] >= 117
    assert eval run_state["revision"] == 117
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.choice.record.line.003'
    advance until eval run_state["revision"] >= 118
    assert eval run_state["revision"] == 118
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.choice.record.line.004'
    advance until eval run_state["revision"] >= 119
    assert eval run_state["revision"] == 119
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.after.001'
    advance until eval run_state["revision"] >= 120
    assert eval run_state["revision"] == 120
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.showing.after.002'
    advance until eval run_state["revision"] >= 122
    assert eval run_state["revision"] == 122
    assert screen 'agenda'
    $ qa_scroll_to('agenda_rest')
    pause 0.05
    click id 'agenda_rest'
    assert eval run_state["revision"] == 123
    assert screen 'agenda'
    $ qa_scroll_to('agenda_rest')
    pause 0.05
    click id 'agenda_rest'
    assert eval run_state["revision"] == 124
    assert screen 'night_summary'
    click id 'night_next'
    assert eval run_state["revision"] == 125
    assert screen 'calendar_card'
    click id 'calendar_begin'
    assert eval run_state["revision"] == 126
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.line.001'
    advance until eval run_state["revision"] >= 127
    assert eval run_state["revision"] == 127
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.line.002'
    advance until eval run_state["revision"] >= 128
    assert eval run_state["revision"] == 128
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.line.003'
    advance until eval run_state["revision"] >= 129
    assert eval run_state["revision"] == 129
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.line.004'
    advance until eval run_state["revision"] >= 130
    assert eval run_state["revision"] == 130
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.line.005'
    advance until eval run_state["revision"] >= 131
    assert eval run_state["revision"] == 131
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.line.006'
    advance until eval run_state["revision"] >= 132
    assert eval run_state["revision"] == 132
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.line.007'
    advance until eval run_state["revision"] >= 133
    assert eval run_state["revision"] == 133
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.line.008'
    advance until eval run_state["revision"] >= 134
    assert eval run_state["revision"] == 134
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.decision'
    pause .3
    click id 'p3.common.echo.choice.together'
    assert eval run_state["revision"] == 135
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.choice.together.line.001'
    advance until eval run_state["revision"] >= 136
    assert eval run_state["revision"] == 136
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.choice.together.line.002'
    advance until eval run_state["revision"] >= 137
    assert eval run_state["revision"] == 137
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.choice.together.line.003'
    advance until eval run_state["revision"] >= 138
    assert eval run_state["revision"] == 138
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.after.line.001'
    advance until eval run_state["revision"] >= 139
    assert eval run_state["revision"] == 139
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.echo.after.line.002'
    advance until eval run_state["revision"] >= 141
    assert eval run_state["revision"] == 141
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.line.001'
    advance until eval run_state["revision"] >= 142
    assert eval run_state["revision"] == 142
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.line.002'
    advance until eval run_state["revision"] >= 143
    assert eval run_state["revision"] == 143
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.line.003'
    advance until eval run_state["revision"] >= 144
    assert eval run_state["revision"] == 144
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.line.004'
    advance until eval run_state["revision"] >= 145
    assert eval run_state["revision"] == 145
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.line.005'
    advance until eval run_state["revision"] >= 146
    assert eval run_state["revision"] == 146
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.line.006'
    advance until eval run_state["revision"] >= 147
    assert eval run_state["revision"] == 147
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.line.007'
    advance until eval run_state["revision"] >= 148
    assert eval run_state["revision"] == 148
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.line.008'
    advance until eval run_state["revision"] >= 149
    assert eval run_state["revision"] == 149
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.decision'
    pause .3
    click id 'p3.saeyan.rain.choice.pause'
    assert eval run_state["revision"] == 150
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.choice.pause.line.001'
    advance until eval run_state["revision"] >= 151
    assert eval run_state["revision"] == 151
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.choice.pause.line.002'
    advance until eval run_state["revision"] >= 152
    assert eval run_state["revision"] == 152
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.choice.pause.line.003'
    advance until eval run_state["revision"] >= 153
    assert eval run_state["revision"] == 153
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.choice.pause.line.004'
    advance until eval run_state["revision"] >= 154
    assert eval run_state["revision"] == 154
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.after.001'
    advance until eval run_state["revision"] >= 155
    assert eval run_state["revision"] == 155
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.rain.after.002'
    advance until eval run_state["revision"] >= 157
    assert eval run_state["revision"] == 157
    assert screen 'agenda'
    $ qa_scroll_to('agenda_rest')
    pause 0.05
    click id 'agenda_rest'
    assert eval run_state["revision"] == 158
    assert screen 'agenda'
    $ qa_scroll_to('agenda_rest')
    pause 0.05
    click id 'agenda_rest'
    assert eval run_state["revision"] == 159
    assert screen 'night_summary'
    click id 'night_next'
    assert eval run_state["revision"] == 160
    assert screen 'calendar_card'
    click id 'calendar_begin'
    assert eval run_state["revision"] == 161
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.memory_review.line.001'
    advance until eval run_state["revision"] >= 162
    assert eval run_state["revision"] == 162
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.memory_review.line.002'
    advance until eval run_state["revision"] >= 163
    assert eval run_state["revision"] == 163
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.memory_review.line.003'
    advance until eval run_state["revision"] >= 164
    assert eval run_state["revision"] == 164
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.memory_review.line.004'
    advance until eval run_state["revision"] >= 165
    assert eval run_state["revision"] == 165
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.memory_review.line.006'
    advance until eval run_state["revision"] >= 166
    assert eval run_state["revision"] == 166
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.memory_review.line.007'
    advance until eval run_state["revision"] >= 167
    assert eval run_state["revision"] == 167
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.memory_review.line.008'
    advance until eval run_state["revision"] >= 168
    assert eval run_state["revision"] == 168
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.memory_review.decision'
    pause .3
    click id 'p3.common.memory_review.choice.together'
    assert eval run_state["revision"] == 169
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.memory_review.choice.together.line.001'
    advance until eval run_state["revision"] >= 170
    assert eval run_state["revision"] == 170
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.memory_review.choice.together.line.002'
    advance until eval run_state["revision"] >= 171
    assert eval run_state["revision"] == 171
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.memory_review.choice.together.line.003'
    advance until eval run_state["revision"] >= 172
    assert eval run_state["revision"] == 172
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.memory_review.after.line.001'
    advance until eval run_state["revision"] >= 174
    assert eval run_state["revision"] == 174
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.line.001'
    advance until eval run_state["revision"] >= 175
    assert eval run_state["revision"] == 175
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.line.002'
    advance until eval run_state["revision"] >= 176
    assert eval run_state["revision"] == 176
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.line.003'
    advance until eval run_state["revision"] >= 177
    assert eval run_state["revision"] == 177
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.line.004'
    advance until eval run_state["revision"] >= 178
    assert eval run_state["revision"] == 178
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.line.005'
    advance until eval run_state["revision"] >= 179
    assert eval run_state["revision"] == 179
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.line.006'
    advance until eval run_state["revision"] >= 180
    assert eval run_state["revision"] == 180
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.line.007'
    advance until eval run_state["revision"] >= 181
    assert eval run_state["revision"] == 181
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.line.008'
    advance until eval run_state["revision"] >= 182
    assert eval run_state["revision"] == 182
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.decision'
    pause .3
    click id 'p3.saeyan.summer.choice.quiet'
    assert eval run_state["revision"] == 183
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.choice.quiet.line.001'
    advance until eval run_state["revision"] >= 184
    assert eval run_state["revision"] == 184
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.choice.quiet.line.002'
    advance until eval run_state["revision"] >= 185
    assert eval run_state["revision"] == 185
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.choice.quiet.line.003'
    advance until eval run_state["revision"] >= 186
    assert eval run_state["revision"] == 186
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.choice.quiet.line.004'
    advance until eval run_state["revision"] >= 187
    assert eval run_state["revision"] == 187
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.choice.quiet.line.005'
    advance until eval run_state["revision"] >= 188
    assert eval run_state["revision"] == 188
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.after.001'
    advance until eval run_state["revision"] >= 189
    assert eval run_state["revision"] == 189
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.summer.after.002'
    advance until eval run_state["revision"] >= 191
    assert eval run_state["revision"] == 191
    assert screen 'agenda'
    $ qa_scroll_to('agenda_rest')
    pause 0.05
    click id 'agenda_rest'
    assert eval run_state["revision"] == 192
    assert screen 'agenda'
    $ qa_scroll_to('agenda_rest')
    pause 0.05
    click id 'agenda_rest'
    assert eval run_state["revision"] == 193
    assert screen 'night_summary'
    click id 'night_next'
    assert eval run_state["revision"] == 194
    assert screen 'calendar_card'
    click id 'calendar_begin'
    assert eval run_state["revision"] == 195
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.archive_context.line.001'
    advance until eval run_state["revision"] >= 196
    assert eval run_state["revision"] == 196
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.archive_context.line.003'
    advance until eval run_state["revision"] >= 197
    assert eval run_state["revision"] == 197
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.archive_context.line.005'
    advance until eval run_state["revision"] >= 198
    assert eval run_state["revision"] == 198
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.archive_context.line.006'
    advance until eval run_state["revision"] >= 199
    assert eval run_state["revision"] == 199
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.archive_context.line.007'
    advance until eval run_state["revision"] >= 200
    assert eval run_state["revision"] == 200
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.archive_context.line.008'
    advance until eval run_state["revision"] >= 201
    assert eval run_state["revision"] == 201
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.archive_context.line.009'
    advance until eval run_state["revision"] >= 202
    assert eval run_state["revision"] == 202
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.archive_context.decision'
    pause .3
    click id 'p3.common.archive_context.choice.together'
    assert eval run_state["revision"] == 203
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.archive_context.choice.together.line.001'
    advance until eval run_state["revision"] >= 204
    assert eval run_state["revision"] == 204
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.archive_context.choice.together.line.002'
    advance until eval run_state["revision"] >= 205
    assert eval run_state["revision"] == 205
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.archive_context.choice.together.line.003'
    advance until eval run_state["revision"] >= 206
    assert eval run_state["revision"] == 206
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.archive_context.after.line.001'
    advance until eval run_state["revision"] >= 208
    assert eval run_state["revision"] == 208
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.line.001'
    advance until eval run_state["revision"] >= 209
    assert eval run_state["revision"] == 209
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.line.present_contribution'
    advance until eval run_state["revision"] >= 210
    assert eval run_state["revision"] == 210
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.line.002'
    advance until eval run_state["revision"] >= 211
    assert eval run_state["revision"] == 211
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.line.004'
    advance until eval run_state["revision"] >= 212
    assert eval run_state["revision"] == 212
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.line.005'
    advance until eval run_state["revision"] >= 213
    assert eval run_state["revision"] == 213
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.line.006'
    advance until eval run_state["revision"] >= 214
    assert eval run_state["revision"] == 214
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.line.007'
    advance until eval run_state["revision"] >= 215
    assert eval run_state["revision"] == 215
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.line.008'
    advance until eval run_state["revision"] >= 216
    assert eval run_state["revision"] == 216
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.line.009'
    advance until eval run_state["revision"] >= 217
    assert eval run_state["revision"] == 217
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.decision'
    pause .3
    click id 'p3.saeyan.edit.choice.cut'
    assert eval run_state["revision"] == 218
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.choice.cut.line.001'
    advance until eval run_state["revision"] >= 219
    assert eval run_state["revision"] == 219
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.choice.cut.line.002'
    advance until eval run_state["revision"] >= 220
    assert eval run_state["revision"] == 220
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.choice.cut.line.003'
    advance until eval run_state["revision"] >= 221
    assert eval run_state["revision"] == 221
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.choice.cut.line.004'
    advance until eval run_state["revision"] >= 222
    assert eval run_state["revision"] == 222
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.after.001'
    advance until eval run_state["revision"] >= 223
    assert eval run_state["revision"] == 223
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.edit.after.002'
    advance until eval run_state["revision"] >= 225
    assert eval run_state["revision"] == 225
    assert screen 'agenda'
    $ qa_scroll_to('agenda_rest')
    pause 0.05
    click id 'agenda_rest'
    assert eval run_state["revision"] == 226
    assert screen 'agenda'
    $ qa_scroll_to('agenda_rest')
    pause 0.05
    click id 'agenda_rest'
    assert eval run_state["revision"] == 227
    assert screen 'night_summary'
    click id 'night_next'
    assert eval run_state["revision"] == 228
    assert screen 'calendar_card'
    click id 'calendar_begin'
    assert eval run_state["revision"] == 229
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.deadline.line.001'
    advance until eval run_state["revision"] >= 230
    assert eval run_state["revision"] == 230
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.deadline.line.002'
    advance until eval run_state["revision"] >= 231
    assert eval run_state["revision"] == 231
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.deadline.line.003'
    advance until eval run_state["revision"] >= 232
    assert eval run_state["revision"] == 232
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.deadline.line.004'
    advance until eval run_state["revision"] >= 233
    assert eval run_state["revision"] == 233
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.deadline.line.005'
    advance until eval run_state["revision"] >= 234
    assert eval run_state["revision"] == 234
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.deadline.line.006'
    advance until eval run_state["revision"] >= 235
    assert eval run_state["revision"] == 235
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.deadline.line.007'
    advance until eval run_state["revision"] >= 236
    assert eval run_state["revision"] == 236
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.deadline.line.008'
    advance until eval run_state["revision"] >= 237
    assert eval run_state["revision"] == 237
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.deadline.line.009'
    advance until eval run_state["revision"] >= 238
    assert eval run_state["revision"] == 238
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.deadline.line.010'
    advance until eval run_state["revision"] >= 239
    assert eval run_state["revision"] == 239
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.deadline.line.011'
    advance until eval run_state["revision"] >= 240
    assert eval run_state["revision"] == 240
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.deadline.line.012'
    advance until eval run_state["revision"] >= 242
    assert eval run_state["revision"] == 242
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.line.001'
    advance until eval run_state["revision"] >= 243
    assert eval run_state["revision"] == 243
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.line.002'
    advance until eval run_state["revision"] >= 244
    assert eval run_state["revision"] == 244
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.line.003'
    advance until eval run_state["revision"] >= 245
    assert eval run_state["revision"] == 245
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.line.004'
    advance until eval run_state["revision"] >= 246
    assert eval run_state["revision"] == 246
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.line.005'
    advance until eval run_state["revision"] >= 247
    assert eval run_state["revision"] == 247
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.line.006'
    advance until eval run_state["revision"] >= 248
    assert eval run_state["revision"] == 248
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.line.007'
    advance until eval run_state["revision"] >= 249
    assert eval run_state["revision"] == 249
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.line.008'
    advance until eval run_state["revision"] >= 250
    assert eval run_state["revision"] == 250
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.line.009'
    advance until eval run_state["revision"] >= 251
    assert eval run_state["revision"] == 251
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.decision'
    pause .3
    click id 'p3.saeyan.intent.choice.project'
    assert eval run_state["revision"] == 252
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.choice.project.line.001'
    advance until eval run_state["revision"] >= 253
    assert eval run_state["revision"] == 253
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.choice.project.line.002'
    advance until eval run_state["revision"] >= 254
    assert eval run_state["revision"] == 254
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.choice.project.line.003'
    advance until eval run_state["revision"] >= 255
    assert eval run_state["revision"] == 255
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.choice.project.line.004'
    advance until eval run_state["revision"] >= 256
    assert eval run_state["revision"] == 256
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.after.001'
    advance until eval run_state["revision"] >= 257
    assert eval run_state["revision"] == 257
    assert eval run_state["cursor"]["nodeID"] == 'p3.saeyan.intent.after.002'
    advance until eval run_state["revision"] >= 259
    assert eval run_state["revision"] == 259
    assert screen 'agenda'
    $ qa_scroll_to('agenda_rest')
    pause 0.05
    click id 'agenda_rest'
    assert eval run_state["revision"] == 260
    assert screen 'agenda'
    $ qa_scroll_to('agenda_rest')
    pause 0.05
    click id 'agenda_rest'
    assert eval run_state["revision"] == 261
    assert screen 'night_summary'
    click id 'night_next'
    assert eval run_state["revision"] == 262
    assert screen 'calendar_card'
    click id 'calendar_begin'
    assert eval run_state["revision"] == 263
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.exam.line.001'
    advance until eval run_state["revision"] >= 264
    assert eval run_state["revision"] == 264
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.exam.line.002'
    advance until eval run_state["revision"] >= 265
    assert eval run_state["revision"] == 265
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.exam.line.003'
    advance until eval run_state["revision"] >= 266
    assert eval run_state["revision"] == 266
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.exam.line.004'
    advance until eval run_state["revision"] >= 267
    assert eval run_state["revision"] == 267
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.exam.line.005'
    advance until eval run_state["revision"] >= 268
    assert eval run_state["revision"] == 268
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.exam.line.006'
    advance until eval run_state["revision"] >= 269
    assert eval run_state["revision"] == 269
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.exam.line.007'
    advance until eval run_state["revision"] >= 270
    assert eval run_state["revision"] == 270
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.exam.line.008'
    advance until eval run_state["revision"] >= 271
    assert eval run_state["revision"] == 271
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.exam.line.009'
    advance until eval run_state["revision"] >= 273
    assert eval run_state["revision"] == 273
    assert screen 'route_candidates'
    $ qa_checkpoint("candidate-before")
    click id "detail_cast.01"
    assert screen "candidate_details"
    click id "candidate_cancel"
    assert eval qa_same("candidate-before")
    screenshot 'p3_native_early_close-gate.png'
    click id 'decline_route'
    assert eval run_state["revision"] == 274
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.ending.early_close.line.001'
    advance until eval run_state["revision"] >= 275
    assert eval run_state["revision"] == 275
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.ending.early_close.line.004'
    advance until eval run_state["revision"] >= 276
    assert eval run_state["revision"] == 276
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.ending.early_close.line.005'
    advance until eval run_state["revision"] >= 277
    assert eval run_state["revision"] == 277
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.ending.early_close.line.006'
    advance until eval run_state["revision"] >= 278
    assert eval run_state["revision"] == 278
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.ending.early_close.line.007'
    advance until eval run_state["revision"] >= 279
    assert eval run_state["revision"] == 279
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.ending.early_close.line.008'
    advance until eval run_state["revision"] >= 280
    assert eval run_state["revision"] == 280
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.ending.early_close.line.009'
    advance until eval run_state["revision"] >= 281
    assert eval run_state["revision"] == 281
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.ending.early_close.line.010'
    advance until eval run_state["revision"] >= 282
    assert eval run_state["revision"] == 282
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.ending.early_close.line.011'
    advance until eval run_state["revision"] >= 283
    assert eval run_state["revision"] == 283
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.ending.early_close.line.012'
    advance until eval run_state["revision"] >= 284
    assert eval run_state["revision"] == 284
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.ending.early_close.line.013'
    advance until eval run_state["revision"] >= 285
    assert eval run_state["revision"] == 285
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.ending.early_close.line.014'
    advance until eval run_state["revision"] >= 286
    assert eval run_state["revision"] == 286
    assert eval run_state["cursor"]["nodeID"] == 'p3.common.ending.early_close.line.015'
    advance until eval run_state["revision"] >= 288
    assert eval run_state["revision"] == 288
    assert screen 'ending_result'
    $ qa_verify_trace([{'kind': 'begin', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.common.prologue.choice.together'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'rest', 'itemID': None}, {'kind': 'rest', 'itemID': None}, {'kind': 'next_day', 'itemID': None}, {'kind': 'begin', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.meet.choice.later'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'rest', 'itemID': None}, {'kind': 'rest', 'itemID': None}, {'kind': 'next_day', 'itemID': None}, {'kind': 'begin', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.project.choice.one'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'rest', 'itemID': None}, {'kind': 'rest', 'itemID': None}, {'kind': 'next_day', 'itemID': None}, {'kind': 'begin', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.overbook.choice.cover'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'rest', 'itemID': None}, {'kind': 'rest', 'itemID': None}, {'kind': 'next_day', 'itemID': None}, {'kind': 'begin', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.showing.choice.record'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'rest', 'itemID': None}, {'kind': 'rest', 'itemID': None}, {'kind': 'next_day', 'itemID': None}, {'kind': 'begin', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.common.echo.choice.together'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.rain.choice.pause'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'rest', 'itemID': None}, {'kind': 'rest', 'itemID': None}, {'kind': 'next_day', 'itemID': None}, {'kind': 'begin', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.common.memory_review.choice.together'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.summer.choice.quiet'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'rest', 'itemID': None}, {'kind': 'rest', 'itemID': None}, {'kind': 'next_day', 'itemID': None}, {'kind': 'begin', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.common.archive_context.choice.together'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.edit.choice.cut'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'rest', 'itemID': None}, {'kind': 'rest', 'itemID': None}, {'kind': 'next_day', 'itemID': None}, {'kind': 'begin', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'choose', 'itemID': 'p3.saeyan.intent.choice.project'}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'rest', 'itemID': None}, {'kind': 'rest', 'itemID': None}, {'kind': 'next_day', 'itemID': None}, {'kind': 'begin', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'decline', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}, {'kind': 'advance', 'itemID': None}],'p3_native_early_close')
    screenshot 'p3_native_early_close-result.png'

testcase p3_load_choice_before:
    run Function(load_native, 'qa-choice_before')
    assert eval qa_same('choice_before')
    screenshot 'load-choice_before.png'
    $ qa_prepare_first('choice_before',{'kind': 'choose', 'itemID': 'p3.saeyan.meet.choice.lake'})
    pause .3
    click id 'p3.saeyan.meet.choice.lake'
    $ qa_verify_first('choice_before')
    screenshot 'first-choice_before.png'

testcase p3_load_choice_after:
    run Function(load_native, 'qa-choice_after')
    assert eval qa_same('choice_after')
    screenshot 'load-choice_after.png'
    $ qa_prepare_first('choice_after',{'kind': 'advance', 'itemID': None})
    advance until eval run_state["revision"] >= 76
    $ qa_verify_first('choice_after')
    screenshot 'first-choice_after.png'

testcase p3_load_prelock:
    run Function(load_native, 'qa-prelock')
    assert eval qa_same('prelock')
    screenshot 'load-prelock.png'
    $ qa_prepare_first('prelock',{'kind': 'lock_route', 'itemID': 'route.01', 'boundaryID': 'p3.boundary.exam.completed', 'gameCastID': 'cast.01'})
    click id 'lock_cast.01'
    $ qa_verify_first('prelock')
    screenshot 'first-prelock.png'

testcase p3_load_postlock:
    run Function(load_native, 'qa-postlock')
    assert eval qa_same('postlock')
    screenshot 'load-postlock.png'
    $ qa_prepare_first('postlock',{'kind': 'advance', 'itemID': None})
    advance until eval run_state["revision"] >= 501
    $ qa_verify_first('postlock')
    screenshot 'first-postlock.png'

testcase p3_load_intruder:
    run Function(load_native, 'qa-intruder')
    assert eval qa_same('intruder')
    screenshot 'load-intruder.png'
    $ qa_prepare_first('intruder',{'kind': 'advance', 'itemID': None})
    advance until eval run_state["revision"] >= 523
    $ qa_verify_first('intruder')
    screenshot 'first-intruder.png'

testcase p3_load_repair_before:
    run Function(load_native, 'qa-repair_before')
    assert eval qa_same('repair_before')
    screenshot 'load-repair_before.png'
    $ qa_prepare_first('repair_before',{'kind': 'choose', 'itemID': 'p3.saeyan.repair.choice.one_task'})
    pause .3
    click id 'p3.saeyan.repair.choice.one_task'
    $ qa_verify_first('repair_before')
    screenshot 'first-repair_before.png'

testcase p3_load_repair_after:
    run Function(load_native, 'qa-repair_after')
    assert eval qa_same('repair_after')
    screenshot 'load-repair_after.png'
    $ qa_prepare_first('repair_after',{'kind': 'rest', 'itemID': None})
    $ qa_scroll_to('agenda_rest')
    pause 0.05
    click id 'agenda_rest'
    $ qa_verify_first('repair_after')
    screenshot 'first-repair_after.png'

testcase p3_load_last_activity:
    run Function(load_native, 'qa-last_activity')
    assert eval qa_same('last_activity')
    screenshot 'load-last_activity.png'
    $ qa_prepare_first('last_activity',{'kind': 'rest', 'itemID': None})
    $ qa_scroll_to('agenda_rest')
    pause 0.05
    click id 'agenda_rest'
    $ qa_verify_first('last_activity')
    screenshot 'first-last_activity.png'

testcase p3_load_prefinale:
    run Function(load_native, 'qa-prefinale')
    assert eval qa_same('prefinale')
    screenshot 'load-prefinale.png'
    $ qa_prepare_first('prefinale',{'kind': 'choose', 'itemID': 'p3.saeyan.finale.choice.identify'})
    pause .3
    click id 'p3.saeyan.finale.choice.identify'
    $ qa_verify_first('prefinale')
    screenshot 'first-prefinale.png'

testcase p3_load_result:
    run Function(load_native, 'qa-result')
    assert eval qa_same('result')
    screenshot 'load-result.png'
    run ShowMenu("gallery")
    assert screen "gallery"
    assert eval qa_same('result')
    $ qa_write('report-load-result', {"status":"PASS","point":'result',"firstInput":"gallery-open","stateUnchanged":True})
    click id "menu_return"
    assert screen "ending_result"
    assert eval qa_same("result")
    run MainMenu(confirm=False)

testcase p3_native_hidden:
    run Function(load_native,'qa-prefinale')
    assert eval qa_same('prefinale')
    pause .3
    click id 'p3.saeyan.finale.choice.unresolved'
    advance until screen "ending_result"
    assert eval run_state["ending"]["endingID"] == 'draft.route.01.hidden'
    $ qa_write('report-native-hidden', {"status":"PASS","ending":run_state["ending"],"legalNativeSaveBranch":True,"revision":run_state["revision"]})
    screenshot 'hidden-result.png'

testcase p3_native_decline:
    run Function(load_native,'qa-prelock')
    assert eval qa_same('prelock')
    pause .3
    click id 'decline_route'
    advance until screen "ending_result"
    assert eval run_state["ending"]["endingID"] == 'draft.common.early_close'
    $ qa_write('report-native-decline', {"status":"PASS","ending":run_state["ending"],"legalNativeSaveBranch":True,"revision":run_state["revision"]})
    screenshot 'decline-result.png'

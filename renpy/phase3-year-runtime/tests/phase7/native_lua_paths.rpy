# Generated legal native UI traces for the four Lua encounters on three dates.

testcase p7_native_lua_try:
    click id 'route_selector'
    click id 'route_select_dev_lua'
    click id 'setup_advanced'
    click id 'setup_qa.initial.0'
    $ renpy.get_widget('player_setup', 'setup_options_scroll').yadjustment.change(500)
    pause 0.1
    click id 'setup_comparison_gt'
    click id 'setup_begin'
    assert screen 'calendar_card'
    screenshot 'p7-lua-try-date-0.png'
    click id 'calendar_begin'
    assert eval run_state['revision'] == 1
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.arrival.module.remember_private'
    screenshot 'p7-lua-try-callback-2.png'
    advance until eval run_state['revision'] > 1
    assert eval run_state['revision'] == 2
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.arrival.module.open'
    advance until eval run_state['revision'] > 2
    assert eval run_state['revision'] == 3
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.arrival.module.invite'
    pause .3
    screenshot 'p7-lua-try-choice-4.png'
    click id 'p7.lua.arrival.module.try_now'
    assert eval run_state['revision'] == 4
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.arrival.module.reflect'
    advance until eval run_state['revision'] > 4
    assert eval run_state['revision'] == 5
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.arrival.module.join'
    advance until eval run_state['revision'] > 5
    assert eval run_state['revision'] == 6
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.arrival.module.callback_now'
    advance until eval run_state['revision'] > 6
    assert eval run_state['revision'] == 7
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.arrival.module.close'
    $ p7_checkpoint('lua-try-mid')
    $ assert save_native('qa-lua-try-mid', quiet=True)
    $ load_native('qa-lua-try-mid')
    pause .3
    assert eval p7_same('lua-try-mid')
    advance until eval run_state['revision'] > 7
    assert eval run_state['revision'] == 9
    click id 'night_next'
    assert eval run_state['revision'] == 10
    assert screen 'calendar_card'
    screenshot 'p7-lua-try-date-1.png'
    click id 'calendar_begin'
    assert eval run_state['revision'] == 11
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reunion.module.remember_shared'
    screenshot 'p7-lua-try-callback-12.png'
    advance until eval run_state['revision'] > 11
    assert eval run_state['revision'] == 12
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reunion.module.open'
    advance until eval run_state['revision'] > 12
    assert eval run_state['revision'] == 13
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reunion.module.invite'
    pause .3
    screenshot 'p7-lua-try-choice-14.png'
    click id 'p7.lua.reunion.module.try_now'
    assert eval run_state['revision'] == 14
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reunion.module.reflect'
    advance until eval run_state['revision'] > 14
    assert eval run_state['revision'] == 15
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reunion.module.join'
    advance until eval run_state['revision'] > 15
    assert eval run_state['revision'] == 16
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reunion.module.callback_now'
    advance until eval run_state['revision'] > 16
    assert eval run_state['revision'] == 17
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reunion.module.close'
    advance until eval run_state['revision'] > 17
    assert eval run_state['revision'] == 19
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.boundary.module.remember_shared'
    screenshot 'p7-lua-try-callback-20.png'
    advance until eval run_state['revision'] > 19
    assert eval run_state['revision'] == 20
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.boundary.module.open'
    advance until eval run_state['revision'] > 20
    assert eval run_state['revision'] == 21
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.boundary.module.invite'
    pause .3
    screenshot 'p7-lua-try-choice-22.png'
    click id 'p7.lua.boundary.module.try_now'
    assert eval run_state['revision'] == 22
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.boundary.module.reflect'
    advance until eval run_state['revision'] > 22
    assert eval run_state['revision'] == 23
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.boundary.module.join'
    advance until eval run_state['revision'] > 23
    assert eval run_state['revision'] == 24
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.boundary.module.callback_now'
    advance until eval run_state['revision'] > 24
    assert eval run_state['revision'] == 25
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.boundary.module.close'
    advance until eval run_state['revision'] > 25
    assert eval run_state['revision'] == 27
    click id 'night_next'
    assert eval run_state['revision'] == 28
    assert screen 'calendar_card'
    screenshot 'p7-lua-try-date-2.png'
    click id 'calendar_begin'
    assert eval run_state['revision'] == 29
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reading.module.remember_shared'
    screenshot 'p7-lua-try-callback-30.png'
    advance until eval run_state['revision'] > 29
    assert eval run_state['revision'] == 30
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reading.module.open'
    advance until eval run_state['revision'] > 30
    assert eval run_state['revision'] == 31
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reading.module.invite'
    pause .3
    screenshot 'p7-lua-try-choice-32.png'
    click id 'p7.lua.reading.module.try_now'
    assert eval run_state['revision'] == 32
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reading.module.reflect'
    advance until eval run_state['revision'] > 32
    assert eval run_state['revision'] == 33
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reading.module.join'
    advance until eval run_state['revision'] > 33
    assert eval run_state['revision'] == 34
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reading.module.callback_now'
    advance until eval run_state['revision'] > 34
    assert eval run_state['revision'] == 35
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reading.module.close'
    advance until eval run_state['revision'] > 35
    assert eval run_state['revision'] == 37
    assert screen 'dev_lua_slice_complete'
    assert eval run_state['ending'] is None and not run_state['endingSeen']
    assert eval run_state['completedEvents'] == ['p7.lua.arrival', 'p7.lua.reunion', 'p7.lua.boundary', 'p7.lua.reading']
    assert eval run_state['relationships']['cast.04']['affection'] == 0
    assert eval persistent.year_profile == p3_ui_state.data['lua-try-mid.profile']
    screenshot 'p7-lua-try-completed.png'
    $ p3_ui_write('p7-lua-try', {'status':'PASS','actualState':run_state,'legalUICommands':37})

testcase p7_native_lua_wait:
    click id 'route_selector'
    click id 'route_select_dev_lua'
    click id 'setup_advanced'
    click id 'setup_qa.initial.0'
    $ renpy.get_widget('player_setup', 'setup_options_scroll').yadjustment.change(500)
    pause 0.1
    click id 'setup_comparison_gt'
    click id 'setup_begin'
    assert screen 'calendar_card'
    screenshot 'p7-lua-wait-date-0.png'
    click id 'calendar_begin'
    assert eval run_state['revision'] == 1
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.arrival.module.remember_private'
    screenshot 'p7-lua-wait-callback-2.png'
    advance until eval run_state['revision'] > 1
    assert eval run_state['revision'] == 2
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.arrival.module.open'
    advance until eval run_state['revision'] > 2
    assert eval run_state['revision'] == 3
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.arrival.module.invite'
    pause .3
    screenshot 'p7-lua-wait-choice-4.png'
    click id 'p7.lua.arrival.module.wait_first'
    assert eval run_state['revision'] == 4
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.arrival.module.pause'
    advance until eval run_state['revision'] > 4
    assert eval run_state['revision'] == 5
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.arrival.module.join'
    advance until eval run_state['revision'] > 5
    assert eval run_state['revision'] == 6
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.arrival.module.callback_wait'
    advance until eval run_state['revision'] > 6
    assert eval run_state['revision'] == 7
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.arrival.module.close'
    $ p7_checkpoint('lua-wait-mid')
    $ assert save_native('qa-lua-wait-mid', quiet=True)
    $ load_native('qa-lua-wait-mid')
    pause .3
    assert eval p7_same('lua-wait-mid')
    advance until eval run_state['revision'] > 7
    assert eval run_state['revision'] == 9
    click id 'night_next'
    assert eval run_state['revision'] == 10
    assert screen 'calendar_card'
    screenshot 'p7-lua-wait-date-1.png'
    click id 'calendar_begin'
    assert eval run_state['revision'] == 11
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reunion.module.remember_private'
    screenshot 'p7-lua-wait-callback-12.png'
    advance until eval run_state['revision'] > 11
    assert eval run_state['revision'] == 12
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reunion.module.open'
    advance until eval run_state['revision'] > 12
    assert eval run_state['revision'] == 13
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reunion.module.invite'
    pause .3
    screenshot 'p7-lua-wait-choice-14.png'
    click id 'p7.lua.reunion.module.wait_first'
    assert eval run_state['revision'] == 14
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reunion.module.pause'
    advance until eval run_state['revision'] > 14
    assert eval run_state['revision'] == 15
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reunion.module.join'
    advance until eval run_state['revision'] > 15
    assert eval run_state['revision'] == 16
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reunion.module.callback_wait'
    advance until eval run_state['revision'] > 16
    assert eval run_state['revision'] == 17
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reunion.module.close'
    advance until eval run_state['revision'] > 17
    assert eval run_state['revision'] == 19
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.boundary.module.remember_private'
    screenshot 'p7-lua-wait-callback-20.png'
    advance until eval run_state['revision'] > 19
    assert eval run_state['revision'] == 20
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.boundary.module.open'
    advance until eval run_state['revision'] > 20
    assert eval run_state['revision'] == 21
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.boundary.module.invite'
    pause .3
    screenshot 'p7-lua-wait-choice-22.png'
    click id 'p7.lua.boundary.module.wait_first'
    assert eval run_state['revision'] == 22
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.boundary.module.pause'
    advance until eval run_state['revision'] > 22
    assert eval run_state['revision'] == 23
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.boundary.module.join'
    advance until eval run_state['revision'] > 23
    assert eval run_state['revision'] == 24
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.boundary.module.callback_wait'
    advance until eval run_state['revision'] > 24
    assert eval run_state['revision'] == 25
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.boundary.module.close'
    advance until eval run_state['revision'] > 25
    assert eval run_state['revision'] == 27
    click id 'night_next'
    assert eval run_state['revision'] == 28
    assert screen 'calendar_card'
    screenshot 'p7-lua-wait-date-2.png'
    click id 'calendar_begin'
    assert eval run_state['revision'] == 29
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reading.module.remember_private'
    screenshot 'p7-lua-wait-callback-30.png'
    advance until eval run_state['revision'] > 29
    assert eval run_state['revision'] == 30
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reading.module.open'
    advance until eval run_state['revision'] > 30
    assert eval run_state['revision'] == 31
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reading.module.invite'
    pause .3
    screenshot 'p7-lua-wait-choice-32.png'
    click id 'p7.lua.reading.module.wait_first'
    assert eval run_state['revision'] == 32
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reading.module.pause'
    advance until eval run_state['revision'] > 32
    assert eval run_state['revision'] == 33
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reading.module.join'
    advance until eval run_state['revision'] > 33
    assert eval run_state['revision'] == 34
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reading.module.callback_wait'
    advance until eval run_state['revision'] > 34
    assert eval run_state['revision'] == 35
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reading.module.close'
    advance until eval run_state['revision'] > 35
    assert eval run_state['revision'] == 37
    assert screen 'dev_lua_slice_complete'
    assert eval run_state['ending'] is None and not run_state['endingSeen']
    assert eval run_state['completedEvents'] == ['p7.lua.arrival', 'p7.lua.reunion', 'p7.lua.boundary', 'p7.lua.reading']
    assert eval run_state['relationships']['cast.04']['affection'] == 20
    assert eval persistent.year_profile == p3_ui_state.data['lua-wait-mid.profile']
    screenshot 'p7-lua-wait-completed.png'
    $ p3_ui_write('p7-lua-wait', {'status':'PASS','actualState':run_state,'legalUICommands':37})

testcase p7_native_lua_approved:
    click id 'route_selector'
    click id 'route_select_dev_lua'
    assert eval setup_profile_id == 'approved.mbti' and setup_comparison == 'gte'
    click id 'setup_begin'
    assert eval run_state['initialStateProfile'] == 'approved.mbti.ENTJ'
    assert screen 'calendar_card'
    screenshot 'p7-lua-approved-date-0.png'
    click id 'calendar_begin'
    assert eval run_state['revision'] == 1
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.arrival.module.remember_private'
    screenshot 'p7-lua-approved-callback-2.png'
    advance until eval run_state['revision'] > 1
    assert eval run_state['revision'] == 2
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.arrival.module.open'
    advance until eval run_state['revision'] > 2
    assert eval run_state['revision'] == 3
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.arrival.module.invite'
    pause .3
    screenshot 'p7-lua-approved-choice-4.png'
    click id 'p7.lua.arrival.module.try_now'
    assert eval run_state['revision'] == 4
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.arrival.module.reflect'
    advance until eval run_state['revision'] > 4
    assert eval run_state['revision'] == 5
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.arrival.module.join'
    advance until eval run_state['revision'] > 5
    assert eval run_state['revision'] == 6
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.arrival.module.callback_now'
    advance until eval run_state['revision'] > 6
    assert eval run_state['revision'] == 7
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.arrival.module.close'
    $ p7_checkpoint('lua-approved-mid')
    $ assert save_native('qa-lua-approved-mid', quiet=True)
    $ load_native('qa-lua-approved-mid')
    pause .3
    assert eval p7_same('lua-approved-mid')
    advance until eval run_state['revision'] > 7
    assert eval run_state['revision'] == 9
    click id 'night_next'
    assert eval run_state['revision'] == 10
    assert screen 'calendar_card'
    screenshot 'p7-lua-approved-date-1.png'
    click id 'calendar_begin'
    assert eval run_state['revision'] == 11
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reunion.module.remember_shared'
    screenshot 'p7-lua-approved-callback-12.png'
    advance until eval run_state['revision'] > 11
    assert eval run_state['revision'] == 12
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reunion.module.open'
    advance until eval run_state['revision'] > 12
    assert eval run_state['revision'] == 13
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reunion.module.invite'
    pause .3
    screenshot 'p7-lua-approved-choice-14.png'
    click id 'p7.lua.reunion.module.try_now'
    assert eval run_state['revision'] == 14
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reunion.module.reflect'
    advance until eval run_state['revision'] > 14
    assert eval run_state['revision'] == 15
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reunion.module.join'
    advance until eval run_state['revision'] > 15
    assert eval run_state['revision'] == 16
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reunion.module.callback_now'
    advance until eval run_state['revision'] > 16
    assert eval run_state['revision'] == 17
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reunion.module.close'
    advance until eval run_state['revision'] > 17
    assert eval run_state['revision'] == 19
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.boundary.module.remember_shared'
    screenshot 'p7-lua-approved-callback-20.png'
    advance until eval run_state['revision'] > 19
    assert eval run_state['revision'] == 20
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.boundary.module.open'
    advance until eval run_state['revision'] > 20
    assert eval run_state['revision'] == 21
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.boundary.module.invite'
    pause .3
    screenshot 'p7-lua-approved-choice-22.png'
    click id 'p7.lua.boundary.module.try_now'
    assert eval run_state['revision'] == 22
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.boundary.module.reflect'
    advance until eval run_state['revision'] > 22
    assert eval run_state['revision'] == 23
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.boundary.module.join'
    advance until eval run_state['revision'] > 23
    assert eval run_state['revision'] == 24
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.boundary.module.callback_now'
    advance until eval run_state['revision'] > 24
    assert eval run_state['revision'] == 25
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.boundary.module.close'
    advance until eval run_state['revision'] > 25
    assert eval run_state['revision'] == 27
    click id 'night_next'
    assert eval run_state['revision'] == 28
    assert screen 'calendar_card'
    screenshot 'p7-lua-approved-date-2.png'
    click id 'calendar_begin'
    assert eval run_state['revision'] == 29
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reading.module.remember_shared'
    screenshot 'p7-lua-approved-callback-30.png'
    advance until eval run_state['revision'] > 29
    assert eval run_state['revision'] == 30
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reading.module.open'
    advance until eval run_state['revision'] > 30
    assert eval run_state['revision'] == 31
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reading.module.invite'
    pause .3
    screenshot 'p7-lua-approved-choice-32.png'
    click id 'p7.lua.reading.module.try_now'
    assert eval run_state['revision'] == 32
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reading.module.reflect'
    advance until eval run_state['revision'] > 32
    assert eval run_state['revision'] == 33
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reading.module.join'
    advance until eval run_state['revision'] > 33
    assert eval run_state['revision'] == 34
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reading.module.callback_now'
    advance until eval run_state['revision'] > 34
    assert eval run_state['revision'] == 35
    assert eval run_state['cursor']['nodeID'] == 'p7.lua.reading.module.close'
    advance until eval run_state['revision'] > 35
    assert eval run_state['revision'] == 37
    assert screen 'dev_lua_slice_complete'
    assert eval run_state['ending'] is None and not run_state['endingSeen']
    assert eval run_state['completedEvents'] == ['p7.lua.arrival', 'p7.lua.reunion', 'p7.lua.boundary', 'p7.lua.reading']
    assert eval run_state['relationships']['cast.04']['affection'] == catalog['raw']['initialProfiles']['approved.mbti.ENTJ']['affection']['cast.04']
    assert eval persistent.year_profile == p3_ui_state.data['lua-approved-mid.profile']
    screenshot 'p7-lua-approved-completed.png'
    $ p3_ui_write('p7-lua-approved', {'status':'PASS','actualState':run_state,'legalUICommands':37})


testcase p8_native_setup_help:
    click id 'start_game'
    assert screen 'player_setup'
    assert eval setup_profile_id == 'approved.mbti' and setup_comparison == 'gte'
    assert eval renpy.get_widget('player_setup', 'setup_qa.initial.0') is None
    screenshot 'p8-normal-setup.png'
    click id 'setup_help'
    assert screen 'reading_help'
    screenshot 'p8-reading-help.png'
    click id 'reading_help_close'
    assert screen 'player_setup'
    click id 'setup_advanced'
    assert eval renpy.get_widget('player_setup', 'setup_qa.initial.0') is not None
    screenshot 'p8-advanced-setup.png'
    click id 'setup_qa.initial.0'
    $ renpy.get_widget('player_setup', 'setup_options_scroll').yadjustment.change(500)
    pause 0.1
    click id 'setup_comparison_gt'
    $ renpy.get_widget('player_setup', 'setup_options_scroll').yadjustment.change(0)
    pause 0.1
    click id 'setup_advanced'
    assert eval setup_profile_id == 'qa.initial.0' and setup_comparison == 'gt'
    click id 'setup_restore_defaults'
    assert eval setup_profile_id == 'approved.mbti' and setup_comparison == 'gte'
    click id 'setup_begin'
    assert screen 'calendar_card'
    assert eval run_state['initialStateProfile'].startswith('approved.mbti.') and run_state['candidateComparison'] == 'gte'

testcase p8_native_preview_purity:
    click id 'start_game'
    click id 'setup_begin'
    click id 'calendar_begin'
    assert screen 'say'
    $ p3_ui_checkpoint('p8-preview')
    $ p3_ui_state.data['p8-read'] = list(persistent.year_read_line_ids)
    click id 'scene_menu'
    click id 'pause_help'
    click id 'reading_help_close'
    assert eval p3_ui_same('p8-preview')
    click id 'pause_preferences'
    assert screen 'preferences'
    $ persistent.text_size = 36
    $ preferences.text_cps = 20
    $ preferences.afm_time = 15
    $ renpy.restart_interaction()
    pause 0.1
    assert eval reading_speed_caption() == '초당 20자'
    assert eval '4.5초' in reading_wait_caption()
    screenshot 'p8-reading-settings.png'
    click id 'reading_preview_open'
    assert screen 'reading_preview'
    pause 2.0
    assert eval renpy.render(renpy.get_widget('reading_preview', 'reading_preview_text'), 900, 500, 3, 3).get_size()[0] <= 900
    screenshot 'p8-speed-preview.png'
    click id 'reading_preview_close'
    assert screen 'preferences'
    assert eval p3_ui_same('p8-preview')
    assert eval persistent.year_read_line_ids == p3_ui_state.data['p8-read']
    $ preferences.text_cps = 0
    assert eval reading_speed_caption() == '한 번에 표시'
    click id 'reading_preview_open'
    pause 0.2
    click id 'reading_preview_close'
    click id 'menu_return'
    assert screen 'say'
    assert eval p3_ui_same('p8-preview')


testcase p8_native_history_latest:
    click id 'route_selector'
    click id 'route_select_dev_lua'
    click id 'setup_begin'
    click id 'calendar_begin'
    advance until screen 'route_choice'
    pause .3
    click id 'p7.lua.arrival.module.try_now'
    advance until eval run_state['revision'] == 7
    $ p3_ui_checkpoint('p8-history')
    $ p3_ui_state.data['p8-history-read'] = list(persistent.year_read_line_ids)
    click id 'scene_history'
    assert screen 'history'
    pause .3
    assert eval renpy.get_widget('history', 'history_scroll').yadjustment.range > 0
    assert eval abs(renpy.get_widget('history', 'history_scroll').yadjustment.value - renpy.get_widget('history', 'history_scroll').yadjustment.range) < 1
    screenshot 'p8-history-latest.png'
    $ renpy.get_widget('history', 'history_scroll').yadjustment.change(250)
    pause .1
    screenshot 'p8-history-choice-marker.png'
    $ renpy.get_widget('history', 'history_scroll').yadjustment.change(0)
    pause .1
    click id 'history_latest'
    assert eval abs(renpy.get_widget('history', 'history_scroll').yadjustment.value - renpy.get_widget('history', 'history_scroll').yadjustment.range) < 1
    click id 'menu_return'
    assert screen 'say'
    assert eval p3_ui_same('p8-history')
    assert eval persistent.year_read_line_ids == p3_ui_state.data['p8-history-read']
    click id 'scene_history'
    pause .2
    assert eval abs(renpy.get_widget('history', 'history_scroll').yadjustment.value - renpy.get_widget('history', 'history_scroll').yadjustment.range) < 1
    click id 'menu_return'
    assert eval p3_ui_same('p8-history')

testcase p8_native_lua_auto_restore:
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

    $ p7_checkpoint('p8-lua-complete')
    assert eval slot_status('auto-lua-complete') == 'ready'
    assert eval reading_save_timestamp('auto-lua-complete') != ''
    click id 'lua_complete_routes'
    click id 'route_select_saeyan'
    click id 'setup_begin'
    click id 'calendar_begin'
    $ p7_checkpoint('p8-saeyan-before-load')
    click id 'scene_load'
    click id 'slots_auto'
    pause .2
    screenshot 'p8-automatic-saves.png'
    click id 'load_auto-lua-complete'
    assert screen 'confirm'
    click id 'confirm_no'
    assert eval p7_same('p8-saeyan-before-load')
    click id 'load_auto-lua-complete'
    click id 'confirm_yes'
    pause .3
    assert screen 'dev_lua_slice_complete'
    assert eval active_route_key == 'lua' and p7_same('p8-lua-complete')

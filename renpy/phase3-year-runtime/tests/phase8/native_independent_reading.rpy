# Independent choice-boundary purity proof. Test instrumentation never ships.
testcase p8_independent_choice_menu_purity:
    click id 'route_selector'
    click id 'route_select_dev_lua'
    click id 'setup_begin'
    click id 'calendar_begin'
    advance until screen 'route_choice'
    pause .4
    $ p3_ui_checkpoint('independent-choice')
    $ p3_ui_state.data['independent-read'] = list(persistent.year_read_line_ids)
    click id 'scene_menu'
    click id 'pause_help'
    pause .2
    click id 'reading_help_close'
    click id 'pause_preferences'
    $ preferences.text_cps = 0
    $ persistent.text_size = 36
    click id 'reading_preview_open'
    pause .3
    assert eval renpy.render(renpy.get_widget('reading_preview', 'reading_preview_text'), 900, 500, 3, 3).get_size()[0] <= 900
    click id 'reading_preview_close'
    click id 'menu_return'
    assert screen 'route_choice'
    assert eval p3_ui_same('independent-choice')
    assert eval persistent.year_read_line_ids == p3_ui_state.data['independent-read']
    click id 'scene_history'
    pause .2
    click id 'history_latest'
    click id 'menu_return'
    assert screen 'route_choice'
    assert eval p3_ui_same('independent-choice')
    assert eval persistent.year_read_line_ids == p3_ui_state.data['independent-read']
    pause .3
    click id 'p7.lua.arrival.module.try_now'
    assert eval run_state['revision'] == p3_ui_state.data['independent-choice']['revision'] + 1
    $ p3_ui_write('independent-choice-purity', {'status':'PASS','runProfileReadFlagsUnchangedByMenus':True,'chosenOnceAfterReturn':True})

# Phase7 isolated native route selector tests. No canonical story state injection.
init 140 python:
    def p7_checkpoint(name):
        p3_ui_state.data[name] = copy.deepcopy(run_state)
        p3_ui_state.data[name + '.route'] = active_route_key
        p3_ui_state.data[name + '.profile'] = copy.deepcopy(persistent.year_profile)
    def p7_same(name):
        p3_ui_write('p7-load-check-' + name, {'route': active_route_key, 'expectedRoute': p3_ui_state.data[name + '.route'], 'loadError': load_validation_error, 'actual': run_state, 'expected': p3_ui_state.data[name], 'catalogHash': catalog['structureFingerprint']})
        return run_state == p3_ui_state.data[name] and active_route_key == p3_ui_state.data[name + '.route'] and persistent.year_profile == p3_ui_state.data[name + '.profile']

testcase p7_native_route_selector:
    click id 'route_selector'
    assert screen 'narrative_route_selector'
    screenshot 'p7-two-route-selector.png'
    click id 'route_select_dev_lua'
    assert screen 'player_setup'
    assert eval active_route_key == 'lua'
    assert eval 'actor.lua' in ACTOR_MANIFESTS
    screenshot 'p7-lua-setup.png'
    click id 'setup_begin'
    assert screen 'calendar_card'
    screenshot 'p7-lua-first-date.png'
    $ p7_checkpoint('lua-start')
    $ assert save_native('qa-lua-start', quiet=True)
    assert eval save_compatible('qa-lua-start')
    run MainMenu(confirm=False)
    click id 'route_selector'
    click id 'route_select_saeyan'
    assert screen 'player_setup'
    assert eval active_route_key == 'saeyan'
    click id 'setup_begin'
    assert screen 'calendar_card'
    $ p7_checkpoint('saeyan-start')
    $ assert save_native('qa-saeyan-start', quiet=True)
    assert eval save_compatible('qa-saeyan-start') and save_compatible('qa-lua-start')
    assert eval '루아' in safe_slot_info('qa-lua-start') and '새얀' in safe_slot_info('qa-saeyan-start')
    $ load_native('qa-lua-start')
    pause .3
    assert eval p7_same('lua-start')
    screenshot 'p7-lua-restored-across-route.png'
    $ load_native('qa-saeyan-start')
    pause .3
    assert eval p7_same('saeyan-start')
    $ p3_ui_write('p7-route-selector-save-isolation', {'status':'PASS','crossRouteLoads':2,'profilesUnchanged':True})


testcase p7_native_approved_defaults:
    click id 'start_game'
    assert eval setup_profile_id == 'approved.mbti' and setup_comparison == 'gte'
    click id 'setup_mbti_ENFP'
    screenshot 'p7-approved-mbti-setup.png'
    click id 'setup_begin'
    assert eval run_state['initialStateProfile'] == 'approved.mbti.ENFP'
    assert eval run_state['candidateComparison'] == 'gte'
    assert eval run_state['relationships']['cast.01']['affection'] == catalog['raw']['initialProfiles']['approved.mbti.ENFP']['affection']['cast.01']
    $ p3_ui_write('p7-approved-defaults', {'status':'PASS','playerProfile':run_state['initialStateProfile'],'comparator':run_state['candidateComparison'],'affection':run_state['relationships']['cast.01']['affection']})

testcase p7_native_route_cancel:
    click id 'route_selector'
    click id 'route_select_cancel'
    assert screen 'main_menu'
    click id 'route_selector'
    keysym 'K_ESCAPE'
    assert screen 'main_menu'

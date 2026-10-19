# QA-only: normal menu entry, real reducer commands, config review isolation.
init 130 python:
    def p5_assert_review(node_suffix):
        assert module_review_mode
        assert current_node()['id'].endswith(node_suffix), current_node()['id']
        narrative_core.validate_state(run_state, catalog)

    def p5_capture_production():
        p3_ui_state.data['annualFingerprint'] = catalog['contractFingerprint']
        p3_ui_state.data['annualProfile'] = copy.deepcopy(persistent.year_profile)
        p3_ui_state.data['annualRead'] = list(persistent.year_read_line_ids)
        p3_ui_state.data['annualSlot'] = p3_ui_slot_hash('qa-p4-choice') if renpy.can_load('qa-p4-choice') else None

    def p5_check_isolation():
        assert not module_review_mode and run_state is None
        assert catalog['contractFingerprint'] == p3_ui_state.data['annualFingerprint']
        assert persistent.year_profile == p3_ui_state.data['annualProfile']
        assert persistent.year_read_line_ids == p3_ui_state.data['annualRead']
        if p3_ui_state.data['annualSlot']:
            assert p3_ui_slot_hash('qa-p4-choice') == p3_ui_state.data['annualSlot']
        p3_ui_write('module-review-isolation', {'status': 'PASS', 'nativeAnnualSlotUnchanged': bool(p3_ui_state.data['annualSlot']), 'profileUnchanged': True, 'readFlagsUnchanged': True, 'catalogRestored': True})

testcase p5_native_review_enfp:
    $ p5_capture_production()
    click id 'module_review_start'
    assert screen 'module_review_select'
    screenshot 'p5-module-config-menu.png'
    click id 'module_enfp'
    $ p5_assert_review('.module.open')
    advance until screen 'route_choice'
    pause .3
    screenshot 'p5-module-shared-choice.png'
    click id 'p3.common.prologue.module.try_now'
    $ p5_assert_review('.module.active')
    screenshot 'p5-module-enfp-branch.png'
    $ assert save_native('qa-p4-choice', capture=False) is False
    advance until eval current_node()['id'].endswith('.module.callback_now')
    screenshot 'p5-module-earlier-choice-callback.png'
    advance until screen 'module_review_complete'
    click id 'module_done'
    assert screen 'main_menu'
    $ p5_check_isolation()
    click id 'start_game'
    click id 'setup_begin'
    assert eval not module_review_mode and catalog['contractFingerprint'] == p3_ui_state.data['annualFingerprint']

testcase p5_native_review_infp:
    $ p5_capture_production()
    click id 'module_review_start'
    click id 'module_infp'
    advance until screen 'route_choice'
    pause .3
    click id 'p3.common.prologue.module.try_now'
    $ p5_assert_review('.module.reflect')
    screenshot 'p5-module-infp-hypothesis-branch.png'
    advance until screen 'module_review_complete'
    click id 'module_done'
    assert screen 'main_menu'
    $ p5_check_isolation()

testcase p5_native_review_cancel:
    $ p5_capture_production()
    click id 'module_review_start'
    click id 'module_enfp'
    keysym 'K_ESCAPE'
    assert screen 'main_menu'
    $ p5_check_isolation()
    click id 'module_review_start'
    keysym 'K_ESCAPE'
    assert screen 'main_menu'
    $ p5_check_isolation()

init 130 python:
    def p5_copy_legacy_slot():
        import shutil
        source = p3_ui_os.environ['MIYEONSI_LEGACY_NATIVE_SAVE']
        target = config.savedir + '/qa-legacy-contract' + renpy.savegame_suffix
        shutil.copy2(source, target)
        p3_ui_state.data['legacySlotHash'] = p3_ui_slot_hash('qa-legacy-contract')
        renpy.loadsave.location.scan()
        renpy.loadsave.clear_cache()

testcase p5_native_legacy_save_rejection:
    click id 'start_game'
    click id 'setup_begin'
    click id 'calendar_begin'
    $ qa_checkpoint('p5-before-legacy')
    $ p5_copy_legacy_slot()
    assert eval slot_status('qa-legacy-contract') == 'incompatible'
    run Function(load_native, 'qa-legacy-contract')
    assert screen 'operation_error'
    assert eval qa_same('p5-before-legacy')
    assert eval p3_ui_slot_hash('qa-legacy-contract') == p3_ui_state.data['legacySlotHash']
    screenshot 'p5-legacy-save-preserved.png'
    $ p3_ui_write('p5-legacy-save-rejection', {'status': 'PASS', 'source': 'actual native save produced by pre-migration build in earlier independent engine process', 'slotPreserved': True, 'activeRunUnchanged': True})

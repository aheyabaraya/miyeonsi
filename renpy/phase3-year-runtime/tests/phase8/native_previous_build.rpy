# Actual Phase7 engine-generated saves, supplied from an isolated verified source run.
init 120 python:
    def p8_import_phase7():
        import shutil, pathlib
        folder = pathlib.Path(qa_os.environ['PHASE7_SAVE_DIR'])
        p3_ui_state.data['phase7-originals'] = {}
        for source_slot, destination_slot in [('qa-lua-start', 'phase7-lua'), ('qa-saeyan-start', 'phase7-saeyan')]:
            source = folder / (source_slot + renpy.savegame_suffix)
            p3_ui_state.data['phase7-originals'][str(source)] = qa_hashlib.sha256(source.read_bytes()).hexdigest()
            shutil.copy2(str(source), config.savedir + '/' + destination_slot + renpy.savegame_suffix)
        renpy.loadsave.location.scan()
        for slot in ['phase7-lua', 'phase7-saeyan']:
            assert slot_status(slot) == 'ready'
            p3_ui_state.data[slot] = copy.deepcopy(renpy.slot_json(slot)['year_state_preflight'])

    def p8_previous_unchanged():
        import pathlib
        return all(qa_hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest() == digest for path, digest in p3_ui_state.data['phase7-originals'].items())

testcase p8_native_phase7_compatible:
    $ p8_import_phase7()
    run Function(load_native, 'phase7-lua')
    assert screen 'calendar_card'
    assert eval active_route_key == 'lua' and run_state == p3_ui_state.data['phase7-lua']
    run Function(load_native, 'phase7-saeyan')
    assert screen 'calendar_card'
    assert eval active_route_key == 'saeyan' and run_state == p3_ui_state.data['phase7-saeyan']
    assert eval p8_previous_unchanged()
    $ p3_ui_write('p8-actual-phase7-save-compatibility', {'status':'PASS','sourceApp':'0.6.0-private-development','targetApp':config.version,'bothRoutesExactState':True,'originalSlotsByteUnchanged':True,'contentFingerprintUnchanged':True})

init 121 python:
    def p8_corrupt_fixtures():
        import pathlib
        before = copy.deepcopy(run_state)
        for slot, kind in [('p8-future', 'future'), ('p8-cast', 'cast'), ('p8-node', 'node')]:
            bad = copy.deepcopy(before)
            if kind == 'future': bad['schemaVersion'] = 999
            # Version labels no longer reject saves (save contract R5); a cast MBTI
            # identity that differs from the structure still must.
            elif kind == 'cast': bad['castIdentity'] = {'cast.01': 'INFP'}
            else: bad['cursor']['nodeID'] = 'missing.node'
            store.run_state = bad
            renpy.save(slot)
        store.run_state = before
        path = pathlib.Path(config.savedir) / ('p8-bytes' + renpy.savegame_suffix)
        path.write_bytes(b'invalid isolated QA archive')
        renpy.loadsave.location.scan()
        p3_ui_checkpoint('p8-corrupt')
        p3_ui_state.data['p8-corrupt-sha'] = {slot:p3_ui_slot_hash(slot) for slot in ['p8-future','p8-cast','p8-node','p8-bytes']}

    def p8_corrupt_unchanged():
        return p3_ui_same('p8-corrupt') and all(p3_ui_slot_hash(slot)==digest for slot,digest in p3_ui_state.data['p8-corrupt-sha'].items())

testcase p8_native_corrupt_preservation:
    click id 'start_game'
    click id 'setup_begin'
    click id 'calendar_begin'
    $ p8_corrupt_fixtures()
    run Function(load_native, 'p8-future')
    assert screen 'operation_error'
    click id 'error_return'
    run Function(load_native, 'p8-cast')
    assert screen 'operation_error'
    click id 'error_return'
    run Function(load_native, 'p8-node')
    assert screen 'operation_error'
    click id 'error_return'
    run Function(load_native, 'p8-bytes')
    assert screen 'operation_error'
    click id 'error_return'
    assert eval p8_corrupt_unchanged()
    $ p3_ui_write('p8-corrupt-save-preservation', {'status':'PASS','fixtures':['future schema','invalid cast identity','missing node','invalid bytes'],'stateProfileAndSlotsUnchanged':True,'fixtureKind':'artificial corruption, separate from actual Phase7 compatible saves'})

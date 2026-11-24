# QA only, never distributed. C10: real saves from an earlier build load in this
# build, and in a text-only patch of this build, without touching the originals.
# Env: MIYEONSI_SAVE_FIXTURES = fixture folder (manifest.json + *.save)
#      MIYEONSI_TEST_LIB      = tests/phase9 (for the text-patch catalogs)
init 130 python:
    import os as p9_os, sys as p9_sys, shutil as p9_shutil, hashlib as p9_hashlib
    P9_SCREENS = {'calendar': 'calendar_card', 'agenda': 'agenda', 'night': 'night_summary',
                  'boundary': 'route_candidates', 'ending': 'ending_result'}
    p9_data = {}

    def p9_folder():
        return p9_os.environ['MIYEONSI_SAVE_FIXTURES']

    def p9_hash(path):
        with open(path, 'rb') as stream:
            return p9_hashlib.sha256(stream.read()).hexdigest()

    def p9_import():
        with open(p9_os.path.join(p9_folder(), 'manifest.json')) as stream:
            manifest = json.load(stream)
        p9_data['manifest'] = {row['slot']: row for row in manifest['saves']}
        for row in manifest['saves']:
            source = p9_os.path.join(p9_folder(), row['file'])
            assert p9_hash(source) == row['sha256'], 'fixture changed: ' + row['file']
            p9_shutil.copy2(source, config.savedir + '/' + row['slot'] + renpy.savegame_suffix)
            # Fixtures were signed in another isolated HOME. Trust their public
            # verifying keys, as a player answering Ren'Py's trust prompt would;
            # each save's signature is still verified on load (no bypass).
            import zipfile as p9_zip
            with p9_zip.ZipFile(source) as archive:
                signatures = archive.read('signatures').decode('utf-8')
            for key in renpy.savetoken.get_keys_from_signatures(signatures):
                if key not in renpy.savetoken.verifying_keys:
                    renpy.savetoken.verifying_keys.append(key)
        renpy.loadsave.location.scan()
        for slot in p9_data['manifest']:
            assert slot_status(slot) == 'ready', slot + ' -> ' + slot_load_status(slot)
            p9_data[slot + '.bytes'] = p9_hash(config.savedir + '/' + slot + renpy.savegame_suffix)

    def p9_apply_text_patch():
        p9_sys.path.insert(0, p9_os.environ['MIYEONSI_TEST_LIB'])
        import save_lib
        annual_mut, lua_mut = save_lib.text_mutated_catalogs()
        ROUTE_CATALOGS['saeyan'] = annual_mut
        ROUTE_CATALOGS['lua'] = lua_mut
        store.annual_catalog = annual_mut
        store.catalog = annual_mut
        for manifest in ACTOR_MANIFESTS.values():
            if manifest.get('canonicalMemberID') == 'M01':
                manifest['canonicalMemberID'] = 'M09'
        p9_data['patched'] = True

    def p9_check_loaded(slot):
        row = p9_data['manifest'][slot]
        got = (run_state['mode'], run_state['cursor']['nodeID'], run_state['revision'])
        assert got == (row['mode'], row['nodeID'], row['revision']), slot + ': ' + repr(got) + ' err=' + repr(load_validation_error) + ' screens=' + repr([n for n in ('operation_error', 'fatal_load_error', 'calendar_card', 'say', 'route_choice') if renpy.get_screen(n)]) + ' recovery=' + repr(visual_presentation.LOAD_RECOVERY)
        assert run_state['schemaVersion'] == narrative_core.SAVE_SCHEMA_VERSION
        assert run_state['structureFingerprint'] == catalog['structureFingerprint']
        assert active_route_key == row['route']
        node = current_node()
        if run_state['mode'] == 'story':
            assert renpy.get_screen('route_choice' if node['kind'] == 'choice' else 'say') is not None, slot
        else:
            assert renpy.get_screen(P9_SCREENS[run_state['mode']]) is not None, slot
        if p9_data.get('patched') and run_state['mode'] == 'story' and node['kind'] == 'dialogue':
            # The screen shows the patched build's text, not the copy kept in the save.
            assert active_line.endswith(' ·'), active_line
        if slot not in p9_data.get('checked', []):
            p9_data['checked'] = p9_data.get('checked', []) + [slot]
        return True

    P9_FIRST_OPTION = 'p3.common.prologue.choice.practical'

    def p9_prepare_first_choice():
        option = P9_FIRST_OPTION
        assert option in [o['id'] for o in current_node()['options']]
        expected, status = narrative_core.execute(copy.deepcopy(run_state), catalog, narrative_core.command_for(run_state, 'choose', option))
        p9_data['first'] = (option, expected)
        return option

    def p9_verify_first_choice():
        option, expected = p9_data['first']
        assert run_state['revision'] == expected['revision'] and run_state['relationships'] == expected['relationships'], 'first input duplicated or diverged'
        return True

    def p9_originals_unchanged():
        for slot in p9_data['manifest']:
            assert p9_hash(config.savedir + '/' + slot + renpy.savegame_suffix) == p9_data[slot + '.bytes'], slot
            assert renpy.can_load(MIGRATED_BACKUP_PREFIX + slot + '-schema4'), 'missing backup for ' + slot
        return True

    def p9_report(name):
        qa_write('report-' + name, {'status': 'PASS', 'checked': p9_data.get('checked', []), 'textPatch': bool(p9_data.get('patched')),
                                    'originalsByteUnchanged': True, 'backupsCreated': True})

testcase p9_native_old_saves:
    $ _test.timeout = 300.0
    $ p9_import()
    run Function(load_native, 'fx-calendar')
    pause 1.0
    assert eval p9_check_loaded('fx-calendar')
    run Function(load_native, 'fx-dialogue')
    pause 1.0
    assert eval p9_check_loaded('fx-dialogue')
    run Function(load_native, 'fx-agenda')
    pause 1.0
    assert eval p9_check_loaded('fx-agenda')
    run Function(load_native, 'fx-night')
    pause 1.0
    assert eval p9_check_loaded('fx-night')
    run Function(load_native, 'fx-boundary')
    pause 1.0
    assert eval p9_check_loaded('fx-boundary')
    run Function(load_native, 'fx-prefinale')
    pause 1.0
    assert eval p9_check_loaded('fx-prefinale')
    run Function(load_native, 'fx-result')
    pause 1.0
    assert eval p9_check_loaded('fx-result')
    run Function(load_native, 'fx-lua-choice')
    pause 1.0
    assert eval p9_check_loaded('fx-lua-choice')
    run Function(load_native, 'fx-response')
    pause 1.0
    assert eval p9_check_loaded('fx-response')
    run Function(load_native, 'fx-choice')
    pause 1.0
    assert eval p9_check_loaded('fx-choice')
    $ p9_first = p9_prepare_first_choice()
    pause .3
    click id 'p3.common.prologue.choice.practical'
    pause .3
    assert eval p9_verify_first_choice()
    assert eval p9_originals_unchanged()
    $ p9_report('p9-native-old-saves')

testcase p9_native_old_saves_text_patch:
    $ _test.timeout = 300.0
    $ p9_apply_text_patch()
    $ p9_import()
    run Function(load_native, 'fx-calendar')
    pause 1.0
    assert eval p9_check_loaded('fx-calendar')
    run Function(load_native, 'fx-dialogue')
    pause 1.0
    assert eval p9_check_loaded('fx-dialogue')
    assert eval speaker_name(active_speaker_id) in ('', '루미') or active_speaker_id in ('narrator', 'player', 'naingi', 'intruder')
    run Function(load_native, 'fx-night')
    pause 1.0
    assert eval p9_check_loaded('fx-night')
    run Function(load_native, 'fx-boundary')
    pause 1.0
    assert eval p9_check_loaded('fx-boundary')
    run Function(load_native, 'fx-result')
    pause 1.0
    assert eval p9_check_loaded('fx-result')
    run Function(load_native, 'fx-lua-choice')
    pause 1.0
    assert eval p9_check_loaded('fx-lua-choice')
    run Function(load_native, 'fx-choice')
    pause 1.0
    assert eval p9_check_loaded('fx-choice')
    $ p9_first = p9_prepare_first_choice()
    pause .3
    click id 'p3.common.prologue.choice.practical'
    pause .3
    assert eval p9_verify_first_choice()
    assert eval p9_originals_unchanged()
    $ p9_report('p9-native-old-saves-text-patch')

init 131 python:
    def p9_roundtrip_check():
        expected = p9_data['roundtrip']
        assert run_state == expected, 'schema 5 round trip changed RunState'
        assert run_state['schemaVersion'] == narrative_core.SAVE_SCHEMA_VERSION
        assert renpy.slot_json('p9-new')['year_structure_fingerprint'] == catalog['structureFingerprint']
        assert not renpy.can_load(MIGRATED_BACKUP_PREFIX + 'p9-new-' + catalog['structureFingerprint'][:8])
        return True

testcase p9_native_new_save_roundtrip:
    $ _test.timeout = 120.0
    click id 'start_game'
    click id 'setup_begin'
    click id 'calendar_begin'
    advance until eval run_state["revision"] >= 3
    pause 0.3
    $ p9_data['roundtrip'] = copy.deepcopy(run_state)
    $ assert save_native('p9-new', quiet=True)
    run MainMenu(confirm=False)
    pause 0.5
    run Function(load_native, 'p9-new')
    pause 1.0
    assert eval p9_roundtrip_check()
    advance until eval run_state["revision"] >= 4
    assert eval run_state["revision"] == 4
    $ qa_write('report-p9-new-save-roundtrip', {'status': 'PASS', 'revision': run_state['revision'], 'schemaVersion': run_state['schemaVersion']})

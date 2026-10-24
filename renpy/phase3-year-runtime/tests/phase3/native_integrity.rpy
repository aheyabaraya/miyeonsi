# Isolated native regression probes, never part of the distributable.
init 112 python:
    def qa_archive_path(slot):return config.savedir+'/'+slot+renpy.savegame_suffix
    def qa_archive_hash(slot):
        return qa_hashlib.sha256(open(qa_archive_path(slot),'rb').read()).hexdigest()
    def qa_prepare_corrupt_archives():
        before=copy.deepcopy(run_state)
        for slot,key,value in [('manual-2','schemaVersion',999),('manual-3','castMappingVersion','phase2.provisional.1'),('manual-4','missingNode',None)]:
            bad=copy.deepcopy(before)
            if key=='missingNode':bad['cursor']['nodeID']='missing.node'
            else:bad[key]=value
            store.run_state=bad;renpy.save(slot)
        store.run_state=before
        with open(qa_archive_path('manual-5'),'wb') as f:f.write(b'invalid isolated QA archive')
        import shutil
        legacy_file=config.basedir+'/legacy-save-source.txt'
        if qa_os.path.exists(legacy_file):
            source=open(legacy_file).read().strip()
            shutil.copy2(source,qa_archive_path('manual-6'))
            qa_module.data['legacyOriginalPath']=source
            qa_module.data['legacyOriginalSHA256']=qa_hashlib.sha256(open(source,'rb').read()).hexdigest()
        renpy.loadsave.location.scan()
        qa_module.data['badHashes']={slot:qa_archive_hash(slot) for slot in ['manual-2','manual-3','manual-4','manual-5','manual-6']}
        qa_checkpoint('integrity-before')
    def qa_verify_corrupt_archives():
        assert qa_same('integrity-before')
        assert qa_module.data['badHashes']=={slot:qa_archive_hash(slot) for slot in qa_module.data['badHashes']}
        assert qa_hashlib.sha256(open(qa_module.data['legacyOriginalPath'],'rb').read()).hexdigest()==qa_module.data['legacyOriginalSHA256']
        qa_write('report-native-save-isolation',{'status':'PASS','fixtures':['future schema','old castmapping','missing node','corrupt bytes','actual pre-migration native save'], 'savedFilesUnchanged':True,'activeRunUnchanged':True,'legacyOriginalUnchanged':True})

testcase p3_native_route_rollback:
    run Function(load_native,'qa-prelock')
    assert screen "route_candidates"
    assert eval qa_same('prelock')
    click id "lock_cast.01"
    assert eval run_state['route']['chosenRouteID'] == 'route.01'
    $ qa_module.data['abandonedCommand'] = captured_command('advance')
    run Rollback()
    assert screen "route_candidates"
    assert eval qa_same('prelock')
    screenshot "p3-route-rollback-restored.png"
    click id "decline_route"
    assert eval run_state['ending']['reason'] == 'explicit_decline'
    $ qa_reject(qa_module.data['abandonedCommand'])
    assert eval run_state['route']['chosenRouteID'] is None
    $ qa_write('report-route-native-rollback', {'status':'PASS','exactPrelockSnapshotRestored':True,'alternateExplicitDecline':True,'abandonedCommandRejected':True})
    screenshot "p3-route-rollback-alternate.png"

testcase p3_native_save_isolation:
    run Function(load_native,'qa-prelock')
    assert screen "route_candidates"
    $ qa_prepare_corrupt_archives()
    run Function(load_native,'manual-2')
    assert screen "operation_error"
    click id "error_return"
    run Function(load_native,'manual-3')
    assert screen "operation_error"
    click id "error_return"
    run Function(load_native,'manual-4')
    assert screen "operation_error"
    click id "error_return"
    run Function(load_native,'manual-5')
    assert screen "operation_error"
    click id "error_return"
    run Function(load_native,'manual-6')
    assert screen "operation_error"
    screenshot "p3-legacy-save-rejected.png"
    click id "error_return"
    $ qa_verify_corrupt_archives()

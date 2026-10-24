# Isolated native QA only. This file is excluded from distribution.
init 100 python:
    import os as qa_os
    import hashlib as qa_hashlib
    import types as qa_types
    import sys as qa_sys
    qa_module = qa_types.ModuleType('phase3_native_qa_state')
    qa_module.data = {}
    qa_sys.modules['phase3_native_qa_state'] = qa_module
    config.needs_redraw_callbacks.append(lambda: renpy.is_in_test())
    def qa_write(name,data):
        with open(config.basedir+'/'+name+'.json','w') as stream:
            json.dump(data,stream,ensure_ascii=False,indent=2,sort_keys=True)
    def qa_checkpoint(name,persist=False):
        qa_module.data[name]=copy.deepcopy(run_state)
        if persist: qa_write('checkpoint-'+name,run_state)
    def qa_expected(name):
        return qa_module.data[name] if name in qa_module.data else json.load(open(config.basedir+'/checkpoint-'+name+'.json'))
    def qa_same(name):return run_state==qa_expected(name)
    def qa_scroll_to(target):
        # Viewport positioning only. Selection below remains a real native click.
        widget=renpy.get_widget('agenda','agenda_scroll')
        ids=[row['event']['id'] for row in pending_activities]+['agenda_rest']
        if widget is not None and target in ids:
            widget.yadjustment.change(ids.index(target)*126)
            renpy.restart_interaction()
    def qa_reject(command):
        before=copy.deepcopy(run_state)
        try:narrative_core.execute(run_state,catalog,command)
        except narrative_core.RuleError:pass
        else:raise AssertionError('Expected stale or forged command rejection')
        assert before==run_state
    def qa_verify_trace(actions,name):
        expected=narrative_core.new_run(catalog,run_state['player']['name'],run_state['runID'],run_state['player']['mbti'],profile_id=run_state['initialStateProfile'],comparison=run_state['candidateComparison'])
        for action in actions:
            action=copy.deepcopy(action);kind=action.pop('kind');item=action.pop('itemID')
            expected,status=narrative_core.execute(expected,catalog,narrative_core.command_for(expected,kind,item,**action))
            assert status=='Committed'
        assert expected==run_state, 'Native UI/pure legal command trace mismatch'
        qa_write('report-'+name,{'status':'PASS','kind':'fresh-native-input-trace','stateInjection':False,'commands':len(actions),'revision':run_state['revision'],'ending':run_state['ending'],'relationships':run_state['relationships'],'buddy':run_state['buddy'],'stateSHA256':qa_hashlib.sha256(json.dumps(run_state,sort_keys=True).encode()).hexdigest()})
    def qa_prepare_first(point,action):
        action=copy.deepcopy(action);kind=action.pop('kind');item=action.pop('itemID')
        s=narrative_core.execute(copy.deepcopy(run_state),catalog,narrative_core.command_for(run_state,kind,item,**action))[0]
        while s['mode']=='story' and narrative_core.current_node(s,catalog)['kind']=='complete':
            s=narrative_core.execute(s,catalog,narrative_core.command_for(s,'advance'))[0]
        qa_module.data['first_expected']=s
    def qa_verify_first(point):
        assert run_state==qa_module.data['first_expected'], 'First input duplicated effects or cursor diverged'
        qa_write('report-load-'+point,{'status':'PASS','point':point,'revision':run_state['revision'],'cursor':run_state['cursor'],'receipts':len(run_state['receipts']),'route':run_state['route'],'profileRecords':list(persistent.year_profile['records'])})

testsuite global:
    before testcase:
        $ _test.transition_timeout = 0.01
        $ _test.timeout = 30.0
        $ _preferences.text_cps = 0
        if not screen "main_menu":
            run MainMenu(confirm=False)
    teardown:
        exit

init 105 python:
    def qa_read_stats(state):
        dialogue=[row for row in state['transcript'] if row['id'] in catalog['nodes'] and catalog['nodes'][row['id']]['kind']=='dialogue']
        choices=[row for row in state['transcript'] if row['id'] in catalog['choiceIDs']]
        return {'endingID':state['ending']['endingID'],'reason':state['ending']['reason'],'source':'actual native RunState.transcript',
            'dialogueLinesExposed':len(dialogue),'dialogueCharactersRaw':sum(len(row['text']) for row in dialogue),
            'dialogueCharactersDisplayed':sum(len(visual_presentation.safe_text(row['text'],state)) for row in dialogue),
            'selectedChoicesExposed':len(choices),'choiceCharacters':sum(len(row['text']) for row in choices),
            'runID':state['runID'],'revision':state['revision'],'humanPlaythrough':'NOT_RUN','humanReadingDuration':'NOT_MEASURED'}
    qa_original_unlock=unlock_ending
    def qa_unlock_with_stats():
        qa_original_unlock()
        if run_state and run_state.get('endingSeen'):
            qa_write('readstats-'+run_state['ending']['endingID']+'-'+run_state['ending']['reason'],qa_read_stats(run_state))
    store.unlock_ending=qa_unlock_with_stats

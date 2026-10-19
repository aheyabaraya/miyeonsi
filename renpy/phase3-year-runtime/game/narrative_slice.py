"""Generic reducer-enforced boundary for private authored development slices."""

def validate_definition(catalog, require):
    spec=catalog['raw'].get('developmentSlice')
    if spec is None:return
    require(isinstance(spec,dict) and set(spec)=={'sliceID','calendarEntryIDs','eventIDs','terminalEventID','gameCastID','developmentOnly'},'Invalid development slice metadata')
    require(isinstance(spec['sliceID'],str) and spec['sliceID'] and spec['developmentOnly'] is True,'Invalid development slice identity')
    dates=spec['calendarEntryIDs'];events=spec['eventIDs']
    require(isinstance(dates,list) and dates and len(dates)==len(set(dates)), 'Invalid slice calendar list')
    require(catalog['calendarOrder'][:len(dates)]==dates,'Slice must be an ordered calendar prefix')
    require(isinstance(events,list) and events and len(events)==len(set(events)), 'Invalid slice event list')
    scheduled=[e for day in dates for e in catalog['calendar'][day]['mandatoryEvents']]
    require(scheduled==events,'Slice events must match complete mandatory schedule exactly')
    require(spec['terminalEventID']==events[-1],'Slice terminal must be final scheduled event')
    require(spec['gameCastID'] in catalog['casts'],'Unknown slice cast')
    for eid in events:
        require(eid in catalog['events'] and catalog['events'][eid]['type']=='mandatory','Unknown or invalid slice event')
        require(catalog['events'][eid]['gameCastID'] in (None,spec['gameCastID']), 'Slice event belongs to another cast')
    require(not any(b['afterEventID'] in events for b in catalog['boundaries'].values()),'Slice cannot contain annual route/ending boundary')
    require(all(catalog['calendar'][d]['activityBudget']==0 and not catalog['calendar'][d]['allowActivities'] for d in dates),'Slice has no free activity budget')


def validate_state(state,catalog,require):
    spec=catalog['raw'].get('developmentSlice')
    if spec is None:
        require(state['mode']!='slice_complete','Slice terminal mode requires slice catalog')
        return
    require(state['calendar']['entryID'] in spec['calendarEntryIDs'],'Slice calendar escape')
    require(state['mode'] in ('calendar','story','night','slice_complete'),'Slice mode escape')
    require(state['route']['chosenRouteID'] is None and state['ending'] is None and not state['processedBoundaryIDs'] and state['pendingBoundaryID'] is None,'Slice annual route/ending escape')
    require(set(state['completedEvents'])<=set(spec['eventIDs']),'Slice completed event escape')
    require(all(o['eventID'] in spec['eventIDs'] for o in state['occurrences'].values()),'Slice occurrence escape')
    require(state['cursor']['eventID'] is None or state['cursor']['eventID'] in spec['eventIDs'],'Slice cursor escape')
    terminal=spec['terminalEventID'] in state['completedEvents']
    require((state['mode']=='slice_complete')==terminal,'Slice terminal state mismatch')
    if terminal:
        require(state['completedEvents']==spec['eventIDs'] and state['calendar']['entryID']==spec['calendarEntryIDs'][-1] and state['cursor']['eventID']==spec['terminalEventID'],'Incomplete slice terminal')

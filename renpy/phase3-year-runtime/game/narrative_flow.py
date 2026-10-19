"""Whole-catalog structural contracts; condition satisfiability needs play tests."""

def validate_catalog(catalog,require):
    events=catalog['events'];nodes=catalog['nodes']
    prerequisites={eid:event.get('availability',{}).get('prerequisiteEventIDs',[]) for eid,event in events.items()}
    visiting=set();visited=set()
    def event_walk(eid):
        require(eid not in visiting,'Cyclic mandatory event prerequisite')
        if eid in visited:return
        visiting.add(eid)
        for previous in prerequisites[eid]:
            require(previous in events,'Missing event prerequisite')
            av=events[previous].get('availability',{});current=events[eid].get('availability',{})
            if av.get('notBefore') and current.get('notAfter'):
                require(av['notBefore']<=current['notAfter'],'Prerequisite cannot occur before event expires')
            event_walk(previous)
        visiting.remove(eid);visited.add(eid)
    for eid in events:event_walk(eid)
    for eid,event in events.items():
        owned={nid for nid,n in nodes.items() if n['eventID']==eid};seen=set();todo=[event['start']]
        while todo:
            nid=todo.pop()
            require(nid in owned,'Narrative edge escapes owning event')
            if nid in seen:continue
            seen.add(nid);node=nodes[nid]
            if node['kind']=='dialogue':todo.append(node['next'])
            elif node['kind']=='choice':todo.extend(o['next'] for o in node['options'])
            elif node['kind']=='branch':todo.extend(c['next'] for c in node['cases']);todo.append(node['otherwise'])
            else:require(node['kind']=='complete','Unknown narrative flow node')
        require(seen==owned,'Catalog contains orphan event nodes')
    return {'events':len(events),'nodes':len(nodes),'choiceOptions':len(catalog['choiceIDs']),
            'explicitTemplateEvents':len(catalog.get('narrativeBindings',{})),
            'prerequisiteGraph':'acyclic','scope':'structural only; runtime guards separately tested'}

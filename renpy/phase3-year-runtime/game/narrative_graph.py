"""Explicit event graph compiler, independent of engine and run state.

Templates own local node IDs and topology. Bindings own event/cast/config IDs.
The existing reducer owns typed effects, calendar, transactions and persistence.
No template may mutate arbitrary state or execute Python expressions.
"""
import copy
from narrative_config import PARAMETERS, resolve_profiles


def install(catalog, require, effect_valid):
    raw = catalog['raw']
    bundle = raw.get('narrativeModule')
    bound = [e for e in catalog['events'].values() if 'graphBinding' in e]
    if bundle is None:
        require(not bound, 'Event graph binding requires narrative module')
        return
    profiles = resolve_profiles(bundle, catalog['casts'], require)
    require(isinstance(bundle['templates'], dict) and bool(bundle['templates']), 'Missing graph templates')
    require(bool(bound), 'Narrative module must bind an event')
    catalog['narrativeProfiles'] = profiles
    catalog['narrativeBindings'] = {}
    for event in bound:
        replaced_choice_ids = set()
        eid = event['id']; binding = event['graphBinding']
        require(isinstance(binding, dict) and {'templateID', 'characterConfigID', 'gameCastID'} <= set(binding) <= {'templateID', 'characterConfigID', 'gameCastID', 'nodeIDMap', 'choiceIDMap'}, 'Invalid event graph binding')
        tid, config_id, cast_id = (binding[k] for k in ('templateID', 'characterConfigID', 'gameCastID'))
        require(tid in bundle['templates'], 'Unknown graph template')
        if cast_id is None:
            require(config_id is None and event['gameCastID'] is None, 'Neutral graph cannot bind character identity')
        else:
            require(config_id in profiles and cast_id in catalog['casts'], 'Unknown graph binding target')
            require(profiles[config_id]['canonicalMemberID'] == catalog['casts'][cast_id]['canonicalMemberID'], 'Character config identity mismatch')
            require(event['gameCastID'] in (None, cast_id), 'Event cast differs from graph binding')
            require(cast_id in event['activeCastIDs'], 'Graph actor must be declared on stage')
        catalog['narrativeBindings'][eid] = copy.deepcopy(binding)
        template = bundle['templates'][tid]
        require(isinstance(template, dict) and set(template) == {'version', 'start', 'nodes', 'text'}, 'Invalid template fields')
        require(template['version'] in (1,2), 'Unsupported template version')
        require(isinstance(template['nodes'], list) and bool(template['nodes']), 'Empty graph')
        require(isinstance(template['text'], dict) and all(isinstance(k,str) and isinstance(v,str) and v.strip() for k,v in template['text'].items()), 'Invalid template text')
        overrides=profiles[config_id]['voiceOverrides'] if config_id is not None else {}
        require(set(overrides) <= set(template['text']), 'Unknown voice override key')
        texts = dict(template['text'], **overrides)
        local = {}
        for n in template['nodes']:
            require(isinstance(n,dict) and isinstance(n.get('id'),str) and n['id'] and n['id'] not in local, 'Invalid or duplicate local node ID')
            require(n['id'].replace('_','').replace('-','').isalnum(), 'Local ID must be an identifier')
            local[n['id']] = n
        require(template['start'] in local, 'Unknown graph entry')
        prefix = eid + '.module.'
        node_map = binding.get('nodeIDMap', {})
        choice_map = binding.get('choiceIDMap', {})
        require(isinstance(node_map,dict) and set(node_map)<=set(local), 'Invalid stable node mapping')
        require(isinstance(choice_map,dict), 'Invalid stable choice mapping')
        old_event_nodes = {nid for nid,n in catalog['nodes'].items() if n['eventID']==eid}
        old_event_choices = {o['id'] for nid in old_event_nodes for o in catalog['nodes'][nid].get('options',[])}
        require(set(node_map.values())<=old_event_nodes and len(set(node_map.values()))==len(node_map), 'Stable node mapping must preserve owned IDs')
        require(all(local[k].get('kind')==catalog['nodes'][v]['kind'] for k,v in node_map.items()), 'Stable node mapping cannot change node kind')
        require(set(choice_map.values())<=old_event_choices and len(set(choice_map.values()))==len(choice_map), 'Stable choice mapping must preserve owned IDs')
        def node_id(lid): return node_map.get(lid, prefix+lid)
        def choice_id(lid): return choice_map.get(lid, prefix+lid)
        def target(value):
            require(value in local, 'Dangling graph target: '+str(value))
            return node_id(value)
        def text(key):
            require(key in texts, 'Missing authored text key: '+str(key))
            return texts[key]
        def condition(value):
            if value is None: return None
            require(isinstance(value,dict), 'Condition must be object')
            value = copy.deepcopy(value)
            if value.get('kind') in ('all','any'):
                require(set(value)=={'kind','conditions'} and isinstance(value['conditions'],list), 'Invalid condition group')
                value['conditions']=[condition(x) for x in value['conditions']]
            elif value.get('kind')=='not':
                require(set(value)=={'kind','condition'}, 'Invalid negation')
                value['condition']=condition(value['condition'])
            elif value.get('kind')=='personality':
                require(set(value)=={'kind','parameter','value'} and value['parameter'] in PARAMETERS, 'Invalid personality condition')
                require(value['value'] in PARAMETERS[value['parameter']], 'Invalid personality match value')
                require(config_id is not None, 'Personality condition requires character config')
                value['characterConfigID']=config_id
            elif value.get('kind')=='choiceMade' and isinstance(value.get('id'),str) and value['id'].startswith('@local.'):
                value['id']=choice_id(value['id'][7:])
            if value.get('gameCastID')=='@cast': value['gameCastID']=cast_id
            return value
        def effects(rows):
            require(isinstance(rows,list), 'Effects must be list')
            rows=copy.deepcopy(rows)
            for effect in rows:
                if effect.get('gameCastID')=='@cast': effect['gameCastID']=cast_id
                if 'when' in effect: effect['when']=condition(effect['when'])
                effect_valid(effect,catalog,event)
            return rows
        old_ids={nid for nid,n in catalog['nodes'].items() if n['eventID']==eid}
        old_nodes={}
        for nid in old_ids:
            node=catalog['nodes'].pop(nid); old_nodes[nid]=node
            if node['kind']=='choice': replaced_choice_ids.update(o['id'] for o in node['options'])
        base={'eventID':eid,'scene':event['scene'],'activeCastIDs':list(event['activeCastIDs']), 'pose':'neutral','stageBinding':event.get('stageBinding')}
        adjacency={k:[] for k in local}
        new_choices=set()
        for lid, source in local.items():
            kind=source.get('kind'); node=dict(base,id=node_id(lid),kind=kind)
            # F16 multi-beat events: a node that keeps its ID keeps its beat presentation
            # (beat, background, actors on stage) from the compiled event.
            kept=old_nodes.get(node['id'])
            if kept is not None and kept.get('beat') is not None:
                node.update(beat=kept['beat'],scene=kept['scene'],activeCastIDs=list(kept['activeCastIDs']))
            require(node['id'] not in catalog['nodes'], 'Graph node ID collision')
            if kind=='dialogue':
                require({'id','kind','speaker','textKey','next'} <= set(source) <= {'id','kind','speaker','textKey','next','condition','originalTextKey','reactionOf','emotionTag','variants'}, 'Invalid dialogue node fields')
                require(source['speaker']!='@character' or cast_id is not None, 'Neutral graph cannot use character speaker')
                speaker=catalog['casts'][cast_id]['speakerID'] if source['speaker']=='@character' else source['speaker']
                require(speaker in raw['speakers'], 'Unknown graph speaker')
                node.update(speaker=speaker,text=text(source['textKey']),textKey=source['textKey'],next=target(source['next']))
                if 'condition' in source: node['condition']=condition(source['condition'])
                if 'reactionOf' in source:
                    # EV35: a reaction line names its option (template-local ID) and heroine.
                    ref=source['reactionOf']
                    require(isinstance(ref,dict) and set(ref)=={'option','gameCastID'}, 'Invalid reaction reference')
                    node['reactionOf']={'option':choice_id(ref['option']),'gameCastID':cast_id if ref['gameCastID']=='@cast' else ref['gameCastID']}
                if 'emotionTag' in source: node['emotionTag']=source['emotionTag']
                if 'variants' in source:
                    # Keyed lines of a reaction line (F157): text from the template, seed text key kept for tiers.
                    require(isinstance(source['variants'],list) and all(isinstance(v,dict) and {'key','textKey'} <= set(v) <= {'key','textKey','originalTextKey'} for v in source['variants']), 'Invalid variant lines')
                    node['variants']=[{'key':v['key'],'text':text(v['textKey']),'textKey':v.get('originalTextKey',v['textKey'])} for v in source['variants']]
                if 'originalTextKey' in source:
                    require(isinstance(source['originalTextKey'],str) and bool(source['originalTextKey']), 'Invalid original text key')
                    node['textKey']=source['originalTextKey']
                adjacency[lid].append(source['next'])
            elif kind=='choice':
                require(set(source)=={'id','kind','promptKey','options'}, 'Invalid choice node fields')
                require(isinstance(source['options'],list) and len(source['options'])>=2,'Choice requires alternatives')
                node.update(prompt=text(source['promptKey']),options=[])
                for index, option in enumerate(source['options']):
                    require(isinstance(option,dict) and {'id','textKey','next','requires','effects'} <= set(option) <= {'id','textKey','next','requires','effects','emotionShift'}, 'Invalid choice option fields')
                    require(isinstance(option['id'],str) and option['id'] and option['id'].replace('_','').replace('-','').isalnum(),'Invalid option ID')
                    oid=choice_id(option['id']); require(oid not in new_choices, 'Duplicate graph choice ID'); new_choices.add(oid)
                    row={'id':oid,'text':text(option['textKey']),'next':target(option['next']), 'requires':condition(option['requires']),'effects':effects(option['effects']),'displayOrder':index}
                    if 'emotionShift' in option:   # F149: per heroine, the rule's rows; `when` like any condition
                        row['emotionShift']={cid:dict(copy.deepcopy(cell),**({'when':condition(cell['when'])} if cell.get('when') is not None else {}))
                                             for cid,cell in option['emotionShift'].items()}
                    node['options'].append(row)
                    adjacency[lid].append(option['next'])
                require(any(o['requires'] is None for o in node['options']), 'Choice requires an unconditional fallback')
            elif kind=='branch':
                require(set(source)=={'id','kind','cases','otherwise'}, 'Invalid branch fields')
                require(isinstance(source['cases'],list) and bool(source['cases']), 'Empty branch')
                node['cases']=[]; priorities=set()
                for case in source['cases']:
                    require(isinstance(case,dict) and set(case)=={'priority','when','next'}, 'Invalid branch case')
                    require(type(case['priority']) is int and case['priority'] not in priorities, 'Ambiguous branch priority')
                    require(case['when'] is not None, 'Unconditional branch case belongs in otherwise')
                    priorities.add(case['priority'])
                    node['cases'].append({'priority':case['priority'],'when':condition(case['when']),'next':target(case['next'])})
                    adjacency[lid].append(case['next'])
                node['cases'].sort(key=lambda x:x['priority'])
                node['otherwise']=target(source['otherwise']); adjacency[lid].append(source['otherwise'])
            else:
                require(kind=='complete' and set(source)=={'id','kind'}, 'Unknown graph node kind')
            catalog['nodes'][node['id']]=node
        require(set(choice_map) <= {o['id'] for n in local.values() for o in n.get('options',[])}, 'Unknown stable choice mapping key')
        require(not (new_choices & (set(catalog['nodes']) | (catalog['choiceIDs']-replaced_choice_ids))), 'Graph choice ID collision')
        catalog['choiceIDs'].difference_update(replaced_choice_ids); catalog['choiceIDs'].update(new_choices)
        # Structural reachability and acyclicity guarantee automatic branch settling
        # terminates. Conditional reachability is separately verified by play witnesses.
        visiting=set(); visited=set()
        def walk(lid):
            require(lid not in visiting, 'Event graph cycles are not supported')
            if lid in visited: return
            visiting.add(lid)
            for nxt in adjacency[lid]: walk(nxt)
            visiting.remove(lid); visited.add(lid)
            require(adjacency[lid] or local[lid]['kind']=='complete', 'Nonterminal dead end')
        walk(template['start'])
        require(visited==set(local), 'Unreachable graph node')
        event['start']=target(template['start'])

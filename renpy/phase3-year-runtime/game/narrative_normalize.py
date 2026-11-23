"""Lossless legacy-event to explicit-node template normalization.

Consumes a validated catalog, never run state. Text/conditions/effects remain
owned by authored event data. No MBTI text is invented by this transformation.
"""
import copy


def normalize_event(catalog, event_id, character_config_id=None):
    event=catalog['events'][event_id]
    source={nid:n for nid,n in catalog['nodes'].items() if n['eventID']==event_id}
    local={nid:'node%04d'%i for i,nid in enumerate(sorted(source))}
    nodes=[];texts={};choice_map={}
    for nid,node in sorted(source.items()):
        lid=local[nid];kind=node['kind'];out={'id':lid,'kind':kind}
        if kind=='dialogue':
            key=lid+'.text';texts[key]=node['text']
            out.update(speaker=node['speaker'],textKey=key,originalTextKey=node['textKey'],next=local[node['next']])
            if node.get('scene') and node['scene']!=event['scene']:
                out['scene']=node['scene']
            if 'condition' in node:out['condition']=copy.deepcopy(node['condition'])
        elif kind=='choice':
            key=lid+'.prompt';texts[key]=node['prompt'];options=[]
            for index,option in enumerate(node['options']):
                oid=lid+'choice%02d'%index;key2=oid+'.label';texts[key2]=option['text'];choice_map[oid]=option['id']
                options.append({'id':oid,'textKey':key2,'next':local[option['next']], 'requires':copy.deepcopy(option.get('requires')),'effects':copy.deepcopy(option.get('effects',[]))})
            out.update(promptKey=key,options=options)
        elif kind!='complete':raise ValueError('Normalize legacy nodes only')
        nodes.append(out)
    template={'version':2,'start':local[event['start']],'nodes':nodes,'text':texts}
    binding={'templateID':'normalized.'+event_id+'.v1','characterConfigID':character_config_id,'gameCastID':event['gameCastID'],
             'nodeIDMap':{v:k for k,v in local.items()},'choiceIDMap':choice_map}
    return template,binding

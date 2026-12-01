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
    # Template-local option IDs first, so a reaction line can name its option (EV35 reactionOf).
    local_choice={option['id']:local[nid]+'choice%02d'%index for nid,node in source.items() if node['kind']=='choice'
                  for index,option in enumerate(node['options'])}
    for nid,node in sorted(source.items()):
        lid=local[nid];kind=node['kind'];out={'id':lid,'kind':kind}
        if kind=='dialogue':
            key=lid+'.text';texts[key]=node['text']
            out.update(speaker=node['speaker'],textKey=key,originalTextKey=node['textKey'],next=local[node['next']])
            if 'condition' in node:out['condition']=copy.deepcopy(node['condition'])
            if node.get('reactionOf'):
                out['reactionOf']={'option':local_choice[node['reactionOf']['option']],'gameCastID':node['reactionOf']['gameCastID']}
            if node.get('emotionTag'):out['emotionTag']=node['emotionTag']
            if node.get('variants'):
                # Keyed lines of a reaction line (F157): text through the template table, seed text key kept.
                out['variants']=[]
                for index,variant in enumerate(node['variants']):
                    vkey=lid+'.variant%02d'%index;texts[vkey]=variant['text']
                    row={'key':variant['key'],'textKey':vkey}
                    if variant.get('textKey'):row['originalTextKey']=variant['textKey']
                    out['variants'].append(row)
        elif kind=='choice':
            key=lid+'.prompt';texts[key]=node['prompt'];options=[]
            for index,option in enumerate(node['options']):
                oid=lid+'choice%02d'%index;key2=oid+'.label';texts[key2]=option['text'];choice_map[oid]=option['id']
                row={'id':oid,'textKey':key2,'next':local[option['next']], 'requires':copy.deepcopy(option.get('requires')),'effects':copy.deepcopy(option.get('effects',[]))}
                if option.get('emotionShift'):row['emotionShift']=copy.deepcopy(option['emotionShift'])   # F149 lookup
                options.append(row)
            out.update(promptKey=key,options=options)
        elif kind!='complete':raise ValueError('Normalize legacy nodes only')
        nodes.append(out)
    template={'version':2,'start':local[event['start']],'nodes':nodes,'text':texts}
    binding={'templateID':'normalized.'+event_id+'.v1','characterConfigID':character_config_id,'gameCastID':event['gameCastID'],
             'nodeIDMap':{v:k for k,v in local.items()},'choiceIDMap':choice_map}
    return template,binding

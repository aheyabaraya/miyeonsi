"""Read-only replay of the *recorded* event path from a validated snapshot.

Final flags are not reused to guess earlier branch outcomes: a choice may have
changed them after a line was shown. The historical transcript is checked against
this contract's DAG and exact authored text. No effect or completion is executed.
"""
import copy


def event_lines(event, snapshot, catalog, evaluate, require):
    owned={nid:n for nid,n in catalog['nodes'].items() if n['eventID']==event['id']}
    options={o['id']:o for n in owned.values() for o in n.get('options',[])}
    record=[r for r in snapshot['transcript'] if r['id'] in owned or r['id'] in options]
    require(event['id'] in snapshot['completedEvents'],'Replay event is not complete')
    require(len({r['id'] for r in record})==len(record),'Replay path repeats a DAG decision/line')
    for row in record:
        if row['id'] in options:
            require(row.get('speaker')=='player' and row.get('text')==options[row['id']]['text'],'Historical choice text mismatch')
        else:
            node=owned[row['id']]
            require(node['kind']=='dialogue' and row.get('speaker')==node['speaker'] and row.get('text')==node['text'],'Historical dialogue mismatch')
    memo={};visiting=set()
    def matches(nid,index):
        key=(nid,index)
        if key in memo:return memo[key]
        require(key not in visiting,'Replay graph cycle');visiting.add(key)
        require(nid in owned,'Replay graph escapes event')
        node=owned[nid];kind=node['kind'];answer=False
        if kind=='complete':answer=index==len(record)
        elif kind=='dialogue':
            if index<len(record) and record[index]['id']==nid:answer=matches(node['next'],index+1)
            elif node.get('condition') is not None:answer=matches(node['next'],index)
        elif kind=='choice':
            selected=next((o for o in node['options'] if index<len(record) and o['id']==record[index]['id']),None)
            if selected is not None:answer=matches(selected['next'],index+1)
        elif kind=='branch':
            answer=any(matches(target,index) for target in [c['next'] for c in node['cases']]+[node['otherwise']])
        else:require(False,'Unsupported replay node')
        visiting.remove(key);memo[key]=answer;return answer
    require(matches(event['start'],0),'Historical transcript is not a complete graph path; never guess missing choices')
    result=[]
    for row in record:
        if row['id'] in options:result.append(dict(copy.deepcopy(row),textKey=row['id']))
        else:
            line=copy.deepcopy(owned[row['id']])
            # Already selected from historical traversal. Do not let the gallery
            # re-evaluate the line using final flags or current run state.
            for key in ('kind','next','eventID','condition'):line.pop(key,None)
            result.append(line)
    return result

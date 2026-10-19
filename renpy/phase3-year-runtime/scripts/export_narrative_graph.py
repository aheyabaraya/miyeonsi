"""Export the actual resolved runtime topology for review/editor consumers."""
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'game'))
from narrative_loader import build_annual_catalog
raw=json.loads((ROOT/'game/data/year.json').read_text())
bundle=json.loads((ROOT/'game/data/narrative/annual-bundle.json').read_text())
cat=build_annual_catalog(raw,bundle)
nodes=[];edges=[]
for nid,node in sorted(cat['nodes'].items()):
    nodes.append({'nodeID':nid,'eventID':node['eventID'],'kind':node['kind'],'textKey':node.get('textKey'), 'condition':node.get('condition')})
    if node['kind']=='dialogue':edges.append({'from':nid,'to':node['next'],'trigger':'advance','effects':[]})
    elif node['kind']=='choice':
        edges.extend({'from':nid,'to':o['next'],'trigger':'choice','choiceID':o['id'],'condition':o.get('requires'),'effects':o.get('effects',[])} for o in node['options'])
    elif node['kind']=='branch':
        edges.extend({'from':nid,'to':c['next'],'trigger':'automatic','priority':c['priority'],'condition':c['when'],'effects':[]} for c in node['cases'])
        edges.append({'from':nid,'to':node['otherwise'],'trigger':'automatic_fallback','effects':[]})
report={'schemaVersion':1,'status':'resolved-private-development-topology','contractFingerprint':cat['contractFingerprint'],
 'scope':{'annualRoutes':1,'events':len(cat['events']),'choices':len(cat['choiceIDs']),'explicitTemplateEvents':list(bundle['bindings']),'productionActivated':False},
 'calendar':raw['calendarEntries'],'boundaries':raw['boundaries'],
 'events':[{'eventID':e['id'],'type':e['type'],'entryNodeID':e['start'],'availability':e['availability'],'activityCost':e.get('activityCost',0),'returnPoint':e.get('returnPoint'),'onComplete':e.get('onComplete',[]),'graphBinding':e.get('graphBinding')} for e in cat['events'].values()],
 'nodes':nodes,'edges':edges,
 'notes':['Legacy events also compile into nodes; only explicitTemplateEvents use author-facing reusable templates.','Calendar and boundary arrays define inter-event flow; complete nodes return to their caller, not arbitrary next event.','Edges show structural connections, not proof that every condition combination is playable.']}
path=ROOT/'docs/phase7/runtime-graph.json';path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print('%s: %d nodes, %d edges, %d events' % (path,len(nodes),len(edges),len(cat['events'])))

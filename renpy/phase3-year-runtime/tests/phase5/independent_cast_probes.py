import sys,json,copy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'game'))
import p2_core as c
r=json.loads((ROOT/'game/data/year.json').read_text());b=json.loads((ROOT/'game/data/narrative/review-bundle.json').read_text())
r['members'].append({'canonicalMemberID':'M04'})
cast=copy.deepcopy(r['casts'][0]);cast.update(gameCastID='cast.02',canonicalMemberID='M04',name='검토용 다른 인물',speakerID='test.other',actorID='test.other',roleMBTI='ENFP');r['casts'].append(cast)
r['speakers']['test.other']={'name':'검토용 다른 인물','actorID':'test.other'}
for p in r['initialProfiles'].values():p['affection']['cast.02']=20
b['characters']['test.other.enfp']={'canonicalMemberID':'M04','profileID':'profile.ENFP','parameterOverrides':{'approach':'private_reflection'},'voiceOverrides':{'reflect':'같은 MBTI, 다른 인물의 독립된 말투.'}}
for o in b['templates']['shared.invitation.v1']['nodes'][1]['options']:o['effects']=[{'kind':'affection','gameCastID':'@cast','amount':5}]
for eid,cid,config in [('p3.common.prologue','cast.01','saeyan.enfp.review'),('p3.common.orientation','cast.02','test.other.enfp')]:
 e=next(e for e in r['events'] if e['id']==eid);e['activeCastIDs']=[cid];e['effectTargets']=[cid];e['graphBinding']={'templateID':'shared.invitation.v1','characterConfigID':config,'gameCastID':cid}
r['narrativeModule']=b;cat=c.compile_catalog(r);s=c.new_run(cat,'검토','two-cast');seen=[];checked=[]
for _ in range(150):
 if 'p3.common.orientation' in s['completedEvents']:break
 n=c.current_node(s,cat)
 if s['mode']=='calendar':cmd=c.command_for(s,'begin')
 elif s['mode']=='agenda':cmd=c.command_for(s,'rest')
 elif s['mode']=='night':cmd=c.command_for(s,'next_day')
 elif s['mode']=='story':
  seen.append(n['id'])
  if n['kind']=='choice':
   cmd=c.command_for(s,'choose',n['options'][0]['id']);before=copy.deepcopy(s)
  else:cmd=c.command_for(s,'advance')
 else:raise AssertionError(s['mode'])
 s,_=c.execute(s,cat,cmd)
 if cmd['kind']=='choose' and '.module.' in cmd['itemID']:
  target=cat['narrativeBindings'][before['cursor']['eventID']]['gameCastID'];other='cast.02' if target=='cast.01' else 'cast.01'
  assert s['relationships'][other]==before['relationships'][other]
  assert s['relationships'][target]['affection']==before['relationships'][target]['affection']+5
  assert c.validate_state(json.loads(json.dumps(s)),cat);checked.append(target)
else:raise AssertionError('did not finish')
assert checked==['cast.01','cast.02']
assert 'p3.common.prologue.module.active' in seen and 'p3.common.orientation.module.reflect' in seen
assert any(t['text']=='같은 MBTI, 다른 인물의 독립된 말투.' for t in s['transcript'])
out={'status':'PASS','syntheticFixtureNotProductionCast':True,'sameMBTIDifferentCanonicalMembers':['M01','M04'],'boundCastChecks':checked,'overrideChangedBranch':True,'separateVoiceRendered':True,'saveRoundTripsValid':True}
(ROOT/'evidence/phase5-independent/cast-probes.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))

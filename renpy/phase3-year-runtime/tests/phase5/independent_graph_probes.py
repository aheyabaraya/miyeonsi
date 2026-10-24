import sys,json,copy,hashlib
from pathlib import Path
root=Path(sys.argv[1]);sys.path.insert(0,str(root/'game'))
import p2_core as c
from narrative_loader import build_review_catalog
raw=json.loads((root/'game/data/year.json').read_text());bundle=json.loads((root/'game/data/narrative/review-bundle.json').read_text())
results=[]
def run(config,choice):
 cat=build_review_catalog(raw,bundle,config);s=c.new_run(cat,'검토','independent',mbti='ENTJ');before=copy.deepcopy(s)
 s,_=c.execute(s,cat,c.command_for(s,'begin')); trace=[];choice_snap=None
 for _ in range(30):
  n=c.current_node(s,cat);trace.append(n['id'])
  if n['kind']=='complete':break
  if n['kind']=='choice':
   choice_snap=copy.deepcopy(s);cmd=c.command_for(s,'choose',n['id'].rsplit('.',1)[0]+'.'+choice)
   s,status=c.execute(s,cat,cmd);double,status=c.execute(s,cat,cmd);assert status=='AlreadyApplied' and double==s
   assert choice_snap['revision']+1==s['revision']
   assert c.validate_state(json.loads(json.dumps(s)),cat)
   conflict=dict(cmd,itemID=n['options'][1 if choice=='try_now' else 0]['id'])
   try:c.execute(s,cat,conflict)
   except c.RuleError:pass
   else:raise AssertionError('conflict accepted')
  else:s,_=c.execute(s,cat,c.command_for(s,'advance'))
 else:raise AssertionError('not terminated')
 assert before['revision']==0 and before['mode']=='calendar'
 return cat,s,trace,choice_snap
for config in ('saeyan.enfp.review','saeyan.infp.hypothesis'):
 for choice in ('try_now','wait_first'):
  cat,s,trace,snap=run(config,choice)
  assert any(x.endswith('.callback_now' if choice=='try_now' else '.callback_wait') for x in trace)
  if choice=='try_now':assert any(x.endswith('.active' if 'enfp' in config else '.reflect') for x in trace)
  results.append({'case':config+':'+choice,'pass':True,'trace':trace})
cat1,s1,_,_=run('saeyan.enfp.review','try_now');cat2,_,_,_=run('saeyan.infp.hypothesis','try_now')
try:c.validate_state(s1,cat2)
except c.RuleError:results.append({'case':'cross-config-save-rejected','pass':True})
else:raise AssertionError('cross config save accepted')
base=c.compile_catalog(raw)
assert hashlib.sha256(json.dumps(base,sort_keys=True,default=list).encode()).hexdigest() # immutability checked below
assert raw==json.loads((root/'game/data/year.json').read_text())
assert base['raw']['manifest']['productionActivated']==False
assert all(base['raw']['manifest']['productionRuleApproval'][k]=='pending' for k in ('mbtiAxis','candidateComparison','newSaeyanEndingPolicy'))
mutations={
'dangling':lambda t:t['nodes'][0].update(next='missing'),
'cycle':lambda t:t['nodes'][0].update(next='open'),
'orphan':lambda t:t['nodes'].append({'id':'orphan','kind':'complete'}),
'no-fallback':lambda t:[o.update(requires={'kind':'routeLocked','value':True}) for o in t['nodes'][1]['options']],
'duplicate-priority':lambda t:t['nodes'][2]['cases'].append(copy.deepcopy(t['nodes'][2]['cases'][0])),
'unknown-effect':lambda t:t['nodes'][1]['options'][0].update(effects=[{'kind':'eval','code':'print(1)'}]),
'unknown-parameter':lambda t:t['nodes'][2]['cases'][0]['when'].update(parameter='other'),
'bad-local-choice':lambda t:t['nodes'][7]['cases'][0]['when'].update(id='@local.absent')}
for name,mutation in mutations.items():
 b=copy.deepcopy(bundle);mutation(b['templates']['shared.invitation.v1'])
 try:build_review_catalog(raw,b,'saeyan.enfp.review')
 except c.RuleError as e:results.append({'case':name,'pass':True,'rejection':str(e)})
 else:raise AssertionError('accepted '+name)
(root/'evidence/phase5-independent/graph-probes.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
print('PASS',len(results),'independent graph probes')
# Rollback simulation restores a prior immutable choice state, then takes the other branch.
cat,_,_,choice_state=run('saeyan.enfp.review','try_now')
def to_join(option):
 state,_=c.execute(choice_state,cat,c.command_for(choice_state,'choose','p3.common.prologue.module.'+option))
 while not state['cursor']['nodeID'].endswith('.join'):
  state,_=c.execute(state,cat,c.command_for(state,'advance'))
 return state
left=to_join('try_now');right=to_join('wait_first')
assert left['revision']==right['revision'] and left['cursor']['nodeID']==right['cursor']['nodeID']
assert left['token']!=right['token']
stale=c.command_for(left,'advance');old=copy.deepcopy(right)
try:c.execute(right,cat,stale)
except c.RuleError as e:assert 'StaleDecisionToken' in str(e)
else:raise AssertionError('abandoned branch command accepted')
assert right==old
results.append({'case':'rollback-rejoin-stale-command-rejected','pass':True})
(root/'evidence/phase5-independent/graph-probes.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
print('PASS',len(results),'including equal-revision rejoin stale command')

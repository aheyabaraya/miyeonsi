"""Independent annual adapter/core audit. Cloud Python only; no native claims.
Authored source and production code are read-only. This runner has its own legal
command driver and effect/condition oracle; it imports no author test helpers.
"""
import copy, hashlib, importlib.util, itertools, json, pathlib, subprocess, sys, unittest
BASE=pathlib.Path('/workspace/scratch/722857ae7f37')
ROOT=BASE/'production-work/phase3-year-runtime'
OUT=BASE/'reconcile_mvp/phase3-runtime-review'
sys.path.insert(0,str(ROOT/'game'))
import p2_core as C
RAW=json.loads((ROOT/'game/data/year.json').read_text())
DRAFT=json.loads((BASE/'production-work/phase3-saeyan-year/data/saeyan-year.draft.json').read_text())
CAT=C.compile_catalog(RAW)
AUTH={e['id']:e for e in DRAFT['events']}
HASHES={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ['game/p2_core.py','scripts/compile_year.py','game/data/year.json']}
COUNTS={'assertions':0,'legalTransitions':0,'authoredFields':0,'compiledLines':0,'compiledOptions':0}
RUNS=[]

def check(v,msg):
 COUNTS['assertions']+=1
 if not v:raise AssertionError(msg)
def same(a,b,msg):check(a==b,msg)
def score(s):return s['relationships']['cast.01']['affection']
def cond(c,s):
 if c is None:return True
 k=c['kind'];v=c.get('value',True)
 if k=='all':return all(cond(x,s) for x in c['conditions'])
 if k=='any':return any(cond(x,s) for x in c['conditions'])
 if k=='not':return not cond(c['condition'],s)
 if k=='flag':return (s['flags'] if c['scope']=='world' else s['relationships'][c['gameCastID']]['flags']).get(c['id'],False)==v
 if k=='clue':return (c['id'] in s['mystery']['clues'])==v
 if k=='completedEvent':return (c['id'] in s['completedEvents'])==v
 if k=='choiceMade':return any(x['id']==c['id'] for x in s['transcript'])==v
 if k=='affectionAtLeast':return s['relationships'][c['gameCastID']]['affection']>=v
 if k=='bondAtLeast':return s['buddy']['bond']>=v
 if k=='endingReason':return (s.get('ending') or {}).get('reason')==v
 if k=='routeLocked':return bool(s['route']['chosenRouteID'])==v
 raise AssertionError(k)

def oracle_effects(s,effects):
 result={k:copy.deepcopy(s[k]) for k in ('relationships','flags','mystery','buddy')};deltas=[]
 for e in effects:
  k=e['kind'];change=copy.deepcopy(e)
  if k in ('affection','bond'):
   obj=result['relationships'][e['gameCastID']] if k=='affection' else result['buddy'];key='affection' if k=='affection' else 'bond';old=obj[key];obj[key]=min(100,max(0,old+e['amount']));change['amount']=obj[key]-old
  elif k=='flag':
   obj=result['flags'] if e['scope']=='world' else result['relationships'][e['gameCastID']]['flags'];obj[e['id']]=e['value']
  elif k=='clue':
   if e['id'] not in result['mystery']['clues']:result['mystery']['clues'].append(e['id'])
  else:raise AssertionError(k)
  deltas.append(change)
 return result,deltas

def cmd(s,k='advance',item=None,**kw):return C.command_for(s,k,item,**kw)
def step(s,k='advance',item=None,cat=CAT,**kw):return C.execute(s,cat,cmd(s,k,item,**kw))[0]

def availability(s):
 if s['mode']!='agenda':return set()
 day=next(e for e in DRAFT['calendarEntries'] if e['id']==s['calendar']['entryID']);r=set()
 for e in DRAFT['events']:
  if e['type']!='activity':continue
  a=e['availability'];cid=e['gameCastID']
  if not a['notBefore']<=day['date']<=a['notAfter']:continue
  if any(o['eventID']==e['id'] for o in s['occurrences'].values()):continue
  if not set(a['prerequisiteEventIDs'])<=set(s['completedEvents']):continue
  if a.get('requiresIntroduction') and not s['relationships'][cid]['flags'].get('introduced'):continue
  if a.get('requiresWorldFlag') and not s['flags'].get(a['requiresWorldFlag']):continue
  if a.get('requiresSelectedRouteID') and s['route']['chosenRouteID']!=a['requiresSelectedRouteID']:continue
  if cid and s['route']['chosenGameCastID'] not in (None,cid):continue
  if s['calendar']['activitySpent']+e['activityCost']>day['activityBudget']:continue
  r.add(e['id'])
 return r

def schedule(initial,comparison):
 n=max(0,(80+(5 if comparison=='gt' else 0)-initial)//5-8)
 # Independently encoded published 17-action minimum witness; never state injection.
 base={'2024-02-23':['archive','b01'],'2024-03-08':['a01','a02'],'2024-03-29':['a03','a04'],
 '2024-04-19':['a05','b02'],'2024-05-24':['a06','recording'],'2024-06-21':['a07','b03'],
 '2024-07-19':['a08','a09'],'2024-08-23':['b04','b05'],'2024-11-15':['current']}
 def ident(a):return 'p3.saeyan.'+a if a.startswith('a') and a[1:].isdigit() else 'p3.naingi.'+a if a.startswith('b') else 'p3.investigate.'+a
 return {d:[ident(a) for a in es if not (a.startswith('a') and a[1:].isdigit() and int(a[1:])>n)] for d,es in base.items()}

class Driver:
 def __init__(self,initial=0,comparison='gt',outcome='happy',label=None,decline=False,retain=False):
  self.initial=initial;self.comparison=comparison;self.outcome=outcome;self.decline=decline;self.retain=retain
  self.label=label or 'independent-%s-%s-%s'%(initial,comparison,outcome)
  self.s=C.new_run(CAT,'독립 검수',self.label,mbti='ISFP',profile_id='qa.initial.'+str(initial),comparison=comparison)
  self.schedule={} if outcome=='early_close' and not decline else schedule(initial,comparison)
  self.checkpoints={};self.commands=[];self.activities=[];self.dates=[];self.gate=None;self.final=None
 def option(self,s):
  node=C.current_node(s,CAT);opts=[o for o in node['options'] if cond(o.get('requires'),s)]
  if node['eventID']=='p3.saeyan.finale':return next(o for o in opts if o['id'].endswith('.identify' if self.outcome=='happy' else '.unresolved'))
  effects=lambda o,k:sum(e['amount'] for e in o.get('effects',[]) if e['kind']==k)
  if any(e['kind']=='affection' for o in opts for e in o.get('effects',[])):
   return next(o for o in opts if effects(o,'affection')==0) if self.outcome=='early_close' and not self.decline else max(opts,key=lambda o:effects(o,'affection'))
  if any(e['kind']=='bond' for o in opts for e in o.get('effects',[])):
   return min(opts,key=lambda o:effects(o,'bond')) if self.outcome=='bad' else max(opts,key=lambda o:effects(o,'bond'))
  return opts[0]
 def advance(self):
  s=self.s;m=s['mode'];date=CAT['calendar'][s['calendar']['entryID']]['date'];effects=[]
  if not self.dates or self.dates[-1]!=date:self.dates.append(date)
  if m=='calendar':command=cmd(s,'begin')
  elif m=='story':
   node=C.current_node(s,CAT);eid=node['eventID']
   if self.retain:self.checkpoints.setdefault((eid,node['kind']),s)
   if node['kind']=='choice':
    option=self.option(s);command=cmd(s,'choose',option['id']);effects=option.get('effects',[])
   else:
    command=cmd(s)
    if node['kind']=='complete':effects=AUTH[eid].get('onComplete',[])
    elif node['kind']=='dialogue':same(C.evaluate(node.get('condition'),s,CAT),cond(node.get('condition'),s),'condition evaluator parity');check(cond(node.get('condition'),s),'false conditional shown')
  elif m=='agenda':
   if self.retain:self.checkpoints.setdefault((date,'agenda',s['calendar']['activitySpent']),s)
   same({e['id'] for e in C.available_events(s,CAT)},availability(s),'independent dated availability')
   day=self.schedule.get(date,[]);pos=s['calendar']['activitySpent']
   if pos<len(day):
    check(day[pos] in availability(s),'authored scheduled activity available');command=cmd(s,'activity',day[pos]);self.activities.append((date,day[pos]))
   else:command=cmd(s,'rest')
  elif m=='night':command=cmd(s,'next_day')
  elif m=='boundary':
   self.gate=s;check('p3.common.exam' in s['completedEvents'],'exam complete before gate');check('p3.saeyan.entry' not in s['completedEvents'],'entry after gate');same(s['calendar']['activitySpent'],0,'October budget unspent before gate')
   same({e['id'] for e in C.available_events(s,CAT)},set(),'no gate activities');before=copy.deepcopy(s);choices=C.query_route_candidates(s,CAT);same(s,before,'read-only route query')
   expected=(score(s)>80 if self.comparison=='gt' else score(s)>=80);same(bool(choices['eligible']),expected,'explicit threshold')
   if self.outcome=='early_close' or self.decline:command=cmd(s,'decline')
   else:command=cmd(s,'lock_route','route.01',boundaryID=s['pendingBoundaryID'],gameCastID='cast.01')
  else:raise AssertionError(m)
  expected,deltas=oracle_effects(s,effects)
  before=hashlib.sha256(json.dumps(s,sort_keys=True).encode()).hexdigest();after,status=C.execute(s,CAT,command)
  same(status,'Committed','committed');same(s['revision']+1,after['revision'],'single revision');same(hashlib.sha256(json.dumps(s,sort_keys=True).encode()).hexdigest(),before,'input not mutated')
  for k,v in expected.items():same(after[k],v,'per-effect ordered/clamped state '+k)
  same(after['lastChanges'],deltas,'actual deltas preserved')
  check(C.validate_state(json.loads(json.dumps(after)),CAT),'JSON round-trip valid')
  COUNTS['legalTransitions']+=1;self.commands.append(command);self.s=after;return after
 def finish(self):
  for _ in range(2000):
   if self.s['mode']=='ending':break
   self.advance()
  else:raise AssertionError('driver exceeded bound')
  s=self.s;self.final=s
  same(s['ending']['kind'],self.outcome,'requested representative result')
  check(s['endingSeen'],'ending fully read')
  if self.outcome!='early_close':
   same(self.dates,[x['date'] for x in DRAFT['calendarEntries']],'all fourteen authored dates');same(s['calendar']['activitySpent'],0,'final spent0');same(C.activity_budget(s,CAT),0,'final budget0');same(C.available_events(s,CAT),[],'final no activities')
  else:same(s['ending']['reason'],'explicit_decline' if self.decline else 'no_eligible_routes','early close reason')
  same(len(s['completedEvents']),len(set(s['completedEvents'])),'events exactly once');check(sum(o['cost'] for o in s['occurrences'].values())<=26,'annual shared slot budget')
  RUNS.append({'label':self.label,'initial':self.initial,'comparison':self.comparison,'outcome':self.outcome,'commands':len(self.commands),'gateAffection':score(self.gate),'finalAffection':score(s),'finalBond':s['buddy']['bond'],'activities':self.activities,'freshStart':True,'stateInjection':False,'dates':self.dates})
  return s

class Audit(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.happy=Driver(0,'gt','happy',retain=True);cls.happy.finish()
  cls.hidden=Driver(0,'gte','hidden');cls.hidden.finish()
  cls.bad=Driver(30,'gt','bad');cls.bad.finish()
  cls.early=Driver(30,'gte','early_close');cls.early.finish()
  cls.highhappy=Driver(40,'gt','happy');cls.highhappy.finish()
  cls.highhidden=Driver(40,'gte','hidden');cls.highhidden.finish()
  cls.declined=Driver(40,'gte','early_close',decline=True);cls.declined.finish()
 def reject(self,state,command,cat=CAT):
  before=copy.deepcopy(state)
  with self.assertRaises(C.RuleError):C.execute(state,cat,command)
  self.assertEqual(state,before)
 def badcatalog(self,mutator):
  raw=copy.deepcopy(RAW);mutator(raw)
  with self.assertRaises((C.RuleError,ValueError,TypeError,KeyError)):C.compile_catalog(raw)
 def test_01_source_semantic_parity(self):
  source=BASE/'production-work/phase3-saeyan-year/data/saeyan-year.draft.json'
  same(hashlib.sha256(source.read_bytes()).hexdigest(),'45a66a1c814b087c5f1601c58da076714fe6c7dd76d64677633c21264de9c0ad','immutable source')
  same(len(RAW['events']),len(DRAFT['events']),'event registry parity')
  for old,new in zip(DRAFT['events'],RAW['events']):
   for k,v in old.items():same(new[k],v,'authored field '+old['id']+'/'+k);COUNTS['authoredFields']+=1
  same(RAW['worldFlags'],DRAFT['worldFlags'],'world flags');same(RAW['relationshipFlags'],DRAFT['relationshipFlags'],'relation flags');same(RAW['clues'],DRAFT['clues'],'clues')
  for a,b in zip(DRAFT['calendarEntries'],RAW['calendarEntries']):
   for k,v in a.items():
    if k=='mandatoryEvents':v=[CAT['routes']['route.01']['milestones'][e.split('.',1)[1]] if e.startswith('@selected.') else e for e in b[k]];same(v,a[k],'calendar milestone expansion')
    else:same(v,b[k],'calendar field '+k)
 def test_02_compiled_graph_preserves_every_line_option_effect(self):
  all_lines=set();all_options=set()
  for e in DRAFT['events']:
   def chain(lines,tail,reason=None):
    ids=[x['id'] for x in lines]
    for i,l in enumerate(lines):
     node=CAT['nodes'][l['id']];same(node['kind'],'dialogue','line kind');same(node['eventID'],e['id'],'line owner');same(node['next'],ids[i+1] if i+1<len(ids) else tail,'ordered graph edge')
     for k,v in l.items():same(node[k],v,'compiled line authored '+k)
     if reason:same(node['condition'],{'kind':'endingReason','value':reason},'reason guard')
     all_lines.add(l['id']);COUNTS['compiledLines']+=1
    return ids[0] if ids else tail
   tail=chain(e.get('after',[]),e['id']+'.complete')
   if e.get('choice'):
    authored=e['choice'];node=CAT['nodes'][authored['id']];same(node['prompt'],authored['prompt'],'prompt');same([o['id'] for o in node['options']],[o['id'] for o in authored['options']],'option order')
    for old,new in zip(authored['options'],node['options']):
     for k,v in old.items():same(new[k],v,'compiled option '+k)
     same(new['next'],chain(old.get('response',[]),tail),'response head');all_options.add(old['id']);COUNTS['compiledOptions']+=1
    tail=authored['id']
   tail=chain(e['lines'],tail)
   for reason,lines in reversed(list(e.get('reasonVariantLines',{}).items())):tail=chain(lines,tail,reason)
   same(CAT['events'][e['id']]['start'],tail,'event entry chain')
  same(all_lines,{n['id'] for n in CAT['nodes'].values() if n['kind']=='dialogue'},'no missing or injected dialogue');same(len(all_lines),988,'988 lines');same(all_options,CAT['choiceIDs'],'all choices preserved');same(len(all_options),97,'97 choices')
 def test_03_scope_stays_development(self):
  self.assertFalse(RAW['manifest']['productionActivated']);self.assertEqual(RAW['manifest']['officialEndingsComplete'],0)
  self.assertTrue(all(RAW['manifest']['productionRuleApproval'][k]=='pending' for k in ['mbtiAxis','candidateComparison','newSaeyanEndingPolicy']))
  self.assertEqual(RAW['rules']['endingPolicy'],'comparison-B-development-only');self.assertEqual(set(RAW['initialProfiles']),{'qa.initial.0','qa.initial.30','qa.initial.40'})
  for mutate in [lambda r:r['manifest'].__setitem__('productionActivated',True),lambda r:r['manifest'].__setitem__('officialEndingsComplete',48),lambda r:r['rules'].__setitem__('endingPolicy','A'),lambda r:r['manifest']['productionRuleApproval'].__setitem__('mbtiAxis','approved')]:self.badcatalog(mutate)
 def test_04_catalog_rejects_bad_milestones_dates_and_targets(self):
  for mutate in [lambda r:r['routes'][0]['milestones'].__setitem__('repair','p3.saeyan.entry'),lambda r:r['routes'][0]['milestoneOrder'].reverse(),lambda r:r['calendarEntries'][0]['mandatoryEvents'].append('p3.common.prologue'),lambda r:r['calendarEntries'][-1]['mandatoryEvents'].append('p3.saeyan.finale'),lambda r:r['routes'][0]['milestones'].__setitem__('future','p3.naingi.b01'),lambda r:r['events'][0]['lines'][0].__setitem__('eventID','p3.saeyan.meet'),lambda r:r['events'][0]['lines'][0].__setitem__('condition',{'kind':'eval','script':'1'}),lambda r:r['events'][0]['choice']['options'][0]['effects'].append({'kind':'affection','amount':5}),lambda r:r['events'][0]['choice']['options'][0]['effects'].append({'kind':'affection','amount':5,'gameCastID':'cast.01'}),lambda r:r['events'][0]['choice']['options'][0]['effects'].append({'kind':'flag','id':'introduced','scope':'world','value':True})]:self.badcatalog(mutate)
  for key,val in [('notBefore','2024-04-01'),('notAfter','2024-02-23'),('prerequisiteEventIDs',['missing']),('requiresWorldFlag','made_up'),('arbitrary',True)]:
   def mutate(r,key=key,val=val):
    e=next(e for e in r['events'] if e['id']=='p3.investigate.current');e['availability'][key]=val;e['activity']=dict(e['availability'],cost=e['activityCost'])
   self.badcatalog(mutate)
 def test_05_common_activities_world_scopes_and_actual_unlocks(self):
  for eid in ['p3.naingi.b01','p3.investigate.archive','p3.investigate.recording','p3.investigate.current']:
   e=CAT['events'][eid];self.assertIsNone(e['gameCastID']);self.assertEqual(e['effectTargets'],[])
  a=self.happy.checkpoints[('2024-02-23','agenda',0)];self.assertNotIn('p3.investigate.current',availability(a));self.reject(a,cmd(a,'activity','p3.investigate.current'))
  later=self.happy.checkpoints[('2024-11-15','agenda',0)];self.assertIn('p3.investigate.current',availability(later));self.assertIsNotNone(later['route']['chosenRouteID'])
  self.assertIn('p3.naingi.b06',availability(later));self.assertFalse(later['flags'].get('identity_revealed',False))
  no_prereq=copy.deepcopy(CAT);no_prereq['events']['p3.investigate.current']['availability']['requiresWorldFlag']='identity_revealed'
  self.reject(later,cmd(later,'activity','p3.investigate.current'),no_prereq)
 def test_06_stale_card_and_atomic_failure(self):
  a=self.happy.checkpoints[('2024-02-23','agenda',0)];stale=cmd(a,'activity','p3.investigate.archive');b=step(a,'rest');self.reject(b,stale)
  choice=self.happy.checkpoints[('p3.saeyan.meet','choice')];bad=copy.deepcopy(CAT);node=bad['nodes'][choice['cursor']['nodeID']];opt=node['options'][0];opt['effects']=[{'kind':'affection','gameCastID':'cast.01','amount':5},{'kind':'flag','scope':'world','id':'identity_revealed','value':True}]
  self.reject(choice,cmd(choice,'choose',opt['id']),bad)
 def test_07_same_token_retry_payload_conflict_and_old_receipt(self):
  a=self.happy.checkpoints[('p3.saeyan.meet','choice')];node=C.current_node(a,CAT);command=cmd(a,'choose',node['options'][0]['id']);b,status=C.execute(a,CAT,command)
  c,status=C.execute(b,CAT,command);self.assertIs(c,b);self.assertEqual(status,'AlreadyApplied');self.reject(b,{**command,'itemID':node['options'][1]['id']})
  for _ in range(3):b=step(b)
  self.assertEqual(C.execute(b,CAT,command),(b,'AlreadyApplied'))
 def test_08_reconvergence_history_and_qa_token_isolation(self):
  a=self.happy.checkpoints[('p3.saeyan.meet','choice')];branches=[]
  for o in [C.current_node(a,CAT)['options'][0],C.current_node(a,CAT)['options'][-1]]:
   s=step(a,'choose',o['id'])
   while C.current_node(s,CAT)['kind']!='complete':s=step(s)
   branches.append(s)
  x,y=branches;self.assertEqual(x['cursor']['nodeID'],y['cursor']['nodeID']);self.assertEqual(x['revision'],y['revision']);self.assertEqual(score(x),score(y));self.assertNotEqual(x['historyDigest'],y['historyDigest']);self.assertNotEqual(x['token'],y['token']);self.reject(y,cmd(x))
  with self.assertRaisesRegex(C.RuleError,'StaleDecisionToken'):C.execute(y,CAT,cmd(x))
  states=[C.new_run(CAT,'검수','same-run',profile_id='qa.initial.'+str(n),comparison=cmp) for n,cmp in itertools.product([0,30,40],['gt','gte'])]
  self.assertEqual(len({s['token'] for s in states}),6)
  for s in states[1:]:self.reject(s,cmd(states[0],'begin'))
 def test_09_corrupt_cursor_caller_occurrence_rejection(self):
  a=self.happy.checkpoints[('p3.saeyan.meet','dialogue')]
  mutations=[lambda s:s['cursor'].__setitem__('returnPoint',{'mode':'agenda'}),lambda s:s['cursor']['returnPoint'].__setitem__('index',0),lambda s:s['cursor']['returnPoint'].__setitem__('extra',True),lambda s:s['calendar'].__setitem__('mandatoryIndex',0),lambda s:s['cursor'].__setitem__('gameCastID',None),lambda s:s['occurrences'][s['cursor']['occurrenceID']].__setitem__('entryID',CAT['calendarOrder'][-1]),lambda s:s['occurrences'][s['cursor']['occurrenceID']].__setitem__('cost',1),lambda s:s['occurrences'][s['cursor']['occurrenceID']].__setitem__('completed',True)]
  for mutate in mutations:
   s=copy.deepcopy(a);mutate(s);s['token']=C.token(s)
   with self.assertRaises(C.RuleError):C.validate_state(s,CAT)
  s=copy.deepcopy(a);oid=s['cursor']['occurrenceID'];s['occurrences']['fabricated']=s['occurrences'].pop(oid);s['cursor']['occurrenceID']='fabricated';s['token']=C.token(s)
  with self.assertRaises(C.RuleError):C.validate_state(s,CAT)
 def test_10_historical_budget_future_occurrence_and_receipt_digest(self):
  a=self.happy.final
  for mutate in [lambda s:s['receipts'][next(iter(s['receipts']))].__setitem__('fingerprint','tampered'),lambda s:s.__setitem__('historyDigest','0'*64),lambda s:s['completedEvents'].append(s['completedEvents'][0]),lambda s:s['calendar'].__setitem__('activitySpent',1),lambda s:s['relationships']['cast.01'].__setitem__('affection',101)]:
   s=copy.deepcopy(a);mutate(s);s['token']=C.token(s)
   with self.assertRaises(C.RuleError):C.validate_state(s,CAT)
  s=copy.deepcopy(a);day=CAT['calendarOrder'][0];oid=day+'/rest/1';s['occurrences'][oid]={'eventID':None,'entryID':day,'gameCastID':None,'cost':1,'completed':True};s['completedOccurrences'].append(oid)
  with self.assertRaises(C.RuleError):C.validate_state(s,CAT)
 def test_11_old_future_versions_contract_and_profile_rejection(self):
  for key in C.VERSIONS:
   s=copy.deepcopy(self.happy.final);s[key]=999 if key=='schemaVersion' else 'legacy-or-future'
   with self.assertRaises(C.RuleError):C.validate_state(s,CAT)
  cat=copy.deepcopy(RAW);cat['events'][0]['lines'][0]['text']+='!';changed=C.compile_catalog(cat)
  with self.assertRaises(C.RuleError):C.validate_state(self.happy.final,changed)
  for profile in [{'profileSchemaVersion':1,'records':{}},{'profileSchemaVersion':999,'records':{}}]:
   with self.assertRaises(C.RuleError):C.profile_unlock(profile,self.happy.final,CAT)
 def test_12_replay_first_snapshot_isolated_and_all_ending_ids(self):
  profile=C.new_profile()
  for d in [self.happy,self.hidden,self.bad,self.early]:profile=C.profile_unlock(profile,d.final,CAT)
  self.assertEqual(len(profile['records']),4);before=copy.deepcopy(profile);updated=C.profile_unlock(profile,self.highhappy.final,CAT);self.assertEqual(updated,before)
  for eid in profile['records']:
   replay=C.get_ending_replay(eid,profile,CAT);self.assertEqual(replay['record'],profile['records'][eid]['snapshot']);replay['record']['relationships'].clear();replay['event']['lines'].clear();self.assertEqual(profile,before)
  other=C.new_profile();self.assertEqual(other['records'],{});self.assertFalse(any('test.route.' in k for k in profile['records']))
  with self.assertRaises(C.RuleError):C.get_ending_replay('test.route.04.happy',profile,CAT)
 def test_13_early_replay_preserves_first_reason(self):
  profile=C.profile_unlock(C.new_profile(),self.early.final,CAT);eid=self.early.final['ending']['endingID'];updated=C.profile_unlock(profile,self.declined.final,CAT);self.assertEqual(updated,profile)
  event=C.get_ending_replay(eid,updated,CAT)['event'];expected=AUTH[self.early.final['ending']['eventID']]['reasonVariantLines']['no_eligible_routes'];self.assertEqual(event['lines'][:len(expected)],expected)
 def test_14_fresh_python_resume_and_exact_retry(self):
  checkpoints=[self.happy.gate,self.happy.checkpoints[('p3.saeyan.finale','choice')],self.happy.checkpoints[('p3.saeyan.ending.happy','complete')]]
  for s in checkpoints:
   if s['mode']=='boundary':command=cmd(s,'lock_route','route.01',boundaryID=s['pendingBoundaryID'],gameCastID='cast.01')
   elif C.current_node(s,CAT)['kind']=='choice':command=cmd(s,'choose','p3.saeyan.finale.choice.identify')
   else:command=cmd(s)
   program="import json,sys;sys.path.insert(0,sys.argv[1]);import p2_core as c;d=json.load(sys.stdin);cat=c.compile_catalog(d['raw']);r,status=c.execute(d['state'],cat,d['command']);again,s2=c.execute(r,cat,d['command']);print(json.dumps([r,status,again==r,s2]))"
   proc=subprocess.run([sys.executable,'-c',program,str(ROOT/'game')],input=json.dumps({'raw':RAW,'state':s,'command':command}),text=True,capture_output=True,check=True)
   result=json.loads(proc.stdout);expected,status=C.execute(s,CAT,command);self.assertEqual(result,[expected,status,True,'AlreadyApplied'])
 def test_15_b_policy_unit_truth_table_not_reachability(self):
  source=self.happy.checkpoints[('p3.saeyan.finale','complete')]
  for high,identity,bond in itertools.product([False,True],repeat=3):
   s=copy.deepcopy(source);s['relationships']['cast.01']['affection']=100 if high else 95;s['buddy']['bond']=100 if bond else 95;s['flags']['identity_revealed']=identity;s['token']=C.token(s)
   C.validate_state(s,CAT);result=step(s);expected='happy' if high and identity else 'hidden' if high and bond and not identity else 'bad';self.assertEqual(result['ending']['kind'],expected)
 def test_16_readonly_deadline_and_no_future_reward_guidance(self):
  for s in [self.happy.checkpoints[('2024-02-23','agenda',0)],self.happy.gate,self.happy.checkpoints[('2025-01-17','agenda',0)],self.happy.final]:
   before=copy.deepcopy(s);data=C.guidance_data(s,CAT);C.guidance(s,CAT);self.assertEqual(s,before);self.assertEqual(data['activityDeadline'],'2025-01-17');self.assertLessEqual(data['maxPotentialReleasedActivitiesOnly']['cast.01'],100)
   self.assertTrue(all(CAT['events'][e]['availability']['notBefore']<=C.date_for(s,CAT) for e in data['releasedActivityIDs']))
  data=C.guidance_data(self.happy.final,CAT);self.assertEqual(data['remainingActivitySlots'],0)
  s=self.happy.checkpoints[('2024-02-23','agenda',0)];self.assertNotIn('p3.saeyan.a12',C.guidance_data(s,CAT)['releasedActivityIDs']);self.assertEqual(C.guidance_data(s,CAT)['maxPotentialReleasedActivitiesOnly']['cast.01'],0)
 def test_17_compiler_does_not_mutate_source(self):
  raw=copy.deepcopy(RAW);before=copy.deepcopy(raw);cat=C.compile_catalog(raw);self.assertEqual(raw,before);cat['events'][next(iter(cat['events']))]['lines'][0]['text']='mutation';self.assertEqual(raw,before)
 def test_18_controlled_corrupt_ending_reason_rejection(self):
  for d in [self.early,self.happy]:
   for value in [None,'invalid_reason']:
    s=copy.deepcopy(d.final)
    if value is None:s['ending'].pop('reason')
    else:s['ending']['reason']=value
    with self.assertRaises(C.RuleError):C.validate_state(s,CAT)

 def test_19_compiler_rejects_malformed_availability_and_final_budget(self):
  for mutate in [lambda r:r['events'][0]['availability'].__setitem__('requiresIntroduction','false'),lambda r:r['events'][0]['availability'].__setitem__('requiresIntroduction',True),lambda r:next(e for e in r['events'] if e['type']=='ending')['availability'].__setitem__('resolvedEndingID','missing'),lambda r:next(e for e in r['events'] if e['type']=='ending')['availability'].__setitem__('extra',True),lambda r:r['calendarEntries'][-1].update(activityBudget=2,allowActivities=True)]:self.badcatalog(mutate)
 def test_20_selected_stage_binding_and_text_only_speakers(self):
  s=self.happy.checkpoints[('p3.common.possession','dialogue')];before=copy.deepcopy(s);node=C.current_node(s,CAT);self.assertEqual(node['activeCastIDs'],['cast.01']);self.assertEqual(s,before)
  self.assertIsNone(RAW['speakers']['naingi']['actorID']);self.assertIsNone(RAW['speakers']['intruder']['actorID']);self.assertNotEqual(RAW['speakers']['intruder']['name'],RAW['casts'][0]['name'])
  raw=copy.deepcopy(RAW);e=next(e for e in raw['events'] if e['id']=='p3.common.possession');e['effectTargets']=['cast.01']
  with self.assertRaises(C.RuleError):C.compile_catalog(raw)
 def test_21_effect_clamp_order_is_not_linear_budget(self):
  s=copy.deepcopy(self.happy.final);s['lastChanges']=[];e=CAT['events']['p3.saeyan.future'];self.assertEqual(score(s),100)
  for delta in [5,-5]:C.apply_effect(s,{'kind':'affection','gameCastID':'cast.01','amount':delta},CAT,e)
  self.assertEqual(score(s),95);self.assertEqual([d['amount'] for d in s['lastChanges']],[0,-5])
  # Reversing the same nominal zero-sum effects legitimately changes the result.
  t=copy.deepcopy(self.happy.final);t['lastChanges']=[]
  for delta in [-5,5]:C.apply_effect(t,{'kind':'affection','gameCastID':'cast.01','amount':delta},CAT,e)
  self.assertEqual(score(t),100);self.assertEqual([d['amount'] for d in t['lastChanges']],[-5,5])
 def test_22_valid_common_explicit_relationship_target_stays_scoped(self):
  raw=copy.deepcopy(RAW);e=raw['events'][0];self.assertIsNone(e['gameCastID']);e['effectTargets']=['cast.01'];e['choice']['options'][0]['effects']=[{'kind':'affection','gameCastID':'cast.01','amount':5}];cat=C.compile_catalog(raw);s=C.new_run(cat,'검수','common-target',profile_id='qa.initial.30');s=step(s,'begin',cat=cat)
  while C.current_node(s,cat)['kind']!='choice':s=step(s,cat=cat)
  result=step(s,'choose',e['choice']['options'][0]['id'],cat=cat);self.assertEqual(score(result),35);self.assertEqual(result['buddy']['bond'],0);self.assertEqual(s['relationships']['cast.01']['affection'],30)
 def test_23_saved_state_json_resume_at_every_kind_no_native_claim(self):
  states=[self.happy.checkpoints[('p3.investigate.archive','choice')],self.happy.checkpoints[('p3.common.prologue','complete')],self.happy.gate,self.happy.checkpoints[('2024-11-15','agenda',0)]]
  for s in states:
   restored=json.loads(json.dumps(s));self.assertTrue(C.validate_state(restored,CAT));self.assertEqual(C.token(restored),C.token(s));self.assertEqual(C.available_events(restored,CAT),C.available_events(s,CAT));self.assertEqual(C.current_node(restored,CAT),C.current_node(s,CAT))

 def test_24_actual_adapter_rebuild_is_byte_deterministic_in_isolation(self):
  import tempfile,shutil
  with tempfile.TemporaryDirectory(prefix='compiler-rebuild-',dir=OUT) as tmp:
   base=pathlib.Path(tmp);root=base/'phase3-year-runtime'
   for directory in ['scripts','game/data','docs']:(root/directory).mkdir(parents=True,exist_ok=True)
   for path in ['scripts/compile_year.py','game/p2_core.py','game/data/slice.json']:shutil.copyfile(ROOT/path,root/path)
   source=base/'phase3-saeyan-year/data/saeyan-year.draft.json';source.parent.mkdir(parents=True);shutil.copyfile(BASE/'production-work/phase3-saeyan-year/data/saeyan-year.draft.json',source)
   for _ in range(2):
    subprocess.run([sys.executable,str(root/'scripts/compile_year.py')],check=True,capture_output=True,text=True)
    self.assertEqual((root/'game/data/year.json').read_bytes(),(ROOT/'game/data/year.json').read_bytes())
   self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(),'45a66a1c814b087c5f1601c58da076714fe6c7dd76d64677633c21264de9c0ad')

 def test_25_exact_threshold_unit_edges_are_not_legal_reachability(self):
  for comparison in ['gt','gte']:
   for value in [79,80,81]:
    s=copy.deepcopy(self.happy.gate);s['candidateComparison']=comparison;s['relationships']['cast.01']['affection']=value;s['token']=C.token(s);C.validate_state(s,CAT);actual=C.query_route_candidates(s,CAT);self.assertEqual(bool(actual['eligible']),value>80 if comparison=='gt' else value>=80)

if __name__=='__main__':
 print('Independent frozen inputs:',json.dumps(HASHES),flush=True)
 suite=unittest.defaultTestLoader.loadTestsFromTestCase(Audit);result=unittest.TextTestRunner(verbosity=2).run(suite)
 now={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in HASHES}
 report={'status':'PASS' if result.wasSuccessful() and now==HASHES else 'FAIL','inputHashes':HASHES,'hashesUnchanged':now==HASHES,'tests':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'counts':COUNTS,'independentLegalRuns':RUNS,'limits':['Cloud Python reducer/JSON model only, not native UI/save/restart','Representative legal paths, not exhaustive annual combinations','Initial0/30/40 and >80/>=80 QA comparisons, not approved MBTI or production ending policy']}
 (OUT/'INDEPENDENT_CORE_RESULTS.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k!='independentLegalRuns'},ensure_ascii=False,indent=2));sys.exit(0 if report['status']=='PASS' else 1)

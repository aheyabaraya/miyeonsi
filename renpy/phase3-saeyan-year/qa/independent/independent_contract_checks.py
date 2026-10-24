"""Independent data-contract checks; not an engine or a legal-play proof."""
import json, hashlib, datetime, collections, itertools
from pathlib import Path
ROOT=Path('/workspace/scratch/722857ae7f37/production-work/phase3-saeyan-year')
OUT=Path(__file__).resolve().parent
load=lambda p:json.loads(p.read_text())
c=load(ROOT/'contracts/year-contract.json');d=load(ROOT/'data/saeyan-year.draft.json')
checks=[]
def check(id,ok,detail=None): checks.append({'id':id,'pass':bool(ok),'detail':detail})
def walk(x):
 if isinstance(x,dict):
  yield x
  for v in x.values():yield from walk(v)
 elif isinstance(x,list):
  for v in x:yield from walk(v)
def lines(e):return e.get('lines',[])+sum((x['response'] for x in e.get('choice',{}).get('options',[])),[])+e.get('after',[])+sum(e.get('reasonVariantLines',{}).values(),[])
es={e['id']:e for e in d['events']};opts={o['id']:o for e in d['events'] for o in e.get('choice',{}).get('options',[])}
ls=[l for e in d['events'] for l in lines(e)]
check('51_unique_events',len(es)==len(d['events'])==51)
check('25_mandatory_22_activity_4_ending',dict(collections.Counter(e['type'] for e in es.values()))=={'mandatory':25,'activity':22,'ending':4})
check('all_line_ids_unique',len(ls)==len({l['id'] for l in ls}))
check('all_choice_ids_unique',len(opts)==sum(len(e.get('choice',{}).get('options',[])) for e in es.values()))
for e in es.values():
 for l in lines(e):
  check('owned_line.'+l['id'],l['id'].startswith(e['id']+'.'))
  check('complete_line.'+l['id'],isinstance(l.get('text'),str) and bool(l['text'].strip()) and l.get('speaker') in ['narrator','player','saeyan','naingi','intruder'])
  check('no_mutation_on_line.'+l['id'],not any(k in l for k in ['effects','onComplete']))
 for o in e.get('choice',{}).get('options',[]):
  check('own_choice.'+o['id'],o['id'].startswith(e['id']+'.choice.'))
  check('response_exists.'+o['id'],len(o.get('response',[]))>=2)
 for ef in e.get('onComplete',[])+sum((o['effects'] for o in e.get('choice',{}).get('options',[])),[]):
  check('effect_kind.'+e['id'],ef['kind'] in ['affection','bond','flag','clue'])
  if ef['kind']=='affection':check('affection_scope.'+e['id'],ef.get('gameCastID')=='cast.01' and ef['amount'] in [-5,0,5] and 'cast.01' in e['effectTargets'])
  if ef['kind']=='flag':
   s=ef.get('scope');check('flag_scope.'+e['id'],s in ['world','relationship'])
   check('flag_definition.'+e['id'],ef['id'] in d['relationshipFlags' if s=='relationship' else 'worldFlags'])
   check('flag_owner.'+e['id'],(ef.get('gameCastID')=='cast.01' and 'cast.01' in e['effectTargets']) if s=='relationship' else 'gameCastID' not in ef)
  if ef['kind']=='clue':check('clue_definition.'+e['id'],ef['id'] in d['clues'] and 'gameCastID' not in ef)
  if ef['kind']=='bond':check('bond_owner.'+e['id'],'gameCastID' not in ef and e['gameCastID'] is None)
 for ref in e['availability'].get('prerequisiteEventIDs',[]):check('prereq.'+e['id']+'.'+ref,ref in es)
 for obj in walk(e):
  if obj.get('kind')=='choiceMade':check('choice_ref.'+e['id'],obj['id'] in opts)
  if obj.get('kind')=='completedEvent':check('event_ref.'+e['id'],obj['id'] in es)
  if obj.get('kind')=='clue':check('clue_ref.'+e['id'],obj['id'] in d['clues'])
  if obj.get('kind')=='flag':check('flag_ref.'+e['id'],obj['id'] in d['relationshipFlags' if obj['scope']=='relationship' else 'worldFlags'])
cal=d['calendarEntries'];dates=[datetime.date.fromisoformat(x['date']) for x in cal]
check('calendar_14_ordered',len(dates)==14 and dates==sorted(set(dates)))
for i,x in enumerate(cal):
 if i:
  g=x['gapFromPrevious'];check('gap.'+x['date'],g['from']==str(dates[i-1]) and g['to']==str(dates[i]) and g['omittedCalendarDays']==(dates[i]-dates[i-1]).days-1)
check('26_slots_18_pregate_final0',sum(x['activityBudget'] for x in cal)==26 and sum(x['activityBudget'] for x in cal[:9])==18 and cal[-1]['activityBudget']==0)
check('common_exam_before_gate',d['boundaries'][0]['afterEventID']=='p3.common.exam' and cal[9]['mandatoryEvents']==['p3.common.exam','p3.saeyan.entry'] and d['boundaries'][0]['oneCandidate']=='explicit confirmation required')
check('first_E_original_delta',[next(f['amount'] for f in opts['p3.saeyan.meet.choice.'+x]['effects'] if f['kind']=='affection') for x in ['lake','library','later']]==[5,-5,0])
check('current_clue_release',es['p3.investigate.current']['availability']['notBefore']=='2024-11-15' and es['p3.investigate.current']['availability']['requiresWorldFlag']=='current_interference_observed' and set(es['p3.investigate.current']['availability']['prerequisiteEventIDs'])=={'p3.investigate.archive','p3.investigate.recording'})
check('disclosure_only_on_repair_completion',[(e['id'],k) for e in es.values() for k,eff in [('onComplete',e.get('onComplete',[]))]+[(o['id'],o['effects']) for o in e.get('choice',{}).get('options',[])] if any(x.get('id')=='naingi_explained' for x in eff)]==[('p3.saeyan.repair','onComplete')])
check('draft_only',d['notRuntimeCatalog'] is True and d['status']['runtimeEnabled'] is False and d['status']['approval']=='unapproved')
check('unresolved_prod_decisions',d['rules']['initialAffectionProduction'] is None and d['rules']['productionCandidateComparison'] is None and all(d['productionRuleApproval'][x]=='pending' for x in ['mbtiAxis','candidateComparison','newSaeyanEndingPolicy']))
# Truth tables test authored selectors. Arbitrary input fixtures are NOT legal game paths.
def ev(c,s):
 if c is None:return True
 k=c['kind']
 if k=='all':return all(ev(v,s) for v in c['conditions'])
 if k=='any':return any(ev(v,s) for v in c['conditions'])
 if k=='not':return not ev(c['condition'],s)
 if k=='flag':return s.get(c['id'],False)==c.get('value',True)
 if k=='clue':return s.get(c['id'],False)==c.get('value',True)
 if k=='affectionAtLeast':return s.get('affection',0)>=c['value']
 raise ValueError(c)
def visible(eid,s):return [l for l in es[eid]['lines'] if ev(l.get('condition'),s)]
for flags in itertools.product([False,True],repeat=4):
 s=dict(zip(['priority_demand','overwrote_account','retaliated_edit','left_work'],flags))
 for aff in [0,95,100]:
  s['affection']=aff; v=visible('p3.saeyan.ending.bad',s);ids={l['id'] for l in v};stem='p3.saeyan.ending.bad.line.'
  conflict=sum(stem+f'{i:03}' in ids for i in range(7,11));innocent=stem+'012' in ids
  check('bad_conflict_partition.'+str(flags)+'.'+str(aff),(conflict==int(any(flags)) and innocent==(not any(flags))) if aff<100 else (conflict==0 and not innocent))
  check('bad_100_preserves_relationship.'+str(flags)+'.'+str(aff),('p3.saeyan.ending.bad.high_relationship.001' in ids)==(aff==100) and (stem+'015' in ids)==(aff<100))
# Selector pair coverage for actual callback groups.
for eid,groups in {
 'p3.saeyan.ending.happy':[['005','007'],['022','023'],['024','025']],
 'p3.saeyan.ending.hidden':[['013','015'],['021','022'],['023','024']]
}.items():
 keys=['photo_title','voice_reply','future_list','naingi_b07_shared']
 for vals in itertools.product([False,True],repeat=len(keys)):
  ids={l['id'] for l in visible(eid,dict(zip(keys,vals)))}
  for grp in groups:check('callback_partition.'+eid+'.'+str(grp)+str(vals),sum(eid+'.line.'+i in ids for i in grp)==1)
for vals in itertools.product([False,True],repeat=3):
 s=dict(zip(['naingi_b02_shared','naingi_b05_shared','naingi_b01_shared'],vals));ids={l['id'] for l in visible('p3.saeyan.ending.hidden',s)}
 check('hidden_memory_priority.'+str(vals),sum('p3.saeyan.ending.hidden.line.'+f'{i:03}' in ids for i in range(7,11))==1)
# Early-investigation paired branches, all flag combinations (including synthetic ones).
for vals in itertools.product([False,True],repeat=2):
 state=dict(zip(['current_echo_observed','current_interference_observed'],vals))
 for eid in ['p3.investigate.archive','p3.investigate.recording']:
  visible_rows=[l for l in lines(es[eid]) if ev(l.get('condition'),state)]
  if not any(vals):
   check('early_no_current_intruder.'+eid,not any(term in l['text'] for l in visible_rows for term in ['현재의 개입','현재 개입','지금 개입하는','지금의 이상한 일','지금 일어나는 것']))
  pairs=([('line.007','line.010'),('line.008','line.011'),('choice.context.line.001','choice.context.line.004'),('choice.context.line.003','choice.context.line.005'),('choice.question.line.001','choice.question.line.004'),('after.line.001','after.line.003')] if eid.endswith('archive') else [('line.009','line.011'),('choice.context.line.001','choice.context.line.004'),('after.line.001','after.line.003')])
  ids={l['id'] for l in visible_rows}
  for pair in pairs:check('early_variant_partition.'+eid+str(vals)+str(pair),sum(eid+'.'+x in ids for x in pair)==1)
# The text index is a derived artifact, not a second authority.
text_index=load(ROOT/'data/texts.ko.draft.json')['texts']
for l in ls:check('derived_text.'+l['id'],text_index.get(l['id'],{}).get('text')==l['text'])
# Reverify read-only inputs independently; no bytecode import or source writes.
manifest=load(ROOT/'qa/immutable-input-hashes.json')
for item in manifest['files']:
 source=ROOT.parents[1]/item['path']
 check('immutable.'+item['path'],source.is_file() and hashlib.sha256(source.read_bytes()).hexdigest()==item['sha256'])

# Text-index and split consistency, without rebuilding author files.
split={e['id']:e for n in ['saeyan-main-prose','saeyan-activities-prose','shared-prose'] for e in load(ROOT/f'data/{n}.json')['events']}
for eid,e in es.items():
 a=split[eid]
 def row_values(ls):return [(l['id'],l['text'],l.get('condition')) for l in ls]
 check('split_body_match.'+eid,row_values(e['lines'])==row_values(a['lines']) and row_values(e.get('after',[]))==row_values(a.get('after',[])))
 for o in e.get('choice',{}).get('options',[]):
  source_option=next(x for x in a['choice']['options'] if x['id']==o['id'])
  check('split_response_match.'+o['id'],row_values(o['response'])==row_values(source_option['response']))
 check('split_reason_match.'+eid,{k:row_values(v) for k,v in e.get('reasonVariantLines',{}).items()}=={k:row_values(v) for k,v in a.get('reasonVariantLines',{}).items()})
baseline=load(OUT/'pre_reorder_common_buddy_options.json')
for eid,e in es.items():
 if eid.startswith(('p3.common.','p3.naingi.')):
  os=e.get('choice',{}).get('options',[])
  for o in os:
   check('reorder_payload_unchanged.'+o['id'],{k:o.get(k) for k in ['text','effects','requires','response']}==baseline[o['id']])
  if os:check('ordered_option_positions.'+eid,[o['displayOrder'] for o in os]==list(range(len(os))))
for prefix,expected in [('p3.common.',5),('p3.naingi.',7)]:
 positive_positions=[]
 for e in es.values():
  if e['id'].startswith(prefix):
   for i,o in enumerate(e.get('choice',{}).get('options',[])):
    if any(ef['kind']=='bond' and ef['amount']>0 for ef in o['effects']):positive_positions.append(i)
 check('positive_order_distributed.'+prefix,len(positive_positions)==expected and len(set(positive_positions))>1,str(positive_positions))
artifacts=['contracts/year-contract.json','data/saeyan-main-prose.json','data/saeyan-activities-prose.json','data/shared-prose.json','data/saeyan-year.draft.json','data/texts.ko.draft.json']
result={'scope':'Independent static contract + authored selector truth tables only. Not runtime, legal annual path, human play, canon or production-rule approval.','result':'PASS' if all(x['pass'] for x in checks) else 'FAIL','checkCount':len(checks),'failed':[x for x in checks if not x['pass']],'statistics':{'events':len(es),'allBranchLines':len(ls),'choices':len(opts),'choicePanels':sum('choice' in e for e in es.values())},'sha256':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in artifacts},'checks':checks}
(OUT/'independent_contract_results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k!='checks'},ensure_ascii=False,indent=2))

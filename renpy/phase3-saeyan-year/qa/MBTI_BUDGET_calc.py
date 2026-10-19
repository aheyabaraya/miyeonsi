"""Numerical/release-window audit only. Reads baselines, writes sibling QA report only."""
import json, math, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
OUT=Path(__file__).resolve().parent
physical=ROOT/'reconcile_mvp/phase1-review/mbti-source-review/physical-matrix.json'
mat=json.loads(physical.read_text()); types=mat['physical_row_order_top_to_bottom']; vals=mat['values_by_physical_row_and_column']; h=types.index('ENFP')
dates=['2024-02-23','2024-03-08','2024-03-29','2024-04-19','2024-05-24','2024-06-21','2024-07-19','2024-08-23','2024-09-20','2024-10-25','2024-11-15','2024-12-20','2025-01-17','2025-02-14']
legacy=json.loads((ROOT/'production-work/phase1-fix/game/data/route.json').read_text()); assert dates==[x['date'] for x in legacy['chapters']]
main_pre=dates[1:9]; main_post=dates[9:13]; bond_main=[dates[i] for i in [0,5,6,7,12]]
s_release={f'a{i:02}':d for i,d in enumerate([dates[1],dates[1],dates[2],dates[2],dates[3],dates[4],dates[5],dates[6],dates[6],dates[7],dates[8],dates[8]],1)}
b_release={f'b{i:02}':d for i,d in enumerate([dates[0],dates[1],dates[3],dates[5],dates[6],dates[10],dates[11]],1)}
i_release={'archive':dates[0],'recording':dates[1],'current-interference':dates[10]}
pre_plan={dates[0]:['archive','b01'],dates[1]:['a01','a02'],dates[2]:['a03','a04'],dates[3]:['a05','b02'],dates[4]:['a06','recording'],dates[5]:['a07','b03'],dates[6]:['a08','a09'],dates[7]:['b04','b05'],dates[8]:[]}
rows=[]
for i,t in enumerate(types):
 a,b=vals[i][h],vals[h][i]; assert a==b
 n=lambda target:max(0,math.ceil((target-a)/5))
 rows.append({'playerMBTI':t,'playerRowHeroineColumn':a,'playerColumnHeroineRow':b,'positiveChoicesTo80':n(80),'positiveChoicesToStrictAbove80':n(85),'positiveChoicesTo100':n(100),'optionalForGateGte80':max(0,n(80)-8),'optionalForGateGt80':max(0,n(85)-8),'optionalFor100WithAll12MainPositive':max(0,n(100)-12),'minimumOptionalForGateAnd100Gte80':max(0,n(80)-8,n(100)-12),'minimumOptionalForGateAnd100Gt80':max(0,n(85)-8,n(100)-12),'conservativeOptionalFor100OnlyEightMainPositive':max(0,n(100)-8)})

def witness(initial,comparison,conservative=False,all_buddy=False):
 target=80 if comparison=='gte' else 85
 gate_needed=max(0,math.ceil((target-initial)/5)-8)
 optional_100=max(0,math.ceil((100-initial)/5)-(8 if conservative else 12))
 total_s=max(gate_needed,optional_100);assert total_s<=12
 selected_pre={f'a{i:02}' for i in range(1,gate_needed+1)}
 schedule={d:[x for x in pre_plan.get(d,[]) if x not in s_release or x in selected_pre] for d in dates}
 post_s=[f'a{i:02}' for i in range(gate_needed+1,total_s+1)];assert len(post_s)<=4
 schedule[dates[9]]=post_s[:2]
 schedule[dates[10]]=['current-interference']+post_s[2:3]
 schedule[dates[11]]=post_s[3:4]
 if all_buddy:schedule[dates[11]].append('b06');schedule[dates[12]].append('b07')
 affection=initial;bond=0;seen=set();gate_value=None;used_pre=used_post=0;logs=[]
 for d in dates:
  before=affection
  if d==dates[9]:gate_value=affection;assert affection>=target,(initial,comparison,conservative,'gate',affection)
  if d in main_pre or (d in main_post and not conservative):affection=min(100,affection+5)
  if d in bond_main:bond=min(100,bond+10)
  assert len(schedule[d]) <= (0 if d==dates[-1] else 2)
  for x in schedule[d]:
   assert x not in seen
   if x in s_release:assert s_release[x]<=d<=dates[-2];affection=min(100,affection+5)
   elif x in b_release:assert b_release[x]<=d<=dates[-2];bond=min(100,bond+10)
   else:
    assert i_release[x]<=d<=dates[-2]
    if x=='current-interference':assert {'archive','recording'}<=seen
   seen.add(x)
  if d<dates[9]:used_pre+=len(schedule[d])
  else:used_post+=len(schedule[d])
  logs.append({'date':d,'optionalActions':schedule[d],'affectionBeforeMandatory':before,'affectionAfterDay':affection,'bondAfterDay':bond,'gateBeforeRouteEntryAndOptionals':gate_value if d==dates[9] else None})
 assert affection==100 and bond==100 and 'current-interference' in seen
 assert used_pre<=18 and used_post<=8 and used_pre+used_post<=26
 return {'initial':initial,'comparison':comparison,'kind':'conservative_zero_postgate_main_gain' if conservative else 'all_twelve_main_positive','saeyanOptionalCount':total_s,'preGateSaeyanCount':gate_needed,'buddyOptionalCount':7 if all_buddy else 5,'investigationCount':3,'preGateOptionalUsed':used_pre,'postGateOptionalUsed':used_post,'annualOptionalUsed':used_pre+used_post,'gateAffection':gate_value,'finalAffection':affection,'finalBond':bond,'happyCondition':'Set identity_revealed true via final decision after three investigations; no extra activity cost assumed.','hiddenCondition':'Keep identity_revealed false via final decision despite clues; no extra activity cost assumed.','schedule':logs}
primary=[witness(s,c) for s in [0,30,40] for c in ['gte','gt']]
conservative=[witness(s,c,True) for s in [0,30,40] for c in ['gte','gt']]
all_buddy=[witness(s,c,False,True) for s in [0,30,40] for c in ['gte','gt']]
full_conservative=[witness(0,c,True,True) for c in ['gte','gt']]
report={'status':'numerical_capacity_and_release_schedule_audit_only','runtimeReachabilityVerified':False,'axisDecision':None,'candidateComparisonDecision':None,'productionCastAssignmentApproved':False,'canonicalReference':{'canonicalMemberID':'M01','name':'새얀','canonicalMBTI':'ENFP','roleMBTIUsedForThisProposedPilot':'ENFP'},'sources':{'physicalMatrix':str(physical.relative_to(ROOT)),'physicalMatrixSHA256':hashlib.sha256(physical.read_bytes()).hexdigest(),'physicalSourceCommit':mat['source_commit'],'physicalSourcePDFSHA256':mat['source_pdf_sha256'],'review':'reconcile_mvp/phase1-review/mbti-source-review/MBTI_SOURCE_REVIEW.md:7-10,46-68,70-81','identity':'production-work/phase2-two-route/docs/design-reference/ARCHITECTURE.md:72-88','growthAndUnresolvedRules':'production-work/phase2-two-route/docs/design-reference/DESIGN.md:78-142,197-229','legacyYearDates':'production-work/phase1-fix/game/data/route.json:chapters[*].date','runtimeContractReference':'production-work/phase2-two-route/game/p2_core.py:254-266,282-295,332-376,382-402','releaseAndCapacityProposal':'Parent task amendment received 2026-10-11 09:42 UTC; proposed Phase3 content, not original-source fact.'},'calendarDates':dates,'legacyAnnualDatesExactlyMatch':True,'capacity':{'optionalPerDate':2,'optionalDates':13,'finalDateOptional':0,'preGateDates':9,'preGateSlots':18,'postGateDates':4,'postGateSlots':8,'annualSlots':26,'gateDate':dates[9],'gateOrder':'Immediately after common exam completion, before route entry and all Oct 25 optionals','mainSaeyanPositivePreGate':8,'mainSaeyanPositivePostGate':4,'mainSaeyanMaximumGain':60,'optionalSaeyanDistinctCount':12,'optionalSaeyanMaximumGain':60,'buddyBase':0,'mandatoryBuddyPositiveCount':5,'optionalBuddyAvailableCount':7,'buddyMaximumRawGain':120,'minimumBuddyPositiveOptionalCountFor100':5},'releaseSchedule':{'saeyan':s_release,'buddy':b_release,'investigation':i_release,'investigationPredecessors':{'current-interference':['archive','recording']},'saeyanPrerequisites':['introduction completed','release date reached'],'buddyPredecessors':None,'mandatoryBondDates':bond_main,'availableThrough':dates[-2],'oncePerRun':True,'costPerOptional':1},'playerCalculations':rows,'minimumCombinedWitnesses':primary,'conservativeCombinedWitnesses':conservative,'allSevenBuddyPrimaryWitnesses':all_buddy,'fullTwelveSaeyanAndSevenBuddyConservativeWorstCaseWitnesses':full_conservative,'maxima':{'minimumCombinedAnnual':max(w['annualOptionalUsed'] for w in primary),'minimumCombinedPreGate':max(w['preGateOptionalUsed'] for w in primary),'conservativeCombinedAnnual':max(w['annualOptionalUsed'] for w in conservative),'conservativeCombinedPreGate':max(w['preGateOptionalUsed'] for w in conservative),'fullTwelveSaeyanSevenBuddyAnnual':max(w['annualOptionalUsed'] for w in full_conservative)},'assumptions':['All credited +5 and +10 options are chosen; no negative outcomes are credited. Mandatory opportunities have zero optional activity cost.','Conservative witnesses choose all eight pre-gate positive main options and neutral (zero), not negative, post-gate main options.','Saeyan introduction occurs before Mar 8 activities. Activities persist, are distinct once-per-run, and impose no further choice/route/mutual-exclusion requirements.','Buddy activities are independent as requested; first five are all available by Jul 19.','Collecting all three investigation results does not force identity disclosure. Happy and hidden need separate legal final decisions.','Final identity decision costs zero optional slots and changes affection by zero.','Legacy narrow hidden example is provisional; no general ending-rule approval is inferred.','These simulated arithmetic witnesses do not execute Phase3 engine content, prove runtime reachability, approve axis direction, approve cast assignment, or validate save behavior.'],'warnings':['A late-unlock statement alone would not prove pre-gate feasibility; supplied dated releases remove this numerical scheduling gap.','The zero-start conservative ledger has exactly 100 maximum affection from 8 pre-gate main plus 12 optional positives, so one missed/negative reward cannot be absorbed without post-gate positive main gains.','Phase2 new_run uses fixture initialProfiles rather than the physical source matrix; these are source-derived design calculations, not claims about current Phase2 runtime starting values.','Phase2 compile/available_events currently require cast-bound introduced activities; supporting common investigation and buddy activities needs separate Phase3 implementation and tests.']}
(OUT/'MBTI_BUDGET.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print('Validated',len(primary)+len(conservative)+len(all_buddy)+len(full_conservative),'release-aware numerical witnesses')
for w in primary:print(w['initial'],w['comparison'],'S',w['saeyanOptionalCount'],'pre',w['preGateOptionalUsed'],'post',w['postGateOptionalUsed'],'year',w['annualOptionalUsed'],'gate',w['gateAffection'])
print(json.dumps(report['maxima']))

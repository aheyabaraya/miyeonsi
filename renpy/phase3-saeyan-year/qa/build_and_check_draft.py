"""Assemble review data and check static contracts. This is NOT a runtime interpreter."""
from pathlib import Path
import json,hashlib,copy,datetime,sys
ROOT=Path(__file__).resolve().parents[1]; WS=ROOT.parents[1]
load=lambda p:json.loads(p.read_text())
raw=load(ROOT/'contracts/year-contract.json'); event_index={e['id']:e for e in raw['events']}
splits=['saeyan-main-prose.json','saeyan-activities-prose.json','shared-prose.json']
prose={};checks=[]
def check(name,condition,detail=''):
 checks.append({'id':name,'passed':bool(condition),'detail':detail})
 if not condition:raise AssertionError(name+': '+detail)
for name in splits:
 p=load(ROOT/'data'/name)
 for e in p['events']:
  check('unique.prose.'+e['id'],e['id']not in prose)
  prose[e['id']]=e
check('all51events',set(prose)==set(event_index),str(sorted(set(prose)^set(event_index))))
check('inactive',raw['status']['runtimeEnabled'] is False and raw['notRuntimeCatalog'] is True)
check('no_prod_rule_defaults',raw['rules']['productionCandidateComparison'] is None and raw['rules']['initialAffectionProduction'] is None)
positions=[]
for e in raw['events']:
 opts=e.get('choice',{}).get('options',[])
 for n,o in enumerate(opts):
  if any(ef['kind']=='bond' and ef.get('amount')==10 for ef in o['effects']):positions.append(n)
check('bond.choice_order.balanced',len(positions)==12 and positions.count(0)==6 and positions.count(1)==6, str(positions))
allchoice={o['id']for e in raw['events']for o in e.get('choice',{}).get('options',[])}
alllines=[]; texts={};lineids=set();speakers={'narrator','player','saeyan','naingi','intruder'}
condition_count=0

def condition(c):
 global condition_count
 if c is None:return
 condition_count+=1;k=c.get('kind')
 check('condition.kind.'+str(condition_count),k in ['all','any','not','flag','clue','completedEvent','choiceMade','affectionAtLeast','bondAtLeast','routeLocked'],str(c))
 if k in ('all','any'):
  check('condition.nonempty.'+str(condition_count),bool(c.get('conditions')))
  for cc in c['conditions']:condition(cc)
 elif k=='not':condition(c['condition'])
 elif k=='flag':
  if c['scope']=='relationship':check('condition.cast.'+str(condition_count),c.get('gameCastID')=='cast.01');registry=raw['relationshipFlags']
  else:check('condition.scope.'+str(condition_count),c['scope']=='world');registry=raw['worldFlags']
  check('condition.flagref.'+str(condition_count),c['id']in registry,str(c))
 elif k=='choiceMade':check('condition.choiceref.'+str(condition_count),c['id']in allchoice,c['id'])
 elif k=='completedEvent':check('condition.eventref.'+str(condition_count),c['id']in event_index,c['id'])
 elif k=='clue':check('condition.clueref.'+str(condition_count),c['id']in raw['clues'],c['id'])
 elif k=='affectionAtLeast':check('condition.affection.'+str(condition_count),c.get('gameCastID')=='cast.01'and 0<=c['value']<=100)

def addlines(rows,event):
 for l in rows:
  check('line.unique.'+l['id'],l['id']not in lineids);lineids.add(l['id'])
  check('line.complete.'+l['id'],bool(l.get('text','').strip())and l.get('speaker')in speakers)
  check('line.noeffect.'+l['id'],not({'effects','onComplete'}&set(l)))
  condition(l.get('condition'))
  l['textKey']=l['id'];texts[l['id']]={'locale':'ko','text':l['text'],'revision':1,'reviewStatus':'authored_draft_pending_independent_review','source':'game_adaptation','sourceIDs':event['sourceIDs']}
  alllines.append(l)

assembled=copy.deepcopy(raw)
for e in assembled['events']:
 p=prose[e['id']];e['lines']=copy.deepcopy(p['lines']);e['after']=copy.deepcopy(p.get('after',[]))
 check('prose.nonempty.'+e['id'],len(e['lines'])>=3)
 if 'choice'in e:
  check('choice.panel.'+e['id'],p['choice']['id']==e['choice']['id'])
  po={o['id']:o for o in p['choice']['options']}
  check('choice.set.'+e['id'],set(po)=={o['id']for o in e['choice']['options']})
  for o in e['choice']['options']:
   o['response']=copy.deepcopy(po[o['id']]['response']);check('choice.response.'+o['id'],len(o['response'])>=2)
   o['textKey']=o['id']+'.label';texts[o['textKey']]={'locale':'ko','text':o['text'],'revision':1,'reviewStatus':'authored_draft_pending_independent_review','source':'game_adaptation'}
   condition(o.get('requires'));addlines(o['response'],e);o['authoredDialogueStatus']='full_scene_draft'
   for ef in o['effects']:
    if ef['kind']=='affection':check('effect.affection.'+o['id'],ef['gameCastID']=='cast.01'and ef['gameCastID']in e['effectTargets']and ef['amount']in[-5,0,5])
    if ef.get('scope')=='relationship':check('effect.relflag.'+o['id'],ef['gameCastID']=='cast.01'and ef['id']in raw['relationshipFlags'])
    if ef.get('scope')=='world':check('effect.worldflag.'+o['id'],ef['id']in raw['worldFlags']and'gameCastID'not in ef)
    if ef['kind']=='bond':check('effect.bond.'+o['id'],ef['amount']==10 and e['gameCastID']is None)
 if 'reasonVariantLines'in p:
  e['reasonVariantLines']=copy.deepcopy(p['reasonVariantLines']);e['entryVariantContract']=p['entryVariantContract']
  check('early.reasons',set(e['reasonVariantLines'])=={'no_eligible_routes','explicit_decline'})
  for ls in e['reasonVariantLines'].values():addlines(ls,e)
 addlines(e['lines'],e);addlines(e['after'],e)
 for ef in e.get('onComplete',[]):
  if ef['kind']=='clue':check('completion.clue.'+e['id'],ef['id']in raw['clues'])
  if ef.get('scope')=='relationship':check('completion.rel.'+e['id'],ef['id']in raw['relationshipFlags']and ef['gameCastID']=='cast.01')
 for ref in e['availability'].get('prerequisiteEventIDs',[]):check('activity.prereq.'+e['id'],ref in event_index)
 e['status']['authored']='full_scene_draft';e['status']['contentQA']='static_contract_checked_not_runtime';e['status']['runtimeEnabled']=False

calendar=raw['calendarEntries'];dates=[datetime.date.fromisoformat(c['date'])for c in calendar]
check('calendar.14ordered',len(dates)==14 and dates==sorted(set(dates)))
check('calendar.range',str(dates[0])=='2024-02-23'and str(dates[-1])=='2025-02-14')
check('calendar.13gaps',sum(c['gapFromPrevious']is not None for c in calendar)==13)
scheduled=[eid for c in calendar for eid in c['mandatoryEvents']]
check('calendar.schedule',len(scheduled)==len(set(scheduled))and set(scheduled)=={e['id']for e in raw['events']if e['type']=='mandatory'})
check('gate.after.exam',raw['boundaries'][0]['afterEventID']=='p3.common.exam'and calendar[9]['mandatoryEvents']==['p3.common.exam','p3.saeyan.entry'])
check('slots.18before26total',sum(c['activityBudget']for c in calendar[:9])== 18 and sum(c['activityBudget']for c in calendar)== 26 and calendar[-1]['activityBudget']==0)
current=event_index['p3.investigate.current'];check('currentEvidence.nov',current['availability']['notBefore']=='2024-11-15'and set(current['availability']['prerequisiteEventIDs'])=={'p3.investigate.archive','p3.investigate.recording'})
check('ending.minimum',[sum(l['id'].startswith('p3.saeyan.ending.'+k+'.')for l in alllines)>=26 for k in ['happy','hidden','bad']]==[True,True,True])
initial=load(ROOT/'qa/immutable-input-hashes.json');changed=[]
for f in initial['files']:
 p=WS/f['path']
 if not p.is_file()or hashlib.sha256(p.read_bytes()).hexdigest()!=f['sha256']:changed.append(f['path'])
check('baseline.unchanged',not changed,str(changed))
assembled['schema']='miyeonsi.phase3.annual-draft.v0.1';assembled['status']['authored']='full_scene_draft';assembled['status']['contentQA']='static_contract_checked_not_runtime';assembled['status']['independentNarrativeQA']='PENDING';assembled['derivedFrom']=['contracts/year-contract.json']+['data/'+s for s in splits];assembled['notRuntimeCatalog']=True
(O:=ROOT/'data/saeyan-year.draft.json').write_text(json.dumps(assembled,ensure_ascii=False,indent=2)+'\n')
(ROOT/'data/texts.ko.draft.json').write_text(json.dumps({'schema':'miyeonsi.derived-text-index.v1','authoritativeSource':'data/saeyan-year.draft.json inline text derived from three prose files and contract choice text','locale':'ko','texts':texts},ensure_ascii=False,indent=2)+'\n')
stats={'events':len(assembled['events']),'mandatoryEvents':sum(e['type']=='mandatory'for e in assembled['events']),'activities':sum(e['type']=='activity'for e in assembled['events']),'endings':sum(e['type']=='ending'for e in assembled['events']),'choicePanels':sum('choice'in e for e in assembled['events']),'choiceOptions':len(allchoice),'dialogueLinesAllBranches':len(alllines),'dialogueCharactersAllBranches':sum(len(l['text'])for l in alllines),'dialogueWhitespaceUnitsAllBranches':sum(len(l['text'].split())for l in alllines),'conditionExpressions':condition_count,'textKeys':len(texts),'readingMinutes':'NOT_MEASURED','runtimeReachability':'NOT_RUN'}
by={}
for e in assembled['events']:
 ls=e['lines']+e['after']+[l for o in e.get('choice',{}).get('options',[])for l in o['response']]+[l for v in e.get('reasonVariantLines',{}).values()for l in v]
 by[e['id']]={'lines':len(ls),'characters':sum(len(l['text'])for l in ls),'options':len(e.get('choice',{}).get('options',[]))}
report={'result':'PASS_STATIC_DRAFT_CONTRACT_ONLY','status':'independent narrative pending; runtime and human testing NOT_RUN','stats':stats,'byEvent':by,'checkCount':len(checks),'checks':checks,'preservedInputFileCount':len(initial['files']),'scopeLimits':['No runtime compiler/reducer/native game execution.','No production MBTI/gate/ending rules selected.','Conditional prose reference validity is not proof of narrative truth; independent review required.'],'artifactSHA256':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()for p in [ROOT/'contracts/year-contract.json']+[ROOT/'data'/s for s in splits]+[O]}}
(ROOT/'qa/CONTRACT_REVIEW.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'result':report['result'],'stats':stats,'checks':len(checks),'immutableInputFiles':len(initial['files']),'artifactSHA256':report['artifactSHA256']},ensure_ascii=False,indent=2))
# Readable artifact is derived from exactly the combined draft. IDs remain visible for review.
def render_condition(c):
 if not c:return '항상'
 k=c['kind']
 if k in ('all','any'):return '('+(' 그리고 'if k=='all'else' 또는 ').join(render_condition(x)for x in c['conditions'])+')'
 if k=='not':return '아님: '+render_condition(c['condition'])
 if k=='flag':return c.get('gameCastID','world')+'.'+c['id']+'='+str(c.get('value',True)).lower()
 if k in ('clue','completedEvent','choiceMade'):return k+': '+c['id']+'='+str(c.get('value',True)).lower()
 if k=='affectionAtLeast':return c['gameCastID']+' 호감 '+str(c['value'])+' 이상'
 if k=='bondAtLeast':return '나인기 유대 '+str(c['value'])+' 이상'
 return json.dumps(c,ensure_ascii=False)
name={'narrator':'서술','player':'주인공','saeyan':'새얀','naingi':'나인기','intruder':'낯선 목소리'}
script=['# 새얀 연간 파일럿 전체 대본 · DRAFT','', '51사건 전체 분기를 읽기 좋게 옮긴 파생본. 실제 한 회차에는 선택한 응답과 조건을 만족하는 줄만 나온다. 실행 가능 카탈로그/원본 canon/출시 승인 아님.','',f"기준 합본 SHA256: `{report['artifactSHA256']['data/saeyan-year.draft.json']}`",'']
for e in assembled['events']:
 script.extend(['## '+e['title']+' · '+e['id'],'',f"유형: {e['type']} / 날짜 시작: {e['availability'].get('notBefore','결말 판정 뒤')} / 슬롯 비용: {e['activityCost']}",''])
 def emit(rows):
  for l in rows:
   tag=''if 'condition'not in l else ' [조건: '+render_condition(l['condition'])+']'
   script.extend([f"- {name[l['speaker']]}{tag}: {l['text']}",f"  - ID: `{l['id']}`"])
 if'reasonVariantLines'in e:
  for reason,rs in e['reasonVariantLines'].items():script.extend(['### 종료 이유 '+reason,'']);emit(rs);script.append('')
 emit(e['lines']);script.append('')
 if'choice'in e:
  script.extend(['### 선택 · '+e['choice']['prompt'],''])
  for o in e['choice']['options']:
   script.extend(['#### '+o['text'],'',f"선택 ID: `{o['id']}` / 조건: {render_condition(o.get('requires'))}",'', '효과: '+json.dumps(o['effects'],ensure_ascii=False),'']);emit(o['response']);script.append('')
 if e['after']:script.extend(['### 합류 뒤','']);emit(e['after']);script.append('')
(ROOT/'docs/05_FULL_SCRIPT_KO.md').write_text('\n'.join(script)+'\n')

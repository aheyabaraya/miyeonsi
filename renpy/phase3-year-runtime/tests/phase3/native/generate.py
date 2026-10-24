#!/usr/bin/env python3
"""Generate real Ren'Py UI input traces from fresh-start legal command witnesses."""
import copy, json, pathlib, sys
ROOT=pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tests/phase3'))
import paths
import narrative_loader
c=paths.core
cat=narrative_loader.build_annual_catalog(json.loads((ROOT/'game/data/year.json').read_text()), json.loads((ROOT/'game/data/narrative/annual-bundle.json').read_text()))
lines=['# Generated UI traces. No state injection; each writer starts a real new game.']
cases={}; points={}
def emit(x):lines.append('    '+x)
def node(s):return c.current_node(s,cat)
def stable(s):return not (s['mode']=='story' and node(s)['kind']=='complete')
def assertion(s):
 emit('assert eval run_state["revision"] == '+str(s['revision']))
 if s['mode']=='story':emit('assert eval run_state["cursor"]["nodeID"] == '+repr(s['cursor']['nodeID']))
 else:emit('assert screen '+repr({'calendar':'calendar_card','agenda':'agenda','night':'night_summary','boundary':'route_candidates','ending':'ending_result'}[s['mode']]))
def action_ui(command,state,after):
 k=command['kind'];item=command['itemID']
 if k=='advance':emit('advance until eval run_state["revision"] >= '+str(after['revision']))
 else:
  target={'begin':'calendar_begin','rest':'agenda_rest','next_day':'night_next','decline':'decline_route','lock_route':'lock_cast.01'}.get(k,item)
  if k in ('rest','activity'):
   emit('$ qa_scroll_to('+repr(target)+')');emit('pause 0.05')
  if k=='choose':emit('pause .3')
  emit('click id '+repr(target))
def point_for(s):
 nid=s['cursor']['nodeID']
 if nid=='p3.saeyan.meet.decision':return 'choice_before'
 if nid=='p3.saeyan.meet.choice.lake.line.001':return 'choice_after'
 if s['mode']=='boundary':return 'prelock'
 if nid=='p3.saeyan.entry.line.001':return 'postlock'
 if nid=='p3.common.possession.line.003':return 'intruder'
 if nid=='p3.saeyan.repair.decision':return 'repair_before'
 if s['mode']=='agenda' and c.date_for(s,cat)=='2024-12-20' and s['calendar']['activitySpent']==0:return 'repair_after'
 if s['mode']=='agenda' and c.date_for(s,cat)=='2025-01-17' and s['calendar']['activitySpent']==0:return 'last_activity'
 if nid=='p3.saeyan.finale.decision':return 'prefinale'
 if s['mode']=='ending':return 'result'
 return None

def writer(name, outcome='happy', bond='positive', early=False, checkpoints=False):
 lines.append('\ntestcase '+name+':')
 emit('click id "start_game"');emit('$ setup_name = "가나다라마바사아자차카타"');emit('$ persistent.text_size = 36');emit('click id "setup_qa.initial.0"');emit('click id "setup_comparison_gt"');emit('screenshot '+repr(name+'-setup.png'));emit('click id "setup_begin"')
 schedule={} if early else paths.schedule_for(paths.witness())
 driver=paths.LegalRun(cat,name,schedule=schedule,outcome=outcome,bond_policy=bond,main_policy='neutral' if early else 'positive')
 # Same legal mechanics; actual runtime UUID/name are checked by replaying command specifications below.
 actions=[];done=set()
 while True:
  s=driver.state;assertion(s)
  point=point_for(s) if checkpoints else None
  if point and point not in done:
   done.add(point);points[point]={'revision':s['revision'],'mode':s['mode'],'nodeID':s['cursor']['nodeID'],'kind':'fresh-native-play-checkpoint'}
   emit('$ qa_checkpoint('+repr(point)+', persist=True)');emit('$ assert save_native('+repr('qa-'+point)+', quiet=True)');emit('assert eval save_compatible('+repr('qa-'+point)+')');emit('screenshot '+repr('save-'+point+'.png'))
  if s['mode']=='boundary':
   emit('$ qa_checkpoint("candidate-before")');emit('click id "detail_cast.01"');emit('assert screen "candidate_details"');emit('click id "candidate_cancel"');emit('assert eval qa_same("candidate-before")');emit('screenshot '+repr(name+'-gate.png'))
  if s['mode']=='ending':break
  command=driver.command();driver.step();actions.append({k:v for k,v in command.items() if k in ('kind','itemID','boundaryID','gameCastID')})
  while not stable(driver.state):
   auto=driver.command();driver.step();actions.append({k:v for k,v in auto.items() if k in ('kind','itemID','boundaryID','gameCastID')})
  after=driver.state
  action_ui(command,s,after)
  if point and point not in points.get('_first',{}):
   points.setdefault('_first',{})[point]={'command':{k:v for k,v in command.items() if k in ('kind','itemID','boundaryID','gameCastID')},'expectedRevision':after['revision'],'mode':after['mode'],'nodeID':after['cursor']['nodeID']}
 emit('$ qa_verify_trace('+repr(actions)+','+repr(name)+')');emit('screenshot '+repr(name+'-result.png'))
 cases[name]={'freshNativeStart':True,'stateInjection':False,'initial':0,'comparison':'gt','commands':len(actions),'outcome':driver.state['ending']['endingID'],'gateAffection':c.affection(driver.gate_state,'cast.01')}
 return driver
writer('p3_native_full_happy',checkpoints=True)
writer('p3_native_romance100_bad',outcome='bad',bond='neutral')
writer('p3_native_early_close',outcome='bad',early=True)
# Separate invocations of these testcases load actual native archives after the writer process exits.
first=points.pop('_first')
for point,metadata in points.items():
 lines.append('\ntestcase p3_load_'+point+':')
 emit('run Function(load_native, '+repr('qa-'+point)+')');emit('assert eval qa_same('+repr(point)+')');emit('screenshot '+repr('load-'+point+'.png'))
 if point=='result':
  emit('run ShowMenu("gallery")');emit('assert screen "gallery"');emit('assert eval qa_same('+repr(point)+')');emit('$ qa_write('+repr('report-load-'+point)+', {"status":"PASS","point":'+repr(point)+',"firstInput":"gallery-open","stateUnchanged":True})');emit('click id "menu_return"');emit('assert screen "ending_result"');emit('assert eval qa_same("result")');emit('run MainMenu(confirm=False)')
 else:
  f=first[point];emit('$ qa_prepare_first('+repr(point)+','+repr(f['command'])+')')
  k=f['command']['kind'];target={'lock_route':'lock_cast.01','rest':'agenda_rest'}.get(k,f['command']['itemID'])
  if k=='advance':emit('advance until eval run_state["revision"] >= '+str(f['expectedRevision']))
  else:
   if k in ('rest','activity'):emit('$ qa_scroll_to('+repr(target)+')');emit('pause 0.05')
   if k=='choose':emit('pause .3')
   emit('click id '+repr(target))
  emit('$ qa_verify_first('+repr(point)+')');emit('screenshot '+repr('first-'+point+'.png'))
 cases['p3_load_'+point]={'kind':'native-save-process-restart-load-first-input','checkpoint':point,**metadata}
# A legal alternative from the real prefinale archive, and explicit decline from prelock.
for label,slot,item,end in [('hidden','prefinale','p3.saeyan.finale.choice.unresolved','draft.route.01.hidden'),('decline','prelock','decline_route','draft.common.early_close')]:
 lines.append('\ntestcase p3_native_'+label+':');emit('run Function(load_native,'+repr('qa-'+slot)+')');emit('assert eval qa_same('+repr(slot)+')');emit('pause .3');emit('click id '+repr(item));emit('advance until screen "ending_result"');emit('assert eval run_state["ending"]["endingID"] == '+repr(end));emit('$ qa_write('+repr('report-native-'+label)+', {"status":"PASS","ending":run_state["ending"],"legalNativeSaveBranch":True,"revision":run_state["revision"]})');emit('screenshot '+repr(label+'-result.png'))
 cases['p3_native_'+label]={'kind':'legal-native-save-alternate','slot':'qa-'+slot,'expectedEnding':end}
(ROOT/'tests/phase3/native_paths.rpy').write_text('\n'.join(lines)+'\n')
(ROOT/'evidence/native-planned-cases.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2)+'\n')
(ROOT/'evidence/native-checkpoints.json').write_text(json.dumps(points,ensure_ascii=False,indent=2)+'\n')
print('Generated',len(cases),'native cases;', len(points),'restart points')

# Phase8: diagnostics are explicitly opened; scroll only for the lower QA controls.
fixture = ROOT/'tests/phase3/native_paths.rpy'
out = []
for line in fixture.read_text().splitlines(True):
 if 'click id ' in line and 'setup_qa.initial.' in line:
  out.append("    click id 'setup_advanced'\n")
 if 'click id ' in line and 'setup_comparison_' in line:
  out.extend(["    $ renpy.get_widget('player_setup', 'setup_options_scroll').yadjustment.change(500)\n", "    pause 0.1\n"])
 out.append(line)
fixture.write_text(''.join(out))

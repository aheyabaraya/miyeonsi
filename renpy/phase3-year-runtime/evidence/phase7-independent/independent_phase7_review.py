import copy,hashlib,itertools,json,sys
from pathlib import Path
ROOT=Path('production-work/phase7-all-event-modules/loomhq-miyeonsi-game/renpy/phase3-year-runtime').resolve()
sys.path[:0]=[str(ROOT/'game'),str(ROOT/'tests/phase3'),str(ROOT/'tests/phase7')]
import p2_core as c
from narrative_loader import build_annual_catalog
from lua_loader import build_lua_catalog
from narrative_rules import affinity
import paths as p
from test_lua_slice import play
J=lambda f:json.loads((ROOT/f).read_text())
raw=J('game/data/year.json');bundle=J('game/data/narrative/annual-bundle.json');rules=J('game/data/narrative/approved-rules.json');lb=J('game/data/narrative/lua-slice.json')
cat=build_annual_catalog(raw,bundle);legacy=c.compile_catalog(raw);lua=build_lua_catalog(raw,lb,rules)
checks=[]
def ok(name,condition):
 assert condition,name
 checks.append(name)
def reject(name,fn):
 try:fn()
 except c.RuleError:checks.append(name);return
 raise AssertionError(name+' accepted')
recovered=json.loads(Path('next-step-planning/mbti-affinity-approved.json').read_text())
ok('source256matrix-exact',rules['affinity']['types']==recovered['types'] and rules['affinity']['values']==recovered['values'])
ok('asymmetric-axis',affinity(rules,'ENTJ','ISFJ',c.require)==10 and affinity(rules,'ISFJ','ENTJ',c.require)==20)
for mbti in recovered['types']:
 s=c.new_run(cat,'검수','ind-'+mbti,mbti=mbti)
 ok('approved-default-'+mbti,s['candidateComparison']=='gte' and s['initialStateProfile']=='approved.mbti.'+mbti and c.affection(s,'cast.01')==affinity(rules,mbti,'ENFP',c.require))
ok('51bindings',len(cat['narrativeBindings'])==51 and set(cat['narrativeBindings'])==set(cat['events']))
ok('stable51-eventIDs',set(cat['events'])==set(legacy['events']))
ok('stable-choiceIDs',cat['choiceIDs']==legacy['choiceIDs'])
ok('not-release-approval',cat['raw']['manifest']['productionActivated'] is False)
# Synthetic boundary unit probes are NOT legal-path witnesses.
base=c.new_run(cat,'검수','boundary');bid=next(k for k,v in cat['boundaries'].items() if v['kind']=='route')
base.update(mode='boundary',pendingBoundaryID=bid);base['relationships']['cast.01']['flags']['introduced']=True
for val in (79,80,81):
 s=copy.deepcopy(base);s['relationships']['cast.01']['affection']=val
 ok('threshold-'+str(val),bool(c.query_route_candidates(s,cat)['eligible'])==(val>=80))
base=c.new_run(cat,'검수','ending');rid=next(iter(cat['routes']));route=cat['routes'][rid];base['route'].update(chosenRouteID=rid,chosenGameCastID=route['gameCastID']);base['completedEvents'].append(route['finaleEventID'])
for aff,ident,bond in itertools.product((95,100),(False,True),(90,100)):
 s=copy.deepcopy(base);s['relationships']['cast.01']['affection']=aff;s['flags']['identity_revealed']=ident;s['buddy']['bond']=bond
 exp='happy' if aff==100 and ident else 'hidden' if aff==100 and not ident and bond==100 else 'bad'
 ok('ending-B-'+str((aff,ident,bond)),c.resolve_ending(s,cat)['endingID']==route['endings'][exp])
# Legal paired annual path, old QA contract deliberately retained for migration parity.
schedule=p.schedule_for(p.witness(0,'gt'));runs=[]
for cc in (legacy,cat):
 r=p.LegalRun(cc,'independent-phase7',0,'gt',schedule,'happy',retain_choices=True);r.finish();runs.append(r)
a,b=runs
for field in ('transcript','relationships','calendar','completedEvents','ending'):
 ok('annual-parity-'+field,a.state[field]==b.state[field])
reject('old-contract-save-rejected',lambda:c.validate_state(a.state,cat))
prof=c.profile_unlock(c.new_profile(),b.state,cat);saved=copy.deepcopy((prof,b.state,cat));replay=c.get_ending_replay(b.state['ending']['endingID'],prof,cat)
ok('replay-readonly',(prof,b.state,cat)==saved)
ok('replay-actual-transcript',[x['text'] for x in replay['event']['lines']]==[x['text'] for x in b.state['transcript'] if x['id'].startswith(replay['event']['id']+'.')])
oldprof=c.profile_unlock(c.new_profile(),a.state,legacy);migrated=c.profile_unlock(oldprof,b.state,cat)
ok('profile-oldrecord-preserved',oldprof['records'][a.state['ending']['endingID']] in migrated['archivedRecords'].values())
ok('profile-idempotent',c.profile_unlock(migrated,b.state,cat)==migrated)
# Real Lua slice checkpoints and boundaries.
ls=c.new_run(lua,'검수','slice',mbti='ENTJ');final,states,visits=play(lua,start=ls)
ok('lua-no-saeyan-visits',all(n.startswith('p7.lua.') for n in visits))
ok('lua-cast-isolation',final['relationships']['cast.01']==ls['relationships']['cast.01'])
ok('lua-three-dates',len({s['calendar']['entryID'] for s in states})==3)
ok('lua-no-ending',final['ending'] is None and not final['endingSeen'])
for i,s in enumerate(states):
 restored=json.loads(json.dumps(s));c.validate_state(restored,lua)
 reject('lua-saeyan-cross-save-'+str(i),lambda s=s:c.validate_state(s,cat))
for kind in ('begin','advance','next_day','activity','rest','choose','route_select'):
 reject('terminal-reject-'+kind,lambda kind=kind:c.execute(final,lua,c.command_for(final,kind,'p3.saeyan.a01')))
for label,mutate in [('calendar',lambda s:s['calendar'].update(entryID=lua['calendarOrder'][3])),('route',lambda s:s['route'].update(chosenRouteID=rid)),('completed-event',lambda s:s['completedEvents'].append('p3.saeyan.a01'))]:
 s=copy.deepcopy(final);mutate(s);reject('slice-escape-'+label,lambda:c.validate_state(s,lua))
# Broken topology and unapproved rule substitutions are rejected at compile.
for name,mutation in [('axis',lambda x:x['approvedRules']['affinity'].update(rowRole='characterMBTI')),('threshold',lambda x:x['approvedRules']['candidate'].update(comparison='gt')),('dangling',lambda x:next(n for t in x['module']['templates'].values() for n in t['nodes'] if n['kind']=='dialogue').update(next='absent'))]:
 bb=copy.deepcopy(bundle);mutation(bb);reject('malformed-'+name,lambda:build_annual_catalog(raw,bb))
# Saved replay provenance and identity must be checked before traversal.
ending_id=b.state['ending']['endingID']
for name,change in [('cast',lambda record:record.update(gameCastID='cast.04')),('fingerprint',lambda record:record['snapshot'].update(contractFingerprint='invalid')),('identity',lambda record:record['snapshot']['castIdentity'].update({'cast.01':'M04'}))]:
 bad=copy.deepcopy(prof);change(bad['records'][ending_id]);before=copy.deepcopy(bad)
 reject('replay-invalid-'+name,lambda:c.get_ending_replay(ending_id,bad,cat))
 ok('replay-rejection-input-preserved-'+name,bad==before)
# Slice disallows annual commands from every actual checkpoint, not only the end.
for i,s in enumerate(states):
 if s['mode'] in ('calendar','night'):
  for kind,item in [('activity','p3.saeyan.a01'),('route_select','route.01')]:
   prior=copy.deepcopy(s)
   reject('slice-forbidden-'+str(i)+'-'+kind,lambda s=s,kind=kind,item=item:c.execute(s,lua,c.command_for(s,kind,item)))
   ok('rejected-command-preserves-state-'+str(i)+'-'+kind,s==prior)
# Character configurations must not impersonate another canonical identity.
bb=copy.deepcopy(bundle)
config_id=next(k for k,v in bb['module']['characters'].items() if v['canonicalMemberID']=='M01')
bb['module']['characters'][config_id]['canonicalMemberID']='M04'
reject('config-identity-mismatch',lambda:build_annual_catalog(raw,bb))
# Independent synthetic regression: replay must not ask final-state conditions.
from narrative_replay import event_lines
synthetic_event={'id':'ending.test','start':'old'}
synthetic_nodes={
 'old':{'id':'old','eventID':'ending.test','kind':'dialogue','speaker':'narrator','text':'이전의 상태','condition':{'kind':'flag','id':'changed'},'next':'pick'},
 'pick':{'id':'pick','eventID':'ending.test','kind':'choice','options':[{'id':'changed-choice','text':'상태를 바꾼다','next':'done','effects':[{'kind':'flag'}]}]},
 'done':{'id':'done','eventID':'ending.test','kind':'complete'}}
synthetic_snapshot={'completedEvents':['ending.test'],'flags':{'changed':True},'transcript':[{'id':'old','speaker':'narrator','text':'이전의 상태'},{'id':'changed-choice','speaker':'player','text':'상태를 바꾼다'}]}
def never_evaluate(*args):raise AssertionError('Replay evaluated terminal flags')
saved=copy.deepcopy(synthetic_snapshot)
lines=event_lines(synthetic_event,synthetic_snapshot,{'nodes':synthetic_nodes},never_evaluate,c.require)
ok('historical-replay-no-final-state-evaluation',[x['text'] for x in lines]==['이전의 상태','상태를 바꾼다'] and 'condition' not in lines[0] and synthetic_snapshot==saved)
missing=copy.deepcopy(synthetic_snapshot);missing['transcript'].pop()
reject('replay-missing-historical-choice',lambda:event_lines(synthetic_event,missing,{'nodes':synthetic_nodes},never_evaluate,c.require))
wrong=copy.deepcopy(synthetic_snapshot);wrong['transcript'][0]['text']='변조'
reject('replay-wrong-authored-text',lambda:event_lines(synthetic_event,wrong,{'nodes':synthetic_nodes},never_evaluate,c.require))
files=list((ROOT/'game').glob('*.py'))+[ROOT/'game/data/narrative/annual-bundle.json',ROOT/'game/data/narrative/lua-slice.json',ROOT/'game/data/narrative/approved-rules.json']
out={'status':'PASS','checks':checks,'count':len(checks),'annualCommands':[len(r.commands) for r in runs],'annualLines':len(b.state['transcript']),'luaCheckpoints':len(states),'hashes':{str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest() for f in files},'limits':'Synthetic threshold/ending probes separated from one legal annual parity path; no native UI claim. Does not exhaust all paths.'}
Path('next-step-planning/INDEPENDENT_PHASE7_REVIEW.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:out[k] for k in ('status','count','annualCommands','annualLines','luaCheckpoints')}))

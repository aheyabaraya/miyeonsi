import sys,json,copy,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT/'game'),str(ROOT/'tests/phase3')]
import p2_core as c
import paths as p
from narrative_loader import build_annual_catalog
raw=json.loads((ROOT/'game/data/year.json').read_text());bundle=json.loads((ROOT/'game/data/narrative/annual-bundle.json').read_text())
a=c.compile_catalog(raw);b=build_annual_catalog(raw,bundle)
schedule=p.schedule_for(p.witness(0,'gt'))
# Force first activity to migrated event while keeping subsequent annual schedule (a01 opens 4/19, F83).
schedule['2024-04-19'][0]='p3.saeyan.a01'
runs=[]
for cat in (a,b):
 run=p.LegalRun(cat,'independent-annual',0,'gt',schedule,'happy',retain_choices=True)
 run.finish();runs.append(run)
x,y=runs
assert x.state['transcript']==y.state['transcript']
assert x.state['relationships']==y.state['relationships'] and x.state['calendar']==y.state['calendar']
assert x.state['ending']==y.state['ending']
assert x.state['completedEvents']==y.state['completedEvents']
assert 'p3.saeyan.a01' in y.state['completedEvents']
choice=y.choice_states['p3.saeyan.a01'];restored=json.loads(json.dumps(choice));assert c.validate_state(restored,b)
cmd=c.command_for(restored,'choose','p3.saeyan.a01.choice.reverse');done,status=c.execute(restored,b,cmd)
again,status=c.execute(done,b,cmd);assert status=='AlreadyApplied' and again==done
assert c.affection(done,'cast.01')-c.affection(restored,'cast.01')==5
while done['mode']=='story':done,_=c.execute(done,b,c.command_for(done,'advance'))
assert done['mode'] in ('agenda','night') and 'p3.saeyan.a01' in done['completedEvents']
assert c.validate_state(json.loads(json.dumps(done)),b)
profile=c.profile_unlock(c.new_profile(),y.state,b);replay=c.get_ending_replay(y.state['ending']['endingID'],profile,b)
assert replay['record']==y.state
out={'status':'PASS','annualTranscriptIdentical':True,'annualEndingIdentical':True,'migratedActivityCompleted':True,'activityChoiceExactlyOnce':True,'activitySaveBeforeAfterValid':True,'normalCalendarReturn':done['mode'],'legacyEndingReplayValid':True,'commandCounts':[len(r.commands) for r in runs],'transcriptLines':len(y.state['transcript']),'inputHashes':{str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest() for f in [ROOT/'game/p2_core.py',ROOT/'game/narrative_graph.py',ROOT/'game/narrative_loader.py',ROOT/'game/data/narrative/annual-bundle.json']}}
(ROOT/'evidence/phase5-independent/annual-probes.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
# Re-earning the same ending after a contract change must restore current replay
# without destroying the player's old earned snapshot.
old_profile=c.profile_unlock(c.new_profile(),x.state,a)
old_before=copy.deepcopy(old_profile)
new_profile=c.profile_unlock(old_profile,y.state,b)
assert old_profile==old_before
new_replay=c.get_ending_replay(y.state['ending']['endingID'],new_profile,b)
assert new_replay['record']==y.state
print('PASS re-earned ending under new contract remains replayable; input profile unchanged')
assert old_before['records'][x.state['ending']['endingID']] in new_profile['archivedRecords'].values()
assert c.profile_unlock(new_profile,y.state,b)==new_profile
out.update(reearnedEndingReplayValid=True,oldEndingRecordArchivedUnchanged=True,sameContractUnlockIdempotent=True)
(ROOT/'evidence/phase5-independent/annual-probes.json').write_text(json.dumps(out,indent=2))

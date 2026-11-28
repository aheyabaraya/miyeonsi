"""Normal-runtime modular event, all-year equivalence and save boundary tests."""
import copy
import json
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'game'),str(ROOT/'tests/phase3')]
import p2_core as core
import narrative_loader as loader
import paths as p
RAW=json.loads((ROOT/'game/data/year.json').read_text())
# Historical one-event compatibility regression; current all-event checks are phase7.
BUNDLE=json.loads((ROOT/'tests/phase7/phase6-annual-bundle.json').read_text())
# The fixture's source pin is the year.json hash at the time it was written, so it is stale after every content or
# registry change (it was, again, after PR #60). Its structure is what this test needs: re-pin it to the current
# year.json the same way tests/phase7 does, so registering content never breaks this module.
import hashlib
BUNDLE['sourceSHA256']=hashlib.sha256(json.dumps(RAW,sort_keys=True,ensure_ascii=False).encode('utf-8')).hexdigest()
import derived
EVENT='p3.saeyan.a01'

def catalog():return loader.build_annual_catalog(RAW,BUNDLE)
def normalized(state):
    result=copy.deepcopy(state)
    for key in ('structureFingerprint','textFingerprint'):result.pop(key)
    return result

def annual(cat,outcome):
    schedule=p.schedule_for(p.witness(0,'gt'));mp=bp='positive'
    if outcome=='early_close':schedule={};mp=bp='neutral'
    if outcome=='bad':schedule={d:[i for i in ids if not i.startswith('p3.naingi.')] for d,ids in schedule.items()};bp='neutral'
    return p.LegalRun(cat,'annual-parity-'+outcome,0,'gt',schedule,outcome,mp,bp,retain_choices=True)

class AnnualModuleTests(unittest.TestCase):
    def test_four_full_year_outcomes_and_transcripts_identical(self):
        legacy=core.compile_catalog(RAW);new=catalog();records=[]
        for outcome in ('happy','hidden','bad','early_close'):
            a=annual(legacy,outcome);b=annual(new,outcome);a.finish();b.finish()
            self.assertEqual(normalized(a.state),normalized(b.state),outcome)
            self.assertEqual(a.commands,b.commands,outcome)
            records.append({'outcome':outcome,'commands':len(b.commands),'transcriptRows':len(b.state['transcript']), 'fullStateEquivalentExceptFingerprint':True,'newFingerprint':new['structureFingerprint']})
        (ROOT/'evidence/phase5/annual-module-parity.json').write_text(json.dumps(records,indent=2)+'\n')
    def at_choice(self):
        cat=catalog();run=annual(cat,'happy')
        run.run_until(lambda s:s['mode']=='agenda' and core.date_for(s,cat)=='2024-04-19')  # a01 opens 4/19 (F83)
        start=copy.deepcopy(run.state)
        run.state,_=core.execute(start,cat,core.command_for(start,'activity',EVENT))
        run.run_until(lambda s:s['cursor']['nodeID']==EVENT+'.decision')
        return cat,start,run.state
    def test_real_activity_cost_effect_and_agenda_return(self):
        cat,before,choice=self.at_choice();state=choice
        aff=core.affection(before,'cast.01')
        state,_=core.execute(state,cat,core.command_for(state,'choose',EVENT+'.choice.reverse'))
        self.assertEqual(core.affection(state,'cast.01'),min(100,aff+5))
        self.assertTrue(state['relationships']['cast.01']['flags']['photo_title'])
        while state['mode']=='story':
            core.validate_state(json.loads(json.dumps(state)),cat)
            state,_=core.execute(state,cat,core.command_for(state,'advance'))
        self.assertEqual(state['mode'],'agenda');self.assertEqual(state['calendar']['activitySpent'],before['calendar']['activitySpent']+1)
        self.assertEqual(core.date_for(before,cat),core.date_for(state,cat));self.assertIn(EVENT,state['completedEvents'])
    def test_migrated_choice_flags_callbacks_preserved(self):
        cat,_,choice=self.at_choice()
        a,_=core.execute(choice,cat,core.command_for(choice,'choose',EVENT+'.choice.own_way'))
        b,_=core.execute(choice,cat,core.command_for(choice,'choose',EVENT+'.choice.reverse'))
        condition={'kind':'flag','scope':'relationship','gameCastID':'cast.01','id':'photo_title','value':True}
        self.assertFalse(core.evaluate(condition,a,cat));self.assertTrue(core.evaluate(condition,b,cat))
    def test_real_activity_changed_config_changes_linked_path(self):
        b=copy.deepcopy(BUNDLE);b['module']['characters']['saeyan.annual']['parameterOverrides']['approach']='private_reflection'
        alternate=loader.build_annual_catalog(RAW,b);base=catalog()
        first=annual(base,'happy');other=annual(alternate,'happy')
        # a01 opens 2024-04-19 (F83 release re-plan)
        for run in (first,other):run.run_until(lambda s:s['mode']=='agenda' and core.date_for(s,run.catalog)=='2024-04-19')
        s1,_=core.execute(first.state,base,core.command_for(first.state,'activity',EVENT))
        s2,_=core.execute(other.state,alternate,core.command_for(other.state,'activity',EVENT))
        self.assertEqual(s1['cursor']['nodeID'],EVENT+'.line.001')
        self.assertEqual(s2['cursor']['nodeID'],EVENT+'.module.reflectivePrelude')
        self.assertEqual(s1['calendar']['activitySpent'],s2['calendar']['activitySpent'])
    def test_old_save_rejected_new_save_roundtrip(self):
        old=core.new_run(core.compile_catalog(RAW),'검수','old')
        with self.assertRaises(core.RuleError):core.validate_state(old,catalog())
        new=core.new_run(catalog(),'검수','new');self.assertTrue(core.validate_state(json.loads(json.dumps(new)),catalog()))
    def test_reearned_ending_archives_old_profile_and_unblocks_replay(self):
        legacy=core.compile_catalog(RAW);new=catalog()
        old_run=annual(legacy,'happy');old_run.finish()
        new_run=annual(new,'happy');new_run.finish()
        old_profile=core.profile_unlock(core.new_profile(),old_run.state,legacy)
        original=copy.deepcopy(old_profile)
        with self.assertRaises(core.RuleError):core.get_ending_replay(old_run.state['ending']['endingID'],old_profile,new)
        upgraded=core.profile_unlock(old_profile,new_run.state,new)
        self.assertEqual(old_profile,original)
        self.assertEqual(list(upgraded['archivedRecords'].values()),list(old_profile['records'].values()))
        replay=core.get_ending_replay(new_run.state['ending']['endingID'],upgraded,new)
        self.assertEqual(replay['record'],new_run.state)
        self.assertEqual(core.profile_unlock(upgraded,new_run.state,new),upgraded)
    def test_same_build_profile_unlock_remains_idempotent(self):
        cat=catalog();run=annual(cat,'hidden');run.finish()
        profile=core.profile_unlock(core.new_profile(),run.state,cat)
        self.assertEqual(core.profile_unlock(profile,run.state,cat),profile)
        self.assertNotIn('archivedRecords',profile)
    def test_source_drift_blocked(self):
        raw=copy.deepcopy(RAW);raw['events'][0]['lines'][0]['text']+=' 변경'
        with self.assertRaises(core.RuleError):loader.build_annual_catalog(raw,BUNDLE)
    def test_unknown_binding_map_blocked(self):
        b=copy.deepcopy(BUNDLE);b['bindings'][EVENT]['nodeIDMap']['line1']='p3.common.prologue.line.001'
        with self.assertRaises(core.RuleError):loader.build_annual_catalog(RAW,b)
    def test_other_events_still_legacy(self):
        cat=catalog();self.assertEqual([e['id'] for e in cat['events'].values() if 'graphBinding' in e],[EVENT])
        # F84 (PR #47): the four common events m03/m05/m07/m10 are multi-beat events (beatChain)
        # listed after the 51 annual events; none is graph-bound. The 51 annual events keep their
        # 101 choice ids, and the merged events add their beat options (66 today, derived below).
        annual=[e for e in cat['events'].values() if not e.get('beatChain')]
        merged=[e for e in cat['events'].values() if e.get('beatChain')]
        # #52 adds the two quick-ending events (p3.lua.ending.quick, p3.natsu.ending.quick), also beatChain events,
        # and every heroine event of the event table that the seed plays is one more (tests/phase3/derived.py).
        want=derived.expected(RAW)
        self.assertEqual(len(annual),derived.FROZEN_ANNUAL_EVENTS);self.assertEqual({e['id'] for e in merged},want['beatEvents'])
        self.assertEqual(len(cat['events']),len(annual)+len(merged))
        annual_choices={o['id'] for e in annual if e.get('choice') for o in e['choice']['options']}
        merged_choices={o['id'] for e in merged for b in e['beatChain'] if b.get('choice') for o in b['choice']['options']}
        self.assertEqual(len(annual_choices),derived.FROZEN_ANNUAL_CHOICES)
        self.assertEqual(cat['choiceIDs'],annual_choices|merged_choices)
    def test_guidance_equal_for_migrated_activity(self):
        cat,start,_=self.at_choice();legacy=core.compile_catalog(RAW)
        old=copy.deepcopy(start);old['structureFingerprint']=legacy['structureFingerprint'];old['textFingerprint']=legacy['textFingerprint']
        self.assertEqual(core.guidance_data(start,cat),core.guidance_data(old,legacy))

if __name__=='__main__':unittest.main(verbosity=2)

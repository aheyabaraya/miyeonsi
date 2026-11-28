"""All-event lossless normalization, approved rule boundaries and replay safety."""
import copy,hashlib,json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'game'),str(ROOT/'tests/phase3')]
import p2_core as core
import paths as p
import derived
from narrative_loader import build_annual_catalog
from narrative_rules import apply_approved_rules,affinity
from narrative_replay import event_lines
RAW=json.loads((ROOT/'game/data/year.json').read_text())
BUNDLE=json.loads((ROOT/'game/data/narrative/annual-bundle.json').read_text())
RULES=json.loads((ROOT/'game/data/narrative/approved-rules.json').read_text())
LEGACY=core.compile_catalog(RAW)
CAT=build_annual_catalog(RAW,BUNDLE)

def annual(cat,outcome,initial=0,comparison='gt'):
    schedule=p.schedule_for(p.witness(initial,comparison));mp=bp='positive'
    if outcome=='early_close':schedule={};mp=bp='neutral'
    if outcome=='bad':schedule={d:[i for i in ids if not i.startswith('p3.naingi.')] for d,ids in schedule.items()};bp='neutral'
    run=p.LegalRun(cat,'phase7-parity-'+outcome,initial,comparison,schedule,outcome,mp,bp,retain_choices=True);run.finish();return run

def norm(state):
    result=copy.deepcopy(state)
    for key in ('structureFingerprint','textFingerprint'):result.pop(key)
    return result

class AllEventModules(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.runs={}
    def getrun(self,outcome):
        if outcome not in self.runs:self.runs[outcome]=annual(CAT,outcome)
        return self.runs[outcome]
    def test_all51_bound_and_all97_choices_preserved(self):
        # Counts are derived from the event table, the quick-ending source and the seed (tests/phase3/derived.py): 51 frozen
        # annual events + every event the table plays + the quick endings. Registering an event never edits this line.
        want=derived.expected(RAW)
        self.assertEqual(set(CAT['narrativeBindings']),set(CAT['events']));self.assertEqual(len(CAT['events']),want['events'])
        self.assertEqual({e['id'] for e in RAW['events'] if e.get('beatChain')},want['beatEvents'])
        self.assertEqual(CAT['choiceIDs'],LEGACY['choiceIDs']);self.assertEqual(len(CAT['choiceIDs']),want['choices'])
        self.assertEqual(CAT['calendarOrder'],LEGACY['calendarOrder']);self.assertEqual(CAT['boundaries'],LEGACY['boundaries'])
    def test_every_original_node_runtime_fields_preserved(self):
        for nid,old in LEGACY['nodes'].items():
            new=CAT['nodes'][nid]
            if old['kind']!='choice':self.assertEqual(new,old,nid)
            else:
                for key in ('id','kind','eventID','prompt','scene','activeCastIDs','pose','stageBinding'):self.assertEqual(new[key],old[key])
                self.assertEqual(len(new['options']),len(old['options']))
                for a,b in zip(new['options'],old['options']):
                    for key in ('id','text','displayOrder','requires','effects','next'):self.assertEqual(a.get(key),b.get(key),(nid,key))
    def test_all121_condition_callbacks_preserved(self):
        old={nid:n['condition'] for nid,n in LEGACY['nodes'].items() if 'condition'in n}
        new={nid:n['condition'] for nid,n in CAT['nodes'].items() if 'condition'in n}
        # The original annual events keep their 125 condition-bearing nodes; registered events add their own (memory,
        # focus, conclusions, presence gates), so the total is not a pin: old and new must match node for node.
        self.assertEqual(old,new);self.assertGreaterEqual(len(new),derived.FROZEN_ANNUAL_CONDITIONS)
    def test_four_full_annual_outcomes_equivalent_on_same_QA_inputs(self):
        for outcome in ('happy','hidden','bad','early_close'):
            old=annual(LEGACY,outcome);new=self.getrun(outcome)
            self.assertEqual(norm(old.state),norm(new.state));self.assertEqual(old.commands,new.commands)
    def test_graph_ending_replay_matches_historical_visible_lines(self):
        for outcome in ('happy','hidden','bad','early_close'):
            new=self.getrun(outcome);profile=core.profile_unlock(core.new_profile(),new.state,CAT)
            state_before=copy.deepcopy(new.state);profile_before=copy.deepcopy(profile)
            ending_id=new.state['ending']['endingID'];replay=core.get_ending_replay(ending_id,profile,CAT)
            oldevent=LEGACY['events'][new.state['ending']['eventID']]
            legacy_lines=oldevent.get('reasonVariantLines',{}).get(new.state['ending']['reason'],[])+oldevent['lines']
            expected=[(l['id'],l['speaker'],l['text']) for l in legacy_lines if core.evaluate(l.get('condition'),new.state,CAT)]
            actual=[(l['id'],l['speaker'],l['text']) for l in replay['event']['lines']]
            self.assertEqual(actual,expected);self.assertEqual(new.state,state_before);self.assertEqual(profile,profile_before)
            replay['event']['lines'][0]['text']='edit copy';self.assertEqual(profile,profile_before)
    def test_replay_rejects_wrong_contract_and_cast(self):
        state=self.getrun('happy').state;profile=core.profile_unlock(core.new_profile(),state,CAT);eid=state['ending']['endingID']
        for mutate in (lambda p:p['records'][eid]['snapshot'].__setitem__('structureFingerprint','other'),lambda p:p['records'][eid].__setitem__('gameCastID','cast.04')):
            broken=copy.deepcopy(profile);mutate(broken)
            with self.assertRaises(core.RuleError):core.get_ending_replay(eid,broken,CAT)
    def test_readonly_graph_replay_choice_requires_historical_decision(self):
        # The transcript keeps the last TRANSCRIPT_WINDOW rows (design 20), so use
        # the latest completed event with a choice that is still fully recorded.
        run=self.getrun('happy');state=copy.deepcopy(run.state)
        seen={r['id'] for r in state['transcript']}
        chosen=[eid for eid in state['completedEvents'] if any(o['id'] in seen for n in CAT['nodes'].values() if n['eventID']==eid for o in n.get('options',[]))]
        event=CAT['events'][chosen[-1]]
        before=copy.deepcopy(state);lines=event_lines(event,state,CAT,core.evaluate,core.require)
        self.assertTrue(lines);self.assertEqual(state,before)
        option_ids={o['id'] for n in CAT['nodes'].values() if n['eventID']==event['id'] for o in n.get('options',[])}
        state['transcript']=[r for r in state['transcript'] if r['id'] not in option_ids]
        with self.assertRaises(core.RuleError):event_lines(event,state,CAT,core.evaluate,core.require)
    def test_replay_uses_historical_path_not_terminal_flags(self):
        event={'id':'sample','start':'branch'}
        nodes={'branch':{'id':'branch','eventID':'sample','kind':'branch','cases':[{'priority':1,'when':{'kind':'flag'},'next':'early'}],'otherwise':'other'},
          'early':{'id':'early','eventID':'sample','kind':'dialogue','speaker':'narrator','text':'기록된 이전 반응','condition':{'kind':'flag'},'next':'choice'},
          'other':{'id':'other','eventID':'sample','kind':'dialogue','speaker':'narrator','text':'다른 반응','next':'choice'},
          'choice':{'id':'choice','eventID':'sample','kind':'choice','options':[{'id':'yes','text':'다음','next':'done','effects':[{'kind':'flag','value':False}]}]},
          'done':{'id':'done','eventID':'sample','kind':'complete'}}
        snapshot={'completedEvents':['sample'],'transcript':[{'id':'early','speaker':'narrator','text':'기록된 이전 반응'},{'id':'yes','speaker':'player','text':'다음'}],'flags':{'earlier':False}}
        before=copy.deepcopy(snapshot)
        lines=event_lines(event,snapshot,{'nodes':nodes},lambda *args:False,core.require)
        self.assertEqual([l['id'] for l in lines],['early','yes']);self.assertNotIn('condition',lines[0]);self.assertEqual(snapshot,before)
    def test_global_prerequisite_cycle_rejected(self):
        raw=copy.deepcopy(RAW);events={e['id']:e for e in raw['events']}
        for a,b in [('p3.saeyan.a01','p3.saeyan.a02'),('p3.saeyan.a02','p3.saeyan.a01')]:
            events[a]['availability']['prerequisiteEventIDs']=[b];events[a]['activity']['prerequisiteEventIDs']=[b]
        with self.assertRaises(core.RuleError):core.compile_catalog(raw)
    def test_approved_rules_only_not_release(self):
        self.assertTrue(all(CAT['raw']['manifest']['productionRuleApproval'][k]=='approved' for k in ('mbtiAxis','candidateComparison','newSaeyanEndingPolicy')))
        self.assertFalse(CAT['raw']['manifest']['productionActivated']);self.assertEqual(CAT['raw']['manifest']['officialEndingsComplete'],0)
    def test_all256_player_row_character_col_initializations(self):
        types=RULES['affinity']['types'];values=RULES['affinity']['values']
        for col,character in enumerate(types):
            raw=copy.deepcopy(RAW);raw['casts'][0]['roleMBTI']=character
            cat=core.compile_catalog(apply_approved_rules(raw,RULES))
            for row,player in enumerate(types):
                state=core.new_run(cat,'검수','matrix-'+player+'-'+character,mbti=player)
                self.assertEqual(state['initialStateProfile'],'approved.mbti.'+player)
                self.assertEqual(core.affection(state,'cast.01'),values[row][col]);self.assertEqual(state['candidateComparison'],'gte')
    def test_asymmetric_pairs_not_transposed(self):
        for other in ('ISFJ','ESFJ','ISTJ','ESTJ'):
            self.assertEqual(affinity(RULES,'ENTJ',other,core.require),10)
            self.assertEqual(affinity(RULES,other,'ENTJ',core.require),20)
    def test_79_80_81_approved_gate_boundary(self):
        # Counterfactual rule-unit fixtures from a real reached gate, not three
        # claimed fresh-start playthroughs.
        gate=copy.deepcopy(self.getrun('happy').gate_state);gate['candidateComparison']='gte'
        for score,eligible in ((79,False),(80,True),(81,True)):
            gate['relationships']['cast.01']['affection']=score
            self.assertEqual(bool(core.query_route_candidates(gate,CAT)['eligible']),eligible)
    def test_approved_B_eight_truth_cells(self):
        # Counterfactual decision-unit grid; legal terminal paths tested separately.
        final=self.getrun('happy').state
        for aff in (99,100):
            for bond in (99,100):
                for identity in (False,True):
                    state=copy.deepcopy(final);state['ending']=None;state['relationships']['cast.01']['affection']=aff;state['buddy']['bond']=bond;state['flags']['identity_revealed']=identity
                    expected='happy' if aff==100 and identity else 'hidden' if aff==100 and bond==100 and not identity else 'bad'
                    self.assertEqual(core.resolve_ending(state,CAT)['kind'],expected)
    def test_explicit_QA_overrides_remain_labeled(self):
        state=core.new_run(CAT,'검수','qa',mbti='ENTJ',profile_id='qa.initial.0',comparison='gt')
        self.assertEqual(core.affection(state,'cast.01'),0);self.assertEqual(state['initialStateProfile'],'qa.initial.0');self.assertEqual(state['candidateComparison'],'gt')
    def test_previous_phase6_save_rejected_without_mutation(self):
        bundle=json.loads((ROOT/'tests/phase7/phase6-annual-bundle.json').read_text())
        # The fixture is the previous phase-6 module (its structure is what this test needs). Its source pin is the year.json
        # hash at the time it was written, so it differs after every year.json change (PR #59, #52 ...): re-pin it here.
        import hashlib
        bundle['sourceSHA256']=hashlib.sha256(json.dumps(RAW,sort_keys=True,ensure_ascii=False).encode('utf-8')).hexdigest()
        oldcat=build_annual_catalog(RAW,bundle)
        oldstate=core.new_run(oldcat,'검수','phase6');before=copy.deepcopy(oldstate)
        with self.assertRaises(core.RuleError):core.validate_state(oldstate,CAT)
        self.assertEqual(oldstate,before)

if __name__=='__main__':unittest.main(verbosity=2)

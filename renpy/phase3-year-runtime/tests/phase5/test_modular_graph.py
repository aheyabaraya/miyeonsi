"""Config-driven DAG regression. Run python tests/phase5/test_modular_graph.py."""
import copy
import hashlib
import json
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'game'))
import p2_core as core
import narrative_graph
from narrative_loader import build_review_catalog, review_finished, REVIEW_CONFIG_IDS, REVIEW_EVENT_ID
from narrative_config import resolve_profiles
RAW=json.loads((ROOT/'game/data/year.json').read_text())
BUNDLE=json.loads((ROOT/'game/data/narrative/review-bundle.json').read_text())
PREFIX=REVIEW_EVENT_ID+'.module.'

def build(config=REVIEW_CONFIG_IDS[0], bundle=None):
    return build_review_catalog(RAW, bundle or BUNDLE, config)

def run_scene(catalog, option='try_now', run_id='module-test'):
    state=core.new_run(catalog,'검수',run_id)
    visited=[]; states=[]
    for _ in range(40):
        states.append(copy.deepcopy(state))
        if review_finished(state): return state,visited,states
        node=core.current_node(state,catalog)
        if state['mode']=='calendar': command=core.command_for(state,'begin')
        elif node['kind']=='choice':
            visited.append(node['id']); command=core.command_for(state,'choose',PREFIX+option)
        else:
            visited.append(node['id']); command=core.command_for(state,'advance')
        state,status=core.execute(state,catalog,command)
        assert status=='Committed'
    raise AssertionError('Review did not finish')

class ModularGraphTests(unittest.TestCase):
    def test_legacy_compiled_catalog_golden(self):
        golden=json.loads((ROOT/'tests/phase5/legacy-golden.json').read_text())
        self.assertEqual(hashlib.sha256((ROOT/'game/data/year.json').read_bytes()).hexdigest(),golden['rawSHA256'])
        compiled=core.compile_catalog(RAW)
        self.assertEqual(hashlib.sha256(json.dumps(compiled,sort_keys=True,default=lambda x:sorted(x)).encode()).hexdigest(),golden['compiledSHA256'])
    def test_same_template_changes_sequence_not_only_score(self):
        a,an,_=run_scene(build(REVIEW_CONFIG_IDS[0]));b,bn,_=run_scene(build(REVIEW_CONFIG_IDS[1]))
        self.assertIn(PREFIX+'active',an);self.assertNotIn(PREFIX+'reflect',an)
        self.assertIn(PREFIX+'reflect',bn);self.assertNotIn(PREFIX+'active',bn)
        self.assertIn(PREFIX+'join',an);self.assertIn(PREFIX+'join',bn)
        self.assertEqual(a['relationships'],b['relationships'])
        self.assertNotEqual(a['transcript'],b['transcript'])
    def test_choice_memory_survives_reconvergence(self):
        _,an,_=run_scene(build(),'try_now');_,bn,_=run_scene(build(),'wait_first')
        self.assertIn(PREFIX+'join',an);self.assertIn(PREFIX+'join',bn)
        self.assertIn(PREFIX+'callback_now',an);self.assertNotIn(PREFIX+'callback_wait',an)
        self.assertIn(PREFIX+'callback_wait',bn);self.assertNotIn(PREFIX+'callback_now',bn)
    def test_determinism(self):
        self.assertEqual(run_scene(build()),run_scene(build()))
    def test_inputs_not_mutated(self):
        before=copy.deepcopy((RAW,BUNDLE));run_scene(build());self.assertEqual(before,(RAW,BUNDLE))
    def test_every_stable_checkpoint_json_roundtrip(self):
        cat=build();final,_,states=run_scene(cat)
        for state in states+[final]:
            restored=json.loads(json.dumps(state));self.assertTrue(core.validate_state(restored,cat));self.assertEqual(state,restored)
    def test_save_rejects_other_config_without_mutation(self):
        state,_,_=run_scene(build());before=copy.deepcopy(state)
        with self.assertRaises(core.RuleError):core.validate_state(state,build(REVIEW_CONFIG_IDS[1]))
        with self.assertRaises(core.RuleError):core.validate_state(state,core.compile_catalog(RAW))
        self.assertEqual(state,before)
    def test_retry_and_conflicting_choice(self):
        cat=build();_,_,states=run_scene(cat);state=next(s for s in states if s['cursor']['nodeID']==PREFIX+'invite')
        cmd=core.command_for(state,'choose',PREFIX+'try_now');result,status=core.execute(state,cat,cmd)
        again,status=core.execute(result,cat,cmd);self.assertEqual(status,'AlreadyApplied');self.assertEqual(again,result)
        bad=dict(cmd,itemID=PREFIX+'wait_first')
        with self.assertRaises(core.RuleError):core.execute(result,cat,bad)
    def test_rollback_rejoin_rejects_discarded_branch_command(self):
        cat=build();_,_,a=run_scene(cat,'try_now');_,_,b=run_scene(cat,'wait_first')
        sa=next(s for s in a if s['cursor']['nodeID']==PREFIX+'join');sb=next(s for s in b if s['cursor']['nodeID']==PREFIX+'join')
        self.assertEqual(sa['revision'],sb['revision']);self.assertNotEqual(sa['token'],sb['token'])
        before=copy.deepcopy(sb)
        with self.assertRaises(core.RuleError):core.execute(sb,cat,core.command_for(sa,'advance'))
        self.assertEqual(sb,before)
    def test_parameter_override_precedes_profile(self):
        b=copy.deepcopy(BUNDLE);b['characters'][REVIEW_CONFIG_IDS[0]]['parameterOverrides']['approach']='private_reflection'
        _,nodes,_=run_scene(build(bundle=b));self.assertIn(PREFIX+'reflect',nodes)
    def test_author_voice_override(self):
        b=copy.deepcopy(BUNDLE);b['characters'][REVIEW_CONFIG_IDS[0]]['voiceOverrides']['active']='같은 사건, 별도로 집필한 말투.'
        state,_,_=run_scene(build(bundle=b));self.assertIn('같은 사건, 별도로 집필한 말투.',[r['text'] for r in state['transcript']])
    def test_same_mbti_different_identity_and_cast_isolation(self):
        b=copy.deepcopy(BUNDLE)
        b['characters']['other.enfp']={'canonicalMemberID':'M04','profileID':'profile.ENFP','parameterOverrides':{'disclosure':'gradual'},'voiceOverrides':{'active':'다른 인물의 독립된 문장.'}}
        profiles=resolve_profiles(b,{},core.require)
        self.assertEqual(profiles['other.enfp']['mbti'],profiles[REVIEW_CONFIG_IDS[0]]['mbti'])
        self.assertNotEqual(profiles['other.enfp']['canonicalMemberID'],profiles[REVIEW_CONFIG_IDS[0]]['canonicalMemberID'])
        self.assertNotEqual(profiles['other.enfp']['voiceOverrides'],profiles[REVIEW_CONFIG_IDS[0]]['voiceOverrides'])
        cat=build();cast2=copy.deepcopy(cat['casts']['cast.01']);cast2.update(gameCastID='cast.02',canonicalMemberID='M04')
        cat['casts']['cast.02']=cast2
        state={'relationships':{'cast.01':{'affection':10,'flags':{}},'cast.02':{'affection':30,'flags':{}}},'lastChanges':[]}
        core.apply_effect(state,{'kind':'affection','gameCastID':'cast.02','amount':5},cat,{'effectTargets':['cast.02'],'gameCastID':'cast.02'})
        self.assertEqual(state['relationships']['cast.01']['affection'],10);self.assertEqual(state['relationships']['cast.02']['affection'],35)
    def reject(self, change):
        b=copy.deepcopy(BUNDLE);change(b)
        with self.assertRaises(core.RuleError):build(bundle=b)
    def test_dangling(self):self.reject(lambda b:b['templates']['shared.invitation.v1']['nodes'][0].update(next='absent'))
    def test_unreachable(self):self.reject(lambda b:b['templates']['shared.invitation.v1']['nodes'].append({'id':'orphan','kind':'complete'}))
    def test_cycle(self):self.reject(lambda b:b['templates']['shared.invitation.v1']['nodes'][0].update(next='open'))
    def test_duplicate_id(self):self.reject(lambda b:b['templates']['shared.invitation.v1']['nodes'].append(copy.deepcopy(b['templates']['shared.invitation.v1']['nodes'][0])))
    def test_missing_fallback(self):self.reject(lambda b:b['templates']['shared.invitation.v1']['nodes'][2].pop('otherwise'))
    def test_ambiguous_priorities(self):self.reject(lambda b:b['templates']['shared.invitation.v1']['nodes'][2]['cases'].append(copy.deepcopy(b['templates']['shared.invitation.v1']['nodes'][2]['cases'][0])))
    def test_unknown_mbti(self):self.reject(lambda b:b['profiles']['profile.ENFP'].update(mbti='ABCD'))
    def test_unknown_parameter(self):self.reject(lambda b:b['characters'][REVIEW_CONFIG_IDS[0]]['parameterOverrides'].update(evil='x'))
    def test_invalid_parameter(self):self.reject(lambda b:b['characters'][REVIEW_CONFIG_IDS[0]]['parameterOverrides'].update(approach='aggressive'))
    def test_identity_mismatch(self):self.reject(lambda b:b['characters'][REVIEW_CONFIG_IDS[0]].update(canonicalMemberID='M04'))
    def test_missing_voice_key(self):self.reject(lambda b:b['characters'][REVIEW_CONFIG_IDS[0]]['voiceOverrides'].update(absent='typo'))
    def test_arbitrary_code_not_supported(self):self.reject(lambda b:b['templates']['shared.invitation.v1']['nodes'][2]['cases'][0].update(when={'kind':'python','code':'print(1)'}))
    def test_production_stays_blocked(self):
        for cid in REVIEW_CONFIG_IDS:
            cat=build(cid);self.assertFalse(cat['raw']['manifest']['productionActivated']);self.assertEqual(cat['raw']['manifest']['officialEndingsComplete'],0)
            for key in ('mbtiAxis','candidateComparison','newSaeyanEndingPolicy'):self.assertEqual(cat['raw']['manifest']['productionRuleApproval'][key],'pending')

if __name__=='__main__': unittest.main(verbosity=2)

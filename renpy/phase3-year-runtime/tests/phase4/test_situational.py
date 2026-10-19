import unittest,sys,pathlib,json,hashlib,copy
ROOT=pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'game'))
import p4_composition as view
class SituationalTests(unittest.TestCase):
    def test_composition_and_no_mutation(self):
        actors=['actor.saeyan']; voices=['player','saeyan']; before=copy.deepcopy((actors,voices))
        for scene in ('campus_day','library_day','lake_evening','dorm_evening'):
            for choice in (False,True):
                result=view.compose(actors,'saeyan',voices,choice,scene,str)
                self.assertEqual(result['composition'],'closeup')
                self.assertEqual(sum(v['active'] for v in result['participants']),1)
                self.assertEqual(result['participants'][1]['speakerID'],'saeyan')
        self.assertEqual((actors,voices),before)
    def test_layouts(self):
        for count,mode in ((0,'environment'),(1,'closeup'),(2,'two_shot'),(3,'ensemble')):
            for choice in (False,True):
                data=view.compose(['actor.'+str(i) for i in range(count)],'player',['player'],choice,'campus_day',str)
                self.assertEqual(data['composition'],mode)
                self.assertEqual(len(data['actors']),count)
                for a in data['actors']:
                    # Conservatively protect the entire portrait width for side choices.
                    if choice:self.assertLess(a['x']+333*a['zoom'],875)
                    x,y,w,h=a['faceSafe']
                    self.assertLess(y+h,636)
                    if choice:self.assertLess(x+w,875)
    def test_supporting_voice_never_substitutes_portrait(self):
        result=view.compose([], 'naingi',['player','naingi'],False,'dorm_evening',str)
        self.assertEqual(result['actors'],[])
        self.assertEqual(result['participants'][1],{'speakerID':'naingi','name':'naingi','active':True})
    def test_active_actor_kept_in_large_ensemble(self):
        ids=['actor.'+str(i) for i in range(13)]
        result=view.compose(ids,'s12',['s'+str(i) for i in range(13)],True,'campus_day',str,speaker_actor='actor.12')
        self.assertEqual([a['actorID'] for a in result['actors']],['actor.0','actor.1','actor.12'])
        self.assertTrue(any(v['active'] for v in result['participants']))
        self.assertEqual(len(result['participants']),4)
        for active in (ids[0],ids[1],ids[-1]):
            result=view.compose(ids,active,ids,False,'campus_day',str,speaker_actor=active)
            self.assertEqual(len(result['actors']),3)
            self.assertEqual(result['composition'],'ensemble')
            self.assertEqual(len(result['participants']),4)
            self.assertIn(active,[a['actorID'] for a in result['actors']])
    def test_reducer_and_story_unchanged(self):
        # Phase6 mouth work preserves the approved phase5 modular runtime.
        # Archive provenance/hash is recorded separately; phase4 history is untouched.
        baseline=json.loads((ROOT/'evidence/phase6/phase5-preservation-baseline.json').read_text())
        for name,digest in baseline['hashes'].items():
            self.assertEqual(hashlib.sha256((ROOT/name).read_bytes()).hexdigest(),digest,name)
    def test_runtime_contains_no_reference_assets(self):
        for f in (ROOT/'game').rglob('*'):
            self.assertFalse(any(x in f.name.lower() for x in ('chloe','firefly','columbina','lostword','hoyolab','astra')))
if __name__=='__main__':unittest.main()

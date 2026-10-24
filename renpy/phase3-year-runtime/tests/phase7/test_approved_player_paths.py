"""All16 normal (non-QA-profile) player MBTI starts to legal annual happy ending."""
import json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'game'),str(ROOT/'tests/phase3')]
import p2_core as core
import paths as p
from narrative_loader import build_annual_catalog
raw=json.loads((ROOT/'game/data/year.json').read_text());bundle=json.loads((ROOT/'game/data/narrative/annual-bundle.json').read_text())
cat=build_annual_catalog(raw,bundle)
class ApprovedPlayerPaths(unittest.TestCase):
 def test_all16_normal_player_profiles_reach_legal_happy(self):
  reports=[]
  for mbti in bundle['approvedRules']['affinity']['types']:
   label='approved-player-'+mbti
   fresh=core.new_run(cat,'검수',label,mbti=mbti)
   initial=core.affection(fresh,'cast.01');schedule=p.schedule_for(p.witness(initial,'gte'))
   driver=p.LegalRun(cat,label,initial,'gte',schedule,'happy','positive','positive')
   # Supply the genuine new_run output before ANY command. No fixture field
   # mutation or post-start state injection: all later changes use execute.
   driver.state=fresh;driver.finish()
   self.assertEqual(driver.state['initialStateProfile'],'approved.mbti.'+mbti)
   self.assertEqual(driver.state['player']['mbti'],mbti)
   self.assertEqual(driver.state['candidateComparison'],'gte')
   self.assertEqual(driver.state['ending']['kind'],'happy')
   reports.append(dict(driver.report(),playerMBTI=mbti,initialProfile=driver.state['initialStateProfile']))
  (ROOT/'evidence/phase7/approved-player-paths.json').write_text(json.dumps({'status':'PASS','profiles':16,'runs':reports},ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':unittest.main(verbosity=2)

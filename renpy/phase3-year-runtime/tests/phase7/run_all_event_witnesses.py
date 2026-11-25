"""Run existing 70 legal annual witnesses on the actual all-module approved loader.
Source-provenance assertions still check immutable legacy authoring data; new
approved-rule/default assertions live in test_all_event_modules.py.
"""
import hashlib,json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'game'),str(ROOT/'tests/phase3')]
import test_year_paths as suite
from narrative_loader import build_annual_catalog
raw=json.loads((ROOT/'game/data/year.json').read_text());bundle=json.loads((ROOT/'game/data/narrative/annual-bundle.json').read_text())
suite.p.load_catalog=lambda:build_annual_catalog(raw,bundle)
result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(suite.AnnualLegalPaths))
report={'status':'PASS' if result.wasSuccessful() else 'FAIL','loader':'build_annual_catalog(all51,approvedRules)','testMethods':result.testsRun,'terminalPaths':len(suite.p.ALL_RUNS),'commands':sum(r['commands'] for r in suite.p.ALL_RUNS),'choiceSuffixes':len(suite.p.CHOICE_BRANCHES),'distinctChoices':len({r['choiceID'] for r in suite.p.CHOICE_BRANCHES}),'runs':suite.p.ALL_RUNS,'failures':[str(t)+'\n'+e for t,e in result.failures+result.errors],'structureFingerprint':suite.p.load_catalog()['structureFingerprint'],'hashes':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ['game/p2_core.py','game/narrative_graph.py','game/narrative_replay.py','game/narrative_slice.py','game/narrative_rules.py','game/data/narrative/annual-bundle.json']}}
(ROOT/'evidence/phase7/all-event-witnesses.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:report[k] for k in ['status','testMethods','terminalPaths','commands','distinctChoices']},indent=2))
raise SystemExit(0 if result.wasSuccessful() else 1)

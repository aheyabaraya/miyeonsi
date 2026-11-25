"""Executable three-date slice evidence, no native UI claims."""
import copy, itertools, json, sys, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'game'))
import p2_core as core
from lua_loader import build_lua_catalog,dev_lua_slice_finished,LUA_EVENT_IDS
RAW=json.loads((ROOT/'game/data/year.json').read_text())
BUNDLE=json.loads((ROOT/'game/data/narrative/lua-slice.json').read_text())

def catalog(bundle=None):return build_lua_catalog(RAW,bundle or BUNDLE)
def play(cat,choices=('wait_first',)*4,start=None):
 state=copy.deepcopy(start) if start else core.new_run(cat,'검수','lua-proof')
 checkpoints=[]; visits=[]
 for _ in range(200):
  checkpoints.append(copy.deepcopy(state))
  if dev_lua_slice_finished(state):return state,checkpoints,visits
  node=core.current_node(state,cat)
  if state['mode']=='calendar':cmd=core.command_for(state,'begin')
  elif state['mode']=='night':cmd=core.command_for(state,'next_day')
  elif node and node['kind']=='choice':
   index=LUA_EVENT_IDS.index(node['eventID']);cmd=core.command_for(state,'choose',node['eventID']+'.module.'+choices[index])
  else:cmd=core.command_for(state,'advance')
  if node:visits.append(node['id'])
  state,status=core.execute(state,cat,cmd)
  assert status=='Committed'
 raise AssertionError('Slice failed to terminate')

class LuaSliceTests(unittest.TestCase):
 def test_all_sixteen_paths_finish_only_authored_events(self):
  cat=catalog()
  for choices in itertools.product(('try_now','wait_first'),repeat=4):
   final,states,visits=play(cat,choices)
   self.assertEqual(final['completedEvents'],list(LUA_EVENT_IDS))
   self.assertEqual({s['calendar']['entryID'] for s in states},set(cat['raw']['developmentSlice']['calendarEntryIDs']))
   self.assertEqual(final['relationships']['cast.01']['affection'],0)
   self.assertEqual(final['relationships']['cast.04']['affection'],5*choices.count('wait_first'))
   self.assertIsNone(final['ending']);self.assertFalse(final['endingSeen'])
   self.assertTrue(all(x.startswith(LUA_EVENT_IDS) for x in visits))
 def test_cross_event_choice_memory(self):
  cat=catalog();_,_,a=play(cat,('try_now',)*4);_,_,b=play(cat,('wait_first',)*4)
  for eid in LUA_EVENT_IDS[1:]:
   self.assertIn(eid+'.module.remember_shared',a)
   self.assertNotIn(eid+'.module.remember_shared',b)
   self.assertIn(eid+'.module.remember_private',b)
  for eid in LUA_EVENT_IDS:
   self.assertIn(eid+'.module.join',a);self.assertIn(eid+'.module.join',b)
 def test_every_checkpoint_save_resume(self):
  cat=catalog();expected,states,_=play(cat)
  for s in states:
   restored=json.loads(json.dumps(s));core.validate_state(restored,cat)
   final,_,_=play(cat,start=restored)
   self.assertEqual(expected,final)
 def test_config_changes_nodes_not_just_points(self):
  a=catalog();b=copy.deepcopy(BUNDLE)
  for c in b['module']['characters'].values():c['parameterOverrides']['approach']='shared_action'
  sa,_,an=play(a,('try_now',)*4);sb,_,bn=play(catalog(b),('try_now',)*4)
  self.assertEqual(sa['relationships'],sb['relationships'])
  for eid in LUA_EVENT_IDS:
   self.assertIn(eid+'.module.reflect',an);self.assertIn(eid+'.module.active',bn)
 def test_isolated_cast_state(self):
  cat=catalog();s=core.new_run(cat,'검수','isolation',profile_id='qa.initial.40')
  final,_,_=play(cat,start=s)
  self.assertEqual(final['relationships']['cast.01']['affection'],40)
  self.assertEqual(final['relationships']['cast.01']['flags'],{})
  self.assertEqual(final['relationships']['cast.04']['affection'],20)
 def test_old_and_other_config_save_rejected(self):
  cat=catalog();s,_,_=play(cat)
  with self.assertRaises(core.RuleError):core.validate_state(s,core.compile_catalog(RAW))
  # Runtime/save contract (R5): a text-only patch keeps the save valid.
  changed=copy.deepcopy(BUNDLE);changed['module']['characters']['lua.infp.scene1']['voiceOverrides']['open']+=' 수정'
  self.assertTrue(core.validate_state(s,catalog(changed)))
 def test_completion_cannot_leak_into_annual(self):
  cat=catalog();s,_,_=play(cat)
  for kind in ('begin','advance','next_day','activity','rest'):
   with self.assertRaises(core.RuleError):core.execute(s,cat,core.command_for(s,kind))
 def test_approved_matrix_all_sixteen_player_rows(self):
  rules=json.loads((ROOT/'game/data/narrative/approved-rules.json').read_text())
  cat=build_lua_catalog(RAW,BUNDLE,rules);types=rules['affinity']['types']
  for index,player in enumerate(types):
   state=core.new_run(cat,'검수','approved-'+player,mbti=player)
   self.assertEqual(state['relationships']['cast.04']['affection'],rules['affinity']['values'][index][types.index('INFP')])
   self.assertEqual(state['relationships']['cast.01']['affection'],rules['affinity']['values'][index][types.index('ENFP')])
   self.assertEqual(state['candidateComparison'],'gte')
   final,_,_=play(cat,start=state)
   self.assertEqual(final['relationships']['cast.01'],state['relationships']['cast.01'])
   self.assertEqual(final['relationships']['cast.04']['affection'],state['relationships']['cast.04']['affection']+20)
   self.assertIsNone(final['ending'])
 def test_inputs_unchanged(self):
  before=copy.deepcopy((RAW,BUNDLE));catalog();self.assertEqual(before,(RAW,BUNDLE))

if __name__=='__main__':unittest.main()

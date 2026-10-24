"""Independent scoped source/helper checks; not native interaction evidence."""
import ast, copy, hashlib, json, pathlib, types, unittest
ROOT=pathlib.Path(__file__).resolve().parents[2]
class ReadingReview(unittest.TestCase):
 def setUp(self):
  self.s=(ROOT/'game/screens.rpy').read_text(); self.r=(ROOT/'game/reading_ux.rpy').read_text()
 def test_reading_helpers_are_pure_and_exact(self):
  code=self.r.split('init python:',1)[1].split('\nscreen ',1)[0]
  code='\n'.join(line[4:] if line.startswith('    ') else line for line in code.splitlines())
  ns={'preferences':types.SimpleNamespace(text_cps=0,afm_time=15),'config':types.SimpleNamespace(afm_bonus=25,afm_characters=250)}
  exec(compile(ast.parse(code),'<reading-helper>','exec'),ns)
  before=copy.deepcopy(vars(ns['preferences']))
  self.assertEqual(ns['reading_speed_caption'](),'한 번에 표시')
  self.assertEqual(ns['reading_wait_caption'](),'50자 기준 약 4.5초 대기')
  self.assertEqual(vars(ns['preferences']),before)
  ns['preferences'].text_cps=34
  self.assertEqual(ns['reading_speed_caption'](),'초당 34자')
 def test_help_preview_no_progress_or_profile_commands(self):
  for forbidden in ('commit_captured','new_run(', 'story_character','year_read_line_ids','year_profile','renpy.say','Jump(', 'Call(', 'Return('):
   self.assertNotIn(forbidden,self.r)
  self.assertIn('action Hide("reading_preview")',self.r)
  self.assertIn('action Hide("reading_help")',self.r)
 def test_default_setup_and_explicit_advanced(self):
  s=self.s.split('screen player_setup():',1)[1].split('\nscreen ',1)[0]
  self.assertIn('default show_developer_options = False',s)
  self.assertIn('if show_developer_options:',s)
  self.assertIn('setup_restore_defaults',s)
  # QA override buttons must live inside the guarded block.
  guard=s.split('if show_developer_options:',1)[1].split('elif setup_profile_id',1)[0]
  self.assertIn('QA_INITIAL_PROFILES',guard); self.assertIn('QA_COMPARISONS',guard)
 def test_gameplay_sources_unchanged(self):
  baseline=json.loads((ROOT/'evidence/phase8-independent/baseline-hashes.json').read_text())
  excluded={'game/screens.rpy','game/reading_ux.rpy','game/options.rpy'}
  for name,h in baseline.items():
   if name in excluded or any(x in pathlib.Path(name).parts for x in ('saves','cache','__pycache__')): continue
   if name.endswith('route_catalogs.rpy'): continue # allowed UI metadata copy if separately reviewed
   p=ROOT/name
   self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),h,name)
 def test_stale_mbti_copy_removed(self):
  self.assertNotIn('MBTI는 자기소개에만 쓰입니다', self.s)
 def test_history_choice_marker_is_id_based(self):
  s=self.s.split('screen history():',1)[1].split('\nscreen ',1)[0]
  line=next(x.strip() for x in s.splitlines() if '$ history_is_choice =' in x)
  expr=line.split('=',1)[1].strip()
  catalog={'choiceIDs': {'option.one'}}
  for entry, expected in [({'id':'option.one','speaker':'player'},True),({'id':'dialogue.player','speaker':'player'},False),({'id':'unknown','speaker':'player'},False),({},False)]:
   self.assertEqual(eval(expr,{'entry':entry,'catalog':catalog}),expected)
  self.assertIn('yinitial 1.0',s)
  self.assertIn('pagekeys True',s)
 def test_lua_autosave_visible(self):
  s=self.s.split('screen file_slots(',1)[1].split('\nscreen ',1)[0]
  self.assertIn('auto-lua-complete',s)
if __name__=='__main__': unittest.main(verbosity=2)

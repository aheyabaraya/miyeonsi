import pathlib,sys,json
p=pathlib.Path(__file__).resolve().parents[2];sys.path.insert(0,str(p/'game'));import p2_core as c,lua_loader
cat=lua_loader.build_lua_catalog(json.loads((p/'game/data/year.json').read_text()),json.loads((p/'game/data/narrative/lua-slice.json').read_text()),json.loads((p/'game/data/narrative/approved-rules.json').read_text()))
rows=['# Generated legal native UI traces for the four Lua encounters on three dates.']
for pattern in ['try','wait']:
 rows += ['',f'testcase p7_native_lua_{pattern}:',"    click id 'route_selector'","    click id 'route_select_dev_lua'","    click id 'setup_qa.initial.0'","    click id 'setup_comparison_gt'","    click id 'setup_begin'"]
 s=c.new_run(cat,'새내기','trace','ENTJ',profile_id='qa.initial.0',comparison='gt');step=0;dates=set()
 while s['mode']!='slice_complete':
  mode=s['mode'];node=c.current_node(s,cat);step+=1
  assert step<150
  if mode=='calendar':
   rows+=["    assert screen 'calendar_card'",f"    screenshot 'p7-lua-{pattern}-date-{len(dates)}.png'","    click id 'calendar_begin'"];dates.add(c.date_for(s,cat));cmd=c.command_for(s,'begin')
  elif mode=='night':rows += ["    click id 'night_next'"];cmd=c.command_for(s,'next_day')
  elif mode=='story' and node['kind']=='choice':
   option=next(o for o in node['options'] if o['id'].endswith('try_now' if pattern=='try' else 'wait_first'));rows += ["    pause .3",f"    screenshot 'p7-lua-{pattern}-choice-{step}.png'",f"    click id {option['id']!r}"];cmd=c.command_for(s,'choose',option['id'])
  elif mode=='story':
   if '.remember_' in node['id']:rows += [f"    screenshot 'p7-lua-{pattern}-callback-{step}.png'"]
   rows += [f"    advance until eval run_state['revision'] > {s['revision']}"];cmd=c.command_for(s,'advance')
  else:raise ValueError(mode)
  s,status=c.execute(s,cat,cmd);rows += [f"    assert eval run_state['revision'] == {s['revision']}"]
  if s['mode']=='story':rows += [f"    assert eval run_state['cursor']['nodeID'] == {s['cursor']['nodeID']!r}"]
  if step==7:
   rows += [f"    $ p7_checkpoint('lua-{pattern}-mid')",f"    $ assert save_native('qa-lua-{pattern}-mid', quiet=True)",f"    $ load_native('qa-lua-{pattern}-mid')","    pause .3",f"    assert eval p7_same('lua-{pattern}-mid')"]
 rows += ["    assert screen 'dev_lua_slice_complete'","    assert eval run_state['ending'] is None and not run_state['endingSeen']",f"    assert eval run_state['completedEvents'] == {list(lua_loader.LUA_EVENT_IDS)!r}",f"    assert eval run_state['relationships']['cast.04']['affection'] == {s['relationships']['cast.04']['affection']}",f"    screenshot 'p7-lua-{pattern}-completed.png'",f"    $ p3_ui_write('p7-lua-{pattern}', {{'status':'PASS','actualState':run_state,'legalUICommands':{step}}})"]
import re
text='\n'.join(rows)+'\n'
text=re.sub(r"    assert eval run_state\['revision'\] == \d+\n    assert eval run_state\['cursor'\]\['nodeID'\] == '[^']+\.complete'\n    advance until eval run_state\['revision'\] > \d+\n", '', text)
(p/'tests/phase7/native_lua_paths.rpy').write_text(text)
print('Generated',len(rows),'lines')

p=ROOT if 'ROOT' in globals() else p
f=p/'tests/phase7/native_lua_paths.rpy'
s=f.read_text();a=s.index('testcase p7_native_lua_try:');b=s.index('testcase p7_native_lua_wait:')
part=s[a:b].replace('p7_native_lua_try','p7_native_lua_approved').replace("    click id 'setup_qa.initial.0'\n",'').replace("    click id 'setup_comparison_gt'\n",'').replace('lua-try','lua-approved').replace("run_state['relationships']['cast.04']['affection'] == 0", "run_state['relationships']['cast.04']['affection'] == catalog['raw']['initialProfiles']['approved.mbti.ENTJ']['affection']['cast.04']")
part=part.replace("    click id 'setup_begin'\n", "    assert eval setup_profile_id == 'approved.mbti' and setup_comparison == 'gte'\n    click id 'setup_begin'\n    assert eval run_state['initialStateProfile'] == 'approved.mbti.ENTJ'\n",1)
f.write_text(s+'\n'+part)

s=f.read_text()
for name in ['try','wait','approved']:
 s=s.replace(f"    screenshot 'p7-lua-{name}-completed.png'", f"    assert eval persistent.year_profile == p3_ui_state.data['lua-{name}-mid.profile']\n    screenshot 'p7-lua-{name}-completed.png'")
f.write_text(s)

# Phase8: diagnostics are explicitly opened; scroll only for the lower QA controls.
fixture = p/'tests/phase7/native_lua_paths.rpy'
out = []
for line in fixture.read_text().splitlines(True):
 if 'click id ' in line and 'setup_qa.initial.' in line:
  out.append("    click id 'setup_advanced'\n")
 if 'click id ' in line and 'setup_comparison_' in line:
  out.extend(["    $ renpy.get_widget('player_setup', 'setup_options_scroll').yadjustment.change(500)\n", "    pause 0.1\n"])
 out.append(line)
fixture.write_text(''.join(out))

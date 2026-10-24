#!/usr/bin/env python3
"""Isolated Ren'Py presentation lane; not a platform release test."""
import argparse,hashlib,json,os,platform,shutil,subprocess,time
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--tests',nargs='+',required=True);p.add_argument('--touch',action='store_true');p.add_argument('--reuse',action='store_true');a=p.parse_args()
ROOT=Path(__file__).resolve().parents[2];SDK=ROOT.parent/'tooling/renpy-8.5.3-sdk/renpy.sh'
TMP=Path('/tmp/p3-native-ui-touch' if a.touch else '/tmp/p3-native-ui');TARGET=TMP/'project';OUT=ROOT/'evidence/presentation'/('native-touch' if a.touch else 'native')
OUT.mkdir(parents=True,exist_ok=True)
if not a.reuse:
 if TMP.exists():shutil.rmtree(TMP)
 (TMP/'home').mkdir(parents=True)
 shutil.copytree(ROOT/'game',TARGET/'game',ignore=shutil.ignore_patterns('*.rpyc','*.pyc','__pycache__','cache','saves','qa*.rpy'))
for name in ('native_common.rpy','native_ui.rpy'):
 shutil.copy2(ROOT/'tests/phase3'/name,TARGET/'game'/('qa_'+name))
ENV=dict(os.environ,HOME=str(TMP/'home'),SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy',RENPY_RENDERER='sw',RENPY_SCALE_FACTOR='0.8')
if a.touch:ENV.update(RENPY_EMULATOR='touch',RENPY_VARIANT='touch small')
(OUT/'environment.json').write_text(json.dumps({'platform':platform.platform(),'engine':'RenPy 8.5.3.26051504','env':{k:v for k,v in ENV.items() if k.startswith('RENPY_') or k.startswith('SDL_') or k=='HOME'},'nativeLimits':['Physical touch NOT_RUN','Windows/macOS NOT_RUN','GPU/audio hardware NOT_RUN'],'sourceHashes':{str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest() for f in (ROOT/'game').rglob('*') if f.is_file() and f.suffix not in ('.rpyc','.pyc') and not set(f.parts)&{'__pycache__','cache','saves'}}},indent=2))
summary={}
for test in a.tests:
 command=[str(SDK),str(TARGET),'test',test,'--overwrite-screenshots','--hide-execution','no']
 start=time.monotonic()
 with (OUT/(test+'.log')).open('w') as stream:
  stream.write('COMMAND '+json.dumps(command)+'\n');stream.flush()
  try:r=subprocess.run(command,env=ENV,stdout=stream,stderr=subprocess.STDOUT,timeout=240)
  except subprocess.TimeoutExpired:r=subprocess.CompletedProcess(command,124)
 status='PASS' if r.returncode==0 else 'FAIL'
 summary[test]={'status':status,'returnCode':r.returncode,'seconds':round(time.monotonic()-start,3)}
 print(test,summary[test],flush=True)
 (OUT/'summary.json').write_text(json.dumps(summary,indent=2))
 for f in TARGET.rglob('*.png'):
  if 'screenshots' in f.parts or 'tests' in f.parts:
   (OUT/'screenshots').mkdir(exist_ok=True);shutil.copy2(f,OUT/'screenshots'/f.name)
 reports=TARGET/'evidence/native-ui'
 if reports.exists():
  for f in reports.glob('*.json'):shutil.copy2(f,OUT/f.name)
 if r.returncode:
  print((OUT/(test+'.log')).read_text()[-8000:],flush=True)
  break
raise SystemExit(any(x['status']!='PASS' for x in summary.values()))

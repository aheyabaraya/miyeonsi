#!/usr/bin/env python3
"""Independent native-engine runner with isolated saves and immutable source snapshot."""
import argparse,hashlib,json,os,pathlib,shutil,subprocess,time
p=argparse.ArgumentParser();p.add_argument('project',type=pathlib.Path);p.add_argument('--runner',type=pathlib.Path,required=True);p.add_argument('--out',type=pathlib.Path,required=True);p.add_argument('--cases',type=pathlib.Path,nargs='+',required=True);p.add_argument('--tests',nargs='+',required=True);p.add_argument('--timeout',type=int,default=240);p.add_argument('--reuse',action='store_true');p.add_argument('--legacy-save',type=pathlib.Path);a=p.parse_args()
project=a.project.resolve();out=a.out.resolve();target=out/'project';out.mkdir(parents=True,exist_ok=True)
if not a.reuse:
    target.mkdir();(out/'home').mkdir()
    shutil.copytree(project/'game',target/'game',ignore=shutil.ignore_patterns('saves','cache','__pycache__','*.rpyc','*.pyc','qa_*.rpy'))
    hashes={str(f.relative_to(project)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((project/'game').rglob('*')) if f.is_file() and f.suffix in ('.rpy','.py','.json','.png','.jpg','.otf','.ogg') and not any(x in f.parts for x in ('saves','cache','__pycache__'))}
    (out/'source-hashes.json').write_text(json.dumps(hashes,indent=2))
for i,c in enumerate(a.cases):shutil.copy2(c,target/'game'/('qa_independent_'+str(i)+'.rpy'))
env=dict(os.environ,HOME=str(out/'home'),SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy',RENPY_RENDERER='sw',RENPY_SCALE_FACTOR='0.8')
if a.legacy_save:
    assert a.legacy_save.is_file(), 'Missing native legacy save fixture'
    (target/'legacy-save-source.txt').write_text(str(a.legacy_save.resolve()))
    env['MIYEONSI_LEGACY_NATIVE_SAVE']=str(a.legacy_save.resolve())
results=json.loads((out/'summary.json').read_text()) if (out/'summary.json').exists() else {}
for name in a.tests:
    started=time.monotonic()
    with (out/(name+'.log')).open('w') as log:
        try:r=subprocess.run([str(a.runner.resolve()),str(target),'test',name,'--overwrite-screenshots','--hide-execution','no'],env=env,stdout=log,stderr=subprocess.STDOUT,timeout=a.timeout)
        except subprocess.TimeoutExpired:r=subprocess.CompletedProcess(name,124);log.write('\nINDEPENDENT QA: timeout.\n')
    results[name]={'status':'PASS' if r.returncode==0 else 'FAIL','returnCode':r.returncode,'elapsedSeconds':time.monotonic()-started}
    print(name,results[name],flush=True);(out/'summary.json').write_text(json.dumps(results,indent=2))
    if r.returncode:print((out/(name+'.log')).read_text()[-12000:],flush=True)
raise SystemExit(any(r['status']!='PASS' for r in results.values()))

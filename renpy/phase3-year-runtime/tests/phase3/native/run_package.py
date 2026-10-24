#!/usr/bin/env python3
"""Execute the final extracted PC Linux runtime, with isolated test-only instrumentation."""
import argparse,hashlib,json,os,pathlib,shutil,subprocess,time,zipfile
p=argparse.ArgumentParser();p.add_argument('out',type=pathlib.Path);p.add_argument('tests',nargs='+');a=p.parse_args()
r=pathlib.Path(__file__).resolve().parents[3];archive=next((r/'dist').glob('*-pc.zip'));out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
oldhash=hashlib.sha256(archive.read_bytes()).hexdigest()
with zipfile.ZipFile(archive) as z:
 z.extractall(out)
 for info in z.infolist():
  mode=info.external_attr>>16
  if mode:os.chmod(out/info.filename,mode)
project=next(out.glob('*-pc'));home=out/'home';home.mkdir(exist_ok=True)
for i,name in enumerate(('native_common.rpy','native_paths.rpy')):shutil.copy2(r/'tests/phase3'/name,project/'game'/('qa_package_'+str(i)+'.rpy'))
manifest=json.loads((r/'evidence/package-game-hashes.json').read_text())
assert all(hashlib.sha256((project/key).read_bytes()).hexdigest()==v for key,v in manifest.items())
env=dict(os.environ,HOME=str(home),SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy',RENPY_RENDERER='sw',RENPY_SCALE_FACTOR='0.8')
results={}
for name in a.tests:
 start=time.monotonic()
 with (out/(name+'.log')).open('w') as log:
  command=[str(project/'MiyeonsiSaeyanYearDevelopment.sh'),str(project),'test',name,'--overwrite-screenshots','--hide-execution','no']
  log.write('Command: '+json.dumps(command)+'\n');log.flush()
  try:proc=subprocess.run(command,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=600)
  except subprocess.TimeoutExpired:proc=subprocess.CompletedProcess(command,124)
 results[name]={'status':'PASS' if proc.returncode==0 else 'FAIL','returnCode':proc.returncode,'elapsedSeconds':round(time.monotonic()-start,3),'runtime':'actual extracted PC Linux binary; test instrumentation only added to disposable extracted copy'}
 (out/'summary.json').write_text(json.dumps(results,indent=2));print(name,results[name],flush=True)
 if proc.returncode:print((out/(name+'.log')).read_text()[-5000:]);break
assert hashlib.sha256(archive.read_bytes()).hexdigest()==oldhash
(out/'archive-proof.json').write_text(json.dumps({'archive':str(archive),'sha256':oldhash,'unchangedAfterTests':True,'finalSourceFilesMatched':len(manifest),'windowsExecution':'NOT_RUN','macOSExecution':'NOT_RUN'},indent=2))
raise SystemExit(any(v['status']!='PASS' for v in results.values()))

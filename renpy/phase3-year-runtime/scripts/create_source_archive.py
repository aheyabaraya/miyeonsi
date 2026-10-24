#!/usr/bin/env python3
"""Private reproducible checkpoint with sibling frozen authoring inputs; no saves/keys."""
import hashlib,json,pathlib,sys,zipfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
NAME='MiyeonsiSaeyanYear-0.5.0-private-source'
OUT=pathlib.Path(sys.argv[1]).resolve() if len(sys.argv)>1 else ROOT/'dist'/(NAME+'.zip')
OMIT_DIRS={'dist','saves','cache','__pycache__','.git','.aws','.codex','home','private-work','test-work','runtime-projects','extracted'}
OMIT_SUFFIX={'.rpyc','.pyc','.rpyb','.mp4','.mov','.save'}
files=[]
for project in (ROOT,ROOT.parent/'phase3-saeyan-year'):
 for path in sorted(project.rglob('*')):
  if not path.is_file():continue
  rel=path.relative_to(project)
  if any(x in OMIT_DIRS for x in rel.parts) or path.suffix in OMIT_SUFFIX:continue
  if rel.name in ('log.txt','traceback.txt','errors.txt','persistent','security_keys.txt','source-archive.json','source-reproducibility.json','delivery-artifacts.json'):continue
  if rel.parts[0]=='evidence' and path.suffix.lower() in ('.png','.jpg','.jpeg','.wav','.ogg'):continue
  files.append((path,NAME+'/'+project.name+'/'+rel.as_posix()))
OUT.parent.mkdir(parents=True,exist_ok=True)
with zipfile.ZipFile(OUT,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as archive:
 for path,name in files:archive.write(path,name)
with zipfile.ZipFile(OUT) as archive:
 assert archive.testzip() is None
 assert not any('/saves/' in n or n.endswith(('security_keys.txt','/persistent','.save')) for n in archive.namelist())
 for needed in ('phase3-year-runtime/game/p2_core.py','phase3-year-runtime/game/data/year.json','phase3-year-runtime/game/script.rpy','phase3-year-runtime/game/screens.rpy','phase3-year-runtime/game/motion.rpy','phase3-year-runtime/game/images/saeyan/saeyan_base_open.png','phase3-saeyan-year/data/saeyan-year.draft.json','phase3-saeyan-year/qa/MBTI_BUDGET.json'):
  assert NAME+'/'+needed in archive.namelist(),needed
 result={'file':str(OUT),'bytes':OUT.stat().st_size,'sha256':hashlib.sha256(OUT.read_bytes()).hexdigest(),'files':len(files),'zipCRC':'PASS','scope':'local source checkpoint only; no publication; contains frozen authoring sibling for reproducibility'}
print(json.dumps(result,indent=2))

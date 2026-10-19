#!/usr/bin/env python3
"""Verify private desktop packages against final tested source, without altering them."""
import hashlib,json,pathlib,zipfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
manifest=json.loads((ROOT/'evidence/package-game-hashes.json').read_text())
results=[]
for archive in sorted((ROOT/'dist').glob('*-pc.zip'))+sorted((ROOT/'dist').glob('*-mac.zip')):
 with zipfile.ZipFile(archive) as z:
  assert z.testzip() is None, 'CRC failure'
  names=z.namelist()
  for rel,expected in manifest.items():
   candidates=[n for n in names if n.endswith('/'+rel)]
   assert len(candidates)==1,(rel,candidates)
   assert hashlib.sha256(z.read(candidates[0])).hexdigest()==expected,(archive.name,rel)
  banned=['/game/saves/','/game/qa','/evidence/','/.agents/','/game/images/bg-','/game/images/M0','/game/mvp_core.py','/game/data/slice.json','/game/data/lua_actor.json','/game/images/lua/','security_keys.txt']
  assert not [n for n in names if any(b in n for b in banned) or n.endswith('/persistent')], 'Excluded source/private material found'
  entrypoints=[n for n in names if n.endswith(('/MiyeonsiSaeyanYearDevelopment.sh','/MiyeonsiSaeyanYearDevelopment.exe','/Contents/MacOS/MiyeonsiSaeyanYearDevelopment'))]
  assert entrypoints
  results.append({'file':archive.name,'bytes':archive.stat().st_size,'sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'zipCRC':'PASS','frozenGameFilesMatched':len(manifest),'excludedSourcePrivateMaterial':True,'entrypoints':entrypoints,'executionClaims':'Linux separately tested; Windows/macOS build-only'})
assert len(results)==2,'Expected PC and macOS private archives'
(ROOT/'evidence/archive-verification.json').write_text(json.dumps(results,indent=2)+'\n')
print(json.dumps(results,indent=2))

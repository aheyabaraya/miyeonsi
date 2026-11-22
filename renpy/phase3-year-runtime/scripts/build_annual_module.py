"""Normalize all authored annual events into explicit graph modules.
The original year.json is immutable input; event config is separately editable.
No extra MBTI variants are authored by normalization.
"""
import copy
import hashlib
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'game'))
import p2_core
from narrative_normalize import normalize_event
raw=json.loads((ROOT/'game/data/year.json').read_text())
config=json.loads((ROOT/'game/data/narrative/annual-config.json').read_text())
legacy=p2_core.compile_catalog(raw)
templates={};bindings={}
for eid,event in legacy['events'].items():
    config_id=config['eventCharacters'].get(eid)
    if event['gameCastID'] is not None and config_id is None:
        raise ValueError('Missing explicit event character config: '+eid)
    template,binding=normalize_event(legacy,eid,config_id)
    # Keep the accepted a01 demonstration's config-directed optional prelude.
    # Default ENFP still visits exactly the original dialogue and choice IDs.
    if eid=='p3.saeyan.a01':
        old_start=template['start']
        template['text']['reflectivePrelude']='[개발용 성향 설정 비교] 사진을 보기 전에, 각자 떠올린 장면을 잠깐 메모하기로 했다.'
        template['nodes'] += [dict(id='reflectivePrelude',kind='dialogue',speaker='narrator',textKey='reflectivePrelude',next=old_start),
            dict(id='entryStyle',kind='branch',cases=[dict(priority=10,when=dict(kind='personality',parameter='approach',value='shared_action'),next=old_start)],otherwise='reflectivePrelude')]
        template['start']='entryStyle'
    templates[binding['templateID']]=template;bindings[eid]=binding
bundle={'sourceEventIDs':list(bindings),'sourceSHA256':hashlib.sha256(json.dumps(raw,sort_keys=True,ensure_ascii=False).encode('utf-8')).hexdigest(),
 'bindings':bindings,'module':{'moduleVersion':1,'developmentOnly':True,'profiles':config['profiles'],'characters':config['characters'],'templates':templates}}
bundle['approvedRules']=json.loads((ROOT/'game/data/narrative/approved-rules.json').read_text())
output=json.dumps(bundle,ensure_ascii=False,indent=2)+'\n'
output_path=ROOT/'game/data/narrative/annual-bundle.json'
if '--check' in sys.argv[1:]:
    assert output_path.read_text()==output, 'Stale annual-bundle.json: regenerate with build_annual_module.py'
else:
    output_path.write_text(output)
print('Generated %d explicit annual event templates; no new prose variants claimed'%len(bindings))

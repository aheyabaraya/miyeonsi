#!/usr/bin/env python3
"""Deterministic explicit adapter, never a prose/effect editor."""
import copy, hashlib, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE = ROOT.parent / 'phase3-saeyan-year/data/saeyan-year.draft.json'
SOURCE_SHA = '45a66a1c814b087c5f1601c58da076714fe6c7dd76d64677633c21264de9c0ad'
sys.path.insert(0, str(ROOT/'game'))
from p2_core import VERSIONS, compile_catalog

def build():
    source_bytes=SOURCE.read_bytes()
    assert hashlib.sha256(source_bytes).hexdigest()==SOURCE_SHA, 'Frozen authoring source changed'
    draft=json.loads(source_bytes)
    base=json.loads((ROOT/'game/data/slice.json').read_text())
    cast=copy.deepcopy(next(c for c in base['casts'] if c['gameCastID']==draft['cast']['gameCastID']))
    cast['assignmentStatus']='pilot_provisional'
    events=copy.deepcopy(draft['events'])
    # Versioned authoring delta for PR #10. The SHA-locked Phase3 draft is immutable.
    overlay_path=ROOT.parent / 'phase3-saeyan-year/data/saeyan-year-v2-overlay.json'
    overlay=json.loads(overlay_path.read_text())
    assert overlay.get('schemaVersion')==1 and overlay.get('baseSourceSHA256')==SOURCE_SHA, 'Invalid authoring overlay version/source'
    changes=overlay.get('eventChanges')
    assert isinstance(changes,dict) and set(changes)=={'p3.saeyan.meet','p3.saeyan.project','p3.saeyan.showing'}, 'Unknown authoring changes'
    assert set(changes['p3.saeyan.meet'])=={'choice'} and set(changes['p3.saeyan.project'])=={'choice'} and set(changes['p3.saeyan.showing'])=={'lines'}, 'Overlay may only change reviewed content fields'
    event_by_id={e['id']:e for e in events}
    for event_id,fields in changes.items():
        assert event_id in event_by_id, 'Unknown event in overlay: '+event_id
        for field,value in fields.items():
            event_by_id[event_id][field]=copy.deepcopy(value)
    milestones={slot:'p3.saeyan.'+slot for slot in ('entry','aftermath','repair','future','finale')}
    for i,e in enumerate(events):
        e['displayOrder']=i
        if e['type']=='activity':
            e['activity']={'cost':e['activityCost'], **copy.deepcopy(e['availability'])}
        if e.get('bindingContract'):
            assert e['bindingContract']=={'selectedGameCastID':'route.chosenGameCastID','notCanonicalMemberID':True,'noRelationshipEffects':True}
            e['stageBinding']='selectedGameCastID'
    calendar=copy.deepcopy(draft['calendarEntries'])
    index={e['id']:e for e in events}
    for day in calendar:
        day['scene']=index[day['mandatoryEvents'][0]]['scene']
        day['title']=day['date']+' · 연간 개발 검증'
        day['mandatoryEvents']=[next(('@selected.'+k for k,v in milestones.items() if eid==v),eid) for eid in day['mandatoryEvents']]
    boundaries=copy.deepcopy(draft['boundaries'])
    for b in boundaries:
        if b['kind']=='route': b['eligibleRouteIDs']=b.pop('eligibleDraftRouteIDs')
    endings=[{'endingID':e['endingID'],'routeID':('route.01' if e['gameCastID'] else None), 'gameCastID':e['gameCastID'],
              'kind':e['endingID'].split('.')[-1], 'eventID':e['id'],'contentScope':'annual-development-only','official':False}
             for e in events if e['type']=='ending']
    raw={'scope':'phase3.one-route.annual-development','versions':VERSIONS,
      'manifest':{'initialStateProfile':'qa.initial.0','enabledRoutes':['route.01'],'enabledEvents':[e['id'] for e in events],
        'contentStatus':'authored-annual-development','officialEndingsComplete':0,'productionActivated':False,
        'developmentRuntimeEnabled':True,'productionRuleApproval':copy.deepcopy(draft['productionRuleApproval']),
        'sourceSHA256':SOURCE_SHA,'independentNarrativeQA':'PASS_5811_static_assertions_not_runtime'},
      'rules':{'candidateThreshold':80,'candidateComparison':'gt','candidateComparisonsUnderReview':['gte','gt'],
        'approvalStatus':'development-test-only-user-decisions-pending','endingPolicy':'comparison-B-development-only',
        'activityBudget':2,'affectionDeltas':[-5,0,5],'bondDeltas':[-10,-5,0,5,10],
        'identityRequiredClues':draft['clues'],'identityPrerequisiteFlags':['current_interference_observed'],
        'commonCloseEndingID':'draft.common.early_close'},
      'initialProfiles':{'qa.initial.'+str(n):{'affection':{'cast.01':n},'bond':0,'developmentOnly':True,'sourceMeaning':'named QA value; not approved MBTI lookup'} for n in (0,30,40)},
      'mbtiTypes':base['mbtiTypes'],'members':[{'canonicalMemberID':'M01'}],'casts':[cast],
      'routes':[{'routeID':'route.01','gameCastID':'cast.01','entryEventID':milestones['entry'],'finaleEventID':milestones['finale'],
         'milestones':milestones,'milestoneOrder':list(milestones),'endings':{k:'draft.route.01.'+k for k in ('happy','hidden','bad')},
         'runtimeEnabled':True,'contentStatus':'authored-annual-development','displayOrder':0}],
      'calendarEntries':calendar,'boundaries':boundaries,'events':events,'endings':endings,
      'speakers':{k:v for k,v in base['speakers'].items() if k!='lua'},'scenes':base['scenes'],
      'worldFlags':draft['worldFlags'],'relationshipFlags':draft['relationshipFlags'],'clues':draft['clues']}
    raw['speakers'].update(naingi={'name':'나인기','actorID':None},intruder={'name':'침입한 목소리','actorID':None})
    compiled=compile_catalog(raw)
    # Unmodified authored fields must survive; only explicit overlay fields may differ.
    for index,(old,new) in enumerate(zip(draft['events'],raw['events'])):
        allowed=set(changes.get(old['id'],{})) | {'displayOrder'}
        assert new['displayOrder']==index, old['id'] + ': bad generated order'
        assert all(new[key]==value for key,value in old.items() if key not in allowed), old['id']
        assert all(new[key]==changes[old['id']][key] for key in changes.get(old['id'],{})), old['id']
    output=json.dumps(raw,ensure_ascii=False,indent=2)+'\n'
    output_path=ROOT/'game/data/year.json'
    if '--check' in sys.argv[1:]:
        assert output_path.read_text()==output, 'Stale year.json: regenerate with compile_year.py'
    else:
        output_path.write_text(output)
    manifest={'source':str(SOURCE.relative_to(ROOT.parent)), 'sourceSHA256':SOURCE_SHA,
      'catalogSHA256':hashlib.sha256(output.encode()).hexdigest(),'events':len(events),'choices':len(compiled['choiceIDs']),
      'dialogueNodes':sum(n['kind']=='dialogue' for n in compiled['nodes'].values()),
      'authoredFieldEqualityAssertions':sum(len(e) for e in draft['events']),
      'transformations':['Add explicit runtime versions and blocked production manifest','Add one provisional route registry and selected milestone map','Replace selected route calendar IDs with explicit milestone placeholders','Copy availability into activity registry with original activityCost','Add Naingi/intruder text-only speakers; selected actor stage binding only','Compile reasonVariantLines under immutable ending.reason; no extra world flag','Retain all authored event keys including original unapproved status; no line/text/condition/effect edits'],
      'productionActivated':False,'officialEndingsComplete':0,'rules':'QA initial0/30/40 and gt/gte selectable; narrow B comparison only; A/B unresolved'}
    if '--check' not in sys.argv[1:]:
        (ROOT/'docs/TRANSFORMATION_MANIFEST.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(manifest,ensure_ascii=False,indent=2))
if __name__=='__main__': build()

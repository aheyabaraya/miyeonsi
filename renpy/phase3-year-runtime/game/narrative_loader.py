"""Pure content-loading adapter. Callers supply already parsed JSON (Ren'Py/file IO
belongs to the presentation adapter). Default annual data is never modified.
"""
import copy
import p2_core

REVIEW_EVENT_ID = 'p3.common.prologue'
REVIEW_CONFIG_IDS = ('saeyan.enfp.review', 'saeyan.infp.hypothesis')


def build_review_catalog(year_raw, bundle, character_config_id):
    p2_core.require(character_config_id in REVIEW_CONFIG_IDS, 'Unknown review configuration')
    raw = copy.deepcopy(year_raw)
    raw['narrativeModule'] = copy.deepcopy(bundle)
    event = next(e for e in raw['events'] if e['id'] == REVIEW_EVENT_ID)
    event['activeCastIDs'] = ['cast.01']
    event['scene'] = 'campus'
    if event['scene'] not in raw['scenes']:
        event['scene'] = next(e['scene'] for e in raw['events'] if e.get('gameCastID') == 'cast.01')
    # The review event uses its own completion and no annual prologue rewards.
    # The UI MUST return to the review menu when this event completes.
    event['onComplete'] = []
    event['graphBinding'] = {'templateID':'shared.invitation.v1',
                             'characterConfigID':character_config_id,
                             'gameCastID':'cast.01'}
    return p2_core.compile_catalog(raw)


def review_finished(state):
    return REVIEW_EVENT_ID in state['completedEvents']


def build_annual_catalog(year_raw, annual_bundle):
    """Normal gameplay loader: all51 authored annual events use explicit templates.

    Old source remains canonical. Full resolved module/config enters the catalog
    fingerprint, so earlier development saves are rejected rather than remapped.
    """
    import hashlib
    import json
    p2_core.require(isinstance(annual_bundle,dict) and set(annual_bundle) in ({'sourceEventID','sourceSHA256','bindings','module'}, {'sourceEventIDs','sourceSHA256','bindings','module'}, {'sourceEventIDs','sourceSHA256','bindings','module','approvedRules'}), 'Invalid annual module envelope')
    if 'sourceEventIDs' in annual_bundle:
        p2_core.require(len(annual_bundle['sourceEventIDs'])==len(set(annual_bundle['sourceEventIDs'])) and set(annual_bundle['sourceEventIDs'])==set(annual_bundle['bindings']), 'Annual migration source coverage mismatch')
    p2_core.require(isinstance(annual_bundle['bindings'],dict) and bool(annual_bundle['bindings']), 'Missing annual bindings')
    expected=hashlib.sha256(json.dumps(year_raw,sort_keys=True,ensure_ascii=False).encode('utf-8')).hexdigest()
    p2_core.require(annual_bundle['sourceSHA256']==expected, 'Annual module source changed; regenerate before running')
    raw=copy.deepcopy(year_raw)
    raw['narrativeModule']=copy.deepcopy(annual_bundle['module'])
    events={e['id']:e for e in raw['events']}
    for eid,binding in annual_bundle['bindings'].items():
        p2_core.require(eid in events,'Annual binding event missing')
        events[eid]['graphBinding']=copy.deepcopy(binding)
    if 'approvedRules' in annual_bundle:
        from narrative_rules import apply_approved_rules
        raw=apply_approved_rules(raw,annual_bundle['approvedRules'])
    return p2_core.compile_catalog(raw)

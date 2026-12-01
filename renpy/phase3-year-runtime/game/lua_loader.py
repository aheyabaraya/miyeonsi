"""Isolated development slice adapter. Shared reducer; no Lua rule branches.

Annual source supplies a validated backing contract only. developmentSlice fences
four authored encounters on three dates and the reducer owns the terminal stop.
The unplayed scaffold is not Lua content and is never counted as a Lua route.
"""
import copy
import p2_core

LUA_EVENT_IDS = ('p7.lua.arrival','p7.lua.reunion','p7.lua.boundary','p7.lua.reading')
LUA_BACKING_IDS = ('p3.common.prologue','p3.common.orientation','p3.saeyan.meet','p3.saeyan.project')
LUA_CAST_ID = 'cast.04'

def build_lua_catalog(year_raw, lua_bundle, approved_rules=None):
    p2_core.require(lua_bundle.get('sliceID')=='lua.three-date.v1' and lua_bundle.get('developmentOnly') is True, 'Unsupported Lua slice')
    p2_core.require(tuple(e['id'] for e in lua_bundle['events'])==LUA_EVENT_IDS, 'Lua authored encounter registry mismatch')
    # Exact reference substitution retains every annual validator invariant while
    # ensuring saved slice event IDs do not impersonate Saeyan content.
    mapping=dict(zip(LUA_BACKING_IDS,LUA_EVENT_IDS))
    # Unplayed scaffold callbacks must still reference valid choice IDs.
    for event in year_raw['events']:
        if event['id'] in mapping:
            for index, option in enumerate(event.get('choice',{}).get('options',[])):
                mapping[option['id']]=mapping[event['id']]+'.module.'+('try_now' if index==0 else 'wait_first')
    def remap(value):
        if isinstance(value,list): return [remap(x) for x in value]
        if isinstance(value,dict): return {k:remap(v) for k,v in value.items()}
        if isinstance(value,str):
            for old,new in sorted(mapping.items(), key=lambda item:-len(item[0])):
                if value==old or value.startswith(old+'.'): return new+value[len(old):]
        return value
    raw=remap(copy.deepcopy(year_raw))
    # The isolated Lua slice has no F16 common events. Keep its shipped rules and
    # runtime flag inventory stable while the annual catalog gains F16 flow rules.
    raw['rules'].pop('eventOutcome', None)
    raw['rules'].pop('dropout', None)
    raw['rules'].pop('quickEnding', None)
    # EV35 reaction lines live only in the scene-fill common events this slice drops (below).
    raw['rules'].pop('reactionSpeakers', None)
    quick_events = {ending['eventID'] for ending in raw['endings'] if ending['kind'] == 'quick'}
    raw['endings'] = [ending for ending in raw['endings'] if ending['kind'] != 'quick']
    raw['events'] = [event for event in raw['events'] if event['id'] not in quick_events]
    raw['manifest']['enabledEvents'] = [eid for eid in raw['manifest']['enabledEvents'] if eid not in quick_events]
    f16_flags = {'present', 'dropped', 'trend.down1', 'reached20', 'cut', 'contender'}
    raw['relationshipFlags'] = [flag for flag in raw['relationshipFlags']
                                if flag not in f16_flags and not flag.startswith('concl.p3.common.m')]
    # The annual year may already carry Lua as a guest cast; add her only when absent.
    if not any(m['canonicalMemberID']=='M04' for m in raw['members']):
        raw['members'].append({'canonicalMemberID':'M04'})
    if not any(c['gameCastID']==LUA_CAST_ID for c in raw['casts']):
        raw['casts'].append({'gameCastID':LUA_CAST_ID,'canonicalMemberID':'M04','name':'루아','roleMBTI':'INFP','speakerID':'lua','actorID':'actor.lua','assignmentStatus':'pilot_provisional','displayOrder':4})
    raw['speakers']['lua']={'name':'루아','actorID':'actor.lua'}
    for profile in raw['initialProfiles'].values(): profile['affection'][LUA_CAST_ID]=0
    raw['relationshipFlags'].append('lua_shared_attempt')
    raw['narrativeModule']=copy.deepcopy(lua_bundle['module'])
    raw['developmentSlice']={'sliceID':lua_bundle['sliceID'],'calendarEntryIDs':[e['id'] for e in raw['calendarEntries'][:3]],'eventIDs':list(LUA_EVENT_IDS),'terminalEventID':LUA_EVENT_IDS[-1],'gameCastID':LUA_CAST_ID,'developmentOnly':True}
    raw['manifest']['sliceContentStatus']='four-authored-encounters-three-dates-not-full-year'
    authored={e['id']:e for e in lua_bundle['events']}
    for event in raw['events']:
        if event['id'] not in authored: continue
        row=authored[event['id']]
        event.update(title=row['title'],gameCastID=LUA_CAST_ID,effectTargets=[LUA_CAST_ID],activeCastIDs=[LUA_CAST_ID],stageBinding=None,onComplete=[],after=[])
        event.pop('choice',None)
        event['lines']=[{'id':event['id']+'.backing','speaker':'narrator','text':'개발용 모듈 연결 자리. 실행 시 집필된 그래프로 대체됩니다.'}]
        event['availability']['requiresIntroduction']=False
        event['availability']['prerequisiteEventIDs']=[]
        event['graphBinding']={'templateID':'shared.invitation.v1','characterConfigID':row['characterConfigID'],'gameCastID':LUA_CAST_ID}
        event['sourceIDs']=['source.lua.existing-profile','source.phase7.authored-slice']
        event['purpose']='독립 루아 개발 슬라이스; 기존 연간 사건의 서사/보상을 가져오지 않음'
        event['callbacks']=['previous encounter relationship-scoped lua_shared_attempt; current choiceMade after rejoin']
    # The slice plays only its four encounters. Scene-fill common events (they carry
    # sceneInfo; their memory guards point at each other) stay out of the slice catalog.
    dropped={event['id'] for event in raw['events'] if event.get('sceneInfo')}
    for entry in raw['calendarEntries']:
        entry['mandatoryEvents']=[eid for eid in entry['mandatoryEvents'] if eid not in dropped]
    # A day that only held scene-fill events (2024-10-24) leaves the slice calendar too.
    raw['calendarEntries']=[entry for entry in raw['calendarEntries'] if entry['mandatoryEvents']]
    raw['events']=[event for event in raw['events'] if event['id'] not in dropped]
    raw['manifest']['enabledEvents']=[eid for eid in raw['manifest']['enabledEvents'] if eid not in dropped]
    for entry in raw['calendarEntries'][:3]:
        entry['allowActivities']=False
        entry['activityBudget']=0
        entry['title']=entry['date']+' · 루아 개발 슬라이스'
        if entry.get('gapFromPrevious'): entry['gapFromPrevious']['textDraft']='각자의 수업과 일상을 보내고 약속한 날짜에 다시 만났다. 생략 기간에 추가 관계 보상이나 공개 동의가 생기지 않는다.'
    if approved_rules is not None:
        from narrative_rules import apply_approved_rules
        raw = apply_approved_rules(raw, approved_rules)
    return p2_core.compile_catalog(raw)

def dev_lua_slice_finished(state):
    """Development/test slice only (RC28): the three-date Lua encounter has ended."""
    return state.get('mode')=='slice_complete' and LUA_EVENT_IDS[-1] in state.get('completedEvents',[])

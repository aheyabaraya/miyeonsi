"""Single authoritative, engine-independent immutable MVP reducer.
The Ren'Py adapter commits one complete state; views and animation never award progress.
"""
import copy
import datetime
import json

VERSIONS = {'schemaVersion': 2, 'contentVersion': 'lua.year.1.1', 'rulesetVersion': 'mvp.rules.1', 'castMappingVersion': 'mvp.mapping.1', 'buildID': 'miyeonsi-mvp-0.3.1-candidate'}
ROUTE_LOCK_MIN = 80
ACTIVITY_IDS = ('library', 'campus', 'lake', 'investigate', 'buddy', 'rest')
SCENES = ('campus_day', 'library_day', 'lake_evening', 'dorm_evening')
CLUES = ('clue.ledger', 'clue.recording', 'clue.pendant')
ENDING_IDS = ('happy', 'hidden', 'bad', 'early_bad')

class RuleError(ValueError):
    pass

def require(value, message):
    if not value:
        raise RuleError(message)

def evaluate(condition, state):
    if condition is None:
        return True
    if isinstance(condition, list):
        return all(evaluate(c, state) for c in condition)
    kind = condition.get('kind')
    if kind == 'all': return all(evaluate(c, state) for c in condition['conditions'])
    if kind == 'any': return any(evaluate(c, state) for c in condition['conditions'])
    if kind == 'not': return not evaluate(condition['condition'], state)
    if kind == 'flag': return state['flags'].get(condition['id'], False) == condition.get('value', True)
    if kind == 'clue': return (condition['id'] in state['mystery']['clues']) == condition.get('value', True)
    if kind == 'completedEvent': return (condition['id'] in state.get('completedEvents', [])) == condition.get('value', True)
    if kind == 'choiceMade':
        ids = state.get('choiceIDs')
        if ids is None: ids = [entry['id'] for entry in state.get('transcript', [])]
        return (condition['id'] in ids) == condition.get('value', True)
    if kind == 'affectionAtLeast': return affection(state) >= condition['value']
    if kind == 'bondAtLeast': return state['buddy']['bond'] >= condition['value']
    if kind == 'routeLocked': return bool(state['route']['locked']) == condition.get('value', True)
    raise RuleError('Unknown condition: ' + str(kind))

def compile_route(route):
    """Compile authored declarative events into stable node IDs, without executing effects."""
    nodes, events = {}, {}
    def add(node):
        require(node['id'] not in nodes, 'Duplicate node: ' + node['id'])
        nodes[node['id']] = node
    def compile_event(event, event_type, key=None):
        eid = event['id']
        require(eid not in events, 'Duplicate event: ' + eid)
        end_id = eid + '.complete'
        add({'id': end_id, 'kind': 'complete', 'eventID': eid, 'scene': event['scene'], 'lua': event.get('lua', event['scene'] != 'dorm_evening')})
        def lines_chain(lines, tail):
            for line in reversed(lines):
                data = dict(line)
                data.update(kind='dialogue', eventID=eid, next=tail)
                data.setdefault('scene', event['scene'])
                data.setdefault('lua', event.get('lua', event['scene'] != 'dorm_evening'))
                data.setdefault('pose', 'neutral')
                add(data)
                tail = data['id']
            return tail
        tail = lines_chain(event.get('after', []), end_id)
        if event.get('choice'):
            choice = copy.deepcopy(event['choice'])
            choice.update(kind='choice', eventID=eid, scene=event['scene'], lua=event.get('lua', event['scene'] != 'dorm_evening'))
            choice.setdefault('pose', 'neutral')
            for option in choice['options']:
                option['next'] = lines_chain(option.get('response', []), tail)
            add(choice)
            tail = choice['id']
        start = lines_chain(event['lines'], tail)
        events[eid] = {'event': event, 'type': event_type, 'key': key, 'start': start}
    for chapter in route['chapters']: compile_event(chapter, 'chapter')
    for key, activities in route['activities'].items():
        for event in activities: compile_event(event, 'activity', key)
    for key, ending in route['endings'].items(): compile_event(ending, 'ending', key)
    return {'nodes': nodes, 'events': events}

def token(state):
    return '|'.join((state['runID'], str(state['revision']), state['mode'], state['cursor'].get('nodeID') or '-'))

def affection(state):
    return state['relationships']['cast.04']['affection']

def date_for(state, route):
    return route['chapters'][state['calendar']['chapter']]['date']

def current_event(state, graph):
    return graph['events'][state['cursor']['eventID']]['event']

def current_node(state, graph):
    return graph['nodes'].get(state['cursor'].get('nodeID'))

def ending_for(state):
    if affection(state) == 100 and state['flags'].get('identity_revealed'): return 'happy'
    if affection(state) == 100 and state['buddy']['bond'] == 100 and not state['flags'].get('identity_revealed'): return 'hidden'
    return 'bad'

def enter_event(state, graph, event_id):
    state['cursor'] = {'eventID': event_id, 'nodeID': graph['events'][event_id]['start']}
    state['mode'] = 'story'
    settle(state, graph)

def settle(state, graph):
    """Skip conditional lines only. No script, grants, or unbounded graph traversal."""
    for _ in range(len(graph['nodes']) + 1):
        node = current_node(state, graph)
        require(node is not None, 'Missing narrative cursor')
        if node['kind'] == 'dialogue' and not evaluate(node.get('condition'), state):
            state['cursor']['nodeID'] = node['next']
            continue
        return
    raise RuleError('Conditional cycle')

def new_run(catalog, route, name, run_id, mbti='ENTJ'):
    require(isinstance(name, str) and 1 <= len(name.strip()) <= 12, 'Name must contain 1–12 characters')
    require(not any(c in name for c in '{}[]\n\r'), 'Name contains unsupported formatting')
    require(mbti in catalog['mbtiTypes'], 'Invalid MBTI')
    require(isinstance(run_id, str) and bool(run_id), 'Missing run ID')
    state = {**VERSIONS, 'runID': run_id, 'revision': 0,
        'player': {'name': name.strip(), 'mbti': mbti},
        'calendar': {'chapter': 0, 'activitySpent': 0},
        'relationships': {c['gameCastID']: {'affection': 40 if c['gameCastID'] == 'cast.04' else 0} for c in catalog['casts']},
        'route': {'locked': False, 'chosenGameCastID': None, 'chosenRouteID': None},
        'buddy': {'bond': 0}, 'mystery': {'clues': []}, 'flags': {},
        'activityCounts': {key: 0 for key in ACTIVITY_IDS}, 'todayActivities': [],
        'completedEvents': [], 'cursor': {'eventID': None, 'nodeID': None},
        'mode': 'chapter', 'ending': None, 'endingSeen': False,
        'receipts': {}, 'transcript': [], 'lastChanges': []}
    state['token'] = token(state)
    validate_state(state, catalog, route)
    return state

def activity_available(state, route, activity_id):
    if state['mode'] != 'agenda' or state['calendar']['activitySpent'] >= 2: return False
    if activity_id not in ACTIVITY_IDS: return False
    if activity_id == 'rest': return True
    if state['calendar']['chapter'] == 0 and activity_id in ('library', 'campus', 'lake'): return False
    # Each episode once, one visit to a category per playable day.
    if activity_id in state['todayActivities']: return False
    return state['activityCounts'][activity_id] < len(route['activities'].get(activity_id, []))

def activity_event(state, route, activity_id):
    episodes = route['activities'].get(activity_id, [])
    if activity_id == 'rest': return episodes[min(state['activityCounts']['rest'], len(episodes)-1)] if episodes else None
    count = state['activityCounts'][activity_id]
    return episodes[count] if count < len(episodes) else None

def apply_effect(state, effect):
    kind = effect['kind']
    if kind == 'affection':
        amount = effect.get('amount', 0)
        require(type(amount) is int and amount in (-5, 0, 5), 'Affection change must be -5, 0, +5')
        old = affection(state)
        state['relationships']['cast.04']['affection'] = max(0, min(100, old + amount))
        if amount: state['lastChanges'].append({'kind': kind, 'amount': affection(state) - old})
    elif kind == 'bond':
        amount = effect.get('amount', 0)
        require(type(amount) is int and amount in (-10, -5, 0, 5, 10), 'Invalid bond change')
        old = state['buddy']['bond']; state['buddy']['bond'] = max(0, min(100, old + amount))
        if amount: state['lastChanges'].append({'kind': kind, 'amount': state['buddy']['bond'] - old})
    elif kind == 'flag':
        require(type(effect.get('value')) is bool, 'Flag value must be boolean')
        if effect['id'] == 'identity_revealed' and effect['value']:
            require(all(c in state['mystery']['clues'] for c in CLUES), 'Identity requires all three clues')
        state['flags'][effect['id']] = effect['value']
    elif kind == 'clue':
        require(effect['id'] in CLUES, 'Unknown clue')
        if effect['id'] not in state['mystery']['clues']:
            state['mystery']['clues'].append(effect['id']); state['lastChanges'].append({'kind': kind, 'id': effect['id']})
    else: raise RuleError('Unknown effect: ' + str(kind))

def begin_ending(state, route, graph, ending_id):
    require(ending_id in ENDING_IDS, 'Unknown ending')
    state['ending'] = ending_id
    enter_event(state, graph, route['endings'][ending_id]['id'])

def finish_event(state, route, graph):
    event_id = state['cursor']['eventID']; meta = graph['events'][event_id]
    if meta['key'] != 'rest':
        require(event_id not in state['completedEvents'], 'Event already completed')
        state['completedEvents'].append(event_id)
    if meta['type'] == 'ending':
        state['mode'] = 'ending'; state['endingSeen'] = True
    elif meta['type'] == 'chapter':
        if state['calendar']['chapter'] == len(route['chapters']) - 1:
            begin_ending(state, route, graph, ending_for(state))
        else: state['mode'] = 'agenda'
    else:
        state['mode'] = 'night' if state['calendar']['activitySpent'] == 2 else 'agenda'

def command_for(state, kind='advance', item_id=None):
    return {'runID': state['runID'], 'expectedRevision': state['revision'], 'token': state['token'], 'kind': kind, 'id': item_id}

def execute(state, catalog, route, command, graph=None):
    graph = graph or compile_route(route)
    validate_state(state, catalog, route, graph)
    require(command.get('runID') == state['runID'], 'Command belongs to another run')
    fingerprint = json.dumps({'kind': command.get('kind'), 'id': command.get('id')}, sort_keys=True)
    receipt = state['receipts'].get(command.get('token'))
    if receipt:
        require(receipt['fingerprint'] == fingerprint, 'Conflicting retry')
        return state, 'AlreadyApplied'
    require(command.get('expectedRevision') == state['revision'], 'Stale revision')
    require(command.get('token') == state['token'], 'Stale decision token')
    require(not state['endingSeen'], 'Run is complete')
    result = copy.deepcopy(state); result['lastChanges'] = []
    kind, item_id = command.get('kind'), command.get('id')
    if state['mode'] == 'chapter':
        require(kind == 'begin', 'Chapter requires begin')
        enter_event(result, graph, route['chapters'][state['calendar']['chapter']]['id'])
    elif state['mode'] == 'gate':
        require(kind == 'lock', 'Route lock requires a choice')
        require(item_id in ('lua', 'leave'), 'Unknown route choice')
        if item_id == 'lua':
            require(affection(state) >= ROUTE_LOCK_MIN, 'Lua route requires affection at least 80')
            result['route'] = {'locked': True, 'chosenGameCastID': 'cast.04', 'chosenRouteID': 'route.04'}
            result['mode'] = 'chapter'
        else: begin_ending(result, route, graph, 'early_bad')
    elif state['mode'] == 'agenda':
        require(kind == 'activity' and activity_available(state, route, item_id), 'Activity is unavailable')
        event = activity_event(state, route, item_id)
        require(event is not None, 'Missing activity content')
        result['calendar']['activitySpent'] += 1
        result['activityCounts'][item_id] += 1
        result['todayActivities'].append(item_id)
        enter_event(result, graph, event['id'])
    elif state['mode'] == 'night':
        require(kind == 'sleep', 'Night requires sleep')
        result['calendar']['chapter'] += 1; result['calendar']['activitySpent'] = 0; result['todayActivities'] = []
        result['cursor'] = {'eventID': None, 'nodeID': None}
        chapter = route['chapters'][result['calendar']['chapter']]
        result['mode'] = 'gate' if chapter['date'].startswith('2024-10') else 'chapter'
    elif state['mode'] == 'story':
        node = current_node(state, graph)
        if node['kind'] == 'dialogue':
            require(kind == 'advance', 'Dialogue requires advance')
            result['transcript'].append({'id': node['id'], 'speaker': node['speaker'], 'text': node['text']})
            result['cursor']['nodeID'] = node['next']; settle(result, graph)
        elif node['kind'] == 'choice':
            require(kind == 'choose', 'Choice requires choose')
            option = next((o for o in node['options'] if o['id'] == item_id), None)
            require(option is not None, 'Unknown choice')
            require(evaluate(option.get('requires'), state), 'Choice is unavailable')
            result['transcript'].append({'id': node['id'], 'speaker': 'narrator', 'text': node['prompt']})
            result['transcript'].append({'id': item_id, 'speaker': 'player', 'text': option['text']})
            for effect in option.get('effects', []): apply_effect(result, effect)
            result['cursor']['nodeID'] = option['next']; settle(result, graph)
        else:
            require(kind == 'advance', 'Event completion requires advance')
            finish_event(result, route, graph)
    else: raise RuleError('Unknown mode')
    result['revision'] += 1
    result['receipts'][command['token']] = {'fingerprint': fingerprint, 'revision': result['revision']}
    result['token'] = token(result)
    validate_state(result, catalog, route, graph)
    return result, 'Committed'

def validate_state(state, catalog, route, graph=None):
    require(isinstance(state, dict), 'State must be an object')
    for key in ('schemaVersion', 'contentVersion', 'rulesetVersion', 'castMappingVersion'):
        require(state.get(key) == VERSIONS[key], 'Unsupported ' + key + '; original save retained')
    require(type(state.get('revision')) is int and state['revision'] >= 0, 'Invalid revision')
    require(isinstance(state.get('runID'), str) and bool(state['runID']), 'Invalid run ID')
    name = state['player']['name']
    require(isinstance(name, str) and 1 <= len(name) <= 12 and not any(c in name for c in '{}[]\n\r'), 'Invalid player name')
    require(state['player']['mbti'] in catalog['mbtiTypes'], 'Invalid player MBTI')
    require(set(state['activityCounts']) == set(ACTIVITY_IDS), 'Activity IDs changed')
    require(all(a in ACTIVITY_IDS for a in state['todayActivities']), 'Unknown daily activity')
    require(all(type(v) is bool for v in state['flags'].values()), 'Invalid flag')
    require(all(isinstance(k, str) and isinstance(v, dict) and type(v.get('revision')) is int and 0 < v['revision'] <= state['revision'] and isinstance(v.get('fingerprint'), str) for k, v in state['receipts'].items()), 'Invalid command receipt')
    require(len(state['receipts']) == state['revision'], 'Receipt count mismatch')
    require(set(state['relationships']) == {c['gameCastID'] for c in catalog['casts']}, 'Cast set changed')
    for rel in state['relationships'].values(): require(type(rel['affection']) is int and 0 <= rel['affection'] <= 100, 'Invalid affection')
    require(type(state['buddy']['bond']) is int and 0 <= state['buddy']['bond'] <= 100, 'Invalid bond')
    require(type(state['calendar']['chapter']) is int and 0 <= state['calendar']['chapter'] < len(route['chapters']), 'Invalid date')
    require(type(state['calendar']['activitySpent']) is int and 0 <= state['calendar']['activitySpent'] <= 2, 'Activity budget exceeded')
    require(state['calendar']['activitySpent'] == len(state['todayActivities']), 'Activity receipt mismatch')
    require(state['mode'] in ('chapter','gate','story','agenda','night','ending'), 'Invalid mode')
    require(state['token'] == token(state), 'Invalid command token')
    require(state['ending'] in (None,) + ENDING_IDS, 'Invalid ending')
    require(state['endingSeen'] == (state['mode'] == 'ending'), 'Ending cursor mismatch')
    require(len(state['completedEvents']) == len(set(state['completedEvents'])), 'Duplicate event')
    require(len(state['mystery']['clues']) == len(set(state['mystery']['clues'])), 'Duplicate clue')
    require(all(c in CLUES for c in state['mystery']['clues']), 'Unknown saved clue')
    require(not state['flags'].get('identity_revealed') or all(c in state['mystery']['clues'] for c in CLUES), 'Identity without clues')
    require(state['route']['locked'] == (state['route']['chosenGameCastID'] == 'cast.04'), 'Route mismatch')
    require(state['route']['chosenRouteID'] == ('route.04' if state['route']['locked'] else None), 'Route ID mismatch')
    require(all(type(v) is int and v >= 0 for v in state['activityCounts'].values()), 'Invalid activity count')
    for activity_id in ACTIVITY_IDS:
        if activity_id != 'rest': require(state['activityCounts'][activity_id] <= len(route['activities'].get(activity_id, [])), 'Activity count exceeded')
    require(state['mode'] != 'agenda' or state['calendar']['activitySpent'] < 2, 'No agenda budget')
    require(state['mode'] != 'night' or state['calendar']['activitySpent'] == 2, 'Night without spent budget')
    require(state['mode'] != 'gate' or date_for(state, route).startswith('2024-10'), 'Invalid route gate date')
    if graph is not None:
        require(all(e in graph['events'] for e in state['completedEvents']), 'Unknown completed event')
    if graph is not None and state['cursor']['nodeID']:
        require(state['cursor']['nodeID'] in graph['nodes'], 'Missing saved node')
        require(graph['nodes'][state['cursor']['nodeID']]['eventID'] == state['cursor']['eventID'], 'Event cursor mismatch')
    return True

def validate_catalog(catalog, route):
    require(len(catalog['casts']) == 16, 'Expected 16 role records')
    require(len({x['gameCastID'] for x in catalog['casts']}) == 16, 'Duplicate role')
    require(len(catalog['members']) == 13, 'Expected 13 source records')
    members = {x['canonicalMemberID'] for x in catalog['members']}
    for cast in catalog['casts']:
        require(cast['canonicalMemberID'] in members or (cast['canonicalMemberID'] is None and cast['temporaryDuplicate']), 'Invalid member mapping')
    require(set(route['endings']) == set(ENDING_IDS), 'Missing authored ending')
    dates = [datetime.date.fromisoformat(c['date']) for c in route['chapters']]
    require(dates == sorted(set(dates)), 'Dates must be distinct and chronological')
    require(dates[0].strftime('%Y-%m') == '2024-02' and dates[-1].strftime('%Y-%m') == '2025-02', 'Original year contract')
    require(sum(d.strftime('%Y-%m') == '2024-10' for d in dates) == 1, 'Exactly one October gate')
    graph = compile_route(route)
    for node in graph['nodes'].values():
        require(node['scene'] in SCENES, 'Missing scene')
        if node['kind'] == 'dialogue':
            require(bool(node['text']), 'Empty dialogue')
            require(node['speaker'] in ('narrator','player','lua','naingi','kim'), 'Unknown speaker')
            require(node['next'] in graph['nodes'], 'Broken next')
            require(node['pose'] in ('neutral', 'smile'), 'Unsupported pose')
        elif node['kind'] == 'choice':
            require(len(node['options']) >= 2 and bool(node['prompt']), 'Choice needs alternatives')
            require(len({o['id'] for o in node['options']}) == len(node['options']), 'Duplicate choice ID')
            for option in node['options']:
                require(option['next'] in graph['nodes'], 'Broken option target')
                for effect in option.get('effects', []):
                    require(effect['kind'] in ('affection','bond','flag','clue'), 'Unsupported effect')
                    if effect['kind'] == 'affection': require(effect.get('amount', 0) in (-5,0,5), 'Invalid affection delta')
    return graph

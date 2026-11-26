"""Runtime/save contract: field classes, fingerprints, load preparation, migrations.

Design: docs/design/runtime-save-contract/README.md (R5, C9).
Standard library only. Importable from Ren'Py and from production tools
(db/tools), which reuse FIELD_CLASSES for change-impact classification (C5).

A save compares only the structure fingerprint (class S). Display fields (T)
and documentation fields (D) never reject a save. Every value path in the
compiled catalog input must match one FIELD_CLASSES row; an unclassified path
fails the build so new fields are always classified on purpose.
"""
import copy
import hashlib
import json
import re

SAVE_SCHEMA_VERSION = 7
LEGACY_SCHEMA_VERSION = 4
TRACKLESS_SCHEMA_VERSION = 5  # schema 5: before per-event records (design 15.8)
UNMET_SCHEMA_VERSION = 6  # schema 6: before relationships[cid].metOn (F83 affection cap)
LABEL_KEYS = ('contentVersion', 'rulesetVersion', 'castMappingVersion', 'buildID')
STRUCTURE, TEXT, DOC = 'S', 'T', 'D'

# (path pattern, class). '*' = any one map key, '[]' = any list item.
# A pattern covers its whole subtree; the longest matching pattern wins.
FIELD_CLASSES = (
    ('versions', DOC),
    ('scope', DOC),
    ('manifest.contentStatus', DOC),
    ('manifest.officialEndingsComplete', DOC),
    ('manifest.productionActivated', DOC),
    ('manifest.developmentRuntimeEnabled', DOC),
    ('manifest.productionRuleApproval', DOC),
    ('manifest.sourceSHA256', DOC),
    ('manifest.independentNarrativeQA', DOC),
    ('manifest.sliceContentStatus', DOC),
    ('manifest.initialStateProfile', STRUCTURE),
    ('manifest.enabledRoutes', STRUCTURE),
    ('manifest.enabledEvents', STRUCTURE),
    ('rules', STRUCTURE),
    ('rules.approvalStatus', DOC),
    ('rules.candidateComparisonsUnderReview', DOC),
    # F83 "too-early 80" cap {value, months, releaseBy}: a score rule, so a structure field.
    ('rules.affectionCap', STRUCTURE),
    ('initialProfiles.*.affection', STRUCTURE),
    ('initialProfiles.*.bond', STRUCTURE),
    ('initialProfiles.*.developmentOnly', DOC),
    ('initialProfiles.*.sourceMeaning', DOC),
    ('mbtiTypes', STRUCTURE),
    ('members[].canonicalMemberID', TEXT),
    # Member's source MBTI is provenance only; the game reads casts[].roleMBTI.
    ('members[].canonicalMBTI', DOC),
    ('casts[].gameCastID', STRUCTURE),
    ('casts[].roleMBTI', STRUCTURE),
    ('casts[].name', TEXT),
    ('casts[].canonicalMemberID', TEXT),
    ('casts[].speakerID', TEXT),
    ('casts[].actorID', TEXT),
    ('casts[].displayOrder', TEXT),
    ('casts[].assignmentStatus', DOC),
    ('casts[].speechTiers', STRUCTURE),
    ('casts[].relation', TEXT),
    ('casts[].nameKey', TEXT),
    ('casts[].names', TEXT),
    ('casts[].nameKeys', TEXT),
    ('routes', STRUCTURE),
    ('routes[].displayOrder', TEXT),
    ('routes[].contentStatus', DOC),
    ('calendarEntries[].id', STRUCTURE),
    ('calendarEntries[].date', STRUCTURE),
    ('calendarEntries[].mandatoryEvents', STRUCTURE),
    ('calendarEntries[].allowActivities', STRUCTURE),
    ('calendarEntries[].activityBudget', STRUCTURE),
    ('calendarEntries[].scene', TEXT),
    ('calendarEntries[].title', TEXT),
    ('calendarEntries[].gapFromPrevious', DOC),
    ('calendarEntries[].gapFromPrevious.textDraft', TEXT),
    ('calendarEntries[].timeMeaning', DOC),
    ('boundaries[].priority', DOC),
    ('boundaries[].zeroCandidateEndingID', DOC),
    ('boundaries[].oneCandidate', DOC),
    ('boundaries[].declineReason', DOC),
    ('boundaries[].resolution', DOC),
    ('boundaries[].id', STRUCTURE),
    ('boundaries[].kind', STRUCTURE),
    ('boundaries[].afterEventID', STRUCTURE),
    ('boundaries[].eligibleRouteIDs', STRUCTURE),
    ('boundaries[].routeID', STRUCTURE),
    ('events[].purpose', DOC),
    ('events[].beatContract', DOC),
    ('events[].reads', DOC),
    ('events[].returnPoint', DOC),
    ('events[].saveBoundary', DOC),
    ('events[].completionContract', DOC),
    ('events[].status', DOC),
    ('events[].sourceIDs', DOC),
    ('events[].knowledgeDisclosure', DOC),
    ('events[].callbacks', DOC),
    ('events[].presentationContract', DOC),
    ('events[].entryNodeID', DOC),
    ('events[].completionNodeID', DOC),
    ('events[].bindingContract', DOC),
    ('events[].minimumDialogueLines', DOC),
    ('events[].requiredReasonVariants', DOC),
    ('events[].entryVariantContract', DOC),
    ('events[].endingID', DOC),
    ('events[].id', STRUCTURE),
    ('events[].type', STRUCTURE),
    ('events[].gameCastID', STRUCTURE),
    ('events[].effectTargets', STRUCTURE),
    ('events[].repeatPolicy', STRUCTURE),
    ('events[].availability', STRUCTURE),
    ('events[].activity', STRUCTURE),
    ('events[].activityCost', STRUCTURE),
    ('events[].reasonVariants', STRUCTURE),
    ('events[].onComplete', STRUCTURE),
    ('events[].onEnter', STRUCTURE),
    ('events[].graphBinding', STRUCTURE),
    ('events[].presence', STRUCTURE),
    ('events[].conclusion', STRUCTURE),
    ('events[].checkpoint', STRUCTURE),
    ('events[].ladder', STRUCTURE),
    ('events[].beatChain', STRUCTURE),
    ('events[].beatChain[].id', STRUCTURE),
    ('events[].beatChain[].order', STRUCTURE),
    ('events[].beatChain[].title', TEXT),
    ('events[].beatChain[].scene', TEXT),
    ('events[].beatChain[].sceneInfo', TEXT),
    ('events[].beatChain[].audio', TEXT),
    ('events[].beatChain[].video', TEXT),
    ('events[].beatChain[].activeCastIDs', TEXT),
    ('events[].beatChain[].displayOrder', TEXT),
    ('farewellEvents', STRUCTURE),
    ('events[].title', TEXT),
    ('events[].scene', TEXT),
    # Scene-fill badge (weather, clock, place): display-only, keeps saves.
    ('events[].sceneInfo', TEXT),
    ('events[].sceneInfo.weatherKey', TEXT),
    ('events[].sceneInfo.clockKey', TEXT),
    ('events[].sceneInfo.placeKey', TEXT),
    ('events[].audio', TEXT),
    # Scene video from the collaboration tool (path, background|cutin): presentation only.
    ('events[].video', TEXT),
    ('events[].activeCastIDs', TEXT),
    ('events[].stageBinding', TEXT),
    ('events[].displayOrder', TEXT),
    # Empty containers only; children are classified below (unknown children default to S).
    ('events[].lines', STRUCTURE),
    ('events[].after', STRUCTURE),
    ('events[].choice.options[].response', STRUCTURE),
    ('events[].lines[].id', STRUCTURE),
    ('events[].lines[].condition', STRUCTURE),
    ('events[].lines[].reactionOf', STRUCTURE),
    ('events[].lines[].emotionTag', TEXT),
    ('events[].lines[].textVariants', TEXT),
    ('events[].lines[].classScene', TEXT),
    ('events[].lines[].speaker', TEXT),
    ('events[].lines[].text', TEXT),
    ('events[].lines[].textKey', TEXT),
    ('events[].lines[].pose', TEXT),
    ('events[].after[].id', STRUCTURE),
    ('events[].after[].condition', STRUCTURE),
    ('events[].after[].reactionOf', STRUCTURE),
    ('events[].after[].emotionTag', TEXT),
    ('events[].after[].textVariants', TEXT),
    ('events[].after[].classScene', TEXT),
    ('events[].after[].speaker', TEXT),
    ('events[].after[].text', TEXT),
    ('events[].after[].textKey', TEXT),
    ('events[].after[].pose', TEXT),
    ('events[].reasonVariantLines.*[].id', STRUCTURE),
    ('events[].reasonVariantLines.*[].condition', STRUCTURE),
    ('events[].reasonVariantLines.*[].reactionOf', STRUCTURE),
    ('events[].reasonVariantLines.*[].emotionTag', TEXT),
    ('events[].reasonVariantLines.*[].textVariants', TEXT),
    ('events[].reasonVariantLines.*[].classScene', TEXT),
    ('events[].reasonVariantLines.*[].speaker', TEXT),
    ('events[].reasonVariantLines.*[].text', TEXT),
    ('events[].reasonVariantLines.*[].textKey', TEXT),
    ('events[].reasonVariantLines.*[].pose', TEXT),
    ('events[].choice.id', DOC),
    ('events[].choice.prompt', TEXT),
    ('events[].choice.options[].id', STRUCTURE),
    ('events[].choice.options[].requires', STRUCTURE),
    ('events[].choice.options[].effects', STRUCTURE),
    ('events[].choice.options[].text', TEXT),
    ('events[].choice.options[].textKey', TEXT),
    ('events[].choice.options[].displayOrder', TEXT),
    ('events[].choice.options[].response[].id', STRUCTURE),
    ('events[].choice.options[].response[].condition', STRUCTURE),
    ('events[].choice.options[].response[].reactionOf', STRUCTURE),
    ('events[].choice.options[].response[].emotionTag', TEXT),
    ('events[].choice.options[].response[].textVariants', TEXT),
    ('events[].choice.options[].response[].classScene', TEXT),
    ('events[].choice.options[].response[].speaker', TEXT),
    ('events[].choice.options[].response[].text', TEXT),
    ('events[].choice.options[].response[].textKey', TEXT),
    ('events[].choice.options[].response[].pose', TEXT),
    ('events[].choice.options[].responseContract', DOC),
    ('events[].choice.options[].nextContract', DOC),
    ('events[].choice.options[].visibleWhen', DOC),
    ('events[].choice.options[].enabledWhen', DOC),
    ('events[].choice.options[].effectApplication', DOC),
    ('events[].choice.options[].authoredDialogueStatus', DOC),
    ('endings[].endingID', STRUCTURE),
    ('endings[].routeID', STRUCTURE),
    ('endings[].gameCastID', STRUCTURE),
    ('endings[].kind', STRUCTURE),
    ('endings[].eventID', STRUCTURE),
    ('endings[].official', DOC),
    ('endings[].contentScope', DOC),
    ('speakers.*.name', TEXT),
    ('speakers.*.actorID', TEXT),
    ('scenes.*', TEXT),
    # Scene-fill (seed 13): nameplate colour token per speaker (display only).
    ('speakers.*.nameColor', TEXT),
    ('worldFlags', STRUCTURE),
    ('relationshipFlags', STRUCTURE),
    ('clues', STRUCTURE),
    ('developmentSlice', STRUCTURE),
    ('developmentSlice.developmentOnly', DOC),
    ('approvedRules', STRUCTURE),
    ('approvedRules.schemaVersion', DOC),
    ('approvedRules.approval', DOC),
    ('approvedRules.affinity.schemaVersion', DOC),
    ('approvedRules.affinity.status', DOC),
    ('approvedRules.affinity.source', DOC),
    ('approvedRules.affinity.sourceSHA256', DOC),
    ('approvedRules.affinity.legendProvenance', DOC),
    ('approvedRules.affinity.verification', DOC),
    # Content format 5 (design 18): structure file + text table.
    ('format', DOC),
    ('textTable', TEXT),
    ('narrativeProfiles', STRUCTURE),
    ('speakers.*.nameKey', TEXT),
    ('calendarEntries[].titleKey', TEXT),
    ('calendarEntries[].gapKey', TEXT),
    ('events[].titleKey', TEXT),
    ('events[].beats', TEXT),
    ('events[].start', STRUCTURE),
    ('events[].nodes', STRUCTURE),
    ('events[].nodes[].beat', TEXT),
    ('events[].nodes[].scene', TEXT),
    ('events[].nodes[].pose', TEXT),
    ('events[].nodes[].classScene', TEXT),
    ('events[].nodes[].speaker', TEXT),
    ('events[].nodes[].text', TEXT),
    ('events[].nodes[].textKey', TEXT),
    ('events[].nodes[].prompt', TEXT),
    ('events[].nodes[].promptKey', TEXT),
    ('events[].nodes[].emotionTag', TEXT),
    ('events[].nodes[].options[].text', TEXT),
    ('events[].nodes[].options[].textKey', TEXT),
    ('events[].nodes[].options[].displayOrder', TEXT),
    ('narrativeModule.moduleVersion', DOC),
    ('narrativeModule.developmentOnly', DOC),
    ('narrativeModule.profiles', STRUCTURE),
    ('narrativeModule.characters.*.profileID', STRUCTURE),
    ('narrativeModule.characters.*.parameterOverrides', STRUCTURE),
    ('narrativeModule.characters.*.canonicalMemberID', TEXT),
    ('narrativeModule.characters.*.voiceOverrides', TEXT),
    ('narrativeModule.templates.*.version', STRUCTURE),
    ('narrativeModule.templates.*.start', STRUCTURE),
    ('narrativeModule.templates.*.text', TEXT),
    ('narrativeModule.templates.*.nodes[]', STRUCTURE),
    ('narrativeModule.templates.*.nodes[].speaker', TEXT),
    ('narrativeModule.templates.*.nodes[].emotionTag', TEXT),
    ('narrativeModule.templates.*.nodes[].textKey', TEXT),
    ('narrativeModule.templates.*.nodes[].originalTextKey', TEXT),
    ('narrativeModule.templates.*.nodes[].promptKey', TEXT),
    ('narrativeModule.templates.*.nodes[].options[].textKey', TEXT),
)

# Map-valued fields whose keys are data IDs (matched by '*' in patterns).
MAP_FIELDS = frozenset(('initialProfiles', 'affection', 'speakers', 'scenes', 'milestones', 'endings',
                        'templates', 'text', 'profiles', 'characters', 'parameters', 'voiceOverrides',
                        'nodeIDMap', 'choiceIDMap', 'reasonVariantLines', 'parameterOverrides',
                        ))
# Lists whose order carries no meaning: sorted by key inside fingerprints so a
# reordered export does not look like a structure change.
UNORDERED = {'events': 'id', 'casts': 'gameCastID', 'routes': 'routeID', 'calendarEntries': 'id',
             'boundaries': 'id', 'endings': 'endingID', 'members': 'canonicalMemberID', 'options': 'id',
             'nodes': 'id'}
UNORDERED_SCALARS = frozenset(('worldFlags', 'relationshipFlags', 'clues', 'mbtiTypes', 'enabledRoutes',
                               'enabledEvents', 'effectTargets', 'eligibleRouteIDs', 'activeCastIDs',
                               'prerequisiteEventIDs'))


class ContractError(ValueError):
    pass


def _compile_patterns():
    rows = []
    for pattern, kind in FIELD_CLASSES:
        rx = re.escape(pattern).replace(r'\*', r'[^.\[]+').replace(r'\[\]', r'\[\]')
        rows.append((len(pattern), re.compile('^' + rx + r'(?=$|\.|\[)'), kind, pattern))
    rows.sort(key=lambda r: -r[0])
    return rows


_PATTERNS = _compile_patterns()


_CLASS_CACHE = {}


def classify(path):
    """Return S/T/D for a value path such as 'events[].lines[].text'.

    Paths repeat heavily (one per dialogue line), so results are cached: the
    pattern list runs once per distinct path, keeping game start-up fast."""
    kind = _CLASS_CACHE.get(path)
    if kind is not None:
        return kind
    if path.startswith('events[].beatChain[].lines') or path.startswith('events[].beatChain[].after') or path.startswith('events[].beatChain[].choice'):
        kind = classify(path.replace('events[].beatChain[]', 'events[]', 1))
        _CLASS_CACHE[path] = kind
        return kind
    for _, rx, kind, _ in _PATTERNS:
        if rx.match(path):
            _CLASS_CACHE[path] = kind
            return kind
    raise ContractError('Unclassified catalog field: ' + path)


def _walk(value, path, parent_is_map, visit):
    if isinstance(value, dict):
        if not value:
            visit(path, value)
        for key, child in value.items():
            name = '*' if parent_is_map else key
            child_path = (path + '.' + name) if path else name
            _walk(child, child_path, (not parent_is_map) and key in MAP_FIELDS, visit)
    elif isinstance(value, list):
        if not value:
            visit(path, value)
        for child in value:
            _walk(child, path + '[]', False, visit)
    else:
        visit(path, value)


def leaf_paths(raw):
    found = set()
    _walk(raw, '', False, lambda p, v: found.add(p))
    return found


def check_classified(raw):
    for path in sorted(leaf_paths(raw)):
        classify(path)


def project(raw, keep):
    """Copy of raw with only leaves of the classes in `keep`; empty containers dropped."""
    def go(value, path, parent_is_map, key=None):
        if isinstance(value, dict):
            out = {}
            for k, child in value.items():
                name = '*' if parent_is_map else k
                child_path = (path + '.' + name) if path else name
                got = go(child, child_path, (not parent_is_map) and k in MAP_FIELDS, k)
                if got is not _DROP:
                    out[k] = got
            if not value:
                return value if classify(path) in keep else _DROP
            return out if out else _DROP
        if isinstance(value, list):
            items = [go(child, path + '[]', False) for child in value]
            items = [x for x in items if x is not _DROP]
            if not value:
                return value if classify(path) in keep else _DROP
            if not items:
                return _DROP
            if key in UNORDERED and all(isinstance(x, dict) for x in items):
                items.sort(key=lambda x: str(x.get(UNORDERED[key], '')))
            elif key in UNORDERED_SCALARS and all(isinstance(x, str) for x in items):
                items = sorted(items)
            return items
        return value if classify(path) in keep else _DROP
    result = go(raw, '', False)
    return {} if result is _DROP else result


class _Drop(object):
    pass


_DROP = _Drop()


def digest(value):
    text = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'))
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def fingerprints(raw):
    check_classified(raw)
    return {'structure': digest(project(raw, (STRUCTURE,))), 'text': digest(project(raw, (TEXT,)))}


def legacy_fingerprint(raw):
    """The schema-4 `contractFingerprint` algorithm (whole input, text included)."""
    return hashlib.sha256(json.dumps(raw, sort_keys=True).encode('utf-8')).hexdigest()


def cast_identity(catalog):
    return {cid: cast['roleMBTI'] for cid, cast in catalog['casts'].items()}


def rules_fingerprint(raw):
    keep = {k: raw.get(k) for k in ('rules', 'initialProfiles', 'approvedRules', 'mbtiTypes') if k in raw}
    keep['manifest'] = {'initialStateProfile': raw.get('manifest', {}).get('initialStateProfile')}
    return digest(project(keep, (STRUCTURE,)))


def inventory(catalog):
    """Compact ID inventory of one structure, stored per released structure."""
    nodes = catalog['nodes']
    choices = {}
    for node in nodes.values():
        for option in node.get('options', []):
            choices[option['id']] = node['eventID']
    raw = catalog['raw']
    return {'structureFingerprint': catalog['structureFingerprint'],
            'rulesFingerprint': rules_fingerprint(raw),
            'nodes': {nid: [n['kind'], n['eventID']] for nid, n in sorted(nodes.items())},
            'choices': dict(sorted(choices.items())),
            'events': {eid: e['type'] for eid, e in sorted(catalog['events'].items())},
            'casts': cast_identity(catalog),
            'routes': sorted(catalog['routes']), 'boundaries': sorted(catalog['boundaries']),
            'calendar': sorted(catalog['calendar']), 'initialProfiles': sorted(raw['initialProfiles']),
            'worldFlags': sorted(raw['worldFlags']), 'relationshipFlags': sorted(raw['relationshipFlags']),
            'clues': sorted(raw['clues'])}


def additive_compatible(old, new):
    """Old structure is contained in the new one: nothing a save can point to is gone."""
    if old['rulesFingerprint'] != new['rulesFingerprint'] or old['casts'] != {k: new['casts'].get(k) for k in old['casts']}:
        return False
    if any(new['nodes'].get(nid) != value for nid, value in old['nodes'].items()):
        return False
    if any(new['choices'].get(cid) != eid for cid, eid in old['choices'].items()):
        return False
    if any(new['events'].get(eid) != kind for eid, kind in old['events'].items()):
        return False
    for key in ('routes', 'boundaries', 'calendar', 'initialProfiles', 'worldFlags', 'relationshipFlags', 'clues'):
        if not set(old[key]) <= set(new[key]):
            return False
    return set(old['casts']) == set(new['casts'])


# ---------------------------------------------------------------- loading

READY, CONVERTED, MIGRATED, REWOUND = 'ready', 'converted', 'migrated', 'rewound'
FUTURE, INCOMPATIBLE, DAMAGED = 'future', 'incompatible', 'damaged'
LOADABLE = (READY, CONVERTED, MIGRATED, REWOUND)


def _convert_v4(state, compat, inventories):
    target = compat.get('legacySchema4', {}).get(state.get('contractFingerprint'))
    if target is None or target not in inventories:
        raise ContractError('Schema 4 save from unknown content; original save retained')
    result = copy.deepcopy(state)
    result.pop('contractFingerprint', None)
    result['schemaVersion'] = TRACKLESS_SCHEMA_VERSION
    result['structureFingerprint'] = target
    result['textFingerprint'] = None
    result['castIdentity'] = dict(inventories[target]['casts'])
    return result


def _convert_v5(state, catalog):
    """Schema 5 -> 6: add per-event records (design 15.8, RC10).

    Finished occurrences get an empty record: their history was never kept.
    The open occurrence is rebuilt from the choices already made in it: the
    score total is exact when those effects (and onEnter effects) carry no
    `when`. Otherwise, or when 0/100 clamping hides the start value, the row
    starts from the current affection and is marked partial."""
    state['schemaVersion'] = UNMET_SCHEMA_VERSION
    for occurrence in state['occurrences'].values():
        if occurrence['eventID'] is not None:  # rest receipts carry no record
            occurrence.setdefault('track', {})
    oid = state['cursor'].get('occurrenceID')
    occurrence = state['occurrences'].get(oid) if oid else None
    if occurrence is None or occurrence['completed'] or occurrence['eventID'] is None:
        return
    event = catalog['events'][occurrence['eventID']]
    options = catalog.get('optionsByID', {})
    owned = {o for n in catalog['nodes'].values() if n['eventID'] == event['id'] for o in (x['id'] for x in n.get('options', []))}
    effects = list(event.get('onEnter', []))
    for row in state['transcript']:
        if row['id'] in owned and row['id'] in options:
            effects.extend(options[row['id']].get('effects', []))
    exact = all('when' not in e for e in effects)
    for cid in event.get('effectTargets', []):
        current = state['relationships'][cid]['affection']
        total = sum(e['amount'] for e in effects if e.get('kind') == 'affection' and e.get('gameCastID') == cid)
        start = current - total
        if exact and 0 <= start <= 100 and (current not in (0, 100) or total == 0):
            occurrence['track'][cid] = {'start': start, 'deltaSum': total}
        else:
            occurrence['track'][cid] = {'start': current, 'deltaSum': 0, 'partial': True}


def _convert_v6(state, catalog):
    """Schema 6 -> 7: add relationships[cid].metOn, the first-met date of the F83 affection cap.

    For every introduced heroine without one: the calendar date of the earliest completed
    occurrence of an event whose (unconditional) onComplete sets her `introduced` true; else the
    earliest occurrence date where she has a per-event record; else the save's current date.
    Affection is never changed (past values stay, rulesPolicy applyForward)."""
    state['schemaVersion'] = SAVE_SCHEMA_VERSION
    dates = {oid: catalog['calendar'][row['entryID']]['date'] for oid, row in state['occurrences'].items()}
    current = catalog['calendar'][state['calendar']['entryID']]['date']

    def introduces(event_id, cid):
        event = catalog['events'].get(event_id) or {}
        return any(e.get('kind') == 'flag' and e.get('scope') == 'relationship' and e.get('id') == 'introduced'
                   and e.get('gameCastID') == cid and e.get('value') is True and 'when' not in e
                   for e in event.get('onComplete', []))

    for cid, rel in sorted(state['relationships'].items()):
        if rel['flags'].get('introduced') is not True or rel.get('metOn') is not None:
            continue
        met = [dates[oid] for oid, row in state['occurrences'].items()
               if row['completed'] and row.get('eventID') and introduces(row['eventID'], cid)]
        if not met:
            met = [dates[oid] for oid, row in state['occurrences'].items() if cid in row.get('track', {})]
        rel['metOn'] = min(met) if met else current


def _rename(state, kind, mapping):
    """Apply an old->new ID map for one ID kind. None means retired."""
    if not mapping:
        return
    def ren(value):
        return mapping.get(value, value)
    if kind == 'event':
        if any(mapping.get(e, e) is None for e in state['completedEvents']):
            raise ContractError('A completed event was removed; keep it as a retired event')
        state['completedEvents'] = [ren(e) for e in state['completedEvents']]
        occ = {}
        for oid, row in state['occurrences'].items():
            row = dict(row)
            if row['eventID'] is not None:
                new = ren(row['eventID'])
                if new is None:
                    raise ContractError('An occurred event was removed; keep it as a retired event')
                if new != row['eventID']:
                    oid = row['entryID'] + '/' + new + '/1'
                row['eventID'] = new
            occ[oid] = row
        old_ids = dict(zip(state['occurrences'], occ))
        state['occurrences'] = occ
        state['completedOccurrences'] = [old_ids.get(o, o) for o in state['completedOccurrences']]
        state['calendar']['completedOccurrencesToday'] = [old_ids.get(o, o) for o in state['calendar']['completedOccurrencesToday']]
        cursor = state['cursor']
        if cursor['eventID'] is not None:
            cursor['eventID'] = ren(cursor['eventID'])
            cursor['occurrenceID'] = old_ids.get(cursor['occurrenceID'], cursor['occurrenceID'])
    elif kind in ('node', 'choice'):
        for row in state['transcript']:
            if row['id'] in mapping and mapping[row['id']] is not None:
                row['id'] = mapping[row['id']]
        # A retired node (None) keeps its old ID so prepare_load sees the missing
        # cursor and applies the rewind or safe-point rule.
        if kind == 'node' and mapping.get(state['cursor']['nodeID']) is not None:
            state['cursor']['nodeID'] = mapping[state['cursor']['nodeID']]
    elif kind == 'flag':
        for flags in [state['flags']] + [r['flags'] for r in state['relationships'].values()]:
            for old in list(flags):
                if old in mapping:
                    value = flags.pop(old)
                    if mapping[old] is not None:
                        flags[mapping[old]] = value
    elif kind == 'clue':
        state['mystery']['clues'] = [ren(c) for c in state['mystery']['clues'] if ren(c) is not None]
    elif kind in ('route', 'boundary', 'calendar'):
        if kind == 'route' and state['route']['chosenRouteID'] is not None:
            state['route']['chosenRouteID'] = ren(state['route']['chosenRouteID'])
            if state['route']['chosenRouteID'] is None:
                raise ContractError('The locked route was removed')
        if kind == 'boundary':
            state['processedBoundaryIDs'] = [ren(b) for b in state['processedBoundaryIDs']]
            if state['pendingBoundaryID'] is not None:
                state['pendingBoundaryID'] = ren(state['pendingBoundaryID'])
            if state['route']['lockBoundaryID'] is not None:
                state['route']['lockBoundaryID'] = ren(state['route']['lockBoundaryID'])
            if None in state['processedBoundaryIDs'] or (state['mode'] == 'boundary' and state['pendingBoundaryID'] is None):
                raise ContractError('A processed boundary was removed')
        if kind == 'calendar':
            state['calendar']['entryID'] = ren(state['calendar']['entryID'])
            for row in state['occurrences'].values():
                row['entryID'] = ren(row['entryID'])
            if state['calendar']['entryID'] is None or any(r['entryID'] is None for r in state['occurrences'].values()):
                raise ContractError('A visited calendar date was removed')


SAFE_POINT_REASON = 'Saved position no longer exists after a choice; use a safe-point save'


def _merge_history(values, parts, merged):
    out = []
    for value in values:
        if value in parts:
            if merged not in out:
                out.append(merged)
        else:
            out.append(value)
    return out


def _event_merge(state, mapping, catalog, core):
    """Merge completed old scene events or rewind a choice-free open part."""
    rewound = False
    for merged, parts in mapping.items():
        part_set = set(parts)
        old_rows = [(oid, row) for oid, row in state['occurrences'].items()
                    if row.get('eventID') in part_set]
        cursor = state['cursor']
        # Inside = the live story position is in an unfinished part (after the day the cursor still
        # names the last completed part until next_day).
        live = state['occurrences'].get(cursor.get('occurrenceID')) if cursor.get('occurrenceID') else None
        inside = state.get('mode') == 'story' and cursor.get('eventID') in part_set and bool(live) and not live['completed']
        if not old_rows and not inside:
            continue
        entry_id = old_rows[0][1]['entryID'] if old_rows else state['calendar']['entryID']
        slots = catalog['calendar'][entry_id]['mandatoryEvents']
        new_index = slots.index(merged)

        def mapped_index(value):
            if value < new_index:
                return value
            if value < new_index + len(parts):
                return new_index
            return value - len(parts) + 1

        if state['calendar']['entryID'] == entry_id:
            state['calendar']['mandatoryIndex'] = mapped_index(state['calendar']['mandatoryIndex'])
        ret = cursor.get('returnPoint')
        if ret and ret.get('mode') == 'mandatory' and state['calendar']['entryID'] == entry_id:
            ret['index'] = mapped_index(ret['index'])
        if inside:
            made = set(state.get('choicesMade', [])) | {r['id'] for r in state.get('transcript', [])}
            if any(any(chosen.startswith(part + '.choice.') for part in parts) for chosen in made):
                raise ContractError(SAFE_POINT_REASON)
            for oid, _ in old_rows:
                state['occurrences'].pop(oid)
            state['completedEvents'] = [e for e in state['completedEvents'] if e not in part_set]
            old_ids = {oid for oid, _ in old_rows}
            state['completedOccurrences'] = [o for o in state['completedOccurrences'] if o not in old_ids]
            state['calendar']['completedOccurrencesToday'] = [o for o in state['calendar']['completedOccurrencesToday'] if o not in old_ids]
            core.enter_migrated_event(state, catalog, merged, new_index)
            rewound = True
            continue
        if not old_rows or {row['eventID'] for _, row in old_rows} != part_set or not all(row['completed'] for _, row in old_rows):
            raise ContractError('Incomplete old event cannot be merged')
        ordered_rows = [next((oid, row) for oid, row in old_rows if row['eventID'] == part) for part in parts]
        old_ids = {oid for oid, _ in old_rows}
        new_oid = entry_id + '/' + merged + '/1'
        track, rank = {}, []
        for _, row in ordered_rows:
            for cid in row.get('rank', row.get('track', {})):
                if cid not in rank:
                    rank.append(cid)
            for cid, old in row.get('track', {}).items():
                if cid not in track:
                    track[cid] = {'start': old['start'], 'deltaSum': 0, 'end': old['end'], 'outcome': None}
                track[cid]['deltaSum'] += old['deltaSum']
                track[cid]['end'] = old['end']
                if old.get('partial'):
                    track[cid]['partial'] = True
        replacement = {'eventID': merged, 'entryID': entry_id, 'gameCastID': None,
                       'cost': 0, 'completed': True, 'track': track, 'rank': rank}
        occurrences = {}
        for oid, row in state['occurrences'].items():
            if oid in old_ids:
                if new_oid not in occurrences:
                    occurrences[new_oid] = replacement
            else:
                occurrences[oid] = row
        state['occurrences'] = occurrences
        if cursor.get('eventID') in part_set:
            # A save after the day keeps naming the last part: point it at the merged completion.
            cursor['eventID'] = merged
            cursor['occurrenceID'] = new_oid
            cursor['nodeID'] = next(nid for nid, node in catalog['nodes'].items()
                                    if node['eventID'] == merged and node['kind'] == 'complete')
        state['completedEvents'] = _merge_history(state['completedEvents'], part_set, merged)
        state['completedOccurrences'] = _merge_history(state['completedOccurrences'], old_ids, new_oid)
        state['calendar']['completedOccurrencesToday'] = _merge_history(
            state['calendar']['completedOccurrencesToday'], old_ids, new_oid)
    return rewound


def _apply_step(state, step, catalog, core):
    rewound = _event_merge(state, step.get('eventMerge', {}), catalog, core)
    for kind in ('event', 'node', 'choice', 'flag', 'clue', 'route', 'boundary', 'calendar'):
        _rename(state, kind, step.get('idMap', {}).get(kind))
    for cid, change in sorted(step.get('castChanges', {}).items()):
        policy = change.get('policy')
        if policy == 'add':
            profile = catalog['raw']['initialProfiles'].get(state['initialStateProfile'])
            if profile is None or cid not in profile['affection']:
                raise ContractError('No initial value for added cast ' + cid)
            state['relationships'].setdefault(cid, {'affection': profile['affection'][cid], 'flags': {}})
        elif policy == 'remove':
            if state['route']['chosenGameCastID'] == cid:
                raise ContractError('The locked heroine was removed')
            state['relationships'].pop(cid, None)
        elif policy != 'keepAffection':
            raise ContractError('Unknown cast change policy')
    for row in step.get('flagBackfill', []):
        _backfill_flag(state, row, catalog)
    state['structureFingerprint'] = step['to']
    return rewound


def _backfill_flag(state, row, catalog):
    """A new completion effect cannot run for an event the save already completed: set its flag here.

    Row: {"scope": "relationship", "gameCastID", "flag", "value": true, "whenCompletedEvent"}
    or {"scope": "world", "flag", "value": true, "whenCompletedEvent"}. Only a flag; no score,
    checkpoint or conclusion is replayed (judgments already made stay, design 4.3)."""
    if row.get('whenCompletedEvent') not in state['completedEvents']:
        return
    if type(row.get('value')) is not bool:
        raise ContractError('Invalid backfill value')
    if row.get('scope') == 'relationship':
        cid = row.get('gameCastID')
        if cid not in state['relationships'] or row.get('flag') not in catalog['raw']['relationshipFlags']:
            raise ContractError('Invalid relationship flag backfill')
        state['relationships'][cid]['flags'][row['flag']] = row['value']
    elif row.get('scope') == 'world':
        if row.get('flag') not in catalog['raw']['worldFlags']:
            raise ContractError('Invalid world flag backfill')
        state['flags'][row['flag']] = row['value']
    else:
        raise ContractError('Invalid backfill scope')


def _choice_made_in_current_event(state, old_inventory):
    event_id = state['cursor']['eventID']
    choices = old_inventory['choices'] if old_inventory else {}
    made = set(state.get('choicesMade', [])) | {row['id'] for row in state['transcript']}
    return any(choices.get(cid) == event_id for cid in made)


def prepare_load(state, catalog, compat, inventories, core):
    """Pure load preparation on a copy. Returns (status, state_or_None, reason).

    `core` is the reducer module (p2_core); it supplies validate_state and the
    settle/token helpers so this module never duplicates progression rules.
    """
    try:
        if not isinstance(state, dict):
            return INCOMPATIBLE, None, 'Damaged save'
        version = state.get('schemaVersion')
        if type(version) is int and version > SAVE_SCHEMA_VERSION:
            return FUTURE, None, 'Save from a newer game version; original save retained'
        status = READY
        work = copy.deepcopy(state)
        if version == LEGACY_SCHEMA_VERSION:
            work = _convert_v4(work, compat, inventories)
            status = CONVERTED
        elif version in (TRACKLESS_SCHEMA_VERSION, UNMET_SCHEMA_VERSION):
            status = CONVERTED
        elif version != SAVE_SCHEMA_VERSION:
            return INCOMPATIBLE, None, 'Unsupported save schema; original save retained'
        current = catalog['structureFingerprint']
        if work.get('structureFingerprint') != current:
            old_inventory = inventories.get(work.get('structureFingerprint'))
            steps = {s['from']: s for s in compat.get('migrations', [])}
            guard = 0
            while work['structureFingerprint'] != current:
                guard += 1
                if guard > 64:
                    raise ContractError('Migration chain loop')
                here = work['structureFingerprint']
                if here in steps:
                    if _apply_step(work, steps[here], catalog, core):
                        status = REWOUND
                elif here in inventories and additive_compatible(inventories[here], catalog['inventory']):
                    work['structureFingerprint'] = current
                else:
                    return INCOMPATIBLE, None, 'No migration path from this save structure; original save retained'
            if status != REWOUND:
                status = MIGRATED
            work['castIdentity'] = cast_identity(catalog)
            cursor = work['cursor']
            node = catalog['nodes'].get(cursor['nodeID']) if cursor['nodeID'] else None
            if cursor['nodeID'] is not None and (node is None or node['eventID'] != cursor['eventID']):
                if work['mode'] != 'story' or cursor['eventID'] not in catalog['events'] \
                        or _choice_made_in_current_event(work, old_inventory):
                    return INCOMPATIBLE, None, SAFE_POINT_REASON
                cursor['nodeID'] = catalog['events'][cursor['eventID']]['start']
                core.settle(work, catalog)
                status = REWOUND
        if work['schemaVersion'] == TRACKLESS_SCHEMA_VERSION:
            _convert_v5(work, catalog)
        if work['schemaVersion'] == UNMET_SCHEMA_VERSION:
            _convert_v6(work, catalog)
        core.compact_history(work, catalog)  # design 20: bounded receipts/transcript
        work['textFingerprint'] = catalog['textFingerprint']
        if status in (MIGRATED, REWOUND):
            # IDs inside the token changed; the stored token is recomputed only here.
            # Unmigrated saves keep their token so tampering is still detected.
            work['token'] = core.token(work)
        try:
            core.validate_state(work, catalog)
        except core.RuleError as error:
            return (DAMAGED if status in (READY, CONVERTED) else INCOMPATIBLE), None, str(error)
        return status, work, ''
    except (ContractError, core.RuleError, KeyError, TypeError, AttributeError, ValueError) as error:
        return INCOMPATIBLE, None, str(error)


def load_compat(raw_compat, raw_inventories):
    """Validate the compat data file and the per-structure inventories."""
    if not isinstance(raw_compat, dict) or raw_compat.get('schema') != 1:
        raise ContractError('Unsupported save compatibility data')
    for key in ('releasedStructures', 'legacySchema4', 'migrations'):
        if key not in raw_compat:
            raise ContractError('Missing save compatibility key: ' + key)
    for row in raw_compat['releasedStructures']:
        if not isinstance(row, dict) or not {'route', 'structureFingerprint'} <= set(row):
            raise ContractError('Invalid released structure entry')
    for step in raw_compat['migrations']:
        if not {'from', 'to', 'kind'} <= set(step) or step['kind'] not in ('mapped', 'auto-additive'):
            raise ContractError('Invalid migration entry')
        merges = step.get('eventMerge', {})
        if not isinstance(merges, dict):
            raise ContractError('Invalid eventMerge')
        target = raw_inventories.get(step['to'])
        old_parts = []
        for merged, parts in merges.items():
            if not isinstance(merged, str) or not isinstance(parts, list) or not parts or any(not isinstance(p, str) for p in parts):
                raise ContractError('Invalid eventMerge parts')
            old_parts.extend(parts)
            if target is None or merged not in target['events'] or any(part in target['events'] for part in parts):
                raise ContractError('eventMerge target inventory mismatch')
        if len(old_parts) != len(set(old_parts)) or set(merges) & set(old_parts):
            raise ContractError('Duplicate eventMerge part')
        for row in step.get('flagBackfill', []):
            if not isinstance(row, dict) or not {'scope', 'flag', 'value', 'whenCompletedEvent'} <= set(row):
                raise ContractError('Invalid flag backfill entry')
    for fp, inv in raw_inventories.items():
        if inv.get('structureFingerprint') != fp:
            raise ContractError('Inventory key mismatch')
    return raw_compat, raw_inventories


def release_gaps(compat, inventories, catalog):
    """Released structures that cannot reach the current structure (release gate).

    `compat['releasedStructures']` rows are {route, structureFingerprint, build};
    the caller passes only rows of the catalog's route."""
    steps = {s['from']: s for s in compat['migrations']}
    gaps = []
    for row in compat['releasedStructures']:
        fp = row['structureFingerprint']
        seen = set()
        here = fp
        while here != catalog['structureFingerprint']:
            if here in seen:
                gaps.append(fp)
                break
            seen.add(here)
            if here in steps:
                here = steps[here]['to']
            elif here in inventories and additive_compatible(inventories[here], catalog['inventory']):
                break
            else:
                gaps.append(fp)
                break
    return gaps

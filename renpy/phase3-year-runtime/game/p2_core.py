"""Phase 3: generic immutable annual candidate reducer, private development only.
Authored data never executes code. Save compatibility follows save_contract:
only the structure fingerprint is compared; text/name/art changes keep saves.
"""
import copy
import datetime
import hashlib
import json
import save_contract

SAVE_SCHEMA_VERSION = save_contract.SAVE_SCHEMA_VERSION
LABEL_KEYS = save_contract.LABEL_KEYS
# Content label set that compile_year.py writes into year.json `versions` (class D:
# never compared). Its schemaVersion 4 is the historical content label; the save
# schema is SAVE_SCHEMA_VERSION. A catalog's own labels are copied into new runs.
VERSIONS = {'schemaVersion': 4, 'contentVersion': 'annual.pilot.3',
            'rulesetVersion': 'annual.qa-comparison.1', 'castMappingVersion': 'phase3.provisional.3',
            'buildID': 'miyeonsi-annual-0.5.0-private'}
PROFILE_VERSION = 3
LEGACY_PROFILE_VERSIONS = (2,)
ENDING_STRUCTURE_KEYS = ('endingID', 'routeID', 'gameCastID', 'kind', 'eventID')
# Event flow (F16, design 15). Runtime-owned relationship flags; content may read
# them, may not write `present`/`concl.*`, and may never turn one-way flags off.
OUTCOMES = ('good', 'same', 'bad')
RUNTIME_ONLY_FLAGS = ('present', 'tier.casual', 'tier.close')
# Speech tiers (F20, design 17): polite -> casual -> close, never lowered.
SPEECH_TIERS = ('polite', 'casual', 'close')
# F22: wording variants exist only for 해요체/반말; the close (애교) level is a
# state that permits decoration inside casual lines and shows the casual wording.
VARIANT_TIERS = ('polite', 'casual')
# Variant key (generation frame F157, design 9.1): `axis=value|axis=value` in registry order; '' is the base
# line. The registry of record is db/tools/agentq/variants.py; the game reads the same text form and knows how to
# read each axis from the reaction record: stage = the stage before the choice, given = the score actually given.
VARIANT_AXES = (('stage', (0, 20, 40, 60, 80)), ('given', (-5, 0, 5)))
ONE_WAY_FLAGS = ('dropped', 'cut')
EARLY_CLOSE_REASONS = ('no_eligible_routes', 'explicit_decline', 'all_departed')
RANK_KEYS = ('ladder_done', 'affection', 'fixed')
FLOW_EVENT_TYPES = ('mandatory', 'activity')
# Save size (design 20, RC24/RC25): only recent receipts and transcript rows are
# kept. Older receipts fold into receiptBase (the history digest up to there);
# every chosen option ID stays in choicesMade for `choiceMade` conditions.
RECEIPT_WINDOW = 64
TRANSCRIPT_WINDOW = 200

class RuleError(ValueError):
    pass

def require(condition, message):
    if not condition:
        raise RuleError(message)

def _index(rows, key):
    require(isinstance(rows, list), 'Registry must be a list')
    result = {}
    for row in rows:
        require(isinstance(row, dict) and isinstance(row.get(key), str) and row[key], 'Missing registry ID')
        require(row[key] not in result, 'Duplicate registry ID: ' + row[key])
        result[row[key]] = row
    return result

def _target(effect, catalog, event=None):
    target = effect.get('gameCastID')
    require(target in catalog['casts'], 'Explicit known gameCastID required')
    if event is not None:
        require(target in event['effectTargets'], 'Target outside authored binding')
        # A cast-owned event may also affect a guest heroine, but only one declared on stage.
        require(event.get('gameCastID') in (None, target) or target in event.get('activeCastIDs', []), 'Target differs from event cast')
    return target

def _effect_valid(effect, catalog, event=None, authored=True):
    require(isinstance(effect, dict), 'Effect must be an object')
    if 'when' in effect:
        require(effect['when'] is not None, 'Effect when must be a condition')
        if 'choiceIDs' in catalog:
            _condition_valid(effect['when'], catalog, event)
        else:
            # Option effects are checked while choices are still being collected; a guard
            # naming another choice (scene-fill memory reads) is checked once all exist.
            catalog.setdefault('_deferredWhen', []).append((effect['when'], event))
        effect = {k: v for k, v in effect.items() if k != 'when'}
    kind = effect.get('kind')
    if authored and kind == 'flag' and effect.get('scope') == 'relationship':
        fid = effect.get('id')
        require(fid not in RUNTIME_ONLY_FLAGS and not str(fid).startswith('concl.'), 'Runtime-owned flag cannot be written by content: ' + str(fid))
        require(not (fid in ONE_WAY_FLAGS and effect.get('value') is False), 'One-way flag cannot be turned off: ' + str(fid))
    if kind == 'affection':
        _target(effect, catalog, event)
        require(type(effect.get('amount')) is int and effect['amount'] in catalog['rules']['affectionDeltas'], 'Invalid affection amount')
    elif kind == 'bond':
        require(type(effect.get('amount')) is int and effect['amount'] in catalog['rules']['bondDeltas'], 'Invalid bond amount')
    elif kind == 'flag':
        require(type(effect.get('value')) is bool, 'Invalid flag value')
        if effect.get('scope') == 'relationship':
            _target(effect, catalog, event)
            require(effect.get('id') in catalog['raw']['relationshipFlags'], 'Unknown relationship flag')
        else:
            require(effect.get('scope') == 'world' and effect.get('id') in catalog['raw']['worldFlags'], 'Unknown world flag scope')
            require('gameCastID' not in effect, 'World flag cannot target a cast')
    elif kind == 'clue':
        require(effect.get('id') in catalog['raw']['clues'], 'Unknown clue')
    else:
        raise RuleError('Unknown effect: ' + str(kind))

def _condition_valid(condition, catalog, event=None):
    if condition is None:
        return
    require(isinstance(condition, dict), 'Condition must be an object')
    kind = condition.get('kind')
    if kind in ('all', 'any'):
        require(isinstance(condition.get('conditions'), list) and condition['conditions'], 'Empty condition group')
        for child in condition['conditions']: _condition_valid(child, catalog, event)
    elif kind == 'not':
        require('condition' in condition, 'Missing not condition')
        _condition_valid(condition['condition'], catalog, event)
    elif kind == 'flag':
        _effect_valid(dict(condition, value=condition.get('value', True)), catalog, event, authored=False)
    elif kind == 'eventOutcome':
        _target(condition, catalog, event)
        require(set(condition) == {'kind', 'gameCastID', 'outcome'} and condition['outcome'] in OUTCOMES, 'Invalid event outcome condition')
        require(isinstance(catalog['rules'].get('eventOutcome'), dict), 'eventOutcome requires rules.eventOutcome')
    elif kind == 'affectionAtLeast':
        _target(condition, catalog, event)
        require(type(condition.get('value')) is int and 0 <= condition['value'] <= 100, 'Invalid affection condition')
    elif kind == 'bondAtLeast':
        require(type(condition.get('value')) is int and 0 <= condition['value'] <= 100, 'Invalid bond condition')
    elif kind == 'clue':
        require(condition.get('id') in catalog['raw']['clues'], 'Unknown clue condition')
    elif kind == 'completedEvent':
        require(condition.get('id') in catalog['events'], 'Unknown completed-event condition')
    elif kind == 'choiceMade':
        require(condition.get('id') in catalog['choiceIDs'], 'Unknown choice condition')
    elif kind == 'endingReason':
        require(condition.get('value') in EARLY_CLOSE_REASONS, 'Unknown ending reason')
    elif kind == 'personality':
        from narrative_config import PARAMETERS
        require(set(condition) == {'kind','characterConfigID','parameter','value'}, 'Invalid personality condition fields')
        require(condition['characterConfigID'] in catalog.get('narrativeProfiles',{}), 'Unknown personality binding')
        require(condition['parameter'] in PARAMETERS and condition['value'] in PARAMETERS[condition['parameter']], 'Invalid personality parameter')
    elif kind == 'routeLocked':
        require(type(condition.get('value', True)) is bool, 'Invalid route condition')
    else:
        raise RuleError('Unknown condition: ' + str(kind))
    if kind in ('clue', 'completedEvent', 'choiceMade'):
        require(type(condition.get('value', True)) is bool, 'Invalid condition value')

def _flags_registered(raw, ids, why):
    missing = [f for f in ids if f not in raw['relationshipFlags']]
    require(not missing, why + ' needs relationship flags: ' + ', '.join(missing))

def _validate_flow_rules(raw, rules):
    if 'eventOutcome' in rules:
        o = rules['eventOutcome']
        require(isinstance(o, dict) and set(o) == {'goodMinSum', 'badMaxSum'} and type(o['goodMinSum']) is int and type(o['badMaxSum']) is int and o['badMaxSum'] < 0 < o['goodMinSum'], 'Invalid rules.eventOutcome')
    if 'dropout' in rules:
        d = rules['dropout']
        require(isinstance(d, dict) and set(d) == {'consecutiveBad', 'floorAfterReached'} and d['consecutiveBad'] == 2 and type(d['floorAfterReached']) is int and 0 < d['floorAfterReached'] <= 100, 'Invalid rules.dropout (runtime supports consecutiveBad 2)')
        require('eventOutcome' in rules, 'rules.dropout requires rules.eventOutcome')
        _flags_registered(raw, ('trend.down1', 'reached20', 'dropped'), 'rules.dropout')
    if 'reactionSpeakers' in rules:
        require(type(rules['reactionSpeakers']) is int and 1 <= rules['reactionSpeakers'] <= 5, 'Invalid rules.reactionSpeakers')
    if 'presence' in rules:
        require(isinstance(rules['presence'], dict) and set(rules['presence']) == {'lockedMax'} and type(rules['presence']['lockedMax']) is int and 1 <= rules['presence']['lockedMax'] <= 5, 'Invalid rules.presence')

def _validate_speech_tiers(cast, raw):
    spec = cast['speechTiers']
    require(isinstance(spec, dict) and set(spec) == {'casual', 'close', 'politeInClass'} and type(spec['politeInClass']) is bool, 'Invalid speechTiers')
    for tier in ('casual', 'close'):
        rule = spec[tier]
        require(isinstance(rule, dict) and set(rule) == {'minAffection', 'notBefore', 'afterIntroduced'}, 'Invalid speech tier rule')
        require(type(rule['minAffection']) is int and 0 <= rule['minAffection'] <= 100 and type(rule['afterIntroduced']) is bool, 'Invalid speech tier rule values')
        require(rule['notBefore'] is None or (isinstance(rule['notBefore'], str) and len(rule['notBefore']) == 10), 'Invalid speech tier date')
    _flags_registered(raw, ('tier.casual', 'tier.close'), 'speechTiers')

def _validate_flow_event(event, catalog):
    raw, eid = catalog['raw'], event['id']
    if 'presence' in event:
        spec = event['presence']
        require(event['type'] in FLOW_EVENT_TYPES and isinstance(spec, dict) and set(spec) == {'maxPresent', 'rankBy', 'candidates'}, 'Invalid presence rule')
        require(type(spec['maxPresent']) is int and 1 <= spec['maxPresent'] <= 5, 'maxPresent must be 1..5')
        require(isinstance(spec['rankBy'], list) and len(spec['rankBy']) == len(set(spec['rankBy'])) and set(spec['rankBy']) <= set(RANK_KEYS), 'Invalid presence rankBy')
        require(isinstance(spec['candidates'], list) and spec['candidates'], 'Presence needs candidates')
        seen_cast, seen_priority = set(), set()
        for row in spec['candidates']:
            require(isinstance(row, dict) and {'gameCastID', 'priority'} <= set(row) <= {'gameCastID', 'priority', 'requires'}, 'Invalid presence candidate')
            require(row['gameCastID'] in event['effectTargets'] and row['gameCastID'] not in seen_cast, 'Presence candidate must be a unique effect target')
            require(type(row['priority']) is int and row['priority'] not in seen_priority, 'Presence priorities must be unique integers')
            seen_cast.add(row['gameCastID']); seen_priority.add(row['priority'])
            _condition_valid(row.get('requires'), catalog, None)
        _flags_registered(raw, ('present',), 'presence')
    if event.get('conclusion') is not None:
        require(event['conclusion'] is True and event['type'] in FLOW_EVENT_TYPES and 'eventOutcome' in catalog['rules'], 'conclusion needs true, a flow event and rules.eventOutcome')
        _flags_registered(raw, ('concl.%s.good' % eid, 'concl.%s.bad' % eid), 'conclusion')
    if 'checkpoint' in event:
        c = event['checkpoint']
        require(event['type'] in FLOW_EVENT_TYPES and isinstance(c, dict) and set(c) == {'keepMin', 'contenderMin'}, 'Invalid checkpoint')
        for key in ('keepMin', 'contenderMin'):
            require(c[key] is None or (type(c[key]) is int and 0 < c[key] <= 100), 'Invalid checkpoint value')
        require(c['keepMin'] is not None or c['contenderMin'] is not None, 'Empty checkpoint')
        if c['keepMin'] is not None: _flags_registered(raw, ('cut',), 'checkpoint keepMin')
        if c['contenderMin'] is not None: _flags_registered(raw, ('contender',), 'checkpoint contenderMin')
    if 'ladder' in event:
        l = event['ladder']
        require(isinstance(l, dict) and set(l) == {'gameCastID', 'rung'} and l['gameCastID'] in catalog['casts'] and type(l['rung']) is int and l['rung'] >= 0, 'Invalid ladder rung')

V5_DIALOGUE_FIELDS = {'id', 'kind', 'beat', 'scene', 'speaker', 'textKey', 'text', 'next', 'condition', 'reactionOf', 'emotionTag', 'classScene', 'pose', 'variants'}

def _install_v5_event(event, catalog, raw, add, choice_ids, base):
    """Format 5 (design 18): the exported event graph is taken as-is."""
    rows = event.get('nodes')
    require(isinstance(rows, list) and rows, 'Format 5 event needs nodes: ' + event['id'])
    local = {}
    for row in rows:
        require(isinstance(row, dict) and isinstance(row.get('id'), str) and row['id'] and row['id'] not in local, 'Invalid or duplicate node ID')
        local[row['id']] = row
    edges = {}
    for nid, row in local.items():
        kind = row.get('kind')
        beat_meta = next((b for b in event.get('beats', []) if b['id'] == row.get('beat')), {})
        node = dict(base, id=nid, kind=kind, beat=row.get('beat'), scene=row['scene'],
                    activeCastIDs=beat_meta.get('activeCastIDs', base['activeCastIDs']),
                    pose=row.get('pose', 'neutral'))
        require(node['scene'] in raw['scenes'] and node['pose'] in ('neutral', 'smile'), 'Invalid node presentation')
        if row.get('classScene'): node['classScene'] = True
        if kind == 'dialogue':
            require({'id', 'kind', 'beat', 'scene', 'speaker', 'textKey', 'text', 'next'} <= set(row) <= V5_DIALOGUE_FIELDS, 'Invalid dialogue node fields')
            require(row['speaker'] in raw['speakers'] and isinstance(row['text'], str) and row['text'], 'Invalid dialogue')
            node.update({k: copy.deepcopy(row[k]) for k in ('speaker', 'text', 'textKey', 'next', 'condition', 'reactionOf', 'emotionTag', 'variants') if k in row})
            edges[nid] = [row['next']]
        elif kind == 'choice':
            require({'id', 'kind', 'beat', 'scene', 'promptKey', 'prompt', 'options'} <= set(row) <= {'id', 'kind', 'beat', 'scene', 'promptKey', 'prompt', 'options', 'classScene'}, 'Invalid choice node fields')
            require(isinstance(row['options'], list) and len(row['options']) >= 2, 'Choice requires alternatives')
            options = []
            for option in row['options']:
                require(isinstance(option, dict) and {'id', 'textKey', 'text', 'next', 'requires', 'effects'} <= set(option) <= {'id', 'textKey', 'text', 'next', 'requires', 'effects', 'displayOrder', 'emotionShift'}, 'Invalid choice option fields')
                require(option['id'] not in choice_ids and option['id'] not in local, 'Duplicate choice ID')
                choice_ids.add(option['id'])
                require(isinstance(option['effects'], list), 'Effects must be list')
                for effect in option['effects']: _effect_valid(effect, catalog, event)
                options.append(copy.deepcopy(option))
            require(any(o['requires'] is None for o in options), 'Choice requires an unconditional fallback')
            options.sort(key=lambda o: (o.get('displayOrder', 0), o['id']))
            node.update(prompt=row['prompt'], promptKey=row['promptKey'], options=options)
            edges[nid] = [o['next'] for o in options]
        elif kind == 'branch':
            require(set(row) <= {'id', 'kind', 'beat', 'scene', 'cases', 'otherwise'} and isinstance(row.get('cases'), list) and row['cases'], 'Invalid branch')
            priorities = [c.get('priority') for c in row['cases']]
            require(all(isinstance(c, dict) and set(c) == {'priority', 'when', 'next'} and c['when'] is not None for c in row['cases']) and len(set(priorities)) == len(priorities), 'Invalid branch case')
            node.update(cases=sorted(copy.deepcopy(row['cases']), key=lambda c: c['priority']), otherwise=row['otherwise'])
            edges[nid] = [c['next'] for c in row['cases']] + [row['otherwise']]
        else:
            require(kind == 'complete' and set(row) <= {'id', 'kind', 'beat', 'scene'}, 'Unknown node kind')
            edges[nid] = []
        add(node)
    require(event.get('start') in local, 'Unknown event start')
    require(all(t in local for targets in edges.values() for t in targets), 'Edge leaves its event')
    visiting, done = set(), set()
    def walk(nid):
        require(nid not in visiting, 'Event graph cycles are not supported')
        if nid in done: return
        visiting.add(nid)
        for target in edges[nid]: walk(target)
        visiting.remove(nid); done.add(nid)
    walk(event['start'])
    require(done == set(local), 'Unreachable graph node')
    require(any(r['kind'] == 'complete' for r in rows), 'Event needs a completion node')

def parse_variant_key(key):
    """{'stage': 40, 'given': 0} from 'stage=40|given=0'; {} from ''. RuleError on anything else (registry v1)."""
    require(isinstance(key, str), 'Variant key must be text')
    if key == '':
        return {}
    names = [name for name, _values in VARIANT_AXES]
    out, last = {}, -1
    for part in key.split('|'):
        name, sep, raw = part.partition('=')
        require(sep == '=' and name in names and names.index(name) > last, 'Invalid variant key: ' + key)
        last = names.index(name)
        require(raw.lstrip('-').isdigit() and str(int(raw)) == raw and int(raw) in dict(VARIANT_AXES)[name], 'Invalid variant key: ' + key)
        out[name] = int(raw)
    return out

def _validate_variants(node):
    """Keyed lines folded into a reaction line (design 9.2): text only, keys from the registry, no repeats."""
    require(node['kind'] == 'dialogue' and node.get('reactionOf') is not None, 'Variant lines belong to a reaction line')
    rows = node['variants']
    require(isinstance(rows, list) and rows, 'Invalid variant list')
    seen = set()
    for row in rows:
        require(isinstance(row, dict) and set(row) <= {'key', 'text', 'textKey'} and isinstance(row.get('text'), str) and row['text'], 'Invalid variant line')
        require(parse_variant_key(row.get('key')) and row['key'] not in seen, 'Variant key must be non-empty and unique')
        seen.add(row['key'])

def _validate_emotion_shift(option, catalog, event):
    """F149: the score rule's results for this option, per heroine (seed-exported, read only here)."""
    shift = option['emotionShift']
    require(isinstance(shift, dict), 'Invalid emotion shift table')
    deltas = catalog['rules'].get('affectionDeltas', [-5, 0, 5])
    for cid, cell in shift.items():
        require(cid in event.get('effectTargets', []) and isinstance(cell, dict) and set(cell) <= {'when', 'rows'} and isinstance(cell.get('rows'), list), 'Invalid emotion shift cell')
        if cell.get('when') is not None:
            _condition_valid(cell['when'], catalog, event)
        keys = set()
        for row in cell['rows']:
            require(isinstance(row, dict) and {'base', 'given'} <= set(row) <= {'from', 'base', 'given', 'emotion', 'minAffection'}, 'Invalid emotion shift row')
            require(row['base'] in deltas and row['given'] in deltas, 'Emotion shift outside affection deltas')
            require(all(row.get(k) is None or (isinstance(row[k], str) and row[k]) for k in ('from', 'emotion')), 'Invalid emotion name')
            floor = row.get('minAffection', 0)
            require(type(floor) is int and 0 <= floor <= 100, 'Invalid emotion shift floor')
            key = (row.get('from'), row['base'], floor)
            require(key not in keys, 'Duplicate emotion shift row')
            keys.add(key)

def _shift_row(cell, incoming, base, affection_before):
    """The exported rule result for (incoming emotion, base score): the row with the highest floor at or below the
    affection before the choice. None = the rule leaves both the score and the emotion as they are."""
    rows = [r for r in cell['rows'] if r.get('from') == incoming and r['base'] == base and r.get('minAffection', 0) <= affection_before]
    return max(rows, key=lambda r: r.get('minAffection', 0)) if rows else None

def _shifted_effects(state, catalog, event, option):
    """F149 emotion shift in the game, looked up, never recomputed: every `when` reads the pre-choice snapshot.

    Returns (effects to apply, {heroine: given}, {heroine: active emotion after the choice or None}). A heroine the
    option's table names is scored here: her base is the sum of her effects that apply, the table gives the score
    actually given and her active emotion after the choice. Everyone else keeps her effects and emotion."""
    effects = list(option.get('effects', []))
    shift = option.get('emotionShift') or {}
    occurrence = _live_occurrence(state)
    if not shift or occurrence is None:
        return effects, {}, {}
    given, emotions, replaced = {}, {}, set()
    for cid, cell in sorted(shift.items()):
        row = occurrence['track'].get(cid)
        if row is None or not evaluate(cell.get('when'), state, catalog):
            continue   # absent, or not the heroine this option reacts with (score focus @focus)
        base = sum(e['amount'] for e in effects if e['kind'] == 'affection' and e.get('gameCastID') == cid and evaluate(e.get('when'), state, catalog))
        hit = _shift_row(cell, row.get('emotion'), base, affection(state, cid))
        given[cid] = hit['given'] if hit else base
        emotions[cid] = hit.get('emotion') if hit else row.get('emotion')
        replaced.add(cid)
    out = [e for e in effects if not (e['kind'] == 'affection' and e.get('gameCastID') in replaced)]
    for cid in sorted(replaced):
        had = any(e['kind'] == 'affection' and e.get('gameCastID') == cid for e in effects)
        if given[cid] != 0 or had:
            out.append({'kind': 'affection', 'gameCastID': cid, 'amount': given[cid]})
    return out, given, emotions

def variant_for(state, catalog, node):
    """Read-only (design 9.2): the keyed line of a reaction line to show, or None for the base line.

    The state's key is read from the reaction record of the latest choice: stage = the stage before the choice
    (`before`), given = the score actually given (`given`, save 7; an older record has none). Among variants whose
    every axis matches, the one with the most axes wins, then registry order. Redraw, load and replay read the same
    record, so they show the same line (display is not a reward)."""
    variants = node.get('variants') if node else None
    ref = node.get('reactionOf') if node else None
    if not variants or not ref:
        return None
    reaction = (_live_occurrence(state) or {}).get('reaction') if state else None
    if not reaction or reaction.get('option') != ref['option']:
        return None
    cid = ref['gameCastID']
    values = {}
    if cid in reaction.get('before', {}):
        values['stage'] = stage_of(reaction['before'][cid])
    if cid in reaction.get('given', {}):
        values['given'] = reaction['given'][cid]
    names = [name for name, _values in VARIANT_AXES]
    best = None
    for row in variants:
        axes = parse_variant_key(row['key'])
        if all(values.get(name) == value for name, value in axes.items()):
            rank = (-len(axes), [names.index(name) for name in axes])
            if best is None or rank < best[0]:
                best = (rank, row)
    return best[1] if best else None

def line_view(state, catalog, node):
    """The dialogue node as shown now: a chosen variant's text and text key over the base line (speech tier after)."""
    row = variant_for(state, catalog, node)
    if row is None:
        return node
    view = dict(node, text=row['text'])
    if row.get('textKey'):
        view['textKey'] = row['textKey']
    view['variantKey'] = row['key']
    return view

def is_graph_event(event, catalog):
    return 'graphBinding' in event or catalog['raw'].get('format') == 5

def compile_catalog(raw):
    raw = copy.deepcopy(raw)
    versions = raw.get('versions')
    require(isinstance(versions, dict) and all(isinstance(versions.get(k), str) and versions[k] for k in LABEL_KEYS), 'Missing catalog version labels')
    catalog = {'raw': raw, 'rules': raw['rules']}
    for name, key, source in [('casts','gameCastID','casts'),('routes','routeID','routes'),('events','id','events'),
        ('endings','endingID','endings'),('calendar','id','calendarEntries'),('boundaries','id','boundaries')]:
        catalog[name] = _index(raw[source], key)
    try:
        prints = save_contract.fingerprints(raw)
    except save_contract.ContractError as error:
        raise RuleError(str(error))
    catalog['structureFingerprint'] = prints['structure']
    catalog['textFingerprint'] = prints['text']
    # Schema-4 saves stored this whole-input hash; kept only to recognise them.
    catalog['legacyContractFingerprint'] = save_contract.legacy_fingerprint(raw)
    catalog['labels'] = {k: versions[k] for k in LABEL_KEYS}
    import name_tokens
    cast_ids = {row.get('gameCastID') for row in raw['casts']}
    name_kinds = {row.get('gameCastID'): set((row.get('names') or {}).keys()) for row in raw['casts']}
    for row in raw['casts']:
        for problem in name_tokens.name_problems(row.get('name')): raise RuleError(problem)
        if 'speechTiers' in row: _validate_speech_tiers(row, raw)
    def _check_text(path, value):
        if isinstance(value, str) and ('{' in value or '}' in value) and save_contract.classify(path) == save_contract.TEXT:
            for problem in name_tokens.problems(value, cast_ids, name_kinds): raise RuleError(problem)
    save_contract._walk(raw, '', False, _check_text)
    catalog['calendarOrder'] = [row['id'] for row in sorted(raw['calendarEntries'], key=lambda x: x['date'])]
    members = _index(raw['members'], 'canonicalMemberID')
    require(bool(catalog['casts']) and bool(catalog['calendar']), 'Empty runtime catalog')
    rules = catalog['rules']
    _validate_flow_rules(raw, rules)
    require(type(rules.get('candidateThreshold')) is int and 0 <= rules['candidateThreshold'] <= 100, 'Invalid threshold')
    require(rules.get('candidateComparison') in ('gte','gt'), 'Invalid comparison')
    require(type(rules.get('activityBudget')) is int and rules['activityBudget'] > 0, 'Invalid budget')
    require(rules.get('affectionDeltas') == [-5,0,5], 'Unsupported affection policy')
    require(rules.get('bondDeltas') == [-10,-5,0,5,10], 'Unsupported bond policy')
    for cast in catalog['casts'].values():
        require(cast['canonicalMemberID'] in members, 'Unknown canonical member')
        require(cast.get('assignmentStatus') == 'pilot_provisional', 'Annual casting must remain provisional')
        require(cast['speakerID'] in raw['speakers'] and raw['speakers'][cast['speakerID']]['actorID'] == cast['actorID'], 'Cast speaker mapping mismatch')
    require(len({x['actorID'] for x in catalog['casts'].values()}) == len(catalog['casts']), 'Actor IDs must be cast-owned')
    manifest = raw['manifest']
    require(set(manifest['enabledRoutes']) == set(catalog['routes']), 'Enabled route registry mismatch')
    require(set(manifest['enabledEvents']) == set(catalog['events']), 'Enabled event registry mismatch')
    require(len(manifest['enabledEvents']) == len(set(manifest['enabledEvents'])), 'Duplicate enabled event')
    require(manifest['officialEndingsComplete'] == 0 and raw['scope'] == 'phase3.one-route.annual-development', 'False completion scope')
    require(manifest.get('productionActivated') is False and manifest.get('developmentRuntimeEnabled') is True, 'Production activation is blocked')
    require(rules.get('endingPolicy') in ('comparison-B-development-only','approved-narrow-B'), 'Unsupported ending policy')
    decisions={manifest.get('productionRuleApproval',{}).get(key) for key in ('mbtiAxis','candidateComparison','newSaeyanEndingPolicy')}
    require(decisions in ({'pending'},{'approved'}), 'Rule decisions must be explicitly pending or scoped approved')
    if decisions=={'approved'}:
        from narrative_rules import validate_approved_rules
        validate_approved_rules(raw.get('approvedRules'),require)
        require(rules['candidateThreshold']==80 and rules['candidateComparison']=='gte' and rules['endingPolicy']=='approved-narrow-B','Approved runtime rules differ from decision')
    require(set(rules.get('identityRequiredClues',[])) <= set(raw['clues']) and rules.get('identityRequiredClues'), 'Missing identity clue contract')
    require(set(rules.get('identityPrerequisiteFlags',[])) <= set(raw['worldFlags']), 'Invalid identity prerequisite')
    require(manifest['initialStateProfile'] in raw['initialProfiles'], 'InitialAffectionUnresolved')
    for profile in raw['initialProfiles'].values():
        require(profile.get('developmentOnly') is True, 'Only named development initial profiles are available')
        require(set(profile['affection']) == set(catalog['casts']), 'InitialAffectionUnresolved')
        require(all(type(x) is int and 0 <= x <= 100 for x in profile['affection'].values()), 'Invalid initial affection')
        require(type(profile['bond']) is int and 0 <= profile['bond'] <= 100, 'Invalid initial bond')
    dates = [datetime.date.fromisoformat(catalog['calendar'][i]['date']) for i in catalog['calendarOrder']]
    require(len(dates) == len(set(dates)), 'Duplicate calendar date')
    route_casts = []
    for rid, route in catalog['routes'].items():
        require(route['gameCastID'] in catalog['casts'], 'Unknown route cast')
        route_casts.append(route['gameCastID'])
        require(route.get('entryEventID') != route.get('finaleEventID'), 'Route entry and finale must be distinct')
        require(route.get('runtimeEnabled') is True and route.get('contentStatus') == 'authored-annual-development', 'Unready route')
        milestones=route.get('milestones',{}); order=route.get('milestoneOrder',[])
        require(isinstance(milestones,dict) and set(milestones)==set(order) and len(order)==len(set(order)) and len(order)>=2, 'Invalid milestone map')
        require(order[0]=='entry' and order[-1]=='finale' and milestones.get('entry')==route['entryEventID'] and milestones.get('finale')==route['finaleEventID'], 'Milestone endpoints mismatch')
        require(len(set(milestones.values()))==len(milestones), 'Duplicate milestone event')
        for event_id in milestones.values():
            event = catalog['events'].get(event_id)
            require(event is not None and event.get('gameCastID') == route['gameCastID'] and event.get('type') == 'mandatory', 'Missing or mismatched mandatory route entry')
        require(set(route['endings']) == {'happy','hidden','bad'}, 'Missing test endings')
        for kind, ending_id in route['endings'].items():
            ending = catalog['endings'].get(ending_id)
            require(ending is not None and ending['routeID'] == rid and ending['gameCastID'] == route['gameCastID'] and ending['kind'] == kind, 'Ending mapping mismatch')
    require(len(route_casts) == len(set(route_casts)), 'Each active route owns one game cast')
    quick_endings = [e for e in catalog['endings'].values() if e['kind'] == 'quick']
    quick_rule = rules.get('quickEnding')
    require((quick_rule is not None) == bool(quick_endings), 'Quick ending rule mismatch')
    if quick_endings:
        require(isinstance(quick_rule, dict) and set(quick_rule) == {'minAffection'} and
                type(quick_rule['minAffection']) is int and 0 <= quick_rule['minAffection'] <= 100,
                'Invalid quick ending rule')
    quick_casts = set()
    for ending in catalog['endings'].values():
        require(ending.get('official') is False and ending.get('contentScope') == 'annual-development-only', 'Unready official ending')
        event = catalog['events'].get(ending['eventID'])
        require(event is not None and event['type'] == 'ending' and event['gameCastID'] == ending['gameCastID'], 'Ending event mismatch')
        require(ending['routeID'] is None or ending['routeID'] in catalog['routes'], 'Unknown ending route')
        if ending['kind'] == 'quick':
            cid = ending['gameCastID']
            require(ending['routeID'] is None and cid in catalog['casts'] and cid not in route_casts,
                    'Invalid quick ending cast or route')
            require(cid not in quick_casts, 'Duplicate quick ending cast')
            quick_casts.add(cid)
        require(event.get('availability') == {'resolvedEndingID':ending['endingID']}, 'Ending availability mapping mismatch')
        if event.get('reasonVariants'):
            require(set(event.get('reasonVariantLines',{}))==set(event['reasonVariants']), 'Ending reason variant mapping mismatch')
    require(rules.get('commonCloseEndingID') in catalog['endings'] and catalog['endings'][rules['commonCloseEndingID']]['routeID'] is None, 'Missing common annual close')
    milestone_keys=set(next(iter(catalog['routes'].values()))['milestones'])
    require(all(set(r['milestones'])==milestone_keys for r in catalog['routes'].values()), 'Routes must supply identical milestone slots')
    for entry in catalog['calendar'].values():
        require(type(entry.get('activityBudget')) is int and 0<=entry['activityBudget']<=rules['activityBudget'] and entry['allowActivities']==(entry['activityBudget']>0), 'Invalid daily activity budget')
        require(entry['scene'] in raw['scenes'] and type(entry['allowActivities']) is bool, 'Invalid calendar presentation')
        require(isinstance(entry['mandatoryEvents'],list) and entry['mandatoryEvents'], 'Empty mandatory calendar entry')
        for event_id in entry['mandatoryEvents']:
            require(event_id in {'@selected.'+k for k in milestone_keys} or event_id in catalog['events'], 'Unknown mandatory event')
    require(catalog['calendar'][catalog['calendarOrder'][-1]]['activityBudget']==0, 'Final date must have zero activity budget')
    for boundary in catalog['boundaries'].values():
        require(boundary['afterEventID'] in catalog['events'], 'Unknown boundary event')
        require(boundary['kind'] in ('route','ending'), 'Unknown boundary kind')
        if boundary['kind'] == 'route':
            require(set(boundary['eligibleRouteIDs']) == set(catalog['routes']), 'Candidate route set mismatch')
        else:
            require(boundary['routeID'] in catalog['routes'] and catalog['routes'][boundary['routeID']]['finaleEventID'] == boundary['afterEventID'], 'Finale boundary mismatch')
    require(len({b['afterEventID'] for b in catalog['boundaries'].values()}) == len(catalog['boundaries']), 'Ambiguous post-event boundary')
    scheduled = [eid for entry_id in catalog['calendarOrder'] for eid in catalog['calendar'][entry_id]['mandatoryEvents']]
    require(len(scheduled) == len(set(scheduled)), 'Duplicate mandatory event placement')
    require(scheduled.count('@selected.entry') == 1 and scheduled.count('@selected.finale') == 1, 'Selected-route schedule missing')
    require(scheduled[-1] == '@selected.finale' and scheduled.index('@selected.entry') < scheduled.index('@selected.finale'), 'Final calendar must finish selected route')
    for route in catalog['routes'].values():
        placeholders=['@selected.'+k for k in route['milestoneOrder']]
        require(all(scheduled.count(p)==1 for p in placeholders), 'Missing or duplicate selected milestone')
        require([scheduled.index(p) for p in placeholders]==sorted(scheduled.index(p) for p in placeholders), 'Milestone schedule reversed')
    route_owned = {eid for r in catalog['routes'].values() for eid in r['milestones'].values()}
    require(not (route_owned & set(scheduled)), 'Route-owned mandatory events require selected placeholders')
    for eid in scheduled:
        if not eid.startswith('@selected.'):
            require(catalog['events'][eid]['type'] == 'mandatory', 'Non-mandatory event scheduled as mandatory')
    route_boundaries = [b for b in catalog['boundaries'].values() if b['kind'] == 'route']
    require(len(route_boundaries) == 1, 'Exactly one route boundary required')
    gate_event = route_boundaries[0]['afterEventID']
    require(gate_event in scheduled and scheduled.index(gate_event) < scheduled.index('@selected.entry'), 'Route boundary must precede selected events')
    require(catalog['events'][gate_event]['gameCastID'] is None, 'Route boundary requires a common event')
    for rid, route in catalog['routes'].items():
        matches = [b for b in catalog['boundaries'].values() if b['kind'] == 'ending' and b['routeID'] == rid]
        require(len(matches) == 1, 'Missing route finale boundary')
    scheduled_events = {e for e in scheduled if not e.startswith('@selected.')}
    scheduled_events.update(route_owned)
    for entry in catalog['calendar'].values():
        for key in entry['mandatoryEvents']:
            ids=[r['milestones'][key.split('.',1)[1]] for r in catalog['routes'].values()] if key.startswith('@selected.') else [key]
            for eid in ids:
                av=catalog['events'][eid].get('availability',{})
                require(av.get('notBefore')<=entry['date']<=av.get('notAfter'), 'Mandatory event outside date window')
    require(scheduled_events == {e['id'] for e in catalog['events'].values() if e['type'] == 'mandatory'}, 'Orphan or incorrectly scheduled mandatory event')
    fmt5 = raw.get('format') == 5
    if fmt5:
        profiles = raw.get('narrativeProfiles', {})
        require(isinstance(profiles, dict) and all(isinstance(v, dict) and set(v) == {'parameters'} for v in profiles.values()), 'Invalid narrativeProfiles')
        catalog['narrativeProfiles'] = copy.deepcopy(profiles)
    nodes, choice_ids = {}, set()
    def add(node):
        require(node['id'] not in nodes, 'Duplicate node ID')
        nodes[node['id']] = node
    for event_id, event in catalog['events'].items():
        require(event.get('scene') in raw['scenes'], 'Unknown scene')
        require(event.get('gameCastID') is None or event['gameCastID'] in catalog['casts'], 'Unknown event cast')
        require(event.get('type') in ('mandatory','activity','ending','farewell'), 'Unready event')
        require(event.get('repeatPolicy') in ('once-per-run','mandatory-once'), 'Unsupported repeat policy')
        require(set(event.get('effectTargets',[])) <= set(catalog['casts']), 'Unknown binding')
        # Guest heroines (co-present in another heroine's event) are allowed as effect
        # targets only when they are on stage: effectTargets <= owner + activeCastIDs.
        require(event.get('gameCastID') is None or set(event['effectTargets']) <= {event['gameCastID']} | set(event.get('activeCastIDs', [])), 'Cross-cast authored binding')
        require(set(event.get('activeCastIDs',[])) <= set(catalog['casts']), 'Unknown stage actor')
        require(fmt5 or (isinstance(event.get('lines'),list) and (event['lines'] or event.get('beatChain'))), 'Unwritten event')
        if event['type'] == 'activity':
            require(type(event['activity']['cost']) is int and 0 < event['activity']['cost'] <= rules['activityBudget'], 'Unsupported activity cost')
            require(type(event['activity'].get('requiresIntroduction')) is bool, 'Invalid introduction prerequisite')
            require(not event['activity']['requiresIntroduction'] or event['gameCastID'] in catalog['casts'], 'Introduced activity must bind a cast')
        if event['type'] not in ('ending','farewell'):
            av=event.get('availability',{})
            require(set(av)<= {'notBefore','notAfter','requiresIntroduction','prerequisiteEventIDs','requiresSelectedRouteID','requiresWorldFlag','requires'}, 'Unsupported availability field')
            if 'requires' in av:
                # P6: general opening condition. Never on calendar-mandatory events,
                # which must always be enterable or the calendar would stall.
                require(event['type']!='mandatory', 'Mandatory events cannot have an opening condition')
                _condition_valid(av['requires'], catalog, None)
            for k in ('notBefore','notAfter'):
                require(av.get(k) in {e['date'] for e in catalog['calendar'].values()}, 'Unknown availability date')
            require(av['notBefore']<=av['notAfter'], 'Reversed availability window')
            require(type(av.get('requiresIntroduction')) is bool and (not av['requiresIntroduction'] or event['gameCastID'] in catalog['casts']), 'Invalid introduced availability')
            require(isinstance(av.get('prerequisiteEventIDs'),list) and len(av['prerequisiteEventIDs'])==len(set(av['prerequisiteEventIDs'])) and set(av['prerequisiteEventIDs'])<=set(catalog['events']) and event_id not in av['prerequisiteEventIDs'], 'Invalid prerequisites')
            require(av.get('requiresSelectedRouteID') is None or av['requiresSelectedRouteID'] in catalog['routes'], 'Unknown prerequisite route')
            require(av.get('requiresWorldFlag') is None or av['requiresWorldFlag'] in raw['worldFlags'], 'Unknown prerequisite flag')
            if event['type']=='activity':
                require(event['activity']==dict({k:v for k,v in av.items() if k!='requires'},cost=event['activityCost']), 'Activity adapter differs from authored availability')
        require(event.get('stageBinding') in (None,'selectedGameCastID'), 'Unsupported actor binding')
        if event.get('stageBinding'):
            require(event['gameCastID'] is None and not event['effectTargets'] and not event['activeCastIDs'], 'Selected stage binding cannot mutate relationships')
        base = {'eventID':event_id, 'scene':event['scene'], 'activeCastIDs':event.get('activeCastIDs',[]), 'pose':'neutral','stageBinding':event.get('stageBinding')}
        if fmt5:
            _install_v5_event(event, catalog, raw, add, choice_ids, base)
        else:
            end_id = event_id + '.complete'
            final_beat = event.get('beatChain', [])[-1:] 
            complete_base = dict(base, beat=final_beat[0]['id'], scene=final_beat[0]['scene'],
                activeCastIDs=final_beat[0].get('activeCastIDs', base['activeCastIDs'])) if final_beat else base
            add(dict(complete_base, id=end_id, kind='complete'))
            def chain(lines, tail, node_base=base):
                for line in reversed(lines):
                    require(not ({'kind','eventID','next'} & set(line)), 'Dialogue cannot override compiler-owned structure')
                    require(line.get('speaker') in raw['speakers'] and isinstance(line.get('text'),str) and line['text'], 'Invalid dialogue')
                    node = dict(node_base, **line); node.update(kind='dialogue', next=tail)
                    require(node['scene'] in raw['scenes'] and set(node['activeCastIDs']) <= set(catalog['casts']), 'Invalid line presentation')
                    require(node['pose'] in ('neutral','smile'), 'Unknown pose')
                    add(node); tail = node['id']
                return tail
            tail = chain(event.get('after',[]), end_id)
            def install_choice(source, tail, node_base):
                choice = copy.deepcopy(source)
                require(isinstance(choice.get('prompt'),str) and choice['prompt'] and len(choice.get('options',[])) >= 2, 'Choice missing alternatives')
                for option in choice['options']:
                    require(option['id'] not in choice_ids and option['id'] not in nodes, 'Duplicate choice ID')
                    choice_ids.add(option['id'])
                    require(isinstance(option.get('text'),str) and bool(option['text']), 'Empty choice text')
                    option['next'] = chain(option.get('response',[]), tail, node_base)
                    for effect in option.get('effects',[]): _effect_valid(effect,catalog,event)
                choice.update(dict(node_base,kind='choice'))
                choice['options'].sort(key=lambda x:(x.get('displayOrder',0),x['id']))
                add(choice)
                return choice['id']
            if event.get('beatChain'):
                for beat in reversed(event['beatChain']):
                    require(beat.get('scene') in raw['scenes'], 'Unknown beat scene')
                    beat_base = dict(base, beat=beat['id'], scene=beat['scene'],
                                     activeCastIDs=beat.get('activeCastIDs', base['activeCastIDs']))
                    tail = chain(beat.get('after', []), tail, beat_base)
                    if beat.get('choice'):
                        tail = install_choice(beat['choice'], tail, beat_base)
                    tail = chain(beat.get('lines', []), tail, beat_base)
            elif event.get('choice'):
                tail = install_choice(event['choice'], tail, base)
            event['start'] = chain(event['lines'],tail)
            for reason,lines in reversed(list(event.get('reasonVariantLines',{}).items())):
                require(event['type']=='ending' and reason in EARLY_CLOSE_REASONS, 'Invalid ending variant')
                guarded=[]
                for line in lines:
                    require('condition' not in line, 'Reason variant already has condition')
                    guarded.append(dict(line,condition={'kind':'endingReason','value':reason}))
                event['start']=chain(guarded,event['start'])
        for effect in event.get('onComplete',[]): _effect_valid(effect,catalog,event)
        for effect in event.get('onEnter',[]): _effect_valid(effect,catalog,event)
        _validate_flow_event(event, catalog)
    farewells = raw.get('farewellEvents', {})
    require(isinstance(farewells, dict), 'Invalid farewell registry')
    for cid, eid in farewells.items():
        require(cid in catalog['casts'] and eid in catalog['events'] and catalog['events'][eid]['type']=='farewell' and catalog['events'][eid]['gameCastID']==cid, 'Invalid farewell event mapping')
    require(sorted(farewells.values())==sorted(e for e,v in catalog['events'].items() if v['type']=='farewell'), 'Every farewell event needs exactly one heroine')
    require(not farewells or isinstance(rules.get('dropout'), dict), 'Farewell events require rules.dropout')
    catalog.update(nodes=nodes, choiceIDs=choice_ids)
    for when, owner in catalog.pop('_deferredWhen', []):
        _condition_valid(when, catalog, owner)
    for event in catalog['events'].values():
        for beat in event.get('beats', event.get('beatChain', [])) or []:
            if 'showWhen' in beat:
                _condition_valid(beat['showWhen'], catalog, event)   # score-focus beat skip (PR #50)
    from narrative_graph import install as install_event_graphs
    install_event_graphs(catalog, require, _effect_valid)
    require(not (catalog['choiceIDs'] & set(nodes)), 'Choice and node identity collision')
    reaction_nodes = {}
    for node in nodes.values():
        event = catalog['events'][node['eventID']]
        _condition_valid(node.get('condition'),catalog,event)
        if node.get('textVariants') is not None:
            cid = _speaker_cast(node, catalog)
            require(node['kind'] == 'dialogue' and isinstance(node['textVariants'], dict) and set(node['textVariants']) <= set(VARIANT_TIERS)
                    and cid is not None and 'speechTiers' in catalog['casts'][cid], 'Speech variants need a heroine speaker with speechTiers')
        if node.get('reactionOf') is not None:
            ref = node['reactionOf']
            require(node['kind'] == 'dialogue' and isinstance(ref, dict) and set(ref) == {'option', 'gameCastID'}, 'Invalid reaction line')
            owned = {o['id'] for n in nodes.values() if n['eventID'] == node['eventID'] for o in n.get('options', [])}
            require(ref['option'] in owned and ref['gameCastID'] in event['effectTargets'], 'Reaction line must name an option of its event and an effect target')
            require(isinstance(rules.get('reactionSpeakers'), int), 'Reaction lines need rules.reactionSpeakers')
            require((ref['option'], ref['gameCastID']) not in reaction_nodes, 'One reaction line per option and heroine')
            reaction_nodes[(ref['option'], ref['gameCastID'])] = node['id']
        if node.get('variants') is not None:
            _validate_variants(node)
        if node['kind'] == 'choice':
            for option in node['options']:
                _condition_valid(option.get('requires'),catalog,event)
                if option.get('emotionShift') is not None:
                    _validate_emotion_shift(option, catalog, event)
        elif node['kind'] == 'branch':
            for case in node['cases']: _condition_valid(case['when'],catalog,event)
    from narrative_slice import validate_definition
    validate_definition(catalog,require)
    from narrative_flow import validate_catalog as validate_flow
    validate_flow(catalog,require)
    # EV35 index: option -> heroines with a reaction line; (option, heroine) -> node.
    catalog['reactionCasts'] = {}
    for (option_id, cid), nid in sorted(reaction_nodes.items()):
        catalog['reactionCasts'].setdefault(option_id, []).append(cid)
    catalog['reactionNodes'] = {option_id + '|' + cid: nid for (option_id, cid), nid in reaction_nodes.items()}
    catalog['inventory'] = save_contract.inventory(catalog)
    # Display index: current option rows by ID (history and replay show current text).
    catalog['optionsByID'] = {o['id']: o for n in catalog['nodes'].values() for o in n.get('options', [])}
    return catalog

def affection(state, game_cast_id):
    require(game_cast_id in state['relationships'], 'Unknown relationship')
    return state['relationships'][game_cast_id]['affection']

def casanova_eye(state, catalog, game_cast_id):
    require(game_cast_id in catalog['casts'], 'Unknown gameCastID')
    require(game_cast_id in state['relationships'], 'Unknown relationship')
    if state['flags'].get('naingi_introduced') is not True:
        return {'gameCastID': game_cast_id, 'visible': False, 'lockReason': 'eye_not_granted',
                'affection': None, 'affectionStage': None, 'mbti': None}
    if state['relationships'][game_cast_id]['flags'].get('introduced') is not True:
        return {'gameCastID': game_cast_id, 'visible': False, 'lockReason': 'not_introduced',
                'affection': None, 'affectionStage': None, 'mbti': None}
    value = affection(state, game_cast_id)
    return {'gameCastID': game_cast_id, 'visible': True, 'lockReason': None,
            'affection': int(value), 'affectionStage': stage_of(value),
            'mbti': catalog['casts'][game_cast_id].get('roleMBTI') or None}

def evaluate(condition, state, catalog):
    if condition is None: return True
    kind = condition['kind']
    if kind == 'all': return all(evaluate(c,state,catalog) for c in condition['conditions'])
    if kind == 'any': return any(evaluate(c,state,catalog) for c in condition['conditions'])
    if kind == 'not': return not evaluate(condition['condition'],state,catalog)
    if kind == 'flag':
        flags = state['relationships'][condition['gameCastID']]['flags'] if condition['scope'] == 'relationship' else state['flags']
        return flags.get(condition['id'],False) == condition.get('value',True)
    if kind == 'clue': return (condition['id'] in state['mystery']['clues']) == condition.get('value',True)
    if kind == 'completedEvent': return (condition['id'] in state['completedEvents']) == condition.get('value',True)
    if kind == 'choiceMade': return (condition['id'] in state['choicesMade']) == condition.get('value',True)
    if kind == 'affectionAtLeast': return affection(state,condition['gameCastID']) >= condition['value']
    if kind == 'bondAtLeast': return state['buddy']['bond'] >= condition['value']
    if kind == 'endingReason': return (state.get('ending') or {}).get('reason')==condition['value']
    if kind == 'personality':
        return catalog['narrativeProfiles'][condition['characterConfigID']]['parameters'][condition['parameter']] == condition['value']
    if kind == 'routeLocked': return bool(state['route']['chosenRouteID']) == condition.get('value',True)
    if kind == 'eventOutcome':
        row = (_live_occurrence(state) or {}).get('track', {}).get(condition['gameCastID'])
        return outcome_for(row['deltaSum'] if row else 0, catalog) == condition['outcome']
    raise RuleError('Unknown condition')

def outcome_for(delta_sum, catalog):
    rule = catalog['rules']['eventOutcome']
    return 'good' if delta_sum >= rule['goodMinSum'] else 'bad' if delta_sum <= rule['badMaxSum'] else 'same'

def _live_occurrence(state):
    # Tolerates minimal probe states (shell_frame score check has no cursor).
    oid = (state.get('cursor') or {}).get('occurrenceID')
    occurrence = (state.get('occurrences') or {}).get(oid) if oid else None
    return occurrence if occurrence is not None and not occurrence['completed'] else None

def token(state):
    c = state['cursor']
    return '|'.join((state['runID'],str(state['revision']),state['mode'],c.get('occurrenceID') or '-',c.get('nodeID') or '-',state.get('pendingBoundaryID') or '-',state['route']['chosenRouteID'] or '-',state['historyDigest'],state['initialStateProfile'],state['candidateComparison']))

def new_run(catalog, name, run_id, mbti='ENTJ', profile_id=None, comparison=None):
    require(isinstance(name,str) and 1 <= len(name.strip()) <= 12 and not any(c in name for c in '{}[]\n\r'), 'Invalid player name')
    require(isinstance(run_id,str) and bool(run_id) and '|' not in run_id, 'Invalid run ID')
    require(mbti in catalog['raw']['mbtiTypes'], 'Unknown MBTI')
    if catalog['raw'].get('approvedRules') and profile_id in (None,'approved.mbti'):
        profile_id='approved.mbti.'+mbti
    profile_id = profile_id or catalog['raw']['manifest']['initialStateProfile']
    comparison = comparison or catalog['rules']['candidateComparison']
    require(profile_id in catalog['raw']['initialProfiles'] and comparison in ('gt','gte'), 'Unknown QA profile')
    profile = catalog['raw']['initialProfiles'][profile_id]
    state = dict(catalog['labels'], schemaVersion=SAVE_SCHEMA_VERSION, runID=run_id, revision=0, player={'name':name.strip(),'mbti':mbti},
        candidateComparison=comparison, initialStateProfile=profile_id, contentScope=catalog['raw']['scope'],
        structureFingerprint=catalog['structureFingerprint'], textFingerprint=catalog['textFingerprint'],
        castIdentity=save_contract.cast_identity(catalog),
        relationships={cid:{'affection':profile['affection'][cid],'flags':{}} for cid in catalog['casts']},
        buddy={'bond':profile['bond']}, mystery={'clues':[]}, flags={},
        calendar={'entryID':catalog['calendarOrder'][0],'activitySpent':0,'completedOccurrencesToday':[], 'mandatoryIndex':0},
        route={'chosenRouteID':None,'chosenGameCastID':None,'lockBoundaryID':None,'lockedAtRevision':None},
        cursor={'eventID':None,'nodeID':None,'occurrenceID':None,'gameCastID':None,'returnPoint':None},
        completedEvents=[], completedOccurrences=[], occurrences={}, pendingBoundaryID=None, processedBoundaryIDs=[],
        ending=None, endingSeen=False, mode='calendar', receipts={}, transcript=[], lastChanges=[], choicesMade=[],
        receiptBase={'revision':0,'digest':hashlib.sha256(run_id.encode('utf-8')).hexdigest()},
        historyDigest=hashlib.sha256(run_id.encode('utf-8')).hexdigest())
    state['token']=token(state); validate_state(state,catalog); return state

def current_node(state, catalog):
    node=catalog['nodes'].get(state['cursor']['nodeID'])
    if node and node.get('stageBinding')=='selectedGameCastID':
        cid=state['route']['chosenGameCastID']; require(cid in catalog['casts'], 'Selected stage actor required')
        return dict(node, activeCastIDs=[cid])
    by_choice = beat_meta(catalog, node, 'activeCastByChoice') if node and node.get('beat') else None
    if by_choice:
        # A beat whose cast depends on an earlier choice (`@focus`, e.g. "the heroine you walked with"):
        # the exported rows map a chosen option ID to the casts on stage (read-only view, data-driven).
        chosen = set(state['choicesMade'])
        node = dict(node, activeCastIDs=next((list(row['castIDs']) for row in by_choice if row['optionID'] in chosen), []))
    if node and catalog['events'][node['eventID']].get('presence'):
        # P4: draw only the heroines who appeared (read-only view).
        return dict(node, activeCastIDs=[c for c in node.get('activeCastIDs', []) if state['relationships'][c]['flags'].get('present')])
    return node


def beat_meta(catalog, node, field):
    """Read display metadata from the current beat, then the event fallback."""
    if not node:
        return None
    event = catalog['events'].get(node['eventID']) or {}
    beat_id = node.get('beat')
    for beat in event.get('beats', event.get('beatChain', [])):
        if beat.get('id') == beat_id and field in beat:
            return beat[field]
    return event.get(field)


def beat_marker(node):
    """Stable saved marker for event audio and once-per-beat cut-ins."""
    if not node:
        return None
    return node['eventID'] + ('/' + node['beat'] if node.get('beat') and
                              not node['beat'].startswith('b0') else '')

def activity_budget(state,catalog):
    return catalog['calendar'][state['calendar']['entryID']]['activityBudget']

def event_available(event,state,catalog):
    spec=catalog['raw'].get('developmentSlice')
    if spec is not None and event['id'] not in spec['eventIDs']: return False
    av=event.get('availability',{})
    if event['type']=='ending': return (state.get('ending') or {}).get('endingID')==av.get('resolvedEndingID')
    if event['type']=='farewell': return True  # entered only by the completion rule

    date=date_for(state,catalog)
    if not av['notBefore']<=date<=av['notAfter']: return False
    if not set(av['prerequisiteEventIDs'])<=set(state['completedEvents']): return False
    if av.get('requiresWorldFlag') and not state['flags'].get(av['requiresWorldFlag']): return False
    if av.get('requiresSelectedRouteID') and state['route']['chosenRouteID']!=av['requiresSelectedRouteID']: return False
    if av.get('requiresIntroduction') and not state['relationships'][event['gameCastID']]['flags'].get('introduced'): return False
    if 'requires' in av and not evaluate(av['requires'],state,catalog): return False
    return True

def date_for(state,catalog):
    return catalog['calendar'][state['calendar']['entryID']]['date']

def command_for(state,kind='advance',item_id=None,**payload):
    result={'runID':state['runID'],'expectedRevision':state['revision'],'token':state['token'],'kind':kind,'itemID':item_id}
    result.update(payload); return result

def apply_effects(state,effects,catalog,event,snapshot):
    """Apply one effect list. Every `when` reads the same pre-list snapshot, so
    order inside the list never changes the result. Conflicting applied effects
    reject the whole command (nothing is committed)."""
    applied=[e for e in effects if evaluate(e.get('when'),snapshot,catalog)]
    affection_targets=[e['gameCastID'] for e in applied if e['kind']=='affection']
    require(len(affection_targets)==len(set(affection_targets)),'Conflicting affection effects in one list')
    require(sum(1 for e in applied if e['kind']=='bond')<=1,'Conflicting bond effects in one list')
    writes={}
    for e in applied:
        if e['kind']=='flag':
            key=(e['scope'],e.get('gameCastID'),e['id'])
            require(writes.get(key,e['value'])==e['value'],'Conflicting flag effects in one list')
            writes[key]=e['value']
    for effect in applied: apply_effect(state,effect,catalog,event)
    return applied

def apply_effect(state,effect,catalog,event):
    _effect_valid(effect,catalog,event)
    effect={k:v for k,v in effect.items() if k!='when'}
    kind=effect['kind']; change=copy.deepcopy(effect)
    if kind=='affection':
        rel=state['relationships'][effect['gameCastID']]; old=rel['affection']; rel['affection']=max(0,min(100,old+effect['amount'])); change['amount']=rel['affection']-old
        row=(_live_occurrence(state) or {}).get('track',{}).get(effect['gameCastID'])
        if row is not None and 'outcome' not in row:
            # P5: the event's score total counts the given amount, before 0/100 clamping (RC8).
            row['deltaSum']+=effect['amount']
    elif kind=='bond':
        old=state['buddy']['bond']; state['buddy']['bond']=max(0,min(100,old+effect['amount'])); change['amount']=state['buddy']['bond']-old
    elif kind=='flag':
        if effect['scope']=='world':
            if effect['id']=='identity_revealed' and effect['value']:
                require(set(catalog['rules']['identityRequiredClues']) <= set(state['mystery']['clues']) and all(state['flags'].get(f) for f in catalog['rules']['identityPrerequisiteFlags']), 'Identity requires clues and observed current interference')
            state['flags'][effect['id']]=effect['value']
        else: state['relationships'][effect['gameCastID']]['flags'][effect['id']]=effect['value']
    elif kind=='clue':
        if effect['id'] not in state['mystery']['clues']: state['mystery']['clues'].append(effect['id'])
    state['lastChanges'].append(change)

def settle(state,catalog):
    _settle(state,catalog)

def _beat_graph(catalog, event_id):
    """Per beat of one event: its entry node (first reached from the event start) and choice option IDs."""
    event=catalog['events'][event_id]; entry={}; options={}; seen=set(); queue=[event.get('start')]
    while queue:
        nid=queue.pop(0)
        node=catalog['nodes'].get(nid)
        if nid in seen or node is None or node.get('eventID')!=event_id: continue
        seen.add(nid); beat=node.get('beat')
        if beat and beat not in entry: entry[beat]=nid
        if node['kind']=='choice':
            options.setdefault(beat,set()).update(o['id'] for o in node['options']); queue.extend(o['next'] for o in node['options'])
        elif node['kind']=='branch': queue.extend([c['next'] for c in node['cases']]+[node['otherwise']])
        elif node.get('next'): queue.append(node['next'])
    return entry, options

def _skip_to(state,catalog,node):
    """Score focus (PR #50): a beat whose `showWhen` is false is skipped, entry to next beat, unless a
    choice of it was already made (an older save inside it keeps its beat). One condition, exported data."""
    beat_id=node.get('beat'); event=catalog['events'].get(node.get('eventID')) or {}
    beats=event.get('beats', event.get('beatChain', []))
    meta=next((b for b in beats if b.get('id')==beat_id), None) if beat_id else None
    if not meta or 'showWhen' not in meta or evaluate(meta['showWhen'],state,catalog): return None
    entry, options=_beat_graph(catalog, node['eventID'])
    if options.get(beat_id,set()) & set(state['choicesMade']): return None
    later=[b['id'] for b in sorted(beats, key=lambda b: b.get('order',0)) if b.get('order',0)>meta.get('order',0) and b['id'] in entry]
    require(later, 'Skipped beat has no following beat')
    return entry[later[0]]

def _settle(state,catalog):
    for _ in range(len(catalog['nodes'])+1):
        node=current_node(state,catalog); require(node is not None,'Missing narrative cursor')
        skip=_skip_to(state,catalog,node)
        if skip: state['cursor']['nodeID']=skip; continue
        if node['kind']=='dialogue' and (not evaluate(node.get('condition'),state,catalog) or not _speaks(state,node)): state['cursor']['nodeID']=node['next']
        elif node['kind']=='branch':
            state['cursor']['nodeID']=next((case['next'] for case in node['cases'] if evaluate(case['when'],state,catalog)),node['otherwise'])
        else: return
    raise RuleError('Conditional cycle')

def _enter(state,catalog,event_id,return_point,cost=0):
    require(event_id in catalog['events'],'Unknown event')
    event=catalog['events'][event_id]
    require(event_available(event,state,catalog), 'EventUnavailable')
    require(event_id not in state['completedEvents'] and all(o['eventID']!=event_id for o in state['occurrences'].values()),'Event already occurred')
    occurrence_id=state['calendar']['entryID']+'/'+event_id+'/1'
    occurrence={'eventID':event_id,'entryID':state['calendar']['entryID'],'gameCastID':event['gameCastID'],'cost':cost,'completed':False,'track':{}}
    state['occurrences'][occurrence_id]=occurrence
    state['cursor']={'eventID':event_id,'nodeID':event['start'],'occurrenceID':occurrence_id,'gameCastID':event['gameCastID'],'returnPoint':copy.deepcopy(return_point)}
    # 1. presence (decided once), 2. start record per tracked heroine (P5),
    # 3. onEnter effects, all reading the same snapshot taken after 1 and 2 (P2).
    tracked=_decide_presence(state,catalog,event) if event.get('presence') else list(event.get('effectTargets',[]))
    for cid in tracked: occurrence['track'][cid]={'start':affection(state,cid),'deltaSum':0}
    occurrence['rank']=list(tracked)
    apply_effects(state,event.get('onEnter',[]),catalog,event,copy.deepcopy(state))
    state['mode']='story'; _settle(state,catalog)


def enter_migrated_event(state, catalog, event_id, index):
    """Re-enter a merged mandatory event on a load candidate using normal rules."""
    require(state['calendar']['entryID'] in catalog['calendar'], 'Unknown migration day')
    require(catalog['calendar'][state['calendar']['entryID']]['mandatoryEvents'][index] == event_id,
            'Merged event is not at the migration slot')
    state['calendar']['mandatoryIndex'] = index
    state['cursor'] = {'eventID': None, 'nodeID': None, 'occurrenceID': None,
                       'gameCastID': None, 'returnPoint': None}
    _enter(state, catalog, event_id, {'mode': 'mandatory', 'index': index})

def _choose_speakers(state,catalog,before_state,option_id,applied):
    """EV35: at most rules.reactionSpeakers heroines answer out loud. Larger given
    score first (RC13: amount before 0/100 clamping), then presence rank, then ID.
    Ties at zero still speak (RC14); heroines without a reaction line never take
    a place (RC15). Recorded with the pre-choice affection for EV36 faces."""
    occurrence=_live_occurrence(state)
    casts=catalog.get('reactionCasts',{}).get(option_id)
    if occurrence is None or not casts: return
    rank=occurrence.get('rank',[])
    given={e['gameCastID']:e['amount'] for e in applied if e['kind']=='affection'}
    candidates=[c for c in casts if c in occurrence['track']]
    ordered=sorted(candidates,key=lambda c:(-abs(given.get(c,0)),rank.index(c) if c in rank else len(rank),c))
    occurrence['reaction']={'option':option_id,'speakers':ordered[:catalog['rules']['reactionSpeakers']],
        'before':{c:affection(before_state,c) for c in occurrence['track']},
        # Save 7: the score each heroine was actually given (the `given` variant axis); 0 when none applied.
        'given':{c:given.get(c,0) for c in occurrence['track']}}
    tiers={c:speech_tier_now(before_state,c) for c in occurrence['track'] if 'speechTiers' in catalog['casts'][c]}
    if tiers: occurrence['reaction']['tiersBefore']=tiers

def _speaks(state,node):
    ref=node.get('reactionOf')
    if not ref: return True
    reaction=(_live_occurrence(state) or {}).get('reaction')
    if not reaction or reaction['option']!=ref['option']: return True
    return ref['gameCastID'] in reaction['speakers']

def _speaker_cast(node, catalog):
    for cid, cast in catalog['casts'].items():
        if cast.get('speakerID') == node.get('speaker'): return cid
    return None

def _raise_speech_tiers(state, catalog):
    """F20: one-way tier flags, checked before every commit (17.3)."""
    date = date_for(state, catalog)
    for cid, cast in sorted(catalog['casts'].items()):
        spec = cast.get('speechTiers')
        if not spec: continue
        flags = state['relationships'][cid]['flags']
        for tier, flag_id in (('casual', 'tier.casual'), ('close', 'tier.close')):
            if flags.get(flag_id): continue
            if tier == 'close' and not flags.get('tier.casual'): break
            rule = spec[tier]
            if affection(state, cid) < rule['minAffection']: break
            if rule['notBefore'] is not None and date < rule['notBefore']: break
            if rule['afterIntroduced'] and not flags.get('introduced'): break
            flags[flag_id] = True

def speech_tier_now(state, cid):
    flags = state['relationships'][cid]['flags']
    return 'close' if flags.get('tier.close') else 'casual' if flags.get('tier.casual') else 'polite'

def speech_tier_for(state, catalog, node):
    """Read-only (17.4): the tier a heroine's line is shown in, or None."""
    cid = _speaker_cast(node, catalog) if node else None
    if cid is None or 'speechTiers' not in catalog['casts'][cid]: return None
    if node.get('classScene') and catalog['casts'][cid]['speechTiers']['politeInClass']:
        return 'polite'  # a TA stays polite in class whatever the tier (RC17)
    reaction = (_live_occurrence(state) or {}).get('reaction')
    ref = node.get('reactionOf')
    if ref and reaction and reaction['option'] == ref['option'] and cid in reaction.get('tiersBefore', {}):
        return reaction['tiersBefore'][cid]
    return speech_tier_now(state, cid)

def stage_of(value):
    """Expression stage (planning doc p.14: every 20). 100 uses the 80 face."""
    return min(80,(value//20)*20)

def face_for(state,catalog):
    """Read-only EV36 faces for the current line: {heroine: {stage, emotion}}.
    On a reaction line of the latest choice every heroine on stage shows the
    stage from before that choice; from the next line on, the current stage."""
    node=current_node(state,catalog) if state and state.get('mode')=='story' else None
    if not node: return {}
    occurrence=_live_occurrence(state) or {}
    reaction=occurrence.get('reaction')
    ref=node.get('reactionOf')
    in_reaction=bool(ref and reaction and reaction['option']==ref['option'])
    result={}
    for cid in node.get('activeCastIDs',[]):
        value=reaction['before'].get(cid,affection(state,cid)) if in_reaction else affection(state,cid)
        emotion=None
        if in_reaction:
            nid=catalog.get('reactionNodes',{}).get(reaction['option']+'|'+cid)
            emotion=catalog['nodes'][nid].get('emotionTag') if nid else None
        result[cid]={'stage':stage_of(value),'emotion':emotion}
    return result

def _decide_presence(state,catalog,event):
    """Deterministic presence: eligible candidates ranked by rankBy, then priority, then ID."""
    spec=event['presence']
    def flags(cid): return state['relationships'][cid]['flags']
    eligible=[row for row in spec['candidates'] if not flags(row['gameCastID']).get('dropped') and not flags(row['gameCastID']).get('cut') and evaluate(row.get('requires'),state,catalog)]
    def rank(row):
        cid=row['gameCastID']; parts=[]
        for key in spec['rankBy']:
            if key=='ladder_done': parts.append(-sum(1 for eid in state['completedEvents'] if (catalog['events'][eid].get('ladder') or {}).get('gameCastID')==cid))
            elif key=='affection': parts.append(-affection(state,cid))
            else: parts.append(row['priority'])
        return tuple(parts)+(row['priority'],cid)
    ordered=sorted(eligible,key=rank); cap=spec['maxPresent']; locked=state['route']['chosenGameCastID']
    if locked:
        cap=min(cap,catalog['rules'].get('presence',{}).get('lockedMax',cap))
        ordered=[r for r in ordered if r['gameCastID']==locked]+[r for r in ordered if r['gameCastID']!=locked]
    chosen=[row['gameCastID'] for row in ordered[:cap]]
    for cid in chosen: flags(cid)['present']=True
    return chosen

def _mandatory_id(state,catalog,index):
    key=catalog['calendar'][state['calendar']['entryID']]['mandatoryEvents'][index]
    if key.startswith('@selected.'):
        rid=state['route']['chosenRouteID']; require(rid in catalog['routes'],'Selected route required')
        return catalog['routes'][rid]['milestones'][key.split('.',1)[1]]
    return key

def _resume(state,catalog,return_point):
    require(isinstance(return_point,dict),'Missing event return point')
    if return_point['mode']=='farewell':
        return _resume(state,catalog,return_point['then'])
    if return_point['mode']=='agenda':
        state['mode']='agenda' if state['calendar']['activitySpent'] < activity_budget(state,catalog) else 'night'; return
    require(return_point['mode']=='mandatory','Invalid return point')
    entry=catalog['calendar'][state['calendar']['entryID']]; index=return_point['index']+1
    state['calendar']['mandatoryIndex']=index
    if index<len(entry['mandatoryEvents']): _enter(state,catalog,_mandatory_id(state,catalog,index),{'mode':'mandatory','index':index})
    else: state['mode']='agenda' if entry['allowActivities'] and state['calendar']['activitySpent']<activity_budget(state,catalog) else 'night'

def available_events(state,catalog):
    if state['mode']!='agenda': return []
    result=[]
    for event in catalog['events'].values():
        if event['type']!='activity' or event['id'] in state['completedEvents']: continue
        cid=event['gameCastID']; activity=event['activity']
        if not event_available(event,state,catalog): continue
        if state['calendar']['activitySpent']+activity['cost']>activity_budget(state,catalog): continue
        if cid is not None and state['route']['chosenGameCastID'] not in (None,cid): continue
        if any(o['eventID']==event['id'] for o in state['occurrences'].values()): continue
        result.append(event)
    return sorted(result,key=lambda x:(x.get('displayOrder',0),x['id']))

def query_route_candidates(state,catalog,boundary_id=None):
    bid=boundary_id or state['pendingBoundaryID']
    require(state['mode']=='boundary' and bid==state['pendingBoundaryID'] and bid in catalog['boundaries'],'BoundaryNotPending')
    boundary=catalog['boundaries'][bid]; require(boundary['kind']=='route','Not a route boundary')
    result={'boundaryID':bid,'sourceRevision':state['revision'],'eligible':[],'unavailable':[]}
    for rid in sorted(boundary['eligibleRouteIDs'],key=lambda r:(catalog['routes'][r].get('displayOrder',0),r)):
        route=catalog['routes'][rid]; cid=route['gameCastID']; value=affection(state,cid); threshold=catalog['rules']['candidateThreshold']
        row={'routeID':rid,'gameCastID':cid,'name':catalog['casts'][cid]['name'],'affection':value,'displayOrder':route.get('displayOrder',0)}
        eligible=value>=threshold if state['candidateComparison']=='gte' else value>threshold
        reason=None if eligible else 'BelowThreshold'
        if not state['relationships'][cid]['flags'].get('introduced'): reason='NotIntroduced'
        if state['relationships'][cid]['flags'].get('cut'): reason='Cut'
        if state['relationships'][cid]['flags'].get('dropped'): reason='Departed'
        if not route['runtimeEnabled']: reason='RouteUnavailable'
        if reason: row['reasonCode']=reason; result['unavailable'].append(row)
        else: result['eligible'].append(row)
    return result

def resolve_ending(state,catalog):
    rid=state['route']['chosenRouteID']; require(rid in catalog['routes'],'Route required for ending')
    route=catalog['routes'][rid]; cid=route['gameCastID']
    require(state['route']['chosenGameCastID']==cid,'Ending cast mismatch')
    require(route['finaleEventID'] in state['completedEvents'],'Finale must complete before ending')
    value=affection(state,cid); identity=state['flags'].get('identity_revealed',False)
    if value==100 and identity: kind,reason='happy','affection100_and_identity'
    elif value==100 and state['buddy']['bond']==100 and not identity: kind,reason='hidden','affection100_bond100_without_identity'
    else: kind,reason='bad','comparison_B_other_combination_development_only'
    ending=copy.deepcopy(catalog['endings'][route['endings'][kind]])
    ending.update(reason=reason,resolvedAtRevision=state['revision']+1)
    if state['ending'] is not None:
        require(state['ending']['endingID']==ending['endingID'],'Ending already resolved differently')
        return copy.deepcopy(state['ending'])
    return ending

def _begin_ending(state,catalog,ending):
    require(state['ending'] is None,'Ending already resolved')
    state['ending']=ending
    _enter(state,catalog,ending['eventID'],{'mode':'ending'})

def _complete_event(state,catalog):
    cursor=state['cursor']; event=catalog['events'][cursor['eventID']]
    require(current_node(state,catalog)['kind']=='complete','Completion node required')
    occurrence=state['occurrences'][cursor['occurrenceID']]
    require(not occurrence['completed'],'Occurrence already completed')
    return_point=copy.deepcopy(cursor['returnPoint'])
    rules=catalog['rules']; flow=event['type'] in FLOW_EVENT_TYPES
    # 1. Conclusion per tracked heroine, frozen before any completion effect (P5, RC8).
    for row in occurrence['track'].values():
        row['outcome']=outcome_for(row['deltaSum'],catalog) if flow and 'eventOutcome' in rules else None
    newly_dropped=[]
    if flow:
        _apply_conclusion_rules(state,catalog,event,occurrence,newly_dropped)
    # 4. Authored completion effects read the state after rules 1-3 (P2).
    apply_effects(state,event.get('onComplete',[]),catalog,event,copy.deepcopy(state))
    # 5. Close the per-event record and clear presence.
    for cid,row in occurrence['track'].items(): row['end']=affection(state,cid)
    for rel in state['relationships'].values(): rel['flags'].pop('present',None)
    occurrence['completed']=True; state['completedOccurrences'].append(cursor['occurrenceID']); state['completedEvents'].append(event['id'])
    state['calendar']['completedOccurrencesToday'].append(cursor['occurrenceID'])
    spec=catalog['raw'].get('developmentSlice')
    if spec is not None and event['id']==spec['terminalEventID']:
        state['calendar']['mandatoryIndex']=cursor['returnPoint']['index']+1
        state['mode']='slice_complete'
        return
    if event['type']=='ending':
        require(state['ending'] is not None and state['ending']['eventID']==event['id'],'Ending cursor mismatch')
        state['mode']='ending'; state['endingSeen']=True; return
    if event['type']=='farewell':
        # Continue the queue, then finish what the original event left (RC11).
        queue=return_point['queue']
        if queue:
            _enter(state,catalog,queue[0],dict(return_point,queue=queue[1:])); return
        _after_completion(state,catalog,return_point['afterEventID'],return_point['then']); return
    # 6. Farewell scenes for heroines who left in this completion (RC11).
    farewells=[catalog['raw']['farewellEvents'][cid] for cid in sorted(newly_dropped) if cid in catalog['raw'].get('farewellEvents',{})]
    if farewells:
        _enter(state,catalog,farewells[0],{'mode':'farewell','then':return_point,'afterEventID':event['id'],'queue':farewells[1:]}); return
    _after_completion(state,catalog,event['id'],return_point)

def _apply_conclusion_rules(state,catalog,event,occurrence,newly_dropped):
    """Steps 1-3 of design 15.5: conclusion flags, trend/departure, checkpoint."""
    rules=catalog['rules']
    def flags(cid): return state['relationships'][cid]['flags']
    def drop(cid):
        if not flags(cid).get('dropped'):
            flags(cid)['dropped']=True; newly_dropped.append(cid)
    if event.get('conclusion'):
        for cid,row in occurrence['track'].items():
            if row['outcome'] in ('good','bad'): flags(cid)['concl.%s.%s'%(event['id'],row['outcome'])]=True
    if 'dropout' in rules:
        for cid,row in sorted(occurrence['track'].items()):
            if row['outcome']=='bad':
                if flags(cid).get('trend.down1'): drop(cid)
                else: flags(cid)['trend.down1']=True
            elif row['outcome']=='good': flags(cid).pop('trend.down1',None)
        floor=rules['dropout']['floorAfterReached']
        for cid in sorted(catalog['casts']):
            if not flags(cid).get('introduced'): continue
            if affection(state,cid)>=floor: flags(cid)['reached20']=True
            if flags(cid).get('reached20') and affection(state,cid)==0: drop(cid)
    checkpoint=event.get('checkpoint')
    if checkpoint:
        for cid in sorted(catalog['casts']):
            if not flags(cid).get('introduced') or flags(cid).get('dropped'): continue
            if checkpoint['keepMin'] is not None and affection(state,cid)<checkpoint['keepMin']: flags(cid)['cut']=True
            if checkpoint['contenderMin'] is not None:
                if affection(state,cid)>=checkpoint['contenderMin'] and not flags(cid).get('cut'): flags(cid)['contender']=True
                else: flags(cid).pop('contender',None)

def _all_departed(state,catalog):
    if state['route']['chosenRouteID'] is not None or state['ending'] is not None or 'dropout' not in catalog['rules']:
        return False
    casts=[r['gameCastID'] for r in catalog['routes'].values() if r.get('runtimeEnabled')]
    return bool(casts) and all(state['relationships'][c]['flags'].get('dropped') or state['relationships'][c]['flags'].get('cut') for c in casts)

def _quick_ending_id(state,catalog):
    rule = catalog['rules'].get('quickEnding')
    if rule is None:
        return None
    best = None
    for ending in catalog['endings'].values():
        if ending['kind'] != 'quick':
            continue
        rel = state['relationships'][ending['gameCastID']]
        flags = rel['flags']
        if not flags.get('introduced') or flags.get('dropped') or flags.get('cut'):
            continue
        value = rel['affection']
        if value >= rule['minAffection'] and (best is None or value > best[0]):
            best = (value, ending['endingID'])
    return best[1] if best else None

def _after_completion(state,catalog,event_id,return_point):
    if _all_departed(state,catalog):
        # RC12: nobody on a route is left, so the year closes here (checked before the route boundary).
        # A remaining heroine at rules.quickEnding.minAffection gets her short ending instead of the common close.
        ending_id = _quick_ending_id(state,catalog) or catalog['rules']['commonCloseEndingID']
        ending=copy.deepcopy(catalog['endings'][ending_id])
        ending.update(reason='all_departed',resolvedAtRevision=state['revision']+1)
        _begin_ending(state,catalog,ending); return
    boundaries=[b for b in catalog['boundaries'].values() if b['afterEventID']==event_id]
    if boundaries:
        boundary=boundaries[0]; bid=boundary['id']; require(bid not in state['processedBoundaryIDs'],'Boundary already processed')
        if boundary['kind']=='route':
            require(state['route']['chosenRouteID'] is None,'Route already locked')
            state['pendingBoundaryID']=bid; state['mode']='boundary'; return
        require(state['route']['chosenRouteID']==boundary['routeID'],'Wrong finale route')
        ending=resolve_ending(state,catalog); state['processedBoundaryIDs'].append(bid); _begin_ending(state,catalog,ending); return
    _resume(state,catalog,return_point)

def execute(state,catalog,command):
    validate_state(state,catalog)
    require(isinstance(command,dict),'Command must be an object')
    require(set(command)<={'runID','expectedRevision','token','kind','itemID','boundaryID','gameCastID'},'Unknown command field')
    require(command.get('runID')==state['runID'],'Wrong run')
    fingerprint=json.dumps({k:v for k,v in command.items() if k!='token'},sort_keys=True,separators=(',',':'))
    if command.get('token') in state['receipts']:
        require(state['receipts'][command['token']]['fingerprint']==fingerprint,'DecisionPayloadConflict')
        return state,'AlreadyApplied'
    require(command.get('expectedRevision')==state['revision'],'StaleRevision')
    require(command.get('token')==state['token'],'StaleDecisionToken')
    require(state['mode'] not in ('ending','slice_complete'),'Slice is complete')
    result=copy.deepcopy(state); result['lastChanges']=[]; kind=command.get('kind'); item=command.get('itemID')
    require(kind=='lock_route' or not ({'boundaryID','gameCastID'} & set(command)),'Unexpected target payload')
    if state['mode']=='calendar':
        require(kind=='begin' and item is None,'Calendar requires begin')
        _enter(result,catalog,_mandatory_id(result,catalog,0),{'mode':'mandatory','index':0})
    elif state['mode']=='story':
        node=current_node(state,catalog)
        if node['kind']=='dialogue':
            require(kind=='advance' and item is None,'Dialogue requires advance')
            shown=line_view(state,catalog,node)
            row={'id':node['id'],'speaker':node['speaker'],'text':shown['text']}
            if 'variantKey' in shown: row['variant']=shown['variantKey']  # history shows the variant the player saw
            tier=speech_tier_for(state,catalog,node)
            if tier is not None: row['tier']=tier  # history shows the tier the player saw (RC18)
            result['transcript'].append(row)
            result['cursor']['nodeID']=node['next']; _settle(result,catalog)
        elif node['kind']=='choice':
            require(kind=='choose','Choice requires choose')
            option=next((o for o in node['options'] if o['id']==item),None)
            require(option is not None,'Unknown choice'); require(evaluate(option.get('requires'),state,catalog),'ChoiceUnavailable')
            event=catalog['events'][node['eventID']]
            # Every `when` reads the untouched pre-command state (M2). F149: the option's exported emotion-shift
            # table turns base scores into the scores actually given and sets each heroine's active emotion.
            effects,given,emotions=_shifted_effects(state,catalog,event,option)
            applied=apply_effects(result,effects,catalog,event,state)
            live=_live_occurrence(result)
            for cid,emotion in emotions.items():
                live['track'][cid].pop('emotion',None)
                if emotion is not None: live['track'][cid]['emotion']=emotion
            _choose_speakers(result,catalog,state,item,applied)
            result['transcript'].append({'id':item,'speaker':'player','text':option['text']})
            result['choicesMade'].append(item)
            result['cursor']['nodeID']=option['next']; _settle(result,catalog)
        else:
            require(kind=='advance' and item is None,'Completion requires advance'); _complete_event(result,catalog)
    elif state['mode']=='agenda':
        if kind=='rest':
            require(item is None,'Rest has no event target')
            require(result['calendar']['activitySpent']<activity_budget(state,catalog),'No activity budget')
            occurrence_id=result['calendar']['entryID']+'/rest/'+str(result['calendar']['activitySpent']+1)
            result['occurrences'][occurrence_id]={'eventID':None,'entryID':result['calendar']['entryID'],'gameCastID':None,'cost':1,'completed':True}
            result['completedOccurrences'].append(occurrence_id); result['calendar']['completedOccurrencesToday'].append(occurrence_id)
            result['calendar']['activitySpent']+=1
            result['mode']='agenda' if result['calendar']['activitySpent']<activity_budget(state,catalog) else 'night'
        else:
            require(kind=='activity','Agenda requires activity or rest')
            event=next((e for e in available_events(state,catalog) if e['id']==item),None); require(event is not None,'ActivityUnavailable')
            result['calendar']['activitySpent']+=event['activity']['cost']; _enter(result,catalog,item,{'mode':'agenda'},event['activity']['cost'])
    elif state['mode']=='night':
        require(kind=='next_day' and item is None,'Night requires next_day')
        index=catalog['calendarOrder'].index(state['calendar']['entryID'])+1; require(index<len(catalog['calendarOrder']),'No further calendar entry')
        result['calendar']={'entryID':catalog['calendarOrder'][index],'activitySpent':0,'completedOccurrencesToday':[],'mandatoryIndex':0}
        result['cursor']={'eventID':None,'nodeID':None,'occurrenceID':None,'gameCastID':None,'returnPoint':None}; result['mode']='calendar'
    elif state['mode']=='boundary':
        candidates=query_route_candidates(state,catalog); bid=candidates['boundaryID']
        require(kind in ('lock_route','decline'),'Boundary requires explicit decision')
        if kind=='lock_route':
            require(command.get('boundaryID')==bid,'Boundary mismatch')
            candidate=next((c for c in candidates['eligible'] if c['routeID']==item),None); require(candidate is not None,'IneligibleCandidate')
            cid=candidate['gameCastID']; require(command.get('gameCastID',cid)==cid,'Forged cast target')
            require(state['route']['chosenRouteID'] is None,'RouteAlreadyLocked')
            result['route']={'chosenRouteID':item,'chosenGameCastID':cid,'lockBoundaryID':bid,'lockedAtRevision':state['revision']+1}
            result['processedBoundaryIDs'].append(bid); result['pendingBoundaryID']=None; _resume(result,catalog,state['cursor']['returnPoint'])
        else:
            require(item is None,'Decline has no route target')
            ending=copy.deepcopy(catalog['endings'][catalog['rules']['commonCloseEndingID']])
            ending.update(reason='no_eligible_routes' if not candidates['eligible'] else 'explicit_decline',resolvedAtRevision=state['revision']+1)
            result['processedBoundaryIDs'].append(bid); result['pendingBoundaryID']=None; _begin_ending(result,catalog,ending)
    else:
        raise RuleError('Unknown mode')
    _raise_speech_tiers(result,catalog)
    result['revision']+=1; result['receipts'][command['token']]={'fingerprint':fingerprint,'revision':result['revision']}
    result['historyDigest']=hashlib.sha256((state['historyDigest']+'|'+fingerprint).encode('utf-8')).hexdigest()
    trim_history(result)
    result['token']=token(result); validate_state(result,catalog); return result,'Committed'

def _validate_track(occ,catalog):
    track=occ.get('track'); require(isinstance(track,dict),'Missing per-event record')
    if 'rank' in occ:
        require(isinstance(occ['rank'],list) and sorted(occ['rank'])==sorted(track) and len(set(occ['rank']))==len(occ['rank']),'Invalid presence rank record')
    if 'reaction' in occ:
        r=occ['reaction']
        require(isinstance(r,dict) and {'option','speakers','before'} <= set(r) <= {'option','speakers','before','tiersBefore','given'} and r['option'] in catalog.get('reactionCasts',{}),'Invalid reaction record')
        require('given' not in r or (isinstance(r['given'],dict) and set(r['given'])==set(track) and all(type(v) is int for v in r['given'].values())),'Invalid reaction given scores')
        require(all(t in SPEECH_TIERS for t in r.get('tiersBefore',{}).values()),'Invalid reaction tiers')
        require(isinstance(r['speakers'],list) and len(r['speakers'])<=catalog['rules'].get('reactionSpeakers',0) and set(r['speakers'])<=set(catalog['reactionCasts'][r['option']]) and set(r['speakers'])<=set(track),'Invalid reaction speakers')
        require(isinstance(r['before'],dict) and set(r['before'])==set(track) and all(type(v) is int and 0<=v<=100 for v in r['before'].values()),'Invalid reaction before-values')
    for cid,row in track.items():
        require(cid in catalog['casts'] and isinstance(row,dict),'Unknown per-event record cast')
        require({'start','deltaSum'} <= set(row) <= {'start','deltaSum','end','outcome','partial','emotion'},'Invalid per-event record fields')
        require('emotion' not in row or (isinstance(row['emotion'],str) and bool(row['emotion'])),'Invalid active emotion')
        require(type(row['start']) is int and 0<=row['start']<=100 and type(row['deltaSum']) is int,'Invalid per-event record values')
        require(row.get('partial',True) is True,'Invalid partial marker')
        if occ['completed']:
            require(type(row.get('end')) is int and 0<=row['end']<=100 and 'outcome' in row and row['outcome'] in OUTCOMES+(None,),'Unclosed per-event record')
        else:
            require('end' not in row and 'outcome' not in row,'Open event already closed')

def trim_history(state):
    """Keep the newest RECEIPT_WINDOW receipts and TRANSCRIPT_WINDOW rows (RC24/RC25).
    A dropped receipt folds into receiptBase, so the digest chain still checks."""
    extra=len(state['receipts'])-RECEIPT_WINDOW
    if extra>0:
        for token_key,receipt in sorted(state['receipts'].items(),key=lambda kv:kv[1]['revision'])[:extra]:
            base=state['receiptBase']
            require(receipt['revision']==base['revision']+1,'Receipt history gap')
            state['receiptBase']={'revision':receipt['revision'],'digest':hashlib.sha256((base['digest']+'|'+receipt['fingerprint']).encode('utf-8')).hexdigest()}
            del state['receipts'][token_key]
    if len(state['transcript'])>TRANSCRIPT_WINDOW:
        state['transcript']=state['transcript'][-TRANSCRIPT_WINDOW:]

def compact_history(state,catalog):
    """Load-time normalisation for saves written before design 20: add the
    chosen-option list from the full transcript, start the receipt base at the
    run start, then trim. Idempotent; changes neither digest nor token."""
    if 'choicesMade' not in state:
        ids=catalog.get('choiceIDs',set())
        seen=[]
        for row in state.get('transcript',[]):
            if row.get('speaker')=='player' and row['id'] in ids and row['id'] not in seen: seen.append(row['id'])
        state['choicesMade']=seen
    if 'receiptBase' not in state:
        state['receiptBase']={'revision':0,'digest':hashlib.sha256(state['runID'].encode('utf-8')).hexdigest()}
    trim_history(state)

def validate_state(state,catalog):
    require(isinstance(state,dict),'State must be object')
    require(state.get('schemaVersion')==SAVE_SCHEMA_VERSION,'Unsupported schemaVersion; original save retained')
    require(all(isinstance(state.get(k),str) for k in LABEL_KEYS),'Missing version labels')
    require(isinstance(state.get('runID'),str) and bool(state['runID']) and '|' not in state['runID'],'Invalid run ID')
    require(type(state.get('revision')) is int and state['revision']>=0,'Invalid revision')
    require(state.get('candidateComparison') in ('gt','gte'), 'Unknown QA comparison')
    require(state.get('initialStateProfile') in catalog['raw']['initialProfiles'],'Unknown initial profile')
    require(state.get('structureFingerprint')==catalog['structureFingerprint'],'Save structure differs from this build; original save retained')
    require(state.get('castIdentity')==save_contract.cast_identity(catalog),'Cast identity mapping mismatch')
    player=state['player']; require(isinstance(player['name'],str) and 1<=len(player['name'])<=12 and not any(c in player['name'] for c in '{}[]\n\r'),'Invalid name')
    require(player['mbti'] in catalog['raw']['mbtiTypes'],'Invalid MBTI')
    require(set(state['relationships'])==set(catalog['casts']),'Cast mapping mismatch')
    for rel in state['relationships'].values():
        require(type(rel['affection']) is int and 0<=rel['affection']<=100,'Invalid affection')
        require(set(rel['flags'])<=set(catalog['raw']['relationshipFlags']) and all(type(v) is bool for v in rel['flags'].values()),'Invalid relationship flags')
    require(set(state['flags'])<=set(catalog['raw']['worldFlags']) and all(type(v) is bool for v in state['flags'].values()),'Invalid world flags')
    require(type(state['buddy']['bond']) is int and 0<=state['buddy']['bond']<=100,'Invalid bond')
    require(len(state['mystery']['clues'])==len(set(state['mystery']['clues'])) and set(state['mystery']['clues'])<=set(catalog['raw']['clues']),'Invalid clues')
    require(not state['flags'].get('identity_revealed') or (set(catalog['rules']['identityRequiredClues'])<=set(state['mystery']['clues']) and all(state['flags'].get(f) for f in catalog['rules']['identityPrerequisiteFlags'])),'Identity without clues/current observation')
    calendar=state['calendar']; require(calendar['entryID'] in catalog['calendar'],'Missing calendar entry')
    require(type(calendar['activitySpent']) is int and 0<=calendar['activitySpent']<=activity_budget(state,catalog),'Invalid activity budget')
    require(type(calendar['mandatoryIndex']) is int and 0<=calendar['mandatoryIndex']<=len(catalog['calendar'][calendar['entryID']]['mandatoryEvents']),'Invalid mandatory index')
    require(state['mode'] in ('calendar','story','agenda','night','boundary','ending','slice_complete'),'Unknown mode')
    require(len(state['completedEvents'])==len(set(state['completedEvents'])) and set(state['completedEvents'])<=set(catalog['events']),'Invalid completed events')
    require(len(state['completedOccurrences'])==len(set(state['completedOccurrences'])) and set(state['completedOccurrences'])<=set(state['occurrences']),'Invalid completed occurrences')
    completed=[]; completed_events=[]; today=[]; spent=0; unfinished=[]; daily_spent={}
    seen_events=set()
    for oid,occ in state['occurrences'].items():
        require(isinstance(oid,str) and occ['entryID'] in catalog['calendar'],'Invalid occurrence entry')
        require(type(occ['cost']) is int and occ['cost']>=0 and type(occ['completed']) is bool,'Invalid occurrence receipt')
        require(catalog['calendar'][occ['entryID']]['date']<=date_for(state,catalog), 'Occurrence from future date')
        daily_spent[occ['entryID']]=daily_spent.get(occ['entryID'],0)+occ['cost']
        require(daily_spent[occ['entryID']]<=catalog['calendar'][occ['entryID']]['activityBudget'], 'Historical activity budget exceeded')
        if occ['eventID'] is not None:
            require(occ['eventID'] in catalog['events'] and catalog['events'][occ['eventID']]['gameCastID']==occ['gameCastID'],'Occurrence cast mismatch')
            event=catalog['events'][occ['eventID']]
            require(oid==occ['entryID']+'/'+event['id']+'/1' and event['id'] not in seen_events, 'Occurrence identity or repetition mismatch')
            seen_events.add(event['id'])
            if event['type'] not in ('ending','farewell') and not occ['completed']:
                # Completed occurrences are history: a later build may move an event's window (F83 moved
                # Saeyan's activity release dates) and past play is never re-judged (RC3, F49). The open
                # occurrence is still checked; entering an event already checks availability.
                require(event['availability']['notBefore']<=catalog['calendar'][occ['entryID']]['date']<=event['availability']['notAfter'], 'Occurrence outside date window')
            require(occ['cost']==(event['activity']['cost'] if event['type']=='activity' else 0),'Occurrence cost mismatch')
            _validate_track(occ,catalog)
        else:
            require(occ['cost']==1 and occ['gameCastID'] is None and occ['completed'],'Invalid rest receipt')
            require(occ.get('track',{})=={},'Rest has no per-event record')
            prefix=occ['entryID']+'/rest/'
            require(oid.startswith(prefix) and oid[len(prefix):].isdigit() and 1<=int(oid[len(prefix):])<=catalog['calendar'][occ['entryID']]['activityBudget'], 'Invalid rest occurrence identity')
        if not occ['completed']: unfinished.append(oid)
        if occ['completed']:
            completed.append(oid)
            if occ['eventID'] is not None: completed_events.append(occ['eventID'])
            if occ['entryID']==calendar['entryID']: today.append(oid)
        if occ['entryID']==calendar['entryID']: spent+=occ['cost']
    require(set(completed)==set(state['completedOccurrences']) and set(completed_events)==set(state['completedEvents']),'Completion receipt mismatch')
    require(len(completed_events)==len(set(completed_events)),'Duplicate event completion')
    require(set(today)==set(calendar['completedOccurrencesToday']) and len(today)==len(calendar['completedOccurrencesToday']),'Daily occurrence mismatch')
    require(spent==calendar['activitySpent'],'Activity cost receipt mismatch')
    require(unfinished == ([state['cursor']['occurrenceID']] if state['mode']=='story' else []),'Orphan or missing active occurrence')
    route=state['route']; rid=route['chosenRouteID']
    if rid is None: require(all(v is None for v in route.values()),'Partial route lock')
    else:
        require(rid in catalog['routes'] and route['chosenGameCastID']==catalog['routes'][rid]['gameCastID'],'Route mapping mismatch')
        require(route['lockBoundaryID'] in catalog['boundaries'] and catalog['boundaries'][route['lockBoundaryID']]['kind']=='route' and rid in catalog['boundaries'][route['lockBoundaryID']]['eligibleRouteIDs'],'Invalid route lock boundary')
        require(route['lockBoundaryID'] in state['processedBoundaryIDs'] and type(route['lockedAtRevision']) is int and 0<route['lockedAtRevision']<=state['revision'],'Invalid lock receipt')
    require(len(state['processedBoundaryIDs'])==len(set(state['processedBoundaryIDs'])) and set(state['processedBoundaryIDs'])<=set(catalog['boundaries']),'Invalid processed boundaries')
    for bid in state['processedBoundaryIDs']:
        require(catalog['boundaries'][bid]['afterEventID'] in state['completedEvents'],'Boundary before completed event')
    pending=state['pendingBoundaryID']
    require((pending is not None)==(state['mode']=='boundary'),'Boundary cursor mismatch')
    if pending:
        require(pending in catalog['boundaries'] and pending not in state['processedBoundaryIDs'] and rid is None,'Invalid pending boundary')
        require(catalog['boundaries'][pending]['afterEventID'] in state['completedEvents'],'Gate before exam completion')
    cursor=state['cursor']; node_id=cursor['nodeID']
    if node_id is None: require(all(v is None for v in cursor.values()) and state['mode']=='calendar','Missing active cursor')
    else:
        require(node_id in catalog['nodes'] and catalog['nodes'][node_id]['eventID']==cursor['eventID'],'Missing or mismatched node')
        require(cursor['occurrenceID'] in state['occurrences'],'Missing occurrence')
        occurrence=state['occurrences'][cursor['occurrenceID']]
        require(occurrence['eventID']==cursor['eventID'] and occurrence['gameCastID']==cursor['gameCastID'],'Cursor binding mismatch')
        require(occurrence['entryID']==calendar['entryID'],'Cursor calendar entry mismatch')
        ret=cursor['returnPoint']; require(isinstance(ret,dict) and ret.get('mode') in ('agenda','mandatory','ending','farewell'),'Missing return point')
        event=catalog['events'][cursor['eventID']]
        expected_return={'mandatory':'mandatory','activity':'agenda','ending':'ending','farewell':'farewell'}[event['type']]
        shape={'mandatory':{'mode','index'},'farewell':{'mode','then','afterEventID','queue'}}.get(ret['mode'],{'mode'})
        require(ret['mode']==expected_return and set(ret)==shape,'Return point differs from authored event type')
        caller_event=cursor['eventID']
        if ret['mode']=='farewell':
            # A farewell scene stands in for its triggering event until the queue ends.
            require(ret['afterEventID'] in state['completedEvents'] and isinstance(ret['queue'],list) and all(catalog['events'].get(e,{}).get('type')=='farewell' and e not in state['completedEvents'] for e in ret['queue']),'Invalid farewell return point')
            caller_event=ret['afterEventID']; ret=ret['then']
            require(isinstance(ret,dict) and ret.get('mode') in ('agenda','mandatory') and set(ret)==({'mode','index'} if ret['mode']=='mandatory' else {'mode'}),'Invalid farewell continuation')
        if ret['mode']=='mandatory':
            require(type(ret.get('index')) is int and 0<=ret['index']<len(catalog['calendar'][occurrence['entryID']]['mandatoryEvents']),'Invalid caller index')
            require(_mandatory_id(state,catalog,ret['index'])==caller_event,'Caller does not own this mandatory event')
            expected_index=ret['index'] if state['mode'] in ('story','boundary') else ret['index']+1
            require(calendar['mandatoryIndex']==expected_index,'Mandatory index differs from caller')
        elif ret['mode']=='agenda':
            require(calendar['mandatoryIndex']==len(catalog['calendar'][calendar['entryID']]['mandatoryEvents']),'Activity before mandatory schedule completion')
        require(state['mode']!='story' or not occurrence['completed'],'Completed occurrence still in story')
    if state['mode']=='agenda': require(calendar['activitySpent']<activity_budget(state,catalog) and catalog['calendar'][calendar['entryID']]['allowActivities'],'Invalid agenda')
    ending=state['ending']; require(state['endingSeen']==(state['mode']=='ending'),'Ending seen cursor mismatch')
    if ending is not None:
        require(ending['endingID'] in catalog['endings'],'Unknown ending ID')
        definition=catalog['endings'][ending['endingID']]
        require(all(ending.get(k)==definition[k] for k in ENDING_STRUCTURE_KEYS),'Ending mapping mismatch')
        reasons={'happy':{'affection100_and_identity'}, 'hidden':{'affection100_bond100_without_identity'}, 'bad':{'comparison_B_other_combination_development_only'}, 'early_close':set(EARLY_CLOSE_REASONS), 'quick':{'all_departed'}}
        require(ending.get('reason') in reasons.get(definition['kind'],set()), 'Ending reason mismatch')
        if definition['kind'] == 'quick':
            require(ending['routeID'] is None and rid is None, 'Ending route mismatch')
        else:
            require(ending['routeID']==rid and ending['gameCastID']==route['chosenGameCastID'],'Ending route mismatch')
        require(type(ending['resolvedAtRevision']) is int and 0<ending['resolvedAtRevision']<=state['revision'],'Invalid ending revision')
        require(cursor['eventID']==ending['eventID'] and state['mode'] in ('story','ending'),'Ending progression mismatch')
    else: require(not state['endingSeen'],'Missing ending result')
    base=state.get('receiptBase'); require(isinstance(base,dict) and set(base)=={'revision','digest'} and type(base['revision']) is int and 0<=base['revision']<=state['revision'] and isinstance(base['digest'],str),'Invalid receipt base')
    require(base['revision']>0 or base['digest']==hashlib.sha256(state['runID'].encode('utf-8')).hexdigest(),'Invalid receipt base digest')
    require(isinstance(state['receipts'],dict) and len(state['receipts'])==state['revision']-base['revision'] and len(state['receipts'])<=RECEIPT_WINDOW,'Receipt count mismatch')
    require({r['revision'] for r in state['receipts'].values()}==set(range(base['revision']+1,state['revision']+1)),'Receipt revision mismatch')
    require(all(isinstance(k,str) and isinstance(v.get('fingerprint'),str) for k,v in state['receipts'].items()),'Invalid receipt')
    require(isinstance(state.get('transcript'),list) and len(state['transcript'])<=TRANSCRIPT_WINDOW,'Transcript over its window')
    require(isinstance(state.get('choicesMade'),list) and all(isinstance(c,str) for c in state['choicesMade']) and len(set(state['choicesMade']))==len(state['choicesMade']),'Invalid chosen-option list')
    require({r['id'] for r in state['transcript'] if r.get('speaker')=='player' and r['id'] in catalog.get('choiceIDs',())} <= set(state['choicesMade']),'Chosen option missing from list')
    digest=base['digest']
    for receipt in sorted(state['receipts'].values(),key=lambda r:r['revision']):
        digest=hashlib.sha256((digest+'|'+receipt['fingerprint']).encode('utf-8')).hexdigest()
    require(state.get('historyDigest')==digest,'Decision history digest mismatch')
    require(state['token']==token(state),'Token mismatch')
    from narrative_slice import validate_state as validate_slice_state
    validate_slice_state(state,catalog,require)
    return True

def new_profile():
    return {'profileSchemaVersion':PROFILE_VERSION,'records':{}}

def upgrade_profile(profile):
    """Profile 2 -> 3 only relabels; record snapshots are converted when read."""
    require(isinstance(profile,dict) and isinstance(profile.get('records'),dict),'Unsupported profile version')
    version=profile.get('profileSchemaVersion')
    require(version==PROFILE_VERSION or version in LEGACY_PROFILE_VERSIONS,'Unsupported profile version')
    result=copy.deepcopy(profile); result['profileSchemaVersion']=PROFILE_VERSION
    return result

EMPTY_COMPAT=({'schema':1,'releasedStructures':[],'legacySchema4':{},'migrations':[]},{})

def attach_save_compat(catalog,compat,inventories):
    """Loader hook: bind the shipped compatibility data (save_migrations.json and
    per-structure inventories) to a compiled catalog."""
    compat,inventories=save_contract.load_compat(compat,inventories)
    catalog['saveCompat']=(copy.deepcopy(compat),copy.deepcopy(inventories))
    return catalog

def prepare_load(state,catalog):
    import sys
    compat,inventories=catalog.get('saveCompat',EMPTY_COMPAT)
    return save_contract.prepare_load(state,catalog,compat,inventories,sys.modules[__name__])

def profile_unlock(profile,state,catalog):
    validate_state(state,catalog)
    profile=upgrade_profile(profile)
    require(state['endingSeen'],'Ending not complete')
    result=copy.deepcopy(profile); ending=state['ending']; ending_id=ending['endingID']
    compatible = False
    if ending_id in result['records']:
        try:
            get_ending_replay(ending_id, result, catalog)
            compatible = True
        except (RuleError, KeyError, TypeError, AttributeError):
            # Preserve the old development record. Re-earning an ending in a new
            # content contract must not leave the gallery permanently unusable.
            archives = result.setdefault('archivedRecords', {})
            require(isinstance(archives, dict), 'Invalid archived profile records')
            previous = result['records'][ending_id]
            archive_id = hashlib.sha256(json.dumps(previous, sort_keys=True).encode('utf-8')).hexdigest()
            archives.setdefault(archive_id, copy.deepcopy(previous))
    if not compatible:
        result['records'][ending_id]={'versions':{'schemaVersion':SAVE_SCHEMA_VERSION,'structureFingerprint':catalog['structureFingerprint']},
            'endingID':ending_id,'routeID':ending['routeID'],
            'gameCastID':ending['gameCastID'],'contentScope':'annual-development-only','snapshot':copy.deepcopy(state)}
    return result

def get_ending_replay(ending_id,profile,catalog):
    profile=upgrade_profile(profile)
    record=profile.get('records',{}).get(ending_id); require(record is not None,'Ending not unlocked')
    ending=catalog['endings'].get(ending_id); require(ending is not None,'Unknown replay ending')
    require(record.get('endingID')==ending_id and record.get('routeID')==ending['routeID'] and record.get('gameCastID')==ending['gameCastID'],'Replay mapping mismatch')
    # The stored snapshot goes through the same load preparation as a save:
    # text-only changes keep it; structure changes migrate or archive it.
    status,snapshot,reason=prepare_load(record['snapshot'],catalog)
    require(status in save_contract.LOADABLE,'Replay snapshot incompatible: '+reason)
    require(snapshot['endingSeen'] and snapshot['ending']['endingID']==ending_id,'Replay snapshot mismatch')
    event=copy.deepcopy(catalog['events'][ending['eventID']])
    if is_graph_event(event,catalog):
        from narrative_replay import event_lines
        event['lines']=event_lines(event,snapshot,catalog,evaluate,require)
    else:
        event['lines']=copy.deepcopy(event.get('reasonVariantLines',{}).get(snapshot['ending']['reason'],[]))+event['lines']
    return {'record':copy.deepcopy(snapshot),'event':event}

def guidance_data(state,catalog):
    """Read-only public schedule and already released opportunities, never future rewards."""
    date=date_for(state,catalog)
    current=catalog['calendar'][state['calendar']['entryID']]
    active=[e for e in catalog['calendar'].values() if e['activityBudget']>0]
    deadline=max(e['date'] for e in active)
    remaining=max(0,current['activityBudget']-state['calendar']['activitySpent'])
    remaining+=sum(e['activityBudget'] for e in active if e['date']>date)
    if state.get('ending') is not None: remaining=0
    released=[]
    for event in catalog['events'].values():
        if event['type']!='activity' or not event_available(event,state,catalog): continue
        if any(o['eventID']==event['id'] for o in state['occurrences'].values()): continue
        cid=event['gameCastID']
        if cid is not None and state['route']['chosenGameCastID'] not in (None,cid): continue
        released.append(event)
    potential={}
    for cid in catalog['casts']:
        rewards=[]
        for e in released:
            choices = ([n for n in catalog['nodes'].values() if n['eventID']==e['id'] and n['kind']=='choice']
                       if is_graph_event(e,catalog) else [e.get('choice',{})])
            # Guarded effect groups are exclusive, so an option's upper bound is its best group.
            rewards.append(sum(max([max([f.get('amount',0) for f in o.get('effects',[]) if f['kind']=='affection' and f.get('gameCastID')==cid] or [0]) for o in choice.get('options',[])]+[0]) for choice in choices))
        potential[cid]=min(100,affection(state,cid)+sum(sorted(rewards,reverse=True)[:remaining]))
    return {'activityDeadline':deadline,'remainingActivitySlots':remaining,
            'releasedActivityIDs':[e['id'] for e in released], 'maxPotentialReleasedActivitiesOnly':potential,
            'potentialMeaning':'optimistic upper bound from currently released unused activity choices only; shared slots and prerequisites still apply; excludes future mandatory rewards',
            'investigationComplete':set(catalog['rules']['identityRequiredClues'])<=set(state['mystery']['clues'])}

def guidance(state,catalog):
    if catalog['raw'].get('developmentSlice'):
        return ['독립 개발 슬라이스 · 정해진 사건과 날짜만 진행합니다. 연간 본편이나 정식 출시판이 아닙니다.']
    data=guidance_data(state,catalog)
    result=[('확정 규칙: 플레이어 행/상대 열 · 80 이상 진입 · 좁은 B 엔딩. 콘텐츠는 개발 검증용입니다.' if catalog['raw'].get('approvedRules') else '개발 QA: 초기 호감과 후보 비교는 검증용입니다. 정식 MBTI·엔딩 규칙은 미승인입니다.'),
            '현재 일정 활동 %d/%d · 남은 연간 활동 자리 %d' % (state['calendar']['activitySpent'],activity_budget(state,catalog),data['remainingActivitySlots']),
            '마지막 활동·조사 가능일: '+data['activityDeadline']+' · 종장 당일 활동 0회',
            '조사와 나인기·관계 활동은 같은 활동 자리를 씁니다. 쉬기도 1회를 사용합니다.']
    if not state['route']['chosenRouteID'] and state.get('ending') is None:
        result.append('가을 시험 완료 직후 후보를 확인합니다. 그날의 활동은 후보 확인 뒤에 열립니다.')
    if state['mode']=='agenda':
        for cid,value in data['maxPotentialReleasedActivitiesOnly'].items():
            if state['relationships'][cid]['flags'].get('introduced'):
                result.append('%s: 지금 열린 미사용 활동만 모두 좋게 선택했을 때 호감 상한 %d (미래 필수 보상 제외, 공유 자리 필요)' % (catalog['casts'][cid]['name'],value))
    if date_for(state,catalog)==data['activityDeadline']:
        result.append('오늘이 마지막 조사 기회입니다. 날짜를 넘기면 추가 단서를 얻을 수 없습니다.')
    if data['investigationComplete'] and not state['flags'].get('identity_revealed'):
        result.append('자료 대조를 마쳤습니다. 정체를 밝힐지는 종장의 별도 선택입니다.')
    return result

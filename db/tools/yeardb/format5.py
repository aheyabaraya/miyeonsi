"""Production conversion of a compiled annual catalog to format 5."""
import copy
import json
import pathlib

DROP_TOP = ('events', 'narrativeModule', 'speakers', 'casts', 'calendarEntries')


def convert(catalog, seed_dir, save_contract):
    import format5_event
    raw = catalog['raw']
    texts = {}
    seed_dir = pathlib.Path(seed_dir)
    def rows(table):
        path = seed_dir / (table + '.jsonl')
        return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()] if path.exists() else []
    line_rows, keys_by_line = {}, {}
    for table in ('event_line', 'emotion_line', 'memory_line', 'emotion_shift_line', 'stage_tail_line', 'event_outcome_line'):
        for line in rows(table):
            if line.get('text_key'):
                line_rows[line['text_key']] = line
                keys_by_line[line['line_id']] = line['text_key']
    variants = {}
    for line in rows('line_variant'):
        key = line.get('text_key') or keys_by_line.get(line.get('line_id'))
        if key:
            variants.setdefault(key, {})[line['speech_tier']] = line['text']

    def put(key, value):
        entry = {'base': value}
        seed = line_rows.get(key)
        if seed and seed.get('base_tier') is not None:
            entry['baseTier'] = seed['base_tier']
        extra = {tier: text for tier, text in variants.get(key, {}).items() if tier != entry.get('baseTier')}
        if extra:
            entry['variants'] = extra
        if key in texts:
            if texts[key]['base'] != value:
                raise ValueError('Conflicting base text for key ' + key)
        else:
            texts[key] = entry
        return key

    story = {k: copy.deepcopy(v) for k, v in raw.items() if k not in DROP_TOP}
    story['format'] = 5
    story['narrativeProfiles'] = {cid: {'parameters': copy.deepcopy(p['parameters'])}
                                  for cid, p in catalog.get('narrativeProfiles', {}).items()}
    story['casts'] = []
    for cast in raw['casts']:
        row = {k: copy.deepcopy(v) for k, v in cast.items() if k != 'name'}
        row['nameKey'] = put('cast.%s.name' % cast['gameCastID'], cast['name'])
        story['casts'].append(row)
    story['speakers'] = {}
    for sid, speaker in raw['speakers'].items():
        row = {'actorID': speaker.get('actorID')}
        row['nameKey'] = put('speaker.%s.name' % sid, speaker['name']) if speaker.get('name') else None
        story['speakers'][sid] = row
    story['calendarEntries'] = []
    for entry in raw['calendarEntries']:
        row = {k: copy.deepcopy(entry[k]) for k in ('id', 'date', 'mandatoryEvents', 'allowActivities', 'activityBudget', 'scene')}
        row['titleKey'] = put('calendar.%s.title' % entry['id'], entry['title'])
        if entry.get('gapFromPrevious'):
            row['gapKey'] = put('calendar.%s.gap' % entry['id'], entry['gapFromPrevious'].get('textDraft', ''))
        story['calendarEntries'].append(row)
    story['events'] = []
    notes = {'format': 1, 'events': {}}
    for eid, event in catalog['events'].items():
        row = format5_event.copy_fields(event, save_contract.classify, save_contract.ContractError)
        original = next(e for e in raw['events'] if e['id'] == eid)
        def is_doc(field):
            try:
                return save_contract.classify('events[].' + field) == 'D'
            except save_contract.ContractError:
                return False  # Container fields are classified by their children.
        memo = {k: copy.deepcopy(v) for k, v in original.items() if is_doc(k)}
        notes['events'][eid] = memo
        row['titleKey'] = put('event.%s.title' % eid, event['title'])
        format5_event.encode_display(row, eid, put)
        row['beats'] = []
        beat_ids = {}
        authored_beats = original.get('beatChain') or []
        if authored_beats:
            for beat in authored_beats:
                item = {k: copy.deepcopy(beat[k]) for k in format5_event.BEAT_FIELDS if k in beat}
                format5_event.encode_display(item, eid + '.' + beat['id'], put)
                row['beats'].append(item)
        row['start'] = event['start']
        row['nodes'] = []
        for nid, node in catalog['nodes'].items():
            if node['eventID'] != eid:
                continue
            beat_key = (node.get('beat') or authored_beats[0]['id']) if authored_beats else (node['scene'], bool(node.get('classScene')))
            if not authored_beats and beat_key not in beat_ids:
                bid = 'b%d' % len(beat_ids)
                beat_ids[beat_key] = bid
                beat = {'id': bid, 'order': (len(beat_ids)) * 100, 'scene': node['scene']}
                if beat_key[1]:
                    beat['classScene'] = True
                row['beats'].append(beat)
            beat_id = beat_key if authored_beats else beat_ids[beat_key]
            out = {'id': nid, 'kind': node['kind'], 'beat': beat_id, 'scene': node['scene']}
            expected_active = (next(b for b in row['beats'] if b['id'] == beat_id).get('activeCastIDs', event.get('activeCastIDs', []))
                               if authored_beats else event.get('activeCastIDs', []))
            if node['activeCastIDs'] != expected_active:
                raise ValueError('Node active casts differ from event: ' + nid)
            if node.get('pose', 'neutral') != 'neutral':
                out['pose'] = node['pose']
            if node['kind'] == 'dialogue':
                key = node.get('textKey')
                key = key if key in line_rows else 'line.' + nid
                out.update(speaker=node['speaker'], next=node['next'], textKey=put(key, node['text']))
                for k in ('condition', 'reactionOf', 'emotionTag'):
                    if node.get(k) is not None:
                        out[k] = copy.deepcopy(node[k])
                if node.get('variants'):
                    # Keyed lines of a reaction line (F157): key + text key; speech tiers ride in the text table.
                    out['variants'] = []
                    for variant in node['variants']:
                        vkey = variant.get('textKey')
                        vkey = vkey if vkey in line_rows else 'line.%s.%s' % (nid, variant['key'])
                        out['variants'].append({'key': variant['key'], 'textKey': put(vkey, variant['text'])})
            elif node['kind'] == 'choice':
                out['promptKey'] = put('prompt.' + nid, node['prompt'])
                out['options'] = []
                for o in node['options']:
                    opt_row = {'id': o['id'], 'textKey': put('option.' + o['id'], o['text']), 'next': o['next'],
                               'requires': copy.deepcopy(o.get('requires')), 'effects': copy.deepcopy(o.get('effects', [])),
                               'displayOrder': o.get('displayOrder', 0)}
                    if o.get('emotionShift'):
                        opt_row['emotionShift'] = copy.deepcopy(o['emotionShift'])   # F149 lookup (structure)
                    out['options'].append(opt_row)
            elif node['kind'] == 'branch':
                out.update(cases=copy.deepcopy(node['cases']), otherwise=node['otherwise'])
            row['nodes'].append(out)
        story['events'].append(row)
    return story, {'format': 1, 'language': 'ko', 'text': texts}, notes

"""Test-only converter: today's compiled catalog -> content format 5 files.

The real format-5 files come from db-schema's export (design 18.5 step 2).
This converter exists so the runtime can prove, before that export lands,
that a format-5 catalog plays exactly like today's catalog.
"""
import copy
import format5_event
import save_contract

DROP_TOP = ('events', 'narrativeModule', 'speakers', 'casts', 'calendarEntries')


def convert(catalog):
    raw = catalog['raw']
    texts = {}

    def put(key, value):
        assert key not in texts, key
        texts[key] = {'base': value}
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
    for eid, event in catalog['events'].items():
        row = format5_event.copy_fields(event, save_contract.classify, save_contract.ContractError)
        row['titleKey'] = put('event.%s.title' % eid, event['title'])
        format5_event.encode_display(row, eid, put)
        chain = event.get('beatChain') or []
        if chain:
            # F16 multi-beat events: one format-5 beat per authored beat (presentation fields kept).
            row['beats'] = []
            for beat in chain:
                item = {k: copy.deepcopy(beat[k]) for k in format5_event.BEAT_FIELDS if k in beat}
                format5_event.encode_display(item, eid + '.' + beat['id'], put)
                row['beats'].append(item)
        else:
            row['beats'] = [{'id': 'b0', 'order': 100, 'scene': event['scene']}]
        row['start'] = event['start']
        row['nodes'] = []
        for nid, node in catalog['nodes'].items():
            if node['eventID'] != eid:
                continue
            out = {'id': nid, 'kind': node['kind'], 'beat': node.get('beat') or 'b0', 'scene': node['scene']}
            if not chain:
                assert node['scene'] == event['scene'] and node['activeCastIDs'] == event.get('activeCastIDs', []), nid
            if node.get('pose', 'neutral') != 'neutral':
                out['pose'] = node['pose']
            if node['kind'] == 'dialogue':
                out.update(speaker=node['speaker'], next=node['next'], textKey=put('line.' + nid, node['text']))
                for k in ('condition', 'reactionOf', 'emotionTag'):
                    if node.get(k) is not None:
                        out[k] = copy.deepcopy(node[k])
                if node.get('variants'):   # keyed lines of a reaction line (F157), as db/tools/yeardb/format5.py
                    out['variants'] = [{'key': v['key'], 'textKey': put('line.%s.%s' % (nid, v['key']), v['text'])}
                                       for v in node['variants']]
            elif node['kind'] == 'choice':
                out['promptKey'] = put('prompt.' + nid, node['prompt'])
                out['options'] = []
                for o in node['options']:
                    item = {'id': o['id'], 'textKey': put('option.' + o['id'], o['text']), 'next': o['next'],
                            'requires': copy.deepcopy(o.get('requires')), 'effects': copy.deepcopy(o.get('effects', [])),
                            'displayOrder': o.get('displayOrder', 0)}
                    if o.get('emotionShift'):   # F149 lookup, as the production converter
                        item['emotionShift'] = copy.deepcopy(o['emotionShift'])
                    out['options'].append(item)
            elif node['kind'] == 'branch':
                out.update(cases=copy.deepcopy(node['cases']), otherwise=node['otherwise'])
            row['nodes'].append(out)
        story['events'].append(row)
    return story, {'format': 1, 'language': 'ko', 'text': texts}

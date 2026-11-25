"""Test-only converter: today's compiled catalog -> content format 5 files.

The real format-5 files come from db-schema's export (design 18.5 step 2).
This converter exists so the runtime can prove, before that export lands,
that a format-5 catalog plays exactly like today's catalog.
"""
import copy

KEEP_EVENT = ('id', 'type', 'gameCastID', 'effectTargets', 'activeCastIDs', 'repeatPolicy', 'stageBinding',
              'displayOrder', 'availability', 'activity', 'activityCost', 'onComplete', 'onEnter',
              'presence', 'conclusion', 'checkpoint', 'ladder')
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
        row = {k: copy.deepcopy(event[k]) for k in KEEP_EVENT if k in event}
        row['titleKey'] = put('event.%s.title' % eid, event['title'])
        row['beats'] = [{'id': 'b0', 'order': 100, 'scene': event['scene']}]
        row['start'] = event['start']
        row['nodes'] = []
        for nid, node in catalog['nodes'].items():
            if node['eventID'] != eid:
                continue
            out = {'id': nid, 'kind': node['kind'], 'beat': 'b0', 'scene': node['scene']}
            assert node['scene'] == event['scene'] and node['activeCastIDs'] == event.get('activeCastIDs', []), nid
            if node.get('pose', 'neutral') != 'neutral':
                out['pose'] = node['pose']
            if node['kind'] == 'dialogue':
                out.update(speaker=node['speaker'], next=node['next'], textKey=put('line.' + nid, node['text']))
                for k in ('condition', 'reactionOf', 'emotionTag'):
                    if node.get(k) is not None:
                        out[k] = copy.deepcopy(node[k])
            elif node['kind'] == 'choice':
                out['promptKey'] = put('prompt.' + nid, node['prompt'])
                out['options'] = [{'id': o['id'], 'textKey': put('option.' + o['id'], o['text']), 'next': o['next'],
                                   'requires': copy.deepcopy(o.get('requires')), 'effects': copy.deepcopy(o.get('effects', [])),
                                   'displayOrder': o.get('displayOrder', 0)} for o in node['options']]
            elif node['kind'] == 'branch':
                out.update(cases=copy.deepcopy(node['cases']), otherwise=node['otherwise'])
            row['nodes'].append(out)
        story['events'].append(row)
    return story, {'format': 1, 'language': 'ko', 'text': texts}

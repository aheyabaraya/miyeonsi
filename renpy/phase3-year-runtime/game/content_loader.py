"""Content format 5 loader (design 18): structure file + one text table.

story.json  - structure only (IDs, graph, conditions, effects, rules); every
              displayed string is a `...Key` into the text table.
text.ko.json - {"format": 1, "language": "ko", "text": {key: {"base",
              "baseTier"?, "variants"?}}}; speech variants per F20/J6.

The loader fills base text into the familiar catalog fields (names, titles,
node text) so p2_core progression stays the same, and keeps the whole table as
raw['textTable'] for wording variants. Pure and standard-library only.
"""
import copy
import p2_core
import format5_event

STORY_FORMAT = 5
TEXT_FORMAT = 1


def build_raw(story, texts):
    require = p2_core.require
    require(isinstance(story, dict) and story.get('format') == STORY_FORMAT, 'Unsupported story format')
    require(isinstance(texts, dict) and texts.get('format') == TEXT_FORMAT and texts.get('language') == 'ko'
            and isinstance(texts.get('text'), dict), 'Unsupported text table')
    table = texts['text']
    for key, entry in table.items():
        require(isinstance(entry, dict) and isinstance(entry.get('base'), str) and set(entry) <= {'base', 'baseTier', 'variants'},
                'Invalid text entry: ' + str(key))
        require(entry.get('baseTier') in (None,) + p2_core.VARIANT_TIERS, 'Invalid base tier: ' + str(key))
        variants = entry.get('variants', {})
        require(isinstance(variants, dict) and set(variants) <= set(p2_core.VARIANT_TIERS)
                and entry.get('baseTier') not in variants and all(isinstance(v, str) and v for v in variants.values()),
                'Invalid text variants: ' + str(key))
    used = set()

    def text(key, allow_empty=False):
        require(isinstance(key, str) and key in table, 'Missing text key: ' + str(key))
        used.add(key)
        value = table[key]['base']
        require(allow_empty or value, 'Empty text: ' + key)
        return value

    raw = copy.deepcopy(story)
    raw['textTable'] = copy.deepcopy(table)
    for cast in raw['casts']:
        cast['name'] = text(cast['nameKey'])
    for speaker in raw['speakers'].values():
        speaker['name'] = text(speaker['nameKey']) if speaker.get('nameKey') else ''
    for entry in raw['calendarEntries']:
        entry['title'] = text(entry['titleKey'])
        if entry.get('gapKey'):
            entry['gapFromPrevious'] = {'textDraft': text(entry['gapKey'], allow_empty=True)}
    for event in raw['events']:
        event['title'] = text(event.pop('titleKey'))
        format5_event.decode_display(event, text)
        beats = {b['id']: b for b in event.get('beats', [])}
        require(beats and len(beats) == len(event['beats']), 'Event needs uniquely named beats: ' + event['id'])
        for beat in beats.values():
            format5_event.decode_display(beat, text)
        first = min(event['beats'], key=lambda b: (b['order'], b['id']))
        event['scene'] = first['scene']
        for node in event.get('nodes', []):
            beat = beats.get(node.get('beat'))
            require(beat is not None, 'Node beat unknown: ' + str(node.get('id')))
            node['scene'] = beat['scene']
            if beat.get('classScene'):
                node['classScene'] = True
            if node.get('kind') == 'dialogue':
                node['text'] = text(node['textKey'])
                for variant in node.get('variants') or []:
                    variant['text'] = text(variant['textKey'])
            elif node.get('kind') == 'choice':
                node['prompt'] = text(node['promptKey'])
                for option in node['options']:
                    option['text'] = text(option['textKey'])
    unused = sorted(set(table) - used)
    require(not unused, 'Unused text keys: ' + ', '.join(unused[:5]))
    return raw


def build_catalog(story, texts):
    return p2_core.compile_catalog(build_raw(story, texts))

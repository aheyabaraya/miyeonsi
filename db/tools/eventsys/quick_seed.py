"""Regenerate the two draft quick endings from their authored source."""
import copy
import json

from .model import ROOT
from .scene_seed import SEED, _load, _save

SOURCE = 'docs/design/quick-ending/quick-endings.json'
TABLES = ('ending', 'event', 'event_cast_binding', 'template_beat', 'event_line', 'choice', 'choice_option')


def build():
    source = json.loads((ROOT / SOURCE).read_text(encoding='utf-8'))
    drafts = source['endings']
    event_ids = {row['eventID'] for row in drafts}
    ending_ids = {row['endingID'] for row in drafts}
    tables = {name: _load(name) for name in TABLES}
    for name, rows in tables.items():
        tables[name] = [row for row in rows if row.get('event_id') not in event_ids
                        and row.get('ending_id') not in ending_ids]
    next_order = max(row['sort_order'] for row in tables['ending']) + 1
    next_display = max(row['display_order'] for row in tables['event']) + 1
    ending_example = next(row for row in _load('ending') if row['kind'] == 'early_close')
    event_example = next(row for row in _load('event') if row['type'] == 'ending')
    beat_example = _load('template_beat')[0]
    line_example = _load('event_line')[0]
    option_example = _load('choice_option')[0]
    for index, draft in enumerate(drafts):
        eid, cid, ending_id = draft['eventID'], draft['castID'], draft['endingID']
        row = dict(ending_example, ending_id=ending_id, route_id=None, cast_id=cid, kind='quick',
                   event_id=eid, content_scope='annual-development-only', official=0,
                   sort_order=next_order + index)
        tables['ending'].append(row)
        event = copy.deepcopy(event_example)
        event.update(event_id=eid, title=draft['title'], cast_id=cid, purpose=draft['purpose'],
                     scene_id=draft['beats'][0]['scene'], display_order=next_display + index,
                     not_before=None, not_after=None, requires_introduction=None,
                     requires_world_flag_id=None, requires_selected_route_id=None, open_condition_id=None,
                     resolved_ending_id=ending_id, activity_cost=None)
        extra = event['extra_json']
        extra['status'] = dict(extra['status'], authored='full_scene_draft',
                               writer='Claude (prototype exception route)')
        extra['sourceIDs'] = [SOURCE]
        extra['endingID'] = ending_id
        extra['beatContract'] = ['entry', 'choice beat 1', 'choice beat 2', 'ending beat']
        extra['minimumDialogueLines'] = sum(len(beat['lines']) for beat in draft['beats'])
        extra.pop('reasonVariants', None)
        extra.pop('entryVariantContract', None)
        tables['event'].append(event)
        tables['event_cast_binding'].append({'event_id': eid, 'cast_id': cid, 'role': 'active', 'seq': 0})
        for beat_index, beat in enumerate(draft['beats']):
            bid = eid + '.' + beat['key']
            beat_row = copy.deepcopy(beat_example)
            beat_row.update(beat_id=bid, event_id=eid, order_key=beat_index * 100,
                            title=beat['spot'], scene_id=beat['scene'],
                            extra_json={'activeCastIDs': beat['activeCastIDs']}, stage_split=0,
                            location_id=None, season=None, weather=None, time_of_day=None,
                            situation_tag_id=None, focus_from_beat_id=None, note=None, source=SOURCE)
            tables['template_beat'].append(beat_row)
            for line_index, line in enumerate(beat['lines'], 1):
                lid = f'{bid}.line.{line_index:03d}'
                line_row = dict(line_example, line_id=lid, event_id=eid, beat_id=bid,
                                section='body', option_id=None, reason_variant=None, seq=line_index-1,
                                speaker_id=line['speaker'], text=line['text'], base_tier=None,
                                emotion_tag=None, stage=None, text_key=lid, condition_id=None)
                tables['event_line'].append(line_row)
            if 'prompt' not in beat:
                continue
            tables['choice'].append({'event_id': eid, 'beat_id': bid,
                                     'choice_id': bid + '.decision', 'prompt': beat['prompt'],
                                     'choice_family': 'authored'})
            for option_index, option in enumerate(beat['options']):
                oid = bid + '.choice.' + option['key']
                option_row = copy.deepcopy(option_example)
                option_row.update(option_id=oid, event_id=eid, beat_id=bid,
                                  display_order=option_index, appeal=None, intent_id=None,
                                  favors_slot=None, soothe_for_emotion=None, flow='next_beat',
                                  text=option['text'], text_key=oid+'.label', requires_condition_id=None,
                                  visible_when_condition_id=None, enabled_when_condition_id=None,
                                  response_contract=None,
                                  extra_json={'nextContract': 'next beat or event wrap-up',
                                              'effectApplication': 'choose transaction exactly once; re-render/load/replay do not apply',
                                              'authoredDialogueStatus': 'draft_lines_voice_check_pending'})
                tables['choice_option'].append(option_row)
                for reaction_index, line in enumerate(option['reactions'], 1):
                    lid = f'{oid}.line.{reaction_index:03d}'
                    line_row = dict(line_example, line_id=lid, event_id=eid, beat_id=None,
                                    section='response', option_id=oid, reason_variant=None,
                                    seq=reaction_index-1, speaker_id=line['speaker'], text=line['text'],
                                    base_tier=None, emotion_tag=None, stage=None,
                                    text_key=lid, condition_id=None)
                    tables['event_line'].append(line_row)
    keys = {'ending': lambda r: r['ending_id'], 'event': lambda r: r['event_id'],
            'event_cast_binding': lambda r: (r['event_id'], r['role'], r['cast_id']),
            'template_beat': lambda r: r['beat_id'], 'event_line': lambda r: r['line_id'],
            'choice': lambda r: (r['event_id'], r['beat_id']), 'choice_option': lambda r: r['option_id']}
    for name in TABLES:
        _save(name, tables[name], keys[name])
    return {'endings': len(drafts), 'events': len(drafts),
            'lines': sum(len(beat['lines']) + sum(len(opt['reactions']) for opt in beat.get('options', []))
                         for draft in drafts for beat in draft['beats'])}

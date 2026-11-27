"""Base cell and assignment count from prototype fixture dimensions."""
from .model import events, jsonl, prototype_data
from .simulate import all_paths


def calculate():
    data = events()
    per_event = {event['eventID']: sum(len(beat['slots']) if beat['slots'] != ['@focus'] else
                                      len({row['cast'] for rows in event['slotCandidates'].values() for row in rows})
                                      for beat in event['beats']) for event in data}
    beat_heroine = sum(per_event.values())
    beats = sum(len(event['beats']) for event in data)
    heroines = len({row['cast'] for rows in data[0]['slotCandidates'].values() for row in rows})
    ladder_heroines = heroines - 1
    ladder = prototype_data()['ladder']
    rungs = len(ladder['thresholds'])
    # beatsPerRung is one count for every rung or a list per rung (F83 pacing data); counts use the mean.
    beats = ladder['beatsPerRung']
    beats_per_rung = sum(beats) / rungs if isinstance(beats, list) else beats
    blocks = {
        'common_reactions': beat_heroine * 3,
        'common_bodies': beats,
        'entrances': len(data) * heroines,
        'conclusions': len(data) * heroines * 3,
        'ladder': ladder_heroines * rungs * beats_per_rung * 4,
        'reconcile': heroines * 4,
        'warnings': heroines,
        'emotion_inserts': heroines * len(jsonl('emotion')),
        'memory_inserts': heroines * 4,
        'farewell': 2,
    }
    heroine_runs = beat_heroine + ladder_heroines * rungs * beats_per_rung + heroines
    return {'per_event_beat_present': per_event, 'beat_present': beat_heroine, 'blocks': blocks,
            'path_counts': all_paths(),
            'base_cells': sum(blocks.values()), 'heroine_runs': heroine_runs,
            'bundle_runs': heroines, 'narration_runs': 8,
            'total_runs': heroine_runs + heroines + 8,
            'with_body_drafts': heroine_runs + heroines + 8 + beats + ladder_heroines * rungs * beats_per_rung + heroines,
            'stage_split_reactions': None, 'stage_split_total': None,
            'stage_split_reason': 'Requires stage reachability per beat; not derivable from base event data'}

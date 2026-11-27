"""Event settlement matching the flow-event rules in p2_core."""
from .model import jsonl


def outcome(delta_sum):
    rule = jsonl('rule_event_outcome')[0]
    if delta_sum >= rule['good_min_sum']:
        return 'good'
    if delta_sum <= rule['bad_max_sum']:
        return 'bad'
    return 'same'


def settle(relationships, event_id, tracked, checkpoint=None, conclusion=True):
    """Mutate simple {cast: {affection, flags}} rows; tracked is {cast: deltaSum}."""
    dropout = jsonl('rule_dropout')[0]
    results = {cid: outcome(delta) for cid, delta in tracked.items()}
    dropped = []
    def drop(cid):
        flags = relationships[cid]['flags']
        if not flags.get('dropped'):
            flags['dropped'] = True
            dropped.append(cid)
    if conclusion:
        for cid, result in results.items():
            if result in ('good', 'bad'):
                relationships[cid]['flags'][f'concl.{event_id}.{result}'] = True
    for cid in sorted(tracked):
        flags = relationships[cid]['flags']
        if results[cid] == 'bad':
            if flags.get('trend.down1'):
                drop(cid)
            else:
                flags['trend.down1'] = True
        elif results[cid] == 'good':
            flags.pop('trend.down1', None)
    for cid in sorted(relationships):
        row = relationships[cid]
        flags = row['flags']
        if not flags.get('introduced'):
            continue
        if row['affection'] >= dropout['floor_after_reached']:
            flags['reached20'] = True
        if flags.get('reached20') and row['affection'] == 0:
            drop(cid)
    if checkpoint:
        for cid in sorted(relationships):
            row = relationships[cid]
            flags = row['flags']
            if not flags.get('introduced') or flags.get('dropped'):
                continue
            if checkpoint.get('keepMin') is not None and row['affection'] < checkpoint['keepMin']:
                flags['cut'] = True
            if checkpoint.get('contenderMin') is not None:
                if row['affection'] >= checkpoint['contenderMin'] and not flags.get('cut'):
                    flags['contender'] = True
                else:
                    flags.pop('contender', None)
    return {'outcomes': results, 'newlyDropped': dropped}


def end_emotion(active):
    return {'endemo': active, 'emotion': None}


def all_departed(relationships, route_casts):
    casts = list(route_casts)
    return bool(casts) and all(relationships[cid]['flags'].get('dropped') or
                               relationships[cid]['flags'].get('cut') for cid in casts)


def close_year(relationships, route_casts):
    """Resolve the first departure close using seed order, breaking ties by that order."""
    if not all_departed(relationships, route_casts):
        raise ValueError('Route heroines have not all departed')
    rule = jsonl('rule_quick_ending')
    minimum = rule[0]['min_affection'] if rule else None
    best = None
    if minimum is not None:
        for ending in sorted((r for r in jsonl('ending') if r['kind'] == 'quick'),
                             key=lambda r: r['sort_order']):
            cid = ending['cast_id']
            row = relationships[cid]
            flags = row['flags']
            affection = row['affection']
            if (flags.get('introduced') and not flags.get('dropped') and not flags.get('cut') and
                    affection >= minimum and (best is None or affection > best[0])):
                best = (affection, cid)
    return {'ending': 'quick' if best else 'early_close', 'cast': best[1] if best else None}

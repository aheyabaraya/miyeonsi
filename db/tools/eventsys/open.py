"""Prototype availability, presence and boundary checks."""
import datetime
from .model import cast_data, csv_rows, prototype_data


def checkpoint(month):
    rows = csv_rows('checkpoints.csv')
    row = next(r for r in rows if r['when'].startswith(month))
    return {'presenceFloor': int(row['presence_floor']) if row['presence_floor'] else None,
            'keepMin': int(row['keep_min_cut_below']) if row['keep_min_cut_below'] else None,
            'contenderMin': int(row['contender_min']) if row['contender_min'] else None}


def ladder(rung, affection, completed, met=True, walk=False, dropped=False, cut=False, date=None, last=None):
    """Rung `rung` opens when the affection threshold is met (rung 1 also by the March walk memory),
    the previous rung is done and, with a date (F83 pacing data): not before the rung's `earliest`
    date and at least `minGapDays` after the previous rung (`last`)."""
    if dropped or cut or not met:
        return False
    data = prototype_data()['ladder']
    thresholds = data['thresholds']
    if not (1 <= rung <= len(thresholds) and (affection >= thresholds[rung-1] or (rung == 1 and walk)) and completed >= rung-1):
        return False
    if date is not None:
        earliest = data.get('earliest') or [None] * len(thresholds)
        if earliest[rung-1] and date < earliest[rung-1]:
            return False
        if last and data.get('minGapDays') and \
                (datetime.date.fromisoformat(date) - datetime.date.fromisoformat(last)).days < data['minGapDays']:
            return False
    return True


def reconcile(flags):
    return bool(flags.get('endemo.sulk'))


def warning(flags):
    return bool(flags.get('trend.down1') and not flags.get('dropped'))


def presence(relationships, ladder_done, month):
    slots = cast_data()['slots']
    floor = checkpoint(month)['presenceFloor']
    eligible = {cid: row for cid, row in relationships.items() if not row['flags'].get('dropped')
                and not row['flags'].get('cut') and (floor is None or row['affection'] >= floor)}
    main = slots['@main']
    result = [main] if main in eligible else []
    a, b = slots['@a'], slots['@b']
    if a not in eligible and b not in eligible:
        return result
    if a in eligible and b not in eligible:
        return result + [a]
    if b in eligible and a not in eligible:
        return result + [b]
    na, nb = ladder_done.get(a, 0), ladder_done.get(b, 0)
    if na and nb or (not na and not nb and eligible[a]['affection'] >= 40 and eligible[b]['affection'] >= 40):
        return result + [a, b]
    if na or nb:
        return result + [a if na else b]
    return result + [a if eligible[a]['affection'] >= eligible[b]['affection'] else b]


def focus(relationships, ladder_done):
    slots = cast_data()['slots']
    return sorted((slots['@a'], slots['@b']), key=lambda c: (-ladder_done.get(c,0), -relationships[c]['affection'], c))[0]


def boundary(row):
    return row['affection'] >= 80 and not row['flags'].get('dropped') and not row['flags'].get('cut')

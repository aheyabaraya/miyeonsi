"""F175 emotion override: the batch review's correction of the emotion one option lights for one heroine.

Founder 2026-12-01: emotion fit, context and line meaning are judged by a model, not by code. The batch review over an
event's generated lines (agentq, manuscript_gate.v5) may correct the emotion an option x heroine cell lights; the
correction applies at once, recorded with its run, reason and a revert path (docs/design/generation-frame/README.md 18).

The correction is data the rules read. Rows of the seed table `emotion_override` (option_id, cast_id, emotion_id or
NULL = none, run_id, reason, applied_at) are written only by agentq and read here. annotate() puts them on the
calculator events every rule caller loads (model.events, model.heroine_events) as
`option['emotionOverride'] = {slot: emotion | 'none'}`. rules.score gives that tag precedence over the trap tag, the
option tag, jealousy, the type and relationship tables and every fallback; an explicit 'none' lights nothing. The score
is never changed here, and the emotion still lights only at a score it allows (emotion.allowed_deltas).

The game never calls a model: the override reaches the game through the rule results seed-scenes exports (the
emotionShift rows) and through the reaction lines regenerated from the refreshed cards.

The seed directory is the repository seed unless MIYEONSI_SEED_DIR names another (agentq sets it to its --seed-dir, so
a copy of the queue reads the copy's overrides).
"""
import json
import os
import pathlib

NONE = 'none'
ENV = 'MIYEONSI_SEED_DIR'
TABLE = 'emotion_override'


def path(seed_dir=None):
    from .model import SEED
    return pathlib.Path(seed_dir or os.environ.get(ENV) or SEED) / f'{TABLE}.jsonl'


def rows(seed_dir=None):
    p = path(seed_dir)
    if not p.is_file():
        return []
    return [json.loads(line) for line in p.read_text(encoding='utf-8').splitlines() if line.strip()]


def table(seed_dir=None):
    """{(optionID, castID): emotion | 'none'}"""
    return {(r['option_id'], r['cast_id']): (r['emotion_id'] or NONE) for r in rows(seed_dir)}


def option_ids(event):
    """[(beat, option, game option ID)] of one calculator event (the IDs reach.cells and the cards use)."""
    from . import event_table
    game_event = event_table.entry(event['eventID'])['gameEventID']
    out = []
    for beat in event['beats']:
        for option in beat.get('options') or ():
            out.append((beat, option, f'{game_event}.{beat["beatID"].split(".")[1]}.choice.{option["key"]}'))
    return out


def annotate(events, seed_dir=None):
    """Put the overrides on the options of these calculator events. Returns the (optionID, castID) keys it placed."""
    found = table(seed_dir)
    placed = set()
    if not found:
        return placed
    from .model import cast_data
    for event in events:
        slots = cast_data(event)['slots']
        for _beat, option, oid in option_ids(event):
            option.pop('emotionOverride', None)
            for slot, cid in slots.items():
                if (oid, cid) in found:
                    option.setdefault('emotionOverride', {})[slot] = found[(oid, cid)]
                    placed.add((oid, cid))
    return placed


def unplaced(seed_dir=None):
    """Override rows that match no option x bound heroine of the registered events (a stale correction)."""
    from .model import registered_events
    placed = set()
    found = table(seed_dir)
    for event in registered_events():
        slots = cast_data_slots(event)
        for _beat, _option, oid in option_ids(event):
            placed |= {(oid, cid) for cid in slots.values() if (oid, cid) in found}
    return sorted(set(found) - placed)


def cast_data_slots(event):
    from .model import cast_data
    return cast_data(event)['slots']

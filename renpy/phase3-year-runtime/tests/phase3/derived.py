"""Expected counts derived from data, so registering content never means editing a pin (Founder 2026-11-28).

Registering a heroine or a heroine event adds events, choices, calendar days and casts. Tests that pinned those
numbers (58 events, 185 choices, 16 days, 16 casts) failed after every registration and were re-pinned by hand
(PR #51, #59, #60). The expectations are derived instead:

  * FROZEN: the original annual events and their choices never change (51 events, 101 choices); registered content only
    adds beat-chain events and quick endings, which carry `beatChain` in year.json.
  * EVENT TABLE: every event of docs/design/scene-fill/event-table.json that the seed plays is one beat-chain event of
    year.json; the quick endings are the other beat-chain events.
  * SEED: calendar days and casts are the rows of db/seed (year.json is the export of that seed).

A count that does not match is a real finding: an event the table registers but the game lacks, or the reverse.
"""
import json
from pathlib import Path

RUNTIME = Path(__file__).resolve().parents[2]
REPO = RUNTIME.parents[1]
FROZEN_ANNUAL_EVENTS = 51
FROZEN_ANNUAL_CHOICES = 101
FROZEN_ANNUAL_CONDITIONS = 125   # condition-bearing nodes of the original annual events


def _seed(name):
    path = REPO / 'db/seed' / (name + '.jsonl')
    return [json.loads(l) for l in path.read_text(encoding='utf-8').splitlines() if l.strip()]


def table_events():
    """Game event IDs of the event table that the seed plays."""
    seeded = {r['event_id'] for r in _seed('event')}
    rows = json.loads((REPO / 'docs/design/scene-fill/event-table.json').read_text(encoding='utf-8'))['events']
    return {row['gameEventID'] for row in rows if row['gameEventID'] in seeded}


def beat_events(raw):
    return [e for e in raw['events'] if e.get('beatChain')]


def quick_endings():
    """Game event IDs of the quick endings (their authored source, docs/design/quick-ending/quick-endings.json)."""
    path = REPO / 'docs/design/quick-ending/quick-endings.json'
    return {row['eventID'] for row in json.loads(path.read_text(encoding='utf-8'))['endings']}


def choice_ids(event):
    """Choice option IDs of one year.json event: its own choice and one per beat of a beat chain."""
    found = [event['choice']] if event.get('choice') else []
    found += [beat['choice'] for beat in event.get('beatChain', []) if beat.get('choice')]
    return {option['id'] for choice in found for option in choice['options']}


def expected(raw):
    """What year.json (and a catalog built from it) must contain, derived from the table and the seed."""
    registered = table_events() | quick_endings()
    return {
        'events': FROZEN_ANNUAL_EVENTS + len(registered),
        'beatEvents': registered,
        'choices': FROZEN_ANNUAL_CHOICES + sum(len(choice_ids(e)) for e in raw['events'] if e['id'] in registered),
        'calendarDays': len(_seed('calendar_entry')),
        'casts': len(_seed('cast')),
    }

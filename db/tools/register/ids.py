"""ID registries: allocate IDs and refuse a collision with any registry that holds IDs.

A registration allocates cast, member, speaker, actor, event, beat-prefix and calendar IDs. The same ID can live in
several files (the seed, the event table, the relation source, the agent registry, retired IDs), and a collision in
any one of them is what broke the last heroine registration (a duplicate `cast.02`). `Registry` reads all of them
from one repository root, so a scratch copy or the real tree gives the same answer.
"""
import json
import pathlib
import re

from .core import ROOT, RegisterError

CAST = re.compile(r'^cast\.([0-9]{2})$')
MEMBER = re.compile(r'^M([0-9]{2})$')


class Registry:
    def __init__(self, root=ROOT):
        self.root = pathlib.Path(root)
        seed = lambda name: self._jsonl(self.root / 'db/seed' / (name + '.jsonl'))
        table = json.loads((self.root / 'docs/design/scene-fill/event-table.json').read_text(encoding='utf-8'))
        relations = json.loads((self.root / 'db/voice/relations.json').read_text(encoding='utf-8'))
        registry = json.loads((self.root / 'db/agent_registry.json').read_text(encoding='utf-8'))
        self.table = table
        self.relations = {r['castID']: r for r in relations['casts']}
        self.cast_rows = {r['cast_id']: r for r in seed('cast')}
        self.members = {r['member_id']: r for r in seed('member')}
        self.member_names = {r['member_id']: r['text'] for r in seed('member_name') if r['kind'] == 'full' and r['locale'] == 'ko'}
        self.events = {r['event_id'] for r in seed('event')}
        self.calendar = {r['entry_id']: r['date'] for r in seed('calendar_entry')}
        self.retired = {r['id']: r for r in seed('retired_id')}
        self.table_rows = table['events']
        self.templates = {}
        for rel in sorted({row['templateFile'] for row in self.table_rows if row['kind'] == 'heroine_short'}):
            for event in json.loads((self.root / rel).read_text(encoding='utf-8'))['events']:
                self.templates[event['eventID']] = event
        # Every place a cast ID is written down.
        self.cast_places = {
            'db/seed/cast.jsonl': set(self.cast_rows),
            'db/seed/cast_member_assignment.jsonl': {r['cast_id'] for r in seed('cast_member_assignment')},
            'db/seed/initial_profile_affection.jsonl': {r['cast_id'] for r in seed('initial_profile_affection')},
            'db/seed/actor_layout.jsonl': {r['cast_id'] for r in seed('actor_layout')},
            'db/seed/cast_asset.jsonl': {r['cast_id'] for r in seed('cast_asset')},
            'db/voice/relations.json': set(self.relations),
            'db/agent_registry.json persona': {r['castID'] for r in registry['persona']},
            'db/agent_registry.json voice': {r['castID'] for r in registry['voice']},
            'event table': set(table['commonSlots'].values()) | {row['castID'] for row in self.table_rows if 'castID' in row},
        }
        self.speakers = {r['speaker_id']: r for r in seed('speaker')} | {r['speaker_id']: r for r in self.cast_rows.values()}
        self.actors = {r['actor_id'] for r in seed('actor_layout')} | {r['actor_id'] for r in self.cast_rows.values() if r.get('actor_id')}

    @staticmethod
    def _jsonl(path):
        return [json.loads(l) for l in path.read_text(encoding='utf-8').splitlines() if l.strip()]

    # allocation -----------------------------------------------------------------------------------------
    def all_cast_ids(self):
        return set().union(*self.cast_places.values())

    def next_cast_number(self):
        numbers = [int(m.group(1)) for cid in self.all_cast_ids() if (m := CAST.match(cid))]
        return max(numbers, default=0) + 1

    def next_member_number(self):
        numbers = [int(m.group(1)) for mid in set(self.members) | set(self.retired) if (m := MEMBER.match(mid))]
        return max(numbers, default=0) + 1

    # collisions -----------------------------------------------------------------------------------------
    def cast_collisions(self, cast_id):
        found = [f'{cast_id} is already in {place}' for place, ids in self.cast_places.items() if cast_id in ids]
        if cast_id in self.retired:
            found.append(f'{cast_id} is a retired ID (db/seed/retired_id.jsonl)')
        return found

    def heroine_collisions(self, cast_id, member_id):
        """Collisions of one heroine's IDs (cast, member, speaker, actor) with every registry."""
        number = cast_id.split('.')[1]
        speaker, actor = 'm' + number, 'actor.m' + number
        found = self.cast_collisions(cast_id)
        if member_id in self.retired:
            found.append(f'{member_id} is a retired ID (db/seed/retired_id.jsonl)')
        if speaker in self.speakers:
            found.append(f'speaker {speaker} is already in db/seed/speaker.jsonl')
        if actor in self.actors:
            found.append(f'actor {actor} is already in db/seed/actor_layout.jsonl')
        return found

    def event_collisions(self, row):
        """Collisions of one event-table row's IDs (event, game event, beat prefix, owned prefixes, calendar day)."""
        found = []
        for other in self.table_rows:
            for key in ('eventID', 'gameEventID', 'prefix'):
                if other[key] == row[key]:
                    found.append(f'{key} {row[key]} is already in the event table ({other["eventID"]})')
            for mine in row['ownedPrefixes']:
                for theirs in other['ownedPrefixes']:
                    if mine == theirs or mine.startswith(theirs + '.') or theirs.startswith(mine + '.'):
                        found.append(f'owned prefix {mine} overlaps {theirs} ({other["eventID"]})')
        for mine in row['ownedPrefixes']:
            for event_id in sorted(self.events):
                if event_id == mine or event_id.startswith(mine + '.') or mine.startswith(event_id + '.'):
                    found.append(f'owned prefix {mine} overlaps the seed event {event_id}')
        if row['eventID'] in self.templates:
            found.append(f'eventID {row["eventID"]} already has a template')
        for key in ('eventID', 'gameEventID'):
            if row[key] in self.retired:
                found.append(f'{row[key]} is a retired ID')
        return found

    def check(self):
        """Consistency of the registries themselves (a cast written in one place and missing from another)."""
        problems = []
        for place in ('db/seed/cast_member_assignment.jsonl', 'db/seed/initial_profile_affection.jsonl',
                      'db/seed/actor_layout.jsonl', 'db/seed/cast_asset.jsonl'):
            for cid in sorted(self.cast_places[place] - set(self.cast_rows)):
                problems.append(f'{cid} is in {place} but not in db/seed/cast.jsonl')
        for cid in sorted(self.cast_places['event table'] - set(self.cast_rows)):
            problems.append(f'{cid} is in the event table but not in db/seed/cast.jsonl')
        for cid in sorted(set(self.cast_rows) - set(self.relations)):
            problems.append(f'{cid} is a seed cast without a row in db/voice/relations.json')
        for cid in sorted(self.cast_places['db/agent_registry.json persona'] ^ self.cast_places['db/agent_registry.json voice']):
            problems.append(f'{cid} is in only one of the agent registry persona and voice lists')
        for cid in sorted(self.cast_places['db/agent_registry.json persona'] - set(self.cast_rows)):
            problems.append(f'{cid} is in the agent registry but not in db/seed/cast.jsonl')
        return problems


def require_free(found):
    if found:
        raise RegisterError('ID collision, nothing was staged:\n  ' + '\n  '.join(found))

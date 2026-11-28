"""The change-store chapter rule, generated from the event table instead of written by hand in SQL.

Why this exists. The Supabase change store (`collab_changes`) used to carry the four prototype events in its CHECK
constraints, so the first review decision for a new heroine event failed with HTTP 400 and needed a hand-written
migration. The rule is now data: one row per event of docs/design/scene-fill/event-table.json in the table
`public.collab_chapters`, and `collab_changes` accepts a change only for a registered chapter (a foreign key) whose
scene belongs to it (a trigger that reads the beat prefix from the same table). Registering an event adds a row, not a
migration, and the anonymous site role keeps its rights: insert and read on the change store, read-only on the lookup.

  python3 -m db.tools.collab chapters check [--remote]   # offline rule check; --remote also reads the deployed rows
  python3 -m db.tools.collab chapters sql                # the idempotent upsert for the current table (SQL editor)
  python3 -m db.tools.collab chapters sync [--apply]     # upsert the rows through the service key (default: dry run)

`check` never writes. `sync --apply` is a remote write and is the commander's or Founder's step; nothing in the
repository tooling runs it on its own.
"""
import json
import re

from db.tools.eventsys import event_table
from db.tools.eventsys.model import ROOT

TABLE = 'collab_chapters'
# The shape checks written into the migration; the tests read them back out of the SQL so the two cannot drift.
CHAPTER_SHAPE = r'^ev[.][0-9]{4}-[0-9]{2}([.][a-z0-9]+)+$'
SCENE_SHAPE = r'^(ev[.][0-9]{4}-[0-9]{2}([.][a-z0-9]+)+[.](entry|ending)|m[0-9]{2}[.]b[0-9]{1,2})$'
MAX_CHAPTER, MAX_SCENE = 40, 80
COLUMNS = ('chapter', 'beat_prefix', 'kind', 'game_event_id', 'month_key')


def _py(shape):
    return re.compile(shape.replace('[.]', r'\.'))


def expected_rows(path=None):
    """One lookup row per event of the event table, in table order."""
    return [{'chapter': row['eventID'], 'beat_prefix': row['prefix'], 'kind': row['kind'],
             'game_event_id': row['gameEventID'], 'month_key': row['monthKey']} for row in event_table.entries(path=path)]


def accepts(rows, chapter, scene_id):
    """Would the deployed rule accept a change for this chapter and scene? Returns (ok, reason).

    The same three conditions as the migration: chapter shape and registration, scene shape, and the scene belongs
    to the chapter (its entry/ending carry the chapter ID; a beat carries the chapter's beat prefix)."""
    if not _py(CHAPTER_SHAPE).match(chapter) or len(chapter) > MAX_CHAPTER:
        return False, 'chapter shape'
    if not _py(SCENE_SHAPE).match(scene_id) or len(scene_id) > MAX_SCENE:
        return False, 'scene shape'
    row = next((r for r in rows if r['chapter'] == chapter), None)
    if row is None:
        return False, 'chapter not registered'
    if not (scene_id.startswith(chapter + '.') or scene_id.split('.')[0] == row['beat_prefix']):
        return False, 'scene is not in the chapter'
    return True, ''


def scene_ids(row, root=ROOT):
    """Every scene ID a site change can name for one table row: the drafted scenes, else the template's beats."""
    ids = {f'{row["eventID"]}.entry', f'{row["eventID"]}.ending'}
    scenes = json.loads((root / row['sceneFile']).read_text(encoding='utf-8'))['events']
    drafted = next((e for e in scenes if e['eventID'] == row['eventID']), None)
    if drafted is not None:
        ids |= {s['sceneID'] for s in drafted['scenes']}
    else:
        from db.tools.eventsys import model
        template = next((e for e in model.registered_events() if e['eventID'] == row['eventID']), None)
        ids |= {b['beatID'] for b in (template or {}).get('beats', [])}
    return sorted(ids)


def rule_problems(path=None):
    """Offline check: every chapter and scene of the event table passes the rule the migration writes."""
    rows, problems = expected_rows(path), []
    for row in event_table.entries(path=path):
        for scene in scene_ids(row):
            ok, why = accepts(rows, row['eventID'], scene)
            if not ok:
                problems.append(f'{row["eventID"]} / {scene}: the change store would refuse it ({why})')
    chapters = [r['chapter'] for r in rows]
    if len(chapters) != len(set(chapters)):
        problems.append('duplicate chapter in the event table')
    return problems


def render_upsert_sql(rows):
    """Idempotent upsert of the lookup rows (what `sync` sends; also the seed block of the migration)."""
    def lit(value):
        return "'" + str(value).replace("'", "''") + "'"
    values = ',\n'.join('  (' + ', '.join(lit(row[c]) for c in COLUMNS) + ')' for row in rows)
    updates = ', '.join(f'{c} = excluded.{c}' for c in COLUMNS[1:])
    return (f'insert into public.{TABLE} ({", ".join(COLUMNS)}) values\n{values}\n'
            f'on conflict (chapter) do update set {updates};\n')


def drift(expected, remote):
    """Difference between the event table and the deployed lookup: missing, extra and changed chapters."""
    want = {r['chapter']: {c: r[c] for c in COLUMNS} for r in expected}
    have = {r['chapter']: {c: r.get(c) for c in COLUMNS} for r in remote}
    return {'missing': sorted(set(want) - set(have)), 'extra': sorted(set(have) - set(want)),
            'changed': sorted(c for c in set(want) & set(have) if want[c] != have[c])}


def remote_rows(client):
    return client.request(f'/rest/v1/{TABLE}?select=*&order=chapter.asc')


def check(remote=False, client=None, path=None):
    """{'ok', 'problems', 'remote'}: the offline rule check, and with `remote` the deployed lookup against the table."""
    problems = rule_problems(path)
    result = {'chapters': len(event_table.entries(path=path)), 'problems': problems, 'remote': 'not checked'}
    if remote:
        try:
            if client is None:
                from db.tools.collab.supabase_client import Client
                client = Client()
            found = drift(expected_rows(path), remote_rows(client))
        except (RuntimeError, ValueError) as exc:
            missing = '(404)' in str(exc)
            result['remote'] = 'lookup table not found' if missing else 'unreadable'
            problems.append(('the deployed change store has no collab_chapters table: apply migration '
                             '20261128020000_collab_chapter_lookup.sql (the commander\'s or Founder\'s step)') if missing
                            else f'the deployed chapter lookup could not be read: {exc}')
        else:
            result['remote'] = found
            if any(found.values()):
                problems.append('the deployed chapter lookup differs from the event table: ' + json.dumps(found, ensure_ascii=False)
                                + ' (run `collab chapters sync --apply`, the commander\'s or Founder\'s step)')
    result['ok'] = not problems
    return result


def sync(client=None, apply=False, path=None):
    """Plan, and with `apply` perform, the upsert of the missing and changed rows. The default is a dry run."""
    rows = expected_rows(path)
    if client is None:
        from db.tools.collab.supabase_client import Client
        client = Client()
    found = drift(rows, remote_rows(client))
    todo = [r for r in rows if r['chapter'] in set(found['missing']) | set(found['changed'])]
    if apply and todo:
        client.request(f'/rest/v1/{TABLE}?on_conflict=chapter', method='POST', body=todo,
                       prefer='resolution=merge-duplicates,return=minimal')
    return {'applied': bool(apply and todo), 'toWrite': [r['chapter'] for r in todo], 'extra': found['extra'], 'drift': found}

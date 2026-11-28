"""Collab chapter rule from the event table (2026-11-28): the change store reads its rule from a lookup generated
from event-table.json. Offline: no network, no Supabase; the remote calls use a fake client."""
import contextlib
import io
import json
import pathlib
import re
import sys
import unittest

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
from db.tools.collab import __main__ as collab_cli, chapters  # noqa: E402
from db.tools.eventsys import event_table  # noqa: E402

MIGRATIONS = REPO / 'tools/collab-site/supabase/migrations'
LOOKUP = MIGRATIONS / '20261128020000_collab_chapter_lookup.sql'


def rows_plus(extra=()):
    return chapters.expected_rows() + list(extra)


class FakeClient:
    def __init__(self, rows=None, error=None):
        self.rows, self.error, self.calls = rows, error, []

    def request(self, path, *, method='GET', body=None, content_type='application/json', prefer='return=minimal'):
        self.calls.append((method, path, body, prefer))
        if self.error:
            raise self.error
        return self.rows if method == 'GET' else None


class Rule(unittest.TestCase):
    def test_every_table_event_and_scene_passes(self):
        self.assertEqual(chapters.rule_problems(), [])

    def test_rows_follow_the_table_in_order(self):
        rows = chapters.expected_rows()
        self.assertEqual([r['chapter'] for r in rows], [r['eventID'] for r in event_table.entries()])
        self.assertEqual({r['beat_prefix'] for r in rows}, {r['prefix'] for r in event_table.entries()})

    def test_accepts_and_refuses(self):
        rows = chapters.expected_rows()
        self.assertEqual(chapters.accepts(rows, 'ev.2024-03.opening', 'ev.2024-03.opening.entry'), (True, ''))
        self.assertEqual(chapters.accepts(rows, 'ev.2024-03.opening', 'm03.b5'), (True, ''))
        self.assertEqual(chapters.accepts(rows, 'ev.2024-04.m16.meet', 'm16.b1'), (True, ''))
        self.assertEqual(chapters.accepts(rows, 'ev.2024-04.m16.meet', 'ev.2024-04.m16.meet.ending'), (True, ''))
        self.assertEqual(chapters.accepts(rows, 'ev.2024-03.opening', 'm05.b1')[1], 'scene is not in the chapter')
        self.assertEqual(chapters.accepts(rows, 'ev.2024-04.m16.meet', 'ev.2024-03.opening.entry')[1], 'scene is not in the chapter')
        self.assertEqual(chapters.accepts(rows, 'ev.2024-09.zz.unregistered', 'm13.b1')[1], 'chapter not registered')
        self.assertEqual(chapters.accepts(rows, 'ev.2024-03.opening', 'garbage')[1], 'scene shape')
        self.assertEqual(chapters.accepts(rows, 'opening', 'm03.b1')[1], 'chapter shape')
        self.assertEqual(chapters.accepts(rows, 'ev.2024-03.' + 'x' * 40, 'm03.b1')[1], 'chapter shape')

    def test_a_new_event_is_a_row_not_a_migration(self):
        """Founder 2026-11-28: the hand-written list in SQL caused HTTP 400 for every new event. A registered row is all
        the change store needs; the same shape rules cover any year and any beat prefix."""
        new = {'chapter': 'ev.2025-01.m13.meet', 'beat_prefix': 'm13', 'kind': 'heroine_short',
               'game_event_id': 'p3.m13.meet', 'month_key': '2025-01'}
        self.assertEqual(chapters.accepts(rows_plus([new]), 'ev.2025-01.m13.meet', 'm13.b2'), (True, ''))
        self.assertEqual(chapters.accepts(rows_plus([new]), 'ev.2025-01.m13.meet', 'm14.b2')[0], False)
        self.assertEqual(chapters.accepts(chapters.expected_rows(), 'ev.2025-01.m13.meet', 'm13.b2')[1], 'chapter not registered')


class Migration(unittest.TestCase):
    sql = LOOKUP.read_text(encoding='utf-8')

    def test_shape_checks_are_the_ones_the_python_rule_uses(self):
        self.assertIn(chapters.CHAPTER_SHAPE, self.sql)
        self.assertIn(chapters.SCENE_SHAPE, self.sql)
        self.assertIn(f'char_length(chapter) <= {chapters.MAX_CHAPTER}', self.sql)
        self.assertIn(f'char_length(scene_id) <= {chapters.MAX_SCENE}', self.sql)

    def test_seed_rows_are_still_in_the_table(self):
        seeded = re.findall(r"^\s*\('(ev\.[^']+)', '(m[0-9]{2})', '([a-z_]+)', '([^']+)', '([0-9-]+)'\)", self.sql, re.M)
        self.assertGreaterEqual(len(seeded), 5)
        want = {r['chapter']: (r['beat_prefix'], r['kind'], r['game_event_id'], r['month_key']) for r in chapters.expected_rows()}
        for chapter, prefix, kind, game, month in seeded:
            self.assertEqual(want.get(chapter), (prefix, kind, game, month), chapter)

    def test_anon_rights_stay_insert_and_read_only(self):
        """The lookup is read-only for anon; the change store keeps the insert and select policies of the first migration."""
        self.assertIn('create policy collab_chapters_anon_select on public.collab_chapters for select to anon', self.sql)
        self.assertNotRegex(self.sql, r'create policy \w+ on public\.collab_chapters for (insert|update|delete|all)')
        self.assertIn('revoke insert, update, delete, truncate on public.collab_chapters from anon, authenticated', self.sql)
        self.assertNotRegex(self.sql, r'grant\s+(insert|update|delete|all)')
        self.assertNotIn('service_role', self.sql)
        first = (MIGRATIONS / '20261126000000_collab_changes.sql').read_text(encoding='utf-8')
        self.assertIn('collab_changes_anon_insert on public.collab_changes for insert to anon', first)
        self.assertIn('collab_changes_anon_select on public.collab_changes for select to anon', first)
        self.assertNotRegex(self.sql, r'collab_changes_anon_(update|delete)')

    def test_the_change_store_is_tied_to_the_lookup(self):
        self.assertIn('foreign key (chapter) references public.collab_chapters (chapter) not valid', self.sql)
        self.assertIn('create trigger collab_changes_scene_rule before insert on public.collab_changes', self.sql)
        # The hand-written list of events and the year are gone from the constraints.
        self.assertNotIn('(03|05|07|10)', self.sql)
        self.assertNotIn('2024-[0-9]{2}', self.sql.replace('[0-9]{4}-[0-9]{2}', ''))

    def test_upsert_sql_covers_the_table(self):
        sql = chapters.render_upsert_sql(chapters.expected_rows())
        for row in event_table.entries():
            self.assertIn(f"'{row['eventID']}'", sql)
        self.assertIn('on conflict (chapter) do update set', sql)
        self.assertTrue(sql.rstrip().endswith(';'))


class Drift(unittest.TestCase):
    def test_no_drift_when_the_lookup_matches(self):
        self.assertEqual(chapters.drift(chapters.expected_rows(), chapters.expected_rows()),
                         {'missing': [], 'extra': [], 'changed': []})

    def test_missing_extra_and_changed_are_reported(self):
        expected = chapters.expected_rows()
        remote = [dict(r) for r in expected[1:]]
        remote[0]['beat_prefix'] = 'm99'
        remote.append({'chapter': 'ev.2024-09.old.thing', 'beat_prefix': 'm09', 'kind': 'common_slots',
                       'game_event_id': 'p3.common.m09', 'month_key': '2024-09'})
        found = chapters.drift(expected, remote)
        self.assertEqual(found['missing'], [expected[0]['chapter']])
        self.assertEqual(found['extra'], ['ev.2024-09.old.thing'])
        self.assertEqual(found['changed'], [expected[1]['chapter']])

    def test_remote_check_reports_drift_and_never_writes(self):
        client = FakeClient(chapters.expected_rows()[:3])
        result = chapters.check(remote=True, client=client)
        self.assertFalse(result['ok'])
        self.assertEqual(result['remote']['missing'], sorted(r['chapter'] for r in chapters.expected_rows()[3:]))
        self.assertTrue(all(call[0] == 'GET' for call in client.calls))

    def test_remote_check_passes_when_current(self):
        self.assertTrue(chapters.check(remote=True, client=FakeClient(chapters.expected_rows()))['ok'])

    def test_a_missing_lookup_table_says_which_migration_to_apply(self):
        result = chapters.check(remote=True, client=FakeClient(error=RuntimeError('Supabase 요청 실패 (404): ***')))
        self.assertFalse(result['ok'])
        self.assertEqual(result['remote'], 'lookup table not found')
        self.assertIn('20261128020000_collab_chapter_lookup.sql', result['problems'][0])

    def test_sync_is_a_dry_run_unless_applied(self):
        client = FakeClient(chapters.expected_rows()[:2])
        plan = chapters.sync(client=client)
        self.assertFalse(plan['applied'])
        self.assertEqual(plan['toWrite'], [r['chapter'] for r in chapters.expected_rows()[2:]])
        self.assertTrue(all(call[0] == 'GET' for call in client.calls))
        done = chapters.sync(client=client, apply=True)
        self.assertTrue(done['applied'])
        post = [c for c in client.calls if c[0] == 'POST']
        self.assertEqual(len(post), 1)
        self.assertEqual([r['chapter'] for r in post[0][2]], plan['toWrite'])
        self.assertIn('on_conflict=chapter', post[0][1])
        self.assertIn('merge-duplicates', post[0][3])

    def test_sync_with_nothing_to_write_sends_nothing(self):
        client = FakeClient(chapters.expected_rows())
        self.assertFalse(chapters.sync(client=client, apply=True)['applied'])
        self.assertEqual([c[0] for c in client.calls], ['GET'])


class Cli(unittest.TestCase):
    def run_cli(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = collab_cli.main(list(argv))
        return code, out.getvalue()

    def test_check_offline_passes_and_says_remote_not_checked(self):
        code, out = self.run_cli('chapters', 'check')
        self.assertEqual(code, 0)
        result = json.loads(out)
        self.assertTrue(result['ok'])
        self.assertEqual(result['remote'], 'not checked')

    def test_sql_prints_the_upsert(self):
        code, out = self.run_cli('chapters', 'sql')
        self.assertEqual(code, 0)
        self.assertIn('insert into public.collab_chapters', out)


if __name__ == '__main__':
    unittest.main()

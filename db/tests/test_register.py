"""One registration command (2026-11-28): IDs, the event skeleton in a scratch copy, the heroine writer and the
transaction. Offline; each scratch-copy test takes a few seconds. No model run, no network."""
import json
import os
import pathlib
import sys
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
from db.tools import verify  # noqa: E402
from db.tools.register import event, heroine, ids, regen  # noqa: E402
from db.tools.register.__main__ import build_parser  # noqa: E402
from db.tools.register.core import Change, RegisterError, Report, Scratch, write_changes  # noqa: E402

TABLE = 'docs/design/scene-fill/event-table.json'
FAST = ('yeardb check', 'migrate --check', 'save_compat', 'budget', 'ranges', 'score-table', 'voice relations',
        'scene-report', 'modelctx', 'persona', 'event-table', 'collab chapters')


def args(*argv):
    return build_parser().parse_args(list(argv))


def free_heroine():
    """A heroine without a first-meeting event: these tests register one in a scratch copy, whichever is still free."""
    reg = ids.Registry()
    taken = {r.get('castID') for r in reg.table_rows} | set(reg.table['commonSlots'].values())
    free = [c for c in sorted(reg.cast_rows) if c not in taken and reg.relations[c]['firstMeeting'].get('event') is None]
    if not free:
        raise unittest.SkipTest('every heroine already has a first-meeting event')
    return free[0], reg.cast_rows[free[0]]['role_mbti']


def free_day():
    """A calendar day (after the development slice, inside the year) that no calendar entry or table row uses yet."""
    import datetime
    reg = ids.Registry()
    used = set(reg.calendar.values()) | {r['calendar']['date'] for r in reg.table_rows}
    day = datetime.date(2024, 4, 12)
    while day.isoformat() in used:
        day += datetime.timedelta(days=7)
    return day.isoformat()


CAST, MBTI = free_heroine()
NUMBER = CAST.split('.')[1]
DAY = free_day()
EVENT_ID = f'ev.{DAY[:7]}.m{NUMBER}.meet'


class Ids(unittest.TestCase):
    def test_registries_agree(self):
        self.assertEqual(ids.Registry().check(), [])

    def test_allocation_follows_the_largest_number(self):
        reg = ids.Registry()
        self.assertEqual(reg.next_cast_number(), max(int(c.split('.')[1]) for c in reg.all_cast_ids()) + 1)
        self.assertEqual(reg.next_member_number(), max(int(m[1:]) for m in reg.members) + 1)

    def test_a_cast_that_exists_anywhere_collides(self):
        """The duplicate `cast.02` of PR #59: an ID already in a registry is refused, naming where."""
        reg = ids.Registry()
        found = reg.heroine_collisions('cast.02', 'M02')
        self.assertTrue(any('db/seed/cast.jsonl' in f for f in found), found)
        self.assertTrue(any('speaker m02' in f for f in found), found)
        self.assertTrue(any('actor actor.m02' in f for f in found), found)
        with self.assertRaises(RegisterError):
            ids.require_free(found)
        self.assertEqual(reg.heroine_collisions('cast.17', 'M17'), [])

    def test_a_retired_id_is_never_reused(self):
        reg = ids.Registry()
        reg.retired['M17'] = {'id': 'M17'}
        self.assertTrue(any('retired' in f for f in reg.heroine_collisions('cast.17', 'M17')))

    def test_event_row_collisions(self):
        reg = ids.Registry()
        row = json.loads(json.dumps(next(r for r in reg.table_rows if r['kind'] == 'heroine_short')))
        found = reg.event_collisions(row)
        self.assertTrue(any('eventID' in f for f in found) and any('prefix' in f for f in found), found)
        fresh = dict(row, eventID=EVENT_ID, gameEventID=f'p3.m{NUMBER}.meet', prefix=f'm{NUMBER}', ownedPrefixes=[f'p3.m{NUMBER}.meet'])
        self.assertEqual(reg.event_collisions(fresh), [])
        seed_overlap = dict(fresh, ownedPrefixes=['p3.saeyan'])
        self.assertTrue(any('seed event' in f for f in reg.event_collisions(seed_overlap)))


class EventSkeleton(unittest.TestCase):
    """Register the first-meeting skeleton of one of the 12 heroines without an event, in a scratch copy."""

    @classmethod
    def setUpClass(cls):
        cls.scratch = Scratch()
        cls.report = Report()
        cls.args = args('event', '--heroine', CAST, '--template', 'heroine_short', '--date', DAY)
        event.register(cls.scratch, cls.args, cls.report)
        cls.wrote = regen.regenerate(cls.scratch, cls.report)
        cls.changes = {c.rel: c for c in cls.scratch.changes()}

    @classmethod
    def tearDownClass(cls):
        cls.scratch.close()

    def test_the_skeleton_touches_the_registry_and_derived_files_only(self):
        required = {'db/agent_registry.json', 'db/tools/eventsys/fixtures/heroine.events.json', 'db/voice/relations.json',
                    'docs/design/model-context/index.json', TABLE, f'docs/design/scene-fill/lines/{EVENT_ID}.json',
                    'docs/design/scene-fill/lines/score-table.json'}
        derived = {f'db/personas/type.{MBTI}.persona.md', 'docs/design/voice/reports/scene-fill-draft.json',
                   'docs/design/voice/reports/scene-fill-draft.md'}
        self.assertEqual(required - set(self.changes), set())
        self.assertEqual(set(self.changes) - required - derived, set())
        self.assertFalse(any(rel.startswith(('db/seed/', 'renpy/')) for rel in self.changes), 'no seed or game change yet')

    def test_the_table_row_and_template_agree(self):
        table = self.scratch.read_json(TABLE)
        row = table['events'][-1]
        self.assertEqual((row['eventID'], row['gameEventID'], row['prefix'], row['castID']),
                         (EVENT_ID, f'p3.m{NUMBER}.meet', f'm{NUMBER}', CAST))
        self.assertEqual(row['calendar']['entryID'], f'p3.cal.{DAY}')
        self.assertEqual(row['calendar']['newEntry']['date'], DAY)
        template = self.scratch.read_json(event.TEMPLATE_FILE)['events'][-1]
        self.assertEqual([b['beatID'] for b in template['beats']], [f'm{NUMBER}.b1', f'm{NUMBER}.b2'])
        self.assertEqual(template['slotCandidates']['@main'], [{'cast': CAST, 'mbti': MBTI}])
        self.assertEqual(template['beats'][-1]['flow'], 'end_event')

    def test_the_lines_file_is_a_skeleton_with_the_first_meeting_register(self):
        doc = self.scratch.read_json(f'docs/design/scene-fill/lines/{EVENT_ID}.json')
        self.assertEqual((doc['scenes'], doc['registers']), ([], {CAST: 'polite'}))
        self.assertIn('skeleton', doc['status'])

    def test_the_relation_source_names_the_event(self):
        row = next(c for c in self.scratch.read_json(event.RELATIONS)['casts'] if c['castID'] == CAST)
        self.assertEqual((row['firstMeeting']['event'], row['firstMeeting']['date']), (f'p3.m{NUMBER}.meet', DAY))
        self.assertEqual(list(row['firstMeeting'])[:4], ['event', 'date', 'tier', 'decisions'])

    def test_the_agent_registry_has_persona_and_voice(self):
        registry = self.scratch.read_json(event.AGENT_REGISTRY)
        for kind in ('persona', 'voice'):
            self.assertIn(CAST, [r['castID'] for r in registry[kind]])

    def test_the_score_table_is_regenerated_from_the_template(self):
        table = self.scratch.read_json('docs/design/scene-fill/lines/score-table.json')
        self.assertEqual([b['beatID'] for b in table[EVENT_ID]], [f'm{NUMBER}.b1', f'm{NUMBER}.b2'])
        self.assertEqual(table[EVENT_ID][0]['options'][0]['deltas'], {CAST: 5 if 'J' in MBTI else -5})   # option a = J

    def test_structure_is_unchanged_so_no_save_compat_is_drafted(self):
        self.assertFalse(regen.draft_compat(self.scratch, self.report, 'test'))
        self.assertNotIn('renpy/phase3-year-runtime/game/data/save_migrations.json', {c.rel for c in self.scratch.changes()})

    def test_the_data_and_registry_checks_pass_on_the_result(self):
        rows, _ = verify.run(self.scratch.root, only=FAST, skip_tests=True, restore=False)
        failed = [r for r in rows if r['status'] != verify.PASS]
        self.assertEqual(failed, [], failed)
        self.assertEqual(self.scratch.run(['-m', 'db.tools.eventsys', 'event-table', '--check'])[0], 0)
        state = self.scratch.run(['-m', 'db.tools.eventsys', 'event-table', '--check', '--json'])[1]
        self.assertEqual(json.loads(state)['status'][EVENT_ID], 'registered')

    def test_the_real_tree_is_untouched(self):
        self.assertEqual(len(ids.Registry().table_rows), len(json.loads((REPO / TABLE).read_text(encoding='utf-8'))['events']))
        self.assertNotIn(EVENT_ID, (REPO / TABLE).read_text(encoding='utf-8'))


class EventRefusals(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scratch = Scratch()

    @classmethod
    def tearDownClass(cls):
        cls.scratch.close()

    def refuse(self, *argv):
        with self.assertRaises(RegisterError) as ctx:
            event.register(self.scratch, args('event', '--template', 'heroine_short', *argv), Report())
        return str(ctx.exception)

    def test_unknown_heroine(self):
        self.assertIn('not a seed cast', self.refuse('--heroine', 'cast.99', '--date', DAY))

    def test_a_second_event_for_the_same_heroine(self):
        self.assertIn('already', self.refuse('--heroine', 'cast.16', '--date', DAY))

    def test_a_new_day_inside_the_development_slice(self):
        self.assertIn('development slice', self.refuse('--heroine', CAST, '--date', '2024-03-15'))

    def test_a_date_outside_the_year(self):
        self.assertIn('outside the game year', self.refuse('--heroine', CAST, '--date', '2026-01-01'))

    def test_bad_date_slug_and_beats(self):
        self.assertIn('YYYY-MM-DD', self.refuse('--heroine', CAST, '--date', '12/04/2024'))
        self.assertIn('lower-case', self.refuse('--heroine', CAST, '--date', DAY, '--slug', 'Meet!'))
        self.assertIn('--beats', self.refuse('--heroine', CAST, '--date', DAY, '--beats', 'X/Y'))

    def test_an_existing_day_is_reused_and_creates_no_new_day(self):
        scratch = Scratch()
        try:
            event.register(scratch, args('event', '--heroine', CAST, '--template', 'heroine_short',
                                         '--date', '2024-04-19'), Report())
            row = scratch.read_json(TABLE)['events'][-1]
            self.assertNotIn('newEntry', row['calendar'])
            self.assertEqual(row['calendar']['entryID'], 'p3.cal.2024-04-19')
        finally:
            scratch.close()

    def test_a_collision_with_an_existing_event_stops_before_staging(self):
        scratch = Scratch()
        try:
            table = scratch.read_json(TABLE)
            # Another event already owns the beat prefix this heroine would get.
            table['events'].append(dict(table['events'][0], eventID=f'ev.2024-04.m{NUMBER}.other', gameEventID='p3.other.x',
                                        prefix=f'm{NUMBER}', ownedPrefixes=['p3.other.x']))
            scratch.write_json(TABLE, table, 2)
            with self.assertRaises(RegisterError) as ctx:
                event.register(scratch, args('event', '--heroine', CAST, '--template', 'heroine_short',
                                             '--date', DAY), Report())
            self.assertIn(f'prefix m{NUMBER} is already in the event table', str(ctx.exception))
        finally:
            scratch.close()


class HeroineWriter(unittest.TestCase):
    """The registered heroine's seed rows are the generated ones: remove cast.14's cast-level rows, register her
    again and compare. Only the `reason` text and the actors.json position differ, by design."""
    TABLES = ('cast', 'cast_member_assignment', 'cast_asset', 'speaker', 'actor_layout', 'initial_profile_affection',
              'asset_revision', 'asset')

    def test_registering_cast_14_again_reproduces_her_seed_rows(self):
        scratch = Scratch()
        try:
            before = {name: scratch.jsonl(name) for name in self.TABLES}
            portrait = 'asset.member.M14.portrait'

            def without(name, row):
                if name == 'asset_revision':
                    return row['asset_id'] == portrait and row['revision'] == 2
                if name == 'asset':
                    return False
                return row.get('cast_id') == 'cast.14' or row.get('speaker_id') == 'm14'
            for name in self.TABLES:
                rows = [dict(r, current_revision=1) if name == 'asset' and r['asset_id'] == portrait else r
                        for r in before[name] if not without(name, r)]
                scratch.path(f'db/seed/{name}.jsonl').write_text(''.join(
                    json.dumps(r, ensure_ascii=False, separators=(',', ':')) + '\n' for r in rows), encoding='utf-8')
            relations = scratch.read_json(heroine.RELATIONS)
            old = next(c for c in relations['casts'] if c['castID'] == 'cast.14')
            relations['casts'] = [c for c in relations['casts'] if c['castID'] != 'cast.14']
            scratch.write_json(heroine.RELATIONS, relations, 1)
            ids.require_free(ids.Registry(scratch.root).heroine_collisions('cast.14', 'M14'))   # now free everywhere
            report = Report()
            heroine.register(scratch, args('heroine', '--member', 'M14', '--relation', old['relation'],
                                           '--place', old['firstMeeting']['placeKo'], '--month', old['firstMeeting']['monthMd'],
                                           '--basis', 'test'), report)
            for name in self.TABLES:
                now, was = scratch.jsonl(name), before[name]
                if name == 'actor_layout':   # the manifest position follows registration order
                    for rows in (now, was):
                        for r in rows:
                            r['optional_json'] = {k: v for k, v in r['optional_json'].items() if k != '_manifestIndex'}
                if name == 'cast_member_assignment':
                    for rows in (now, was):
                        for r in rows:
                            r.pop('reason')
                key = lambda r: json.dumps(r, sort_keys=True)
                self.assertEqual(sorted(now, key=key), sorted(was, key=key), name)
            stub = next(c for c in scratch.read_json(heroine.RELATIONS)['casts'] if c['castID'] == 'cast.14')
            self.assertEqual((stub['speakerID'], stub['mbti'], stub['status']), ('m14', 'INTP', 'generated'))
            self.assertTrue(any('review the relation stub' in t for t in report.todos))
        finally:
            scratch.close()

    def test_a_heroine_registration_drafts_the_inventory_and_an_unapproved_step(self):
        """Founder 2026-11-28: the save-compat inventory and approval line of an added cast are drafted, marked as
        needing a human reference, and the check fails until a person replaces the marker."""
        scratch = Scratch()
        try:
            portrait = 'asset.member.M14.portrait'
            for name in ('cast', 'cast_member_assignment', 'cast_asset', 'speaker', 'actor_layout', 'initial_profile_affection',
                         'asset_revision', 'asset'):
                rows = [dict(r, current_revision=1) if name == 'asset' and r['asset_id'] == portrait else r for r in scratch.jsonl(name)
                        if not (r.get('cast_id') == 'cast.14' or r.get('speaker_id') == 'm14'
                                or (name == 'asset_revision' and r['asset_id'] == portrait and r['revision'] == 2))]
                scratch.path(f'db/seed/{name}.jsonl').write_text(''.join(
                    json.dumps(r, ensure_ascii=False, separators=(',', ':')) + '\n' for r in rows), encoding='utf-8')
            relations = scratch.read_json(heroine.RELATIONS)
            old = next(c for c in relations['casts'] if c['castID'] == 'cast.14')
            relations['casts'] = [c for c in relations['casts'] if c['castID'] != 'cast.14']
            scratch.write_json(heroine.RELATIONS, relations, 1)
            self.assertEqual(scratch.run(['db/tools/yeardb.py', 'export'])[0], 0)
            runtime = 'renpy/phase3-year-runtime'
            self.assertEqual(scratch.run(['scripts/save_compat.py', 'snapshot'], cwd=runtime)[0], 0)   # the "before" structure
            before = regen.structures(scratch.root)
            report = Report()
            heroine.register(scratch, args('heroine', '--member', 'M14', '--relation', old['relation'],
                                           '--place', old['firstMeeting']['placeKo'], '--month', old['firstMeeting']['monthMd']), report)
            regen.regenerate(scratch, report)
            self.assertTrue(regen.draft_compat(scratch, report, 'test basis', before))
            compat = scratch.read_json(f'{runtime}/game/data/save_migrations.json')
            step = compat['migrations'][-1]
            self.assertEqual(step['from'], before['saeyan'] if step['from'] == before['saeyan'] else before['lua'])
            self.assertEqual(step['castChanges'], {'cast.14': {'policy': 'add'}})
            self.assertEqual((step['kind'], step['idMap'], step['rulesPolicy']), ('mapped', {}, 'none'))
            self.assertTrue(step['approvedBy'].startswith('NEEDS-APPROVAL-REFERENCE: test basis'))
            self.assertTrue(any('human approval reference' in t for t in report.todos))
            code, out, _err = scratch.run(['scripts/save_compat.py', 'check'], cwd=runtime)
            self.assertEqual(code, 1)
            self.assertIn('has no approval reference', out)
            # A person writes the reference; the same data then passes (the added cast is additive, nothing renamed).
            for item in compat['migrations']:
                if item['approvedBy'].startswith('NEEDS-APPROVAL-REFERENCE'):
                    item['approvedBy'] = 'Founder 2026-11-28 test reference'
            scratch.write_json(f'{runtime}/game/data/save_migrations.json', compat, 1)
            self.assertEqual(scratch.run(['scripts/save_compat.py', 'check'], cwd=runtime)[0], 0)
        finally:
            scratch.close()

    PROBE = (
        'import sys, json, copy; sys.path.insert(0, "scripts"); import save_compat as s\n'
        'inv = s.catalogs()["saeyan"]["inventory"]\n'
        'ok, bad = copy.deepcopy(inv), copy.deepcopy(inv)\n'
        'ok["events"]["p3.zz.new"] = "mandatory"\n'
        'gone = next(iter(bad["events"])); del bad["events"][gone]\n'
        'renamed = next(iter(bad["choices"])); bad["choices"][renamed] = "p3.zz.other"\n'
        'bad["casts"]["cast.99"] = "ENFP"\n'
        'print(json.dumps({"ok": s.additions(inv, ok)[1], "bad": s.additions(inv, bad)[1], "added": s.additions(inv, bad)[0]["casts"]}))\n')

    def test_a_removed_or_renamed_id_is_not_additive(self):
        """`draft` refuses a change that removes or renames an ID (it needs a reviewed migration by hand), and a draft
        from a structure that has no inventory writes nothing."""
        scratch = Scratch()
        try:
            runtime = 'renpy/phase3-year-runtime'
            code, out, err = scratch.run(['-c', self.PROBE], cwd=runtime)
            self.assertEqual(code, 0, err)
            result = json.loads(out)
            self.assertEqual(result['ok'], [])
            self.assertEqual(len([p for p in result['bad'] if 'changed or removed' in p]), 2, result['bad'])
            self.assertEqual(result['added'], ['cast.99'])
            compat_path = scratch.path(f'{runtime}/game/data/save_migrations.json')
            saved = compat_path.read_bytes()
            code, out, err = scratch.run(['scripts/save_compat.py', 'draft', '--from', 'saeyan=' + 'f' * 64], cwd=runtime)
            self.assertEqual(code, 1)
            self.assertIn('has no inventory', out + err)
            self.assertEqual(compat_path.read_bytes(), saved)
        finally:
            scratch.close()

    def test_a_member_without_portrait_derivation_is_refused(self):
        scratch = Scratch()
        try:
            for name in ('member', 'member_name'):
                rows = scratch.jsonl(name)
                rows.append(dict(rows[-1], member_id='M17', **({'canonical_mbti': 'INTP', 'sort_order': 16} if name == 'member' else {'text': '새로'})))
                scratch.path(f'db/seed/{name}.jsonl').write_text(''.join(
                    json.dumps(r, ensure_ascii=False, separators=(',', ':')) + '\n' for r in rows), encoding='utf-8')
            with self.assertRaises(RegisterError) as ctx:
                heroine.register(scratch, args('heroine', '--relation', 'peer', '--place', '도서관', '--month', '2024-05'), Report())
            self.assertIn('portrait asset asset.member.M17.portrait', str(ctx.exception))
            self.assertIn('portrait derivation of M17', str(ctx.exception))
        finally:
            scratch.close()

    def test_every_member_having_a_cast_is_refused_without_a_member(self):
        scratch = Scratch()
        try:
            with self.assertRaises(RegisterError) as ctx:
                heroine.register(scratch, args('heroine', '--relation', 'peer', '--place', 'x', '--month', '2024-05'), Report())
            self.assertIn('already has a cast', str(ctx.exception))
        finally:
            scratch.close()

    def test_cast_number_follows_the_member(self):
        scratch = Scratch()
        try:
            with self.assertRaises(RegisterError) as ctx:
                heroine.register(scratch, args('heroine', '--member', 'M14', '--cast', 'cast.99', '--relation', 'peer',
                                               '--place', 'x', '--month', '2024-05'), Report())
            self.assertIn('follows the member number', str(ctx.exception))
        finally:
            scratch.close()


class Transaction(unittest.TestCase):
    def test_write_changes_is_all_or_none(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / 'a.txt').write_text('old a')
            (root / 'blocker').write_text('a file where a folder is needed')
            changes = [Change('a.txt', b'old a', b'new a'), Change('blocker/b.txt', None, b'b')]
            with self.assertRaises(Exception):
                write_changes(changes, root)
            self.assertEqual((root / 'a.txt').read_text(), 'old a', 'the first file was rolled back')
            self.assertFalse(list(root.glob('.*.tmp')) or list(root.glob('.a.txt.*')))

    def test_write_changes_adds_modifies_and_deletes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / 'm.txt').write_text('1')
            (root / 'd.txt').write_text('2')
            write_changes([Change('m.txt', b'1', b'11'), Change('d.txt', b'2', None), Change('x/n.txt', None, b'3')], root)
            self.assertEqual(((root / 'm.txt').read_text(), (root / 'd.txt').exists(), (root / 'x/n.txt').read_text()), ('11', False, '3'))

    def test_scratch_reports_only_real_differences(self):
        scratch = Scratch()
        try:
            self.assertEqual(scratch.changes(), [])
            p = scratch.path('docs/design/scene-fill/event-table.json')
            p.write_text(p.read_text(encoding='utf-8'), encoding='utf-8')   # touched, same bytes
            self.assertEqual(scratch.changes(), [])
            scratch.path('docs/zz-new.txt').write_text('x')
            scratch.path('db/schema.sql').unlink()
            self.assertEqual({(c.rel, c.kind) for c in scratch.changes()}, {('docs/zz-new.txt', 'added'), ('db/schema.sql', 'deleted')})
        finally:
            scratch.close()

    def test_dry_run_writes_nothing_and_prints_the_diff(self):
        import contextlib, io
        from db.tools.register.__main__ import main
        out = io.StringIO()
        with contextlib.redirect_stdout(out), tempfile.TemporaryDirectory() as tmp:
            code = main(['event', '--heroine', CAST, '--template', 'heroine_short', '--date', DAY,
                         '--dry-run', '--no-verify', '--tmp', tmp])
        text = out.getvalue()
        self.assertEqual(code, 0)
        self.assertIn('DRY RUN: nothing was written.', text)
        self.assertIn('+++ b/docs/design/scene-fill/event-table.json', text)
        self.assertNotIn(EVENT_ID, (REPO / TABLE).read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()

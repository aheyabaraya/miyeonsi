#!/usr/bin/env python3
"""F134 relationship table (generation-frame PR 1).

Migration 015 down and up on the live seed (byte-identical game exports), rollback, seed load and CHECK,
relations.spec() (relationStages, currentRelation, F151 before the first meeting, no senior/TA sentence), the
stages.csv ledger (EV37), the frozen packets whose relation block must not change, and the voice reports
(F33-F43 regression).
"""
import copy, hashlib, json, pathlib, shutil, sqlite3, sys, tempfile, unittest
from unittest import mock

TESTS = pathlib.Path(__file__).resolve().parent
ROOT = TESTS.parents[1]
sys.path.insert(0, str(TESTS))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
import change_fixture as fx  # noqa: E402
import yeardb  # noqa: E402
from yeardb.errors import CliError  # noqa: E402
from yeardb.paths import RUNTIME, SEED  # noqa: E402
from db.tools.voice import relations  # noqa: E402

F134 = [(0, '처음 보는 사이'), (20, '얼굴과 이름을 아는 사이'), (40, '편한 친구'), (60, '호감 있는 친구'), (80, '썸')]
TOPS = {0: 19, 20: 39, 40: 59, 60: 79, 80: 100}
# Migration 015 and the steps after it (016 adds the generation-frame card tables, which a format-15 seed lacks).
STEPS = tuple(step for step in fx.MIGRATION_STEPS if step >= '015')
LATER_TABLES = ('event_card', 'option_card', 'rule_reaction_speaker')   # tables added by 016, 017
PRE_F134_KEYS = {'castID', 'relation', 'relationKo', 'month', 'beforeFirstMeeting', 'firstMeetingEvent', 'baseTier',
                 'casualFrom', 'decisions', 'noteKo'}


def _jsonl(path):
    return [json.loads(x) for x in pathlib.Path(path).read_text(encoding='utf-8').splitlines() if x.strip()]


def _rows_by_table(seed_dir):
    return {table: sorted(json.dumps(r, sort_keys=True, ensure_ascii=False) for r in rows)
            for table, rows in yeardb.load_seed_dicts(seed_dir).items()}


def _write_jsonl(path, rows):
    pathlib.Path(path).write_text(''.join(json.dumps(r, ensure_ascii=False, separators=(',', ':')) + '\n'
                                          for r in rows), encoding='utf-8')


class Migration015(unittest.TestCase):
    """Down (the live seed without the table, format 15) and up again through the real migration runner."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = pathlib.Path(self.tmp.name)
        self.seed = root / 'seed'
        self.seed.mkdir()
        for p in SEED.glob('*.jsonl'):
            shutil.copy2(p, self.seed / p.name)
        # Down: what the seed was at format 15 (stage_meaning empty, no relation_ko; no tables of later migrations).
        (self.seed / 'stage_meaning.jsonl').write_text('', encoding='utf-8')
        for table in LATER_TABLES:
            (self.seed / f'{table}.jsonl').unlink()
        _write_jsonl(self.seed / 'seed_meta.jsonl', [{'id': 1, 'seed_format_version': 15}])
        self.migrations = fx.copy_migrations(root / 'migrations')

    def migrate(self, *extra):
        return fx.run_migrate(['--seed-dir', str(self.seed), '--migrations-dir', str(self.migrations), *extra])

    def test_down_then_up_restores_the_live_seed_with_identical_exports(self):
        self.assertEqual(yeardb.seed_format_version(self.seed), 15)
        with self.assertRaises(CliError) as cm:
            yeardb.build(':memory:', self.seed)
        self.assertEqual(cm.exception.code, 'S001')
        code, out, err = self.migrate('--check')
        self.assertEqual((code, out, err), (1, '', f'ERROR M001: pending seed migrations: {",".join(STEPS)}\n'))

        code, out, err = self.migrate()
        self.assertEqual(code, 0, err)
        self.assertEqual(out, f'MIGRATED 15 -> {fx.FORMAT} steps={",".join(STEPS)}\n')
        for name in ('stage_meaning.jsonl', 'seed_meta.jsonl'):
            self.assertEqual((self.seed / name).read_bytes(), (SEED / name).read_bytes(), name)
        # The runner rewrites every file in canonical order (rows by key, columns in schema order); the rows and
        # values are the live seed's.
        self.assertEqual(_rows_by_table(self.seed), _rows_by_table(SEED))

        rows = _jsonl(self.migrations / 'report.jsonl')
        self.assertEqual([r['step'] for r in rows], list(STEPS))
        self.assertTrue(all(r['outputChange'] is False and r['check'] == 'passed' for r in rows))
        row = rows[0]
        self.assertEqual((row['step'], row['fromVersion'], row['toVersion']), ('015', 15, 16))
        self.assertIs(row['outputChange'], False)
        self.assertEqual(row['check'], 'passed')
        exported = row['exportSHA256']
        for rel in ('game/data/year.json', 'game/data/text.ko.json', 'game/data/story.json',
                    'game/data/narrative/annual-bundle.json'):
            self.assertIn(rel, exported)
        for rel, digest in exported.items():
            self.assertEqual(hashlib.sha256((RUNTIME / rel).read_bytes()).hexdigest(), digest, rel)

        code, out, err = self.migrate()
        self.assertEqual((code, out), (0, f'NOOP seed_format_version={fx.FORMAT}\n'), err)

    def test_failed_replacement_rolls_back_to_format_15(self):
        before = fx.snapshot_jsonl(self.seed)
        code, out, err = self.migrate('--inject-fail', 'after_first_replace')
        self.assertEqual(code, 1)
        self.assertTrue(err.startswith('ERROR M003: migration rolled back'), err)
        self.assertEqual(fx.snapshot_jsonl(self.seed), before)
        self.assertEqual(yeardb.seed_format_version(self.seed), 15)

    def test_step_keeps_notes_and_refuses_a_different_name(self):
        mod = next(m for num, _name, m in fx.load_migrate().load_migrations(self.migrations) if num == '015')
        tables = {'stage_meaning': [{'stage': 40, 'face_note': '살짝 웃음', 'dialogue_note': None, 'source': 'x',
                                     'note': None}]}
        frozen = copy.deepcopy(tables)
        out = mod.migrate(tables, None)
        self.assertEqual(tables, frozen)
        self.assertEqual([(r['stage'], r['relation_ko']) for r in out['stage_meaning']], F134)
        row40 = out['stage_meaning'][2]
        self.assertEqual((row40['face_note'], row40['source']), ('살짝 웃음', 'x'))
        self.assertEqual(mod.migrate(out, None), out)       # a second pass changes nothing
        tables['stage_meaning'][0]['relation_ko'] = '친구'
        with self.assertRaises(ValueError):
            mod.migrate(tables, None)


class SeedTable(unittest.TestCase):
    def test_rows_check_and_not_exported(self):
        conn = yeardb.build(':memory:')
        try:
            self.assertEqual(conn.execute('SELECT stage, relation_ko FROM stage_meaning ORDER BY stage').fetchall(),
                             F134)
            for bad in (None, '', '   '):
                with self.assertRaises(sqlite3.IntegrityError):
                    conn.execute('UPDATE stage_meaning SET relation_ko=? WHERE stage=0', (bad,))
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("INSERT INTO stage_meaning(stage, relation_ko) VALUES (10, '친구')")
        finally:
            conn.close()
        self.assertNotIn('relation_ko', (RUNTIME / 'game/data/year.json').read_text(encoding='utf-8'))
        from yeardb import impact
        self.assertIn('stage_meaning', impact.STRUCTURE_TABLES)


class Spec(unittest.TestCase):
    def test_relation_stages(self):
        self.assertEqual(relations.relation_stages(),
                         [{'stage': s, 'minAffection': s, 'maxAffection': TOPS[s], 'relationKo': n} for s, n in F134])

    def test_same_table_for_every_relation_kind_and_no_fixed_sentence(self):
        kinds = {}
        for cid, month in (('cast.01', '2024-07'), ('cast.04', '2024-07'), ('cast.08', '2024-07')):
            sp = relations.spec(cid, month, False)
            kinds[cid] = sp['relation']
            self.assertEqual(set(sp), PRE_F134_KEYS | set(relations.F134_KEYS))
            self.assertEqual(sp['relationStages'], relations.relation_stages())
        self.assertEqual(kinds, {'cast.01': 'peer', 'cast.04': 'senior', 'cast.08': 'peer'})

    def test_before_first_meeting_is_stage_0_whatever_the_score(self):
        for affection in (None, 0, 20, 40, 60, 80, 100):
            sp = relations.spec('cast.08', '2024-03', True, affection=affection)
            self.assertEqual(sp['currentRelation']['relationKo'], '처음 보는 사이', affection)
            self.assertEqual(sp['currentRelation']['stage'], 0)
            self.assertEqual(sp['baseTier'], 'polite')       # speech tier unchanged (F39)

    def test_after_meeting_follows_the_score(self):
        want = {19: '처음 보는 사이', 20: '얼굴과 이름을 아는 사이', 45: '편한 친구', 79: '호감 있는 친구', 80: '썸',
                100: '썸'}
        for affection, name in want.items():
            self.assertEqual(relations.spec('cast.04', '2024-07', False, affection=affection)['currentRelation']
                             ['relationKo'], name)
        self.assertIsNone(relations.spec('cast.04', '2024-07', False)['currentRelation'])
        for bad in (-1, 101, '40', 40.0, True):
            for before in (False, True):
                with self.assertRaises(ValueError):
                    relations.relation_at(bad, before)

    def test_speech_tiers_ignore_the_table(self):
        # 「40 편한 친구」 is a feeling, not a casual-speech rule: base tiers stay as the relation timeline says.
        self.assertEqual(relations.spec('cast.04', '2024-03', False, affection=45)['baseTier'], 'polite')
        self.assertEqual(relations.spec('cast.04', '2024-05', False, affection=0)['baseTier'], 'casual')
        for cid in relations.casts():
            for month in ('2024-03', '2024-05', '2024-07', '2024-10'):
                try:
                    full = relations.spec(cid, month, False, affection=60)
                except (relations.RelationGap, KeyError):
                    continue
                self.assertEqual(set(relations.without_relation_table(full)), PRE_F134_KEYS)

    def test_missing_row_is_a_gap(self):
        with tempfile.TemporaryDirectory() as tmp:
            rows = _jsonl(SEED / 'stage_meaning.jsonl')
            _write_jsonl(pathlib.Path(tmp) / 'stage_meaning.jsonl', rows[:4])
            with self.assertRaises(relations.RelationGap):
                relations.relation_stages(tmp)
            rows[4]['relation_ko'] = ' '
            _write_jsonl(pathlib.Path(tmp) / 'stage_meaning.jsonl', rows)
            with self.assertRaises(relations.RelationGap):
                relations.relation_stages(tmp)


class FrozenPackets(unittest.TestCase):
    """heroine_reaction v5/v7, the gate and reading v7 and the scene draft keep their relation block (input hashes)."""

    def test_packet_relation_block_has_no_f134_keys(self):
        from db.tools.agentq import packet
        for cid, month, event in (('cast.04', '2024-05', 'p3.common.m05'), ('cast.08', '2024-03', 'p3.common.m03'),
                                  ('cast.01', '2024-07', 'p3.common.m07')):
            self.assertEqual(set(packet.relation_spec(cid, month, event)), PRE_F134_KEYS)


class StagesCsv(unittest.TestCase):
    def test_ledger_column_is_generated_from_the_seed(self):
        self.assertEqual(relations.STAGES_CSV.read_bytes(), relations.stages_csv_text().encode('utf-8'))
        text = relations.STAGES_CSV.read_text(encoding='utf-8-sig').splitlines()
        self.assertTrue(text[0].startswith('stage,min_affection,max_affection,relation_ko,'))
        self.assertEqual([line.split(',')[3] for line in text[1:]], [n for _s, n in F134])

    def test_drift_is_reported(self):
        good = relations.STAGES_CSV.read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / 'stages.csv'
            path.write_bytes(good.replace('편한 친구'.encode(), '친구'.encode()))
            with mock.patch.object(relations, 'STAGES_CSV', path):
                self.assertTrue(any('stages.csv relation_ko differs' in p for p in relations.check()))
                relations.write_stages_csv()
            self.assertEqual(path.read_bytes(), good)


class VoiceReports(unittest.TestCase):
    """F33-F43 regression: the written voice reports are byte-identical to a fresh run."""

    def test_scene_and_quick_reports_current(self):
        from db.tools.voice import quick_report, scene_report
        self.assertTrue(scene_report.check_written()[0])
        self.assertTrue(quick_report.check_written()[0])


if __name__ == '__main__':
    unittest.main()

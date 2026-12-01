#!/usr/bin/env python3
"""Generation-frame PR 6: variant lines and body lines into the game (no model calls, TEST lines only).

docs/design/generation-frame/README.md 7-9 and 17 row 6:
  - migration 017 (seed 17 -> 18): event_line.variant_key / reaction_cast_id and rule_reaction_speaker, no export byte;
  - seed-scenes: every heroine's reaction item is her reaction line (EV35 reactionOf); one reaction line per option
    and heroine replaces the third-speaker refusal; manuscript `variants` become keyed lines with the registry key;
    stage only on a stage beat and never in her first-meeting event (F151); given only a score an active emotion
    she can carry gives her (F150); a promoted variant keeps tiers and provenance;
  - export folds keyed lines into the base line's `variants` (node IDs stay) and emits rules.reactionSpeakers;
    F168/F169 checks; the emotionShift tables are the score table's rows;
  - more than one stage beat per event;
  - promotion slot: unit kind, slot and variant key (keyed reaction -> variants, beat_line -> body line `turn`).
The manuscript copies live in temporary folders; the real lines files are never changed.
"""
import copy, hashlib, json, pathlib, shutil, sys, tempfile, unittest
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
from db.tools.agentq import gate  # noqa: E402
from db.tools.eventsys import model, reach, scene_seed, score_table  # noqa: E402

LINES = ROOT / 'docs/design/scene-fill/lines'
JULY = 'ev.2024-07.summer'
B5B = 'p3.common.m07.b5.choice.b'
TEST_TEXT = '[시험] 변형 줄'


def _jsonl(path):
    return [json.loads(x) for x in pathlib.Path(path).read_text(encoding='utf-8').splitlines() if x.strip()]


def _reaction(doc, scene_id, key, speaker):
    scene = next(s for s in doc['scenes'] if s['sceneID'] == scene_id)
    option = next(o for o in scene['options'] if o['key'] == key)
    return option, next((r for r in option['reactions'] if r['speaker'] == speaker), None)


class Workspace(unittest.TestCase):
    """A copy of the seed and of the manuscript folder; seed-scenes and export run on the copies."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = pathlib.Path(self.tmp.name)
        self.seed, self.lines = root / 'seed', root / 'lines'
        shutil.copytree(SEED, self.seed)
        shutil.copytree(LINES, self.lines)

    def edit(self, event, change):
        path = self.lines / f'{event}.json'
        doc = json.loads(path.read_text(encoding='utf-8'))
        change(doc)
        path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')

    def build(self):
        return scene_seed.build(seed_dir=self.seed, lines_dir=self.lines)

    def year(self):
        year_text, _actors, _warnings = yeardb.export_bundle(self.seed)
        return json.loads(year_text)


def _response(year, option_id):
    for event in year['events']:
        for beat in event.get('beatChain', []):
            for option in (beat.get('choice') or {}).get('options', []):
                if option['id'] == option_id:
                    return option
    raise KeyError(option_id)


class Migration017(unittest.TestCase):
    def mod(self):
        return next(m for num, _n, m in fx.load_migrate().load_migrations(fx.MIGRATIONS) if num == '017')

    def test_defaults_and_refusals(self):
        out = self.mod().migrate({'event_line': [{'line_id': 'x', 'stage': None}]}, None)
        self.assertEqual(out['event_line'][0]['variant_key'], '')
        self.assertIsNone(out['event_line'][0]['reaction_cast_id'])
        self.assertEqual(out['rule_reaction_speaker'][0]['max_speakers'], 2)
        with self.assertRaises(ValueError):
            self.mod().migrate({'rule_reaction_speaker': [{'id': 1, 'max_speakers': 3, 'note': None, 'source': None}]}, None)
        with self.assertRaises(ValueError):
            self.mod().migrate({'event_line': [{'line_id': 'x', 'stage': 40, 'variant_key': 'stage=20',
                                                'reaction_cast_id': 'cast.01'}]}, None)

    def test_down_up_keeps_the_live_seed_and_every_export_byte(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            seed = root / 'seed'
            shutil.copytree(SEED, seed)
            (seed / 'rule_reaction_speaker.jsonl').unlink()
            (seed / 'seed_meta.jsonl').write_text('{"id":1,"seed_format_version":17}\n', encoding='utf-8')
            migrations = fx.copy_migrations(root / 'migrations')
            code, out, err = fx.run_migrate(['--seed-dir', str(seed), '--migrations-dir', str(migrations)])
            steps = ','.join(s for s in fx.MIGRATION_STEPS if s >= '017')
            self.assertEqual((code, out), (0, f'MIGRATED 17 -> {fx.FORMAT} steps={steps}\n'), err)
            for name in ('rule_reaction_speaker.jsonl', 'event_line.jsonl', 'seed_meta.jsonl'):
                self.assertEqual((seed / name).read_bytes(), (SEED / name).read_bytes(), name)
            row = _jsonl(migrations / 'report.jsonl')[0]
            self.assertEqual((row['step'], row['check'], row['outputChange']), ('017', 'passed', False))
            for rel, digest in row['exportSHA256'].items():
                self.assertEqual(hashlib.sha256((RUNTIME / rel).read_bytes()).hexdigest(), digest, rel)


class SeedAndExport(Workspace):
    def test_live_seed_marks_every_heroine_reaction_line(self):
        lines = _jsonl(SEED / 'event_line.jsonl')
        marked = [l for l in lines if l['reaction_cast_id']]
        self.assertTrue(marked)
        speakers = {v: k for k, v in scene_seed.SPEAKER_CAST.items()}
        for line in marked:
            self.assertEqual((line['section'], line['speaker_id']), ('response', speakers[line['reaction_cast_id']]))
        keys = [(l['option_id'], l['reaction_cast_id'], l['variant_key']) for l in marked]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(_jsonl(SEED / 'rule_reaction_speaker.jsonl')[0]['max_speakers'], 2)

    def test_emotion_shift_tables_are_the_score_table_rows(self):
        options = {r['option_id']: r for r in _jsonl(SEED / 'choice_option.jsonl')}
        found = 0
        for row in reach.cells():
            rows = score_table.shift_rows(*self._fixture(row))
            stored = ((options[row['optionID']]['extra_json'].get('emotionShift') or {}).get(row['castID']) or {})
            self.assertEqual(stored.get('rows', []), rows, (row['optionID'], row['castID']))
            found += bool(rows)
        self.assertGreater(found, 100)

    @staticmethod
    def _fixture(row):
        event = next(e for e in model.registered_events() if e['eventID'] == row['eventID'])
        beat = next(b for b in event['beats'] if b['beatID'] == row['beatID'])
        option = next(o for o in beat['options'] if o['key'] == row['optionKey'])
        return beat, option, row['slot'], model.cast_data(event)['mbti'][row['castID']]

    def test_variants_become_keyed_lines_folded_into_the_base_line(self):
        def add(doc):
            _option, item = _reaction(doc, 'm07.b5', 'b', 'saeyan')
            item['variants'] = [{'key': 'stage=40|given=0', 'text': TEST_TEXT + ' 3'},
                                {'key': 'stage=40', 'text': TEST_TEXT + ' 1'},
                                {'key': 'given=0', 'text': TEST_TEXT + ' 2'}]
        self.edit(JULY, add)
        self.build()
        rows = [l for l in _jsonl(self.seed / 'event_line.jsonl') if l['option_id'] == B5B and l['reaction_cast_id'] == 'cast.01']
        base = next(l for l in rows if l['variant_key'] == '')
        keyed = {l['variant_key']: l for l in rows if l['variant_key']}
        self.assertEqual(set(keyed), {'stage=40', 'given=0', 'stage=40|given=0'})
        for key, line in keyed.items():
            self.assertEqual((line['seq'], line['condition_id'], line['speaker_id']), (base['seq'], None, base['speaker_id']))
            self.assertEqual(line['stage'], 40 if 'stage' in key else None)
            self.assertTrue(line['line_id'].startswith(base['line_id'] + '.v.'))
        line = next(l for l in _response(self.year(), B5B)['response'] if l['id'] == base['line_id'])
        self.assertEqual(line['reactionOf'], {'option': B5B, 'gameCastID': 'cast.01'})
        self.assertEqual([v['key'] for v in line['variants']], ['stage=40', 'given=0', 'stage=40|given=0'])
        self.assertTrue(all(v['text'].startswith(TEST_TEXT) for v in line['variants']))

    def test_promoted_variant_keeps_tiers_and_provenance(self):
        gen = {'tiers': {'polite': '[시험] 해요체'}, 'emotionTag': None, 'candidateID': 990001, 'runID': 'run.test',
               'inputHash': 'sha256:test', 'approvedAt': '2026-11-30T00:00:00Z'}
        self.edit(JULY, lambda doc: _reaction(doc, 'm07.b5', 'b', 'saeyan')[1].update(
            variants=[{'key': 'stage=40', 'text': TEST_TEXT, 'generated': gen}]))
        self.build()
        keyed = next(l for l in _jsonl(self.seed / 'event_line.jsonl') if l['variant_key'] == 'stage=40')
        self.assertEqual(keyed['base_tier'], 'casual')
        tiers = {r['speech_tier']: r['text'] for r in _jsonl(self.seed / 'line_variant.jsonl') if r['line_id'] == keyed['line_id']}
        self.assertEqual(tiers, {'polite': '[시험] 해요체'})
        prov = [json.loads(r['seed_row_key'])['line_id'] for r in _jsonl(self.seed / 'content_provenance.jsonl')
                if r['candidate_id'] == 990001]
        self.assertEqual(sorted(set(prov)), [keyed['line_id']])

    def test_refusals(self):
        cases = {
            'stage off a stage beat': ('m07.b4', 'a', 'saeyan', [{'key': 'stage=40', 'text': TEST_TEXT}]),
            'given no emotion reaches': ('m07.b1', 'a', 'saeyan', [{'key': 'given=0', 'text': TEST_TEXT}]),
            'unknown axis': ('m07.b5', 'b', 'saeyan', [{'key': 'memory=1', 'text': TEST_TEXT}]),
            'repeated key': ('m07.b5', 'b', 'saeyan', [{'key': 'stage=40', 'text': 'a'}, {'key': 'stage=40', 'text': 'b'}]),
            'empty text': ('m07.b5', 'b', 'saeyan', [{'key': 'stage=40', 'text': ' '}]),
        }
        for why, (scene, key, speaker, variants) in cases.items():
            with self.subTest(why):
                shutil.rmtree(self.lines)
                shutil.copytree(LINES, self.lines)
                self.edit(JULY, lambda doc: _reaction(doc, scene, key, speaker)[1].update(variants=variants))
                with self.assertRaises(ValueError):
                    self.build()

    def test_first_meeting_has_no_stage_variant(self):
        """F151: 「처음 보는 사이」 for her whole first-meeting event (no stage axis even on a stage beat)."""
        registry = scene_seed._variant_registry()
        b = mock.Mock()
        with self.assertRaises(ValueError) as caught:
            scene_seed._variant_lines(b, 'x.line.001', [{'key': 'stage=0', 'text': TEST_TEXT}], 'cast.08', 'opt',
                                      'casual', stage_beat=True, first_meeting=True, given=set())
        self.assertIn('F151', str(caught.exception))
        scene_seed._variant_lines(b, 'x.line.001', [{'key': 'stage=0', 'text': TEST_TEXT}], 'cast.08', 'opt',
                                  'casual', stage_beat=True, first_meeting=False, given=set())
        b.variant_line.assert_called_once()
        self.assertEqual(registry.parse('stage=0'), {'stage': 0})

    def test_one_reaction_line_per_option_and_heroine(self):
        def twice(doc):
            option, item = _reaction(doc, 'm07.b1', 'a', 'saeyan')
            option['reactions'].append(dict(item))
        self.edit(JULY, twice)
        with self.assertRaisesRegex(ValueError, 'one reaction line per option and heroine'):
            self.build()

    def test_three_heroines_may_react_and_all_are_reaction_lines(self):
        """No third-speaker refusal: 나츠 joins 새얀 and 루아; who speaks is the runtime's EV35 choice."""
        self.edit(JULY, lambda doc: _reaction(doc, 'm07.b1', 'c', 'saeyan')[0]['reactions'].append(
            {'speaker': 'natsu', 'text': TEST_TEXT}))
        self.build()
        option = _response(self.year(), 'p3.common.m07.b1.choice.c')
        refs = sorted(l['reactionOf']['gameCastID'] for l in option['response'] if 'reactionOf' in l)
        self.assertEqual(refs, ['cast.01', 'cast.04', 'cast.08'])
        natsu = next(l for l in option['response'] if l.get('reactionOf', {}).get('gameCastID') == 'cast.08')
        self.assertIn('"present"', json.dumps(natsu['condition']))   # F87: hidden while she is absent

    def test_reaction_speakers_only_with_reaction_lines(self):
        year = self.year()
        self.assertEqual(year['rules']['reactionSpeakers'], 2)
        lines = _jsonl(self.seed / 'event_line.jsonl')
        for line in lines:
            line['reaction_cast_id'] = None
        (self.seed / 'event_line.jsonl').write_text(''.join(json.dumps(l, ensure_ascii=False, separators=(',', ':')) + '\n'
                                                            for l in lines), encoding='utf-8')
        self.assertNotIn('reactionSpeakers', self.year()['rules'])

    def test_f168_interior_stage_and_f169_base(self):
        self.edit(JULY, lambda doc: _reaction(doc, 'm07.b5', 'b', 'saeyan')[1].update(
            variants=[{'key': 'stage=20', 'text': 'a'}, {'key': 'stage=60', 'text': 'b'}]))
        self.build()
        with self.assertRaisesRegex(CliError, 'F168'):
            yeardb.export_bundle(self.seed)
        lines = [l for l in _jsonl(self.seed / 'event_line.jsonl') if l['variant_key'] != 'stage=60']
        for line in lines:
            if line['option_id'] == B5B and line['reaction_cast_id'] == 'cast.01' and line['variant_key'] == '':
                line['reaction_cast_id'] = None   # the keyed line loses its base reaction line
        (self.seed / 'event_line.jsonl').write_text(''.join(json.dumps(l, ensure_ascii=False, separators=(',', ':')) + '\n'
                                                            for l in lines), encoding='utf-8')
        with self.assertRaisesRegex(CliError, 'F169'):
            yeardb.export_bundle(self.seed)


class TwoStageBeats(Workspace):
    """More than one stage beat in one event (design 17 row 6): seed, checks, export and the calculator."""

    def patched(self):
        events = copy.deepcopy(model.registered_events())
        july = next(e for e in events if e['eventID'] == JULY)
        for beat in july['beats']:
            if beat['beatID'] in ('m07.b3', 'm07.b5'):
                beat['stageBeat'] = True
        return events, july

    def test_two_stage_beats(self):
        events, july = self.patched()
        self.edit(JULY, lambda doc: [_reaction(doc, s, 'a', 'saeyan')[1].update(variants=[{'key': 'stage=40', 'text': TEST_TEXT}])
                                     for s in ('m07.b3', 'm07.b5')])
        with mock.patch.object(scene_seed, '_fixture_event', lambda eid: next(e for e in events if e['eventID'] == eid)):
            self.build()
        split = {r['beat_id'] for r in _jsonl(self.seed / 'template_beat.jsonl') if r['stage_split'] == 1
                 and r['event_id'] == 'p3.common.m07'}
        self.assertEqual(split, {'p3.common.m07.b3', 'p3.common.m07.b5'})
        year = self.year()
        for option in ('p3.common.m07.b3.choice.a', 'p3.common.m07.b5.choice.a'):
            base = next(l for l in _response(year, option)['response'] if l.get('reactionOf', {}).get('gameCastID') == 'cast.01')
            self.assertEqual([v['key'] for v in base['variants']], ['stage=40'])
        counts = reach.axis_counts([r for r in reach.cells(event_data=[july]) if r['eventID'] == JULY])
        stage_rows = [r for r in reach.cells(event_data=[july]) if r['stageBeat']]
        self.assertEqual({r['beatID'] for r in stage_rows}, {'m07.b3', 'm07.b5'})
        self.assertGreater(counts['total']['stage'], 0)


class ExportPathsDB10(unittest.TestCase):
    """DB-10 (F153): EXPORT_PATHS x save_contract.FIELD_CLASSES; an unmapped column or unclassified path fails."""
    # Paths the map names that today's content does not export (no keyed line yet, no reason-variant condition,
    # no member source version or cast assignment kind in the seed).
    ABSENT_TODAY = {'casts[].assignmentKind', 'events[].choice.options[].response[].variants',
                    'events[].reasonVariantLines.*[].condition', 'members[].sourceVersion'}

    def columns(self):
        conn = yeardb.new_db()
        return lambda table: [r[1] for r in conn.execute(f'PRAGMA table_info("{table}")')]

    def test_every_column_is_classified(self):
        from yeardb import export_paths
        rows = export_paths.check(SEED, yeardb.CONTENT_TABLES, self.columns())
        classes = {(t, c): k for t, c, k, _p in rows}
        self.assertEqual(classes[('event_line', 'variant_key')], 'T')
        self.assertEqual(classes[('event_line', 'reaction_cast_id')], 'S')
        self.assertEqual(classes[('choice_option', 'extra_json')], 'S')        # emotionShift
        self.assertEqual(classes[('rule_reaction_speaker', 'max_speakers')], 'S')
        for table in ('event_card', 'option_card', 'stage_meaning', 'content_provenance'):
            self.assertEqual({k for (t, _c), k in classes.items() if t == table}, {'production-only'}, table)
        self.assertEqual(classes[('line_variant', 'text')], 'T')                  # speech tiers in text.ko.json

    def test_gaps_and_unclassified_paths_fail(self):
        from yeardb import export_paths
        cols = self.columns()
        with self.assertRaisesRegex(CliError, 'D001'):
            export_paths.check(SEED, yeardb.CONTENT_TABLES, lambda t: cols(t) + (['new_column'] if t == 'event' else []))
        with mock.patch.dict(export_paths.EXPORT_PATHS['event'], {'title': ('events[].noSuchField',)}):
            with self.assertRaisesRegex(CliError, 'unclassified export path'):
                export_paths.check(SEED, yeardb.CONTENT_TABLES, cols)
        with tempfile.TemporaryDirectory() as tmp:
            seed = pathlib.Path(tmp)
            shutil.copytree(SEED, seed, dirs_exist_ok=True)
            rows = _jsonl(seed / 'choice_option.jsonl')
            rows[0]['extra_json']['unclassifiedKey'] = 1
            (seed / 'choice_option.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows),
                                                      encoding='utf-8')
            with self.assertRaisesRegex(CliError, 'unclassifiedKey'):
                export_paths.check(seed, yeardb.CONTENT_TABLES, cols)

    def test_mapped_paths_exist_in_the_export(self):
        from yeardb import export_paths
        contract = export_paths.save_contract()
        year = json.loads((RUNTIME / 'game/data/year.json').read_text(encoding='utf-8'))
        leaves = {l.replace('events[].beatChain[].lines', 'events[].lines').replace('events[].beatChain[].after', 'events[].after')
                   .replace('events[].beatChain[].choice', 'events[].choice') for l in contract.leaf_paths(year)}
        leaves |= contract.leaf_paths(year)
        missing = set()
        for _t, _c, _k, found in export_paths.check(SEED, yeardb.CONTENT_TABLES, self.columns()):
            for path in found:
                if path.startswith('@') or path == 'textTable':
                    continue
                if not any(l == path or l.startswith(path + '.') or l.startswith(path + '[') for l in leaves):
                    missing.add(path)
        self.assertEqual(missing, self.ABSENT_TODAY)

    def test_impact_reads_the_classes(self):
        from yeardb import impact
        self.assertEqual(impact._classify('event_line', 'fk:reaction_cast_id'), 'structure')
        self.assertEqual(impact._classify('event_line', 'fk:speaker_id'), 'text')
        self.assertEqual(impact._classify('event_card', 'fk:event_id'), 'production-only')
        self.assertEqual(impact._classify('template_beat', 'fk:location_id'), 'production-only')


class PromotionSlot(unittest.TestCase):
    def doc(self):
        return json.loads((LINES / f'{JULY}.json').read_text(encoding='utf-8'))

    @staticmethod
    def cand(**kw):
        base = {'candidate_id': 7, 'unit_kind': 'reaction', 'event_id': 'p3.common.m07', 'beat_id': 'p3.common.m07.b5',
                'option_id': B5B, 'slot_id': B5B, 'cast_id': 'cast.01', 'variant_key': '', 'stage': None}
        base.update(kw)
        return base

    def test_cell_key_and_slots(self):
        doc = self.doc()
        base = self.cand()
        self.assertEqual(gate.cell_key(base), ('reaction', 'p3.common.m07', 'p3.common.m07.b5', B5B, 'cast.01', ''))
        reactions, idx = gate.manuscript_slot(doc, base)
        self.assertEqual(reactions[idx]['speaker'], 'saeyan')
        keyed = self.cand(variant_key='stage=40', stage=40)
        variants, idx = gate.manuscript_slot(doc, keyed)
        self.assertEqual((variants, idx), ([], None))
        self.assertNotIn('variants', reactions[gate.manuscript_slot(doc, base)[1]])   # reads change nothing
        container, _ = gate.manuscript_slot(doc, keyed, create=True)
        self.assertIs(container, reactions[gate.manuscript_slot(doc, base)[1]]['variants'])

    def test_place_and_items(self):
        doc = self.doc()
        keyed = self.cand(variant_key='given=0')
        container, idx = gate.manuscript_slot(doc, keyed, create=True)
        item = gate._cell_item(keyed, {'speaker': 'saeyan', 'text': TEST_TEXT, 'generated': {'candidateID': 7}}, None)
        gate._place(container, idx, item, keyed)
        self.assertEqual(container, [{'key': 'given=0', 'text': TEST_TEXT, 'generated': {'candidateID': 7}}])
        # replacing the base item keeps the variants under it
        base = self.cand()
        reactions, bidx = gate.manuscript_slot(doc, base)
        previous = reactions[bidx]
        new = gate._cell_item(base, {'speaker': 'saeyan', 'text': 'x', 'generated': {'candidateID': 8, 'replaced': previous}}, previous)
        self.assertEqual(new['variants'], previous['variants'])
        self.assertNotIn('variants', new['generated']['replaced'])
        # a beat_line goes to its turn, in turn order
        lines = [{'speaker': 'narrator', 'text': 'a', 'turn': 'm07.b5.t100'}, {'speaker': 'lua', 'text': 'b', 'turn': 'm07.b5.t300'}]
        turn = self.cand(unit_kind='beat_line', option_id=None, slot_id='m07.b5.t200')
        gate._place(lines, None, gate._cell_item(turn, {'speaker': 'saeyan', 'text': 'c', 'generated': {}}, None), turn)
        self.assertEqual([l['turn'] for l in lines], ['m07.b5.t100', 'm07.b5.t200', 'm07.b5.t300'])

    def test_variant_needs_the_base_item_and_other_kinds_wait(self):
        doc = self.doc()
        from db.tools.agentq.hashing import AgentqError
        with self.assertRaises(AgentqError):
            gate.manuscript_slot(doc, self.cand(cast_id='cast.08', variant_key='stage=40'))   # 나츠 has no b5.b item
        with self.assertRaises(AgentqError):
            gate.manuscript_slot(doc, self.cand(unit_kind='conclusion', slot_id='good'))

    def test_collab_line_keys(self):
        from db.tools.collab import common
        self.assertTrue(common.line_item({'speaker': 'saeyan', 'text': 'a', 'variants': []}))
        self.assertTrue(common.line_item({'speaker': 'saeyan', 'text': 'a', 'generated': {}, 'variants': []}))
        self.assertTrue(common.line_item({'speaker': 'saeyan', 'text': 'a', 'turn': 'm07.b5.t100'}))
        self.assertFalse(common.line_item({'key': 'stage=40', 'text': 'a'}))   # a keyed line is not a free line item


if __name__ == '__main__':
    unittest.main()

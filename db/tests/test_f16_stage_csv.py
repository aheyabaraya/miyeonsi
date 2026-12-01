#!/usr/bin/env python3
"""F16 §8: per-step K1, CSV export, A105, CHECK/FK, F168."""
import copy, csv, io, json, pathlib, sqlite3, sys, tempfile, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import change_fixture as fx  # noqa: E402
import yeardb  # noqa: E402
from yeardb.csv_export import CSV_FILES, README_BODY, _label

EMOTION_ROWS = (
    ('disappointment', 'capPositive', 'event'),
    ('flutter', 'negativeToNeutral', 'event'),
    ('hurt', 'capPositive', 'next_choice'),
    ('jealousy', 'neutralToNegative', 'event'),
    ('moved', 'negativeToNeutral', 'event'),
    ('sulk', 'capPositive', 'event'),
    ('wariness', 'none', 'event'),
)
EMOTION_ORDER = ('sulk', 'jealousy', 'hurt', 'disappointment', 'wariness', 'flutter', 'moved')


def _csv_bytes(header, rows):
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator='\n', quoting=csv.QUOTE_MINIMAL)
    writer.writerow(header)
    for row in rows:
        writer.writerow(row)
    return ('\ufeff' + buf.getvalue()).encode('utf-8')


class F16StageCsvTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = pathlib.Path(self.tmp.name)
        self.highlight = self.root / 'highlight'
        self.highlight.mkdir()

    def test_chain_k1_nulls_and_empty_tables(self):
        seed = self.root / 'seed'
        migrations = self.root / 'migrations'
        fx.copy_repo_seed(seed)
        fx.copy_migrations(migrations)
        migrate_mod = fx.load_migrate()
        mods = migrate_mod.load_migrations(migrations)
        working = yeardb.load_seed_dicts(seed)
        for num, name, mod in mods:
            ctx = migrate_mod.MigrationContext(
                fx.REPO, fx.RUNTIME, seed, mod.FROM_VERSION, mod.TO_VERSION, {},
            )
            with fx.highlight_env(self.highlight):
                result = mod.migrate(copy.deepcopy(working), ctx)
            migrate_mod._set_version(result, mod.TO_VERSION)
            dest = self.root / f'k1-{num}'
            fx.finish_migrations(result, mod.TO_VERSION, mods, dest, self.highlight, seed)
            fx.assert_k1(self, dest, self.highlight)
            if num == '005':
                for row in result['event_line']:
                    self.assertIsNone(row['emotion_tag'])
                    self.assertIsNone(row['stage'])
            elif num == '006':
                self.assertEqual(len(result['template_beat']), 51)
                for row in result['template_beat']:
                    self.assertTrue(row['beat_id'].endswith('.b0'))
                    self.assertEqual(row['stage_split'], 0)
            elif num == '007':
                self.assertEqual(len(result['emotion']), 7)
            elif num == '008':
                self.assertEqual(len(result['emotion']), 7)
                self.assertEqual(result['stage_meaning'], [])
                self.assertEqual(result['emotion_shift_line'], [])
                self.assertEqual(result['stage_tail_line'], [])
                self.assertEqual(result['ladder_template'], [])
            working = result
        conn = yeardb.build(':memory:', self.root / 'k1-011')
        try:
            self.assertEqual(conn.execute('PRAGMA foreign_key_check').fetchall(), [])
        finally:
            conn.close()

    def _filled_catalog(self):
        cat = fx.Catalog(self.root / 'csv-cat')
        cat.rows['emotion'] = [
            {
                'emotion_id': eid, 'read_shift': shift, 'lifetime': life,
                'note': None, 'source': None,
                'allowed_deltas': json.dumps(yeardb.PUBLISHED_ALLOWED_DELTAS[eid], separators=(',', ':')),
            }
            for eid, shift, life in EMOTION_ROWS
        ]
        cat.rows['stage_meaning'] = [{
            'stage': 0, 'face_note': 'Synthetic face', 'dialogue_note': 'Synthetic distance',
            'source': 'Synthetic source', 'note': 'Synthetic, note', 'relation_ko': 'Synthetic relation',
        }]
        cat.rows['expression_stage'] = [{
            'cast_id': fx.CAST, 'min_affection': 0, 'label': None,
            'asset_id': fx.ASSET_NEUTRAL, 'voice_on_click': 1,
        }]
        cat.rows['location'] = [
            {'location_id': 'loc.synthetic', 'name': 'Synthetic hall', 'scene_id': fx.SCENE},
        ]
        cat.rows['template_beat'][0]['location_id'] = 'loc.synthetic'
        cat.rows['relationship_checkpoint'] = [{
            'event_id': fx.EVENT, 'keep_min': 20, 'contender_min': None,
            'note': 'Synthetic keep', 'source': 'Synthetic cp',
        }]
        cat.rows['event_presence_rule'] = [{
            'event_id': fx.EVENT, 'min_affection': 0, 'max_present': 5,
            'rank_by': 'affection', 'note': None, 'source': None,
        }]
        cat.rewrite()
        return cat

    def test_export_csv_bytes_and_check(self):
        cat = self._filled_catalog()
        dest = self.root / 'csv-out'
        code, stdout, err = fx.run_yeardb([
            'export-csv', '--seed-dir', str(cat.seed), '--dir', str(dest),
        ])
        self.assertEqual(code, 0, err)
        self.assertEqual(stdout, f'EXPORTED CSV: {dest} files={len(CSV_FILES)}\n')
        self.assertEqual(tuple(p.name for p in sorted(dest.iterdir(), key=lambda p: p.name)), tuple(sorted(CSV_FILES)))

        emotion_rows = []
        by_id = {eid: (shift, life) for eid, shift, life in EMOTION_ROWS}
        for eid in EMOTION_ORDER:
            shift, life = by_id[eid]
            emotion_rows.append([
                _label('emotion', 'emotion_id', eid),
                _label('emotion', 'read_shift', shift),
                _label('emotion', 'lifetime', life),
                '', '', eid,
            ])
        expected = {
            '감정.csv': _csv_bytes(
                ['감정', '점수 이동', '지속', '설명', '출처', 'ID'], emotion_rows,
            ),
            '함정.csv': _csv_bytes(
                ['유형', '상황 태그', '하는 일', '값', '감정 꼬리표', '근거', '힌트 초안', '수첩 초안', 'ID'],
                [],
            ),
            '단계.csv': _csv_bytes(
                ['단계', '호감 범위', '표정', '대사 거리감', '표정 자산', '클릭 음성', '설명', '출처', 'ID'],
                [[
                    _label('stage', 'stage', 0), '0–19', 'Synthetic face', 'Synthetic distance',
                    '있음', '있음', 'Synthetic, note', 'Synthetic source', f'{fx.CAST}:0',
                ]],
            ),
            '점검.csv': _csv_bytes(
                ['사건', '등장 하한', '탈락 문턱', '유력 문턱', '등장 상한', '등장 순서', '설명', '출처', 'ID'],
                [[
                    'Synthetic title', 0, 20, '', 5, '호감 순',
                    'Synthetic keep', 'Synthetic cp', fx.EVENT,
                ]],
            ),
            '사건 목록.csv': _csv_bytes(
                ['사건', '종류', '비트 순서', '비트', '단계별 반응', '장소', '계절', '날씨', '시간대', '상황 태그', '흐름', '설명', '출처', 'ID'],
                [
                    [
                        'Synthetic title', '본편 사건', 0, '', '공통 반응', 'Synthetic hall',
                        '', '', '', '', '사건 끝', '', '', fx.EVENT + '.b0',
                    ],
                    [
                        'Synthetic close', '엔딩 사건', 0, '', '공통 반응', '',
                        '', '', '', '', '', '', '', fx.CLOSE_EVENT + '.b0',
                    ],
                ],
            ),
            'README.md': README_BODY.encode('utf-8'),
        }
        for name in CSV_FILES:
            got = (dest / name).read_bytes()
            self.assertEqual(got, expected[name], name)
            if name.endswith('.csv'):
                self.assertTrue(got.startswith('\ufeff'.encode('utf-8')), name)
                self.assertNotIn(b'\r', got)
            else:
                self.assertFalse(got.startswith('\ufeff'.encode('utf-8')), name)
        self.assertTrue('Synthetic, note' in expected['단계.csv'].decode('utf-8'))

        code, stdout, err = fx.run_yeardb([
            'export-csv', '--seed-dir', str(cat.seed), '--dir', str(dest), '--check',
        ])
        self.assertEqual(code, 0, err)
        self.assertEqual(stdout, f'OK CSV: {dest} files={len(CSV_FILES)}\n')

        readme = dest / 'README.md'
        before = {p.name: p.read_bytes() for p in dest.iterdir()}
        readme.write_bytes(before['README.md'][:-1] + b'X\n')
        code, stdout, err = fx.run_yeardb([
            'export-csv', '--seed-dir', str(cat.seed), '--dir', str(dest), '--check',
        ])
        self.assertEqual(code, 1)
        self.assertEqual(err, 'ERROR X001: csv differs: README.md\n')
        self.assertEqual({p.name: p.read_bytes() for p in dest.iterdir()}, {
            **before, 'README.md': before['README.md'][:-1] + b'X\n',
        })
        readme.write_bytes(before['README.md'])
        (dest / '단계.csv').unlink()
        code, stdout, err = fx.run_yeardb([
            'export-csv', '--seed-dir', str(cat.seed), '--dir', str(dest), '--check',
        ])
        self.assertEqual(code, 1)
        self.assertEqual(err, 'ERROR X001: csv differs: 단계.csv\n')
        self.assertFalse((dest / '단계.csv').exists())
        (dest / '감정.csv').write_bytes(before['감정.csv'][:-1] + b'Z')
        code, stdout, err = fx.run_yeardb([
            'export-csv', '--seed-dir', str(cat.seed), '--dir', str(dest), '--check',
        ])
        self.assertEqual(code, 1)
        self.assertEqual(err, 'ERROR X001: csv differs: 감정.csv\n')

    def test_empty_tables_header_only(self):
        cat = fx.Catalog(self.root / 'empty-cat')
        dest = self.root / 'csv-empty'
        code, stdout, err = fx.run_yeardb([
            'export-csv', '--seed-dir', str(cat.seed), '--dir', str(dest),
        ])
        self.assertEqual(code, 0, err)
        emotion = (dest / '감정.csv').read_bytes()
        stage = (dest / '단계.csv').read_bytes()
        check = (dest / '점검.csv').read_bytes()
        self.assertEqual(emotion, _csv_bytes(['감정', '점수 이동', '지속', '설명', '출처', 'ID'], []))
        self.assertEqual(
            stage,
            _csv_bytes(
                ['단계', '호감 범위', '표정', '대사 거리감', '표정 자산', '클릭 음성', '설명', '출처', 'ID'],
                [],
            ),
        )
        self.assertEqual(
            check,
            _csv_bytes(
                ['사건', '등장 하한', '탈락 문턱', '유력 문턱', '등장 상한', '등장 순서', '설명', '출처', 'ID'],
                [],
            ),
        )
        self.assertEqual(
            (dest / '함정.csv').read_bytes(),
            _csv_bytes(
                ['유형', '상황 태그', '하는 일', '값', '감정 꼬리표', '근거', '힌트 초안', '수첩 초안', 'ID'],
                [],
            ),
        )
        self.assertEqual((dest / 'README.md').read_bytes(), README_BODY.encode('utf-8'))

    def test_x002_and_x003(self):
        with self.assertRaises(yeardb.CliError) as cm:
            _label('emotion', 'emotion_id', 'anger')
        self.assertEqual(cm.exception.code, 'X002')
        self.assertEqual(cm.exception.message, 'unmapped csv value: emotion.emotion_id=anger')

        cat = self._filled_catalog()
        cat.rows['emotion'][0]['note'] = '=1+1'
        cat.rewrite()
        dest = self.root / 'csv-x003'
        code, stdout, err = fx.run_yeardb([
            'export-csv', '--seed-dir', str(cat.seed), '--dir', str(dest),
        ])
        self.assertEqual(code, 1)
        self.assertTrue(err.startswith('ERROR X003: formula-leading csv text at '), err)
        self.assertFalse(dest.exists() or (dest.is_dir() and any(dest.iterdir())))

    def test_a105_grid_and_legacy_a102(self):
        cat = fx.Catalog(self.root / 'a105')
        cat.rows['speaker'].append({
            'speaker_id': 'speaker.grid', 'name': 'Synthetic B',
            'actor_id': 'actor.grid', 'sort_order': 1,
        })
        cat.rows['cast'].append({
            'cast_id': 'cast.synthetic', 'role_mbti': None,
            'speaker_id': 'speaker.grid', 'actor_id': 'actor.grid',
            'assignment_kind': None, 'assignment_status': 'unassigned', 'display_order': 1,
        })
        cat.rows['cast_member_assignment'].append({
            'cast_id': 'cast.synthetic', 'seq': 0, 'member_id': fx.MEMBER,
            'status': 'approved', 'reason': 'synthetic grid', 'decided_on': '2026-11-25',
        })
        cat.rows['emotion'] = [{
            'emotion_id': 'sulk', 'read_shift': 'capPositive', 'lifetime': 'event',
            'note': None, 'source': None, 'allowed_deltas': '[-5]',
        }]
        cat.rows['cast_asset'].append({
            'cast_id': 'cast.synthetic', 'use': 'emotion', 'affection_stage': 0,
            'emotion_id': 'sulk', 'asset_id': fx.ASSET_NEUTRAL,
        })
        cat.rewrite()
        _year, _actors, warnings = cat.bundle()
        a105 = [w for w in warnings if w[0] == 'A105']
        self.assertEqual(
            a105,
            [('A105', 'cast.synthetic', 'expression grid cast.synthetic: 1/35 filled')],
        )
        a102 = [w for w in warnings if w[0] == 'A102']
        self.assertTrue(any(w[1].startswith(fx.CAST + ':') for w in a102))
        self.assertFalse(any('cast.synthetic' in w[1] or 'cast.synthetic' in w[2] for w in a102))

    def test_f168_and_stage_lines(self):
        cat = fx.Catalog(self.root / 'f168')
        cat.rows['emotion'] = [
            {
                'emotion_id': eid, 'read_shift': shift, 'lifetime': life,
                'note': None, 'source': None,
                'allowed_deltas': json.dumps(yeardb.PUBLISHED_ALLOWED_DELTAS[eid], separators=(',', ':')),
            }
            for eid, shift, life in EMOTION_ROWS
        ]
        cat.rows['event_line'].append({
            'line_id': 'line.stage60', 'event_id': fx.EVENT, 'section': 'body',
            'option_id': None, 'reason_variant': None, 'seq': 1,
            'speaker_id': fx.SPEAKER, 'text': 'Synthetic 60', 'emotion_tag': None,
            'stage': 60, 'text_key': None, 'condition_id': None,
        })
        cat.rows['emotion_line'] = [{
            'cast_id': fx.CAST, 'emotion_id': 'sulk', 'stage': 60,
            'line_id': 'line.stage60',
        }]
        cat.rewrite()
        year_text, _a, _w = cat.bundle()
        obj = json.loads(year_text)
        ev = next(e for e in obj['events'] if e['id'] == fx.EVENT)
        self.assertEqual(len(ev['lines']), 1)
        self.assertEqual(ev['lines'][0]['id'], fx.LINE)

        cat.rows['template_beat'][0]['stage_split'] = 1
        cat.rows['event_line'].extend([
            {
                'line_id': 'line.s20', 'event_id': fx.EVENT, 'section': 'response',
                'option_id': fx.OPTIONS[0], 'reason_variant': None, 'seq': 0,
                'speaker_id': fx.SPEAKER, 'text': 'Synthetic 20', 'emotion_tag': None,
                'stage': 20, 'text_key': None, 'condition_id': None,
            },
            {
                'line_id': 'line.s60r', 'event_id': fx.EVENT, 'section': 'response',
                'option_id': fx.OPTIONS[0], 'reason_variant': None, 'seq': 1,
                'speaker_id': fx.SPEAKER, 'text': 'Synthetic 60r', 'emotion_tag': None,
                'stage': 60, 'text_key': None, 'condition_id': None,
            },
        ])
        cat.rewrite()
        with self.assertRaises(yeardb.CliError) as cm:
            cat.bundle()
        self.assertEqual(cm.exception.code, 'F168')


if __name__ == '__main__':
    unittest.main()

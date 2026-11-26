"""Focused tests for the Unity collaboration command boundary (run by reviewer)."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest import mock

from db.tools.collab import __main__ as collab


class CollabTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.lines = self.root / 'lines'
        self.lines.mkdir()
        self.scene = {'sceneID': 'm03.b1', 'lines': [{'speaker': 'saeyan', 'text': '안녕.'}],
                      'prompt': '갈까?', 'options': [{'key': 'a', 'text': '응.', 'reactions': [{'speaker': 'saeyan', 'text': '좋아.'}]}]}
        self.document = {'eventID': 'ev.2024-03.opening', 'scenes': [self.scene]}
        self.path = self.lines / 'ev.2024-03.opening.json'
        self.original = json.dumps(self.document, ensure_ascii=False, indent=1).encode() + b'\n'
        self.path.write_bytes(self.original)

    def context(self):
        return {'eventID': 'ev.2024-03.opening'}, {'sceneID': 'm03.b1', 'present': ['@main']}

    def test_lines_round_trip_bytes(self):
        actual = collab.DIR / 'lines/ev.2024-03.opening.json'
        self.path.write_bytes(actual.read_bytes())
        before = self.path.read_bytes()
        collab.write_like(self.path, collab.read(self.path))
        self.assertEqual(self.path.read_bytes(), before)

    def test_patch_real_memory_scene_preserves_other_bytes(self):
        real = collab.DIR / 'lines/ev.2024-05.festival.json'
        target = self.lines / real.name
        target.write_bytes(real.read_bytes())
        before = target.read_bytes()
        source = json.loads(before)
        scene = next(s for s in source['scenes'] if s['sceneID'] == 'm05.b2')
        old_text = scene['options'][0]['memoryLines']['cast.04']
        path = '/options/0/memoryLines/cast.04'
        self.assertIn(path, {r['path'] for r in collab.text_rows(scene)})
        patch = self.root / 'patch.json'
        collab.write(patch, {'sceneID': 'm05.b2', 'ops': [{'op': 'set', 'path': path, 'value': '검토용 한 줄.'}]})
        context = ({'eventID': 'ev.2024-05.festival'}, {'sceneID': 'm05.b2', 'present': ['@main', '@a', '@b']})
        with mock.patch.object(collab, 'DIR', self.root), mock.patch.object(collab, 'scene_context', return_value=context):
            collab.writing_patch('m05.b2', patch)
        old_json = json.dumps(old_text, ensure_ascii=False).encode()
        new_json = json.dumps('검토용 한 줄.', ensure_ascii=False).encode()
        self.assertEqual(before.count(old_json), 1)
        self.assertEqual(target.read_bytes(), before.replace(old_json, new_json, 1))

    def test_patch_focus_rows_and_line_insert_delete(self):
        real = collab.DIR / 'lines/ev.2024-03.opening.json'
        focus = next(s for s in json.loads(real.read_text())['scenes'] if s['sceneID'] == 'm03.b6')
        paths = {r['path'] for r in collab.text_rows(focus)}
        self.assertIn('/options/0/reactionsByFocus/cast.01/0/text', paths)
        self.assertIn('/options/0/textByFocus/cast.04', paths)
        self.path.write_bytes(real.read_bytes())
        before = self.path.read_bytes()
        old_text = focus['options'][0]['textByFocus']['cast.04']
        patch = self.root / 'focus-patch.json'
        collab.write(patch, {'sceneID': 'm03.b6', 'ops': [{'op': 'set', 'path': '/options/0/textByFocus/cast.04', 'value': '검토용 선택지.'}]})
        context = ({'eventID': 'ev.2024-03.opening'}, {'sceneID': 'm03.b6', 'present': ['@focus']})
        with mock.patch.object(collab, 'DIR', self.root), mock.patch.object(collab, 'scene_context', return_value=context):
            collab.writing_patch('m03.b6', patch)
        old_json = json.dumps(old_text, ensure_ascii=False).encode()
        new_json = json.dumps('검토용 선택지.', ensure_ascii=False).encode()
        self.assertEqual(before.count(old_json), 1)
        self.assertEqual(self.path.read_bytes(), before.replace(old_json, new_json, 1))
        inserted = collab.apply_patch_ops(self.scene, [{'op': 'insert', 'path': '/lines/1', 'speaker': 'saeyan', 'text': '추가 줄.'}])
        self.assertEqual(len(inserted['lines']), 2)
        deleted = collab.apply_patch_ops(inserted, [{'op': 'delete', 'path': '/lines/1'}])
        self.assertEqual(deleted, self.scene)
        with self.assertRaisesRegex(collab.CheckFailure, '대사 줄 배열'):
            collab.apply_patch_ops(self.scene, [{'op': 'delete', 'path': '/options/0'}])

    def test_full_scene_apply_rejects_nested_field_loss(self):
        old = json.loads(json.dumps(self.scene))
        old['options'][0]['memoryLines'] = {'cast.04': '기억.'}
        self.document['scenes'][0] = old
        collab.write(self.path, self.document, indent=1)
        before = self.path.read_bytes()
        candidate = json.loads(json.dumps(old))
        del candidate['options'][0]['memoryLines']
        source = self.root / 'candidate.json'
        collab.write(source, candidate)
        with mock.patch.object(collab, 'DIR', self.root), mock.patch.object(collab, 'scene_context', return_value=self.context()):
            with self.assertRaisesRegex(collab.CheckFailure, '칸 구성'):
                collab.writing_apply('m03.b1', source)
        self.assertEqual(self.path.read_bytes(), before)

    def test_rejects_option_keys_heroine_and_token_without_write(self):
        for mutate in (
            lambda d: d['options'][0].update(key='b'),
            lambda d: (d['lines'][0].update(speaker='narrator'), d['options'][0]['reactions'][0].update(speaker='narrator')),
            lambda d: d['lines'][0].update(text='안녕 {cast:bad}'),
        ):
            candidate = json.loads(json.dumps(self.scene))
            mutate(candidate)
            source = self.root / 'candidate.json'
            source.write_text(json.dumps(candidate, ensure_ascii=False))
            with mock.patch.object(collab, 'DIR', self.root), mock.patch.object(collab, 'scene_context', return_value=self.context()):
                with self.assertRaises(collab.CheckFailure):
                    collab.writing_apply('m03.b1', source)
            self.assertEqual(self.path.read_bytes(), self.original)

    def test_art_set_and_unknown_background(self):
        art = self.root / 'art.json'
        collab.write(art, {'schema': 'scenefill.art.v1', 'scenes': {'m03.b1': {'background': 'bg.old'}}})
        registry = {'backgrounds': [{'backgroundID': 'bg.new'}]}
        with mock.patch.object(collab, 'DIR', self.root), mock.patch.object(collab, 'scene_context', return_value=self.context()), mock.patch.object(collab.scenes, 'load', return_value=({}, registry)):
            collab.art_set('m03.b1', 'bg.new')
            self.assertEqual(collab.read(art)['scenes']['m03.b1']['background'], 'bg.new')
            before = art.read_bytes()
            with self.assertRaises(collab.CheckFailure): collab.art_set('m03.b1', 'missing')
            self.assertEqual(art.read_bytes(), before)

    def test_sound_set_scene(self):
        collab.write(self.root / 'audio.json', {'schema': 'scenefill.audio.v1', 'scenes': {}})
        with mock.patch.object(collab, 'DIR', self.root), mock.patch.object(collab, 'scene_context', return_value=self.context()), mock.patch.object(collab, 'audio_assets', return_value=[{'audioID': 'asset.audio.quiet_pages'}]):
            collab.sound_set('m03.b1', 'asset.audio.quiet_pages', 'none', .6)
            row = collab.read(self.root / 'audio.json')['scenes']['m03.b1']
            self.assertEqual(row['bgm'], {'audioID': 'asset.audio.quiet_pages', 'volume': .6})
            self.assertIsNone(row['ambience'])

    def test_guard_rejects_other_part_path(self):
        subprocess.run(['git', 'init', '-q'], cwd=self.root, check=True)
        (self.root / 'docs/design/scene-fill').mkdir(parents=True)
        (self.root / 'docs/design/scene-fill/audio.json').write_text('{}')
        with mock.patch.object(collab, 'ROOT', self.root):
            with self.assertRaisesRegex(collab.CheckFailure, 'audio.json'):
                collab.guard('writing')

    def test_sync_failure_restores_every_generated_file(self):
        year = self.root / 'renpy/phase3-year-runtime/game/data/year.json'
        year.parent.mkdir(parents=True)
        year.write_bytes(b'old year')
        seed = self.root / 'db/seed/event.jsonl'
        seed.parent.mkdir(parents=True)
        seed.write_bytes(b'old seed')
        report = self.root / 'docs/design/voice/reports/scene-fill-draft.md'
        report.parent.mkdir(parents=True)
        report.write_bytes(b'old report')
        ranges = self.root / 'docs/design/event-system/data/stage_ranges_prototype.csv'
        ranges.parent.mkdir(parents=True)
        ranges.write_bytes(b'old ranges')
        new_game_file = year.parent / 'narrative/annual-bundle.json'
        def fail(name, args):
            if name == 'seed-scenes': seed.write_bytes(b'new seed')
            if name == 'scene-report': report.write_bytes(b'new report')
            if name == 'ranges': ranges.write_bytes(b'new ranges')
            if name == 'export':
                year.write_bytes(b'new year')
                new_game_file.parent.mkdir(parents=True)
                new_game_file.write_bytes(b'new file')
            if name == 'save-check': raise collab.CheckFailure('SYNC', '실패')
        with mock.patch.object(collab, 'ROOT', self.root):
            with self.assertRaises(collab.CheckFailure): collab.sync(step_runner=fail)
        self.assertEqual(year.read_bytes(), b'old year')
        self.assertEqual(seed.read_bytes(), b'old seed')
        self.assertEqual(report.read_bytes(), b'old report')
        self.assertEqual(ranges.read_bytes(), b'old ranges')
        self.assertFalse(new_game_file.exists())


if __name__ == '__main__':
    unittest.main()

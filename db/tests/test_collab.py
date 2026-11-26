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

    def test_sync_failure_restores_year_and_seed(self):
        year = self.root / 'renpy/phase3-year-runtime/game/data/year.json'
        year.parent.mkdir(parents=True)
        year.write_bytes(b'old year')
        seed = self.root / 'db/seed/event.jsonl'
        seed.parent.mkdir(parents=True)
        seed.write_bytes(b'old seed')
        def fail(name, args):
            year.write_bytes(b'new year')
            seed.write_bytes(b'new seed')
            raise collab.CheckFailure('SYNC', '실패')
        with mock.patch.object(collab, 'ROOT', self.root):
            with self.assertRaises(collab.CheckFailure): collab.sync(step_runner=fail)
        self.assertEqual(year.read_bytes(), b'old year')
        self.assertEqual(seed.read_bytes(), b'old seed')


if __name__ == '__main__':
    unittest.main()

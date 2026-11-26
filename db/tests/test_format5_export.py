"""Production format-5 export contracts. Run by the separate test runner."""
import argparse
import contextlib
import io
import json
import pathlib
import shutil
import sys
import tempfile
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'db/tools'))
from yeardb import cli, paths
from voice.check import tier_for
from voice.scene_report import RELATION
from voice.tiers import profile_for_cast


def args(**changes):
    values = dict(seed_dir=paths.SEED, runtime_root=paths.RUNTIME, year=paths.YEAR,
                  channel='development', list=False)
    values.update(changes)
    return argparse.Namespace(**values)


class Format5Export(unittest.TestCase):
    def test_deterministic_and_list(self):
        first, _ = cli._generated(args())
        second, _ = cli._generated(args())
        self.assertEqual(first, second)
        self.assertEqual(set(first), set(cli._targets(args())))
        self.assertIn(paths.RUNTIME / 'game/data/story.json', first)
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(cli.cmd_export(args(list=True)), 0)
        self.assertEqual(output.getvalue().splitlines(),
                         [str(path.relative_to(paths.REPO)) for path in cli._targets(args())])

    def test_failure_does_not_write(self):
        with tempfile.TemporaryDirectory() as directory:
            seed = pathlib.Path(directory) / 'seed'
            shutil.copytree(paths.SEED, seed)
            with (seed / 'relationship_flag.jsonl').open('a', encoding='utf-8') as stream:
                stream.write('{"flag_id":"broken","sort_order":62,"runtime_ready":1}\n')
            before = {path: path.read_bytes() for path in cli._targets(args())}
            with self.assertRaises(Exception):
                cli._generated(args(seed_dir=seed))
            self.assertEqual(before, {path: path.read_bytes() for path in before})

    def test_release_omits_notes_and_document_fields(self):
        with mock.patch.object(cli.core.assetsmod, 'collect_asset_warnings', return_value=[]):
            files, _ = cli._generated(args(channel='release'))
        self.assertNotIn(paths.RUNTIME / 'game/data/story.notes.json', files)
        story = json.loads(files[paths.RUNTIME / 'game/data/story.json'])
        for event in story['events']:
            self.assertNotIn('presentationContract', event)
            self.assertNotIn('purpose', event)

    def test_speech_tiers_match_checker(self):
        story = json.loads(cli._generated(args())[0][paths.RUNTIME / 'game/data/story.json'])
        for cast in story['casts']:
            relation = cast['relation'] or RELATION
            profile = profile_for_cast(cast['gameCastID'], cast['roleMBTI'])
            rule = cast['speechTiers']['casual']
            # F39: polite until the first-meeting event ends == runtime afterIntroduced.
            self.assertTrue(rule['afterIntroduced'])
            self.assertEqual(tier_for(profile, relation, 80, '2024-12', before_meeting=True), 'polite')
            self.assertEqual(cast['speechTiers']['close']['minAffection'], profile['cute']['minStage'])
            for year, month in ((2024, m) for m in range(3, 13)):
                for stage in (0, 20, 40, 60, 80):
                    current = f'{year}-{month:02d}'
                    expected = ('casual' if stage >= rule['minAffection'] and
                                (rule['notBefore'] is None or current + '-01' >= rule['notBefore'])
                                else 'polite')
                    self.assertEqual(tier_for(profile, relation, stage, current, before_meeting=False),
                                     expected, (cast['gameCastID'], stage, current))
            for month in (1, 2):
                current = f'2025-{month:02d}'
                for stage in (0, 20, 40, 60, 80):
                    expected = ('casual' if stage >= rule['minAffection'] and
                                (rule['notBefore'] is None or current + '-01' >= rule['notBefore'])
                                else 'polite')
                    self.assertEqual(tier_for(profile, relation, stage, current, before_meeting=False),
                                     expected)


if __name__ == '__main__':
    unittest.main()

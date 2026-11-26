#!/usr/bin/env python3
"""Nameplate colour tokens (scene-fill): every speaker distinct and readable (data, not screen code)."""
import json, pathlib, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
import name_colors as nc

YEAR = json.loads((ROOT / 'game/data/year.json').read_text())


class NameColors(unittest.TestCase):
    def test_all_sixteen_heroines_and_voices_have_distinct_readable_colours(self):
        colors = nc.seed_colors()
        self.assertEqual(sorted(k for k in colors if k.startswith('member:')), ['member:M%02d' % i for i in range(1, 17)])
        for voice in ('naingi', 'player', 'narrator', 'intruder'):
            self.assertIn('speaker:' + voice, colors)
        self.assertEqual(nc.problems(colors), [])

    def test_every_exported_speaker_carries_its_token(self):
        for sid, speaker in YEAR['speakers'].items():
            self.assertRegex(speaker.get('nameColor', ''), r'^#[0-9a-f]{6}$', sid)
        self.assertEqual(len({s['nameColor'] for s in YEAR['speakers'].values()}), len(YEAR['speakers']))

    def test_nameplate_reads_the_token(self):
        screens = (ROOT / 'game/screens.rpy').read_text()
        self.assertIn('TintMatrix(speaker_color(active_speaker_id))', screens)


if __name__ == '__main__':
    unittest.main()

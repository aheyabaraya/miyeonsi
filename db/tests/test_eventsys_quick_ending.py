"""Quick-ending calculator, budget, and runtime selection parity."""
import pathlib
import sys
import unittest

from db.tools.eventsys import budget, conclude
from db.tools.voice import quick_report

GAME = pathlib.Path(__file__).resolve().parents[2] / 'renpy/phase3-year-runtime/game'
sys.path.insert(0, str(GAME))
import content_loader  # noqa: E402
import p2_core  # noqa: E402
import json  # noqa: E402


class QuickEndingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        story = json.loads((GAME / 'data/story.json').read_text())
        text = json.loads((GAME / 'data/text.ko.json').read_text())
        cls.catalog = content_loader.build_catalog(story, text)

    def scenario(self, lua, natsu, lua_flags=None, natsu_flags=None):
        state = p2_core.new_run(self.catalog, '검수', 'quick-parity', profile_id='qa.initial.0')
        for cid, value, flags in (('cast.04', lua, lua_flags), ('cast.08', natsu, natsu_flags)):
            state['relationships'][cid]['affection'] = value
            state['relationships'][cid]['flags'] = {'introduced': True, **(flags or {})}
        state['relationships']['cast.01']['flags'] = {'dropped': True}
        return state

    def test_scenarios_and_runtime_parity(self):
        cases = [(85, 60, {}, {}, 'cast.04'), (60, 85, {}, {}, 'cast.08'),
                 (85, 85, {}, {}, 'cast.04'), (85, 90, {}, {}, 'cast.08'),
                 (70, 60, {}, {}, None), (85, 60, {'cut': True}, {}, None),
                 (85, 82, {'dropped': True}, {}, 'cast.08'),
                 (85, 60, {'introduced': False}, {}, None)]
        for lua, natsu, lf, nf, expected in cases:
            with self.subTest(lua=lua, natsu=natsu, flags=(lf, nf)):
                state = self.scenario(lua, natsu, lf, nf)
                branch = conclude.close_year(state['relationships'], ['cast.01'])
                self.assertEqual(branch['cast'], expected)
                selected = p2_core._quick_ending_id(state, self.catalog)
                runtime_cast = self.catalog['endings'][selected]['gameCastID'] if selected else None
                self.assertEqual(runtime_cast, branch['cast'])

    def test_r13_pass(self):
        result = budget.calculate()['R13']
        self.assertEqual(result['status'], 'PASS')
        self.assertEqual(len(result['scenarios']), 8)

    def test_quick_voice_report_current(self):
        fresh, failures = quick_report.check_written()
        self.assertTrue(fresh)
        self.assertEqual(failures, 0)

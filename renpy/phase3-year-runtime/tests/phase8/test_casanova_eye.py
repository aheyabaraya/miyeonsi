"""Casanova's Eye visibility gate: core, presentation, and screen source checks.

Run: python3 tests/phase8/test_casanova_eye.py from phase3-year-runtime.
These checks do not substitute for Ren'Py lint or live click-through.
"""
import copy
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'game'))
import p2_core as core
import p2_presentation as presentation

SCREEN_SOURCE = (ROOT / "game/screens.rpy").read_text(encoding="utf-8")
EYE_KEYS = ('gameCastID', 'visible', 'lockReason', 'affection', 'affectionStage', 'mbti')
STAGE_CASES = (0, 19, 20, 59, 60, 80, 99, 100)
STAGE_FLOORS = {
    0: 0, 19: 0, 20: 20, 59: 40, 60: 60, 80: 80, 99: 80, 100: 80,
}


def catalog():
    return core.compile_catalog(json.loads((ROOT / 'game/data/year.json').read_text()))


def screen(name):
    match = re.search(r"^screen " + re.escape(name) + r"\([^\n]*\):", SCREEN_SOURCE, re.M)
    if not match:
        raise AssertionError("Missing screen: " + name)
    remainder = SCREEN_SOURCE[match.start():]
    next_screen = re.search(r"^screen [a-z_]+\(", remainder[match.end() - match.start():], re.M)
    return remainder if not next_screen else remainder[:match.end() - match.start() + next_screen.start()]


def fresh_run(cat, run_id='eye-fresh'):
    return core.new_run(cat, '검수', run_id)


def with_flags(state, world=None, introduced=None, affection=None, cast_id='cast.01'):
    result = copy.deepcopy(state)
    if world is not None:
        result['flags']['naingi_introduced'] = world
    if introduced is not None:
        result['relationships'][cast_id]['flags']['introduced'] = introduced
    if affection is not None:
        result['relationships'][cast_id]['affection'] = affection
    return result


class CasanovaEyeCoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cat = catalog()

    def _eye(self, state, cast_id='cast.01'):
        return core.casanova_eye(state, self.cat, cast_id)

    def test_new_run_is_locked_before_prologue(self):
        state = fresh_run(self.cat)
        result = self._eye(state)
        self.assertEqual(tuple(result), EYE_KEYS)
        self.assertEqual(result['gameCastID'], 'cast.01')
        self.assertFalse(result['visible'])
        self.assertEqual(result['lockReason'], 'eye_not_granted')
        self.assertIsNone(result['affection'])
        self.assertIsNone(result['affectionStage'])
        self.assertIsNone(result['mbti'])

    def test_world_flag_without_introduction_is_not_introduced(self):
        state = with_flags(fresh_run(self.cat), world=True)
        result = self._eye(state)
        self.assertFalse(result['visible'])
        self.assertEqual(result['lockReason'], 'not_introduced')
        self.assertIsNone(result['affection'])
        self.assertIsNone(result['affectionStage'])
        self.assertIsNone(result['mbti'])

    def test_world_flag_is_checked_before_introduction(self):
        state = with_flags(fresh_run(self.cat), world=False, introduced=True)
        result = self._eye(state)
        self.assertFalse(result['visible'])
        self.assertEqual(result['lockReason'], 'eye_not_granted')

    def test_visible_affection_stage_and_mbti(self):
        for value in STAGE_CASES:
            state = with_flags(fresh_run(self.cat, 'eye-%d' % value),
                               world=True, introduced=True, affection=value)
            result = self._eye(state)
            self.assertEqual(tuple(result), EYE_KEYS)
            self.assertTrue(result['visible'])
            self.assertIsNone(result['lockReason'])
            self.assertEqual(result['affection'], value)
            self.assertEqual(result['affectionStage'], STAGE_FLOORS[value])
            self.assertEqual(result['mbti'], 'ENFP')

    def test_does_not_mutate_state_and_still_validates(self):
        state = with_flags(fresh_run(self.cat), world=True, introduced=True, affection=40)
        original = copy.deepcopy(state)
        catalog_original = copy.deepcopy(self.cat)
        result = self._eye(state)
        self.assertTrue(result['visible'])
        self.assertEqual(state, original)
        self.assertEqual(self.cat, catalog_original)
        core.validate_state(state, self.cat)

    def test_unknown_cast_raises(self):
        state = fresh_run(self.cat)
        with self.assertRaises(core.RuleError):
            core.casanova_eye(state, self.cat, 'cast.unknown')


class CasanovaEyePresentationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cat = catalog()

    def test_stage_text_labels(self):
        self.assertEqual(presentation.eye_stage_text(0), "0–19점 · 눈과 고개를 돌림")
        self.assertEqual(presentation.eye_stage_text(20), "20–39점 · 무표정")
        self.assertEqual(presentation.eye_stage_text(40), "40–59점 · 살짝 웃음")
        self.assertEqual(presentation.eye_stage_text(80), "80–100점 · 홍조")
        self.assertEqual(presentation.eye_stage_text(60), "60–79점")
        self.assertNotIn("·", presentation.eye_stage_text(60))
        with self.assertRaises(KeyError):
            presentation.eye_stage_text(100)

    def test_lock_text(self):
        self.assertEqual(
            presentation.eye_lock_text('eye_not_granted'),
            "카사노바의 눈: 아직 보이지 않음 · 나인기를 만나기 전")
        self.assertEqual(
            presentation.eye_lock_text('not_introduced'),
            "카사노바의 눈: 아직 보이지 않음 · 아직 인사하지 않음")

    def test_eye_rows_match_relationship_order_and_do_not_mutate(self):
        state = with_flags(fresh_run(self.cat), world=True, introduced=True, affection=40)
        original = copy.deepcopy(state)
        catalog_original = copy.deepcopy(self.cat)
        expected_ids = [row['gameCastID'] for row in presentation.relationship_rows(state, self.cat)]
        rows = presentation.eye_rows(state, self.cat)
        self.assertEqual([row['gameCastID'] for row in rows], expected_ids)
        self.assertEqual(rows[0]['name'], self.cat['casts']['cast.01']['name'])
        self.assertTrue(rows[0]['visible'])
        self.assertEqual(rows[0]['affection'], 40)
        self.assertEqual(rows[0]['affectionStage'], 40)
        self.assertEqual(rows[0]['mbti'], 'ENFP')
        self.assertEqual(state, original)
        self.assertEqual(self.cat, catalog_original)
        core.validate_state(state, self.cat)


class CasanovaEyeScreenContractTests(unittest.TestCase):
    def test_gated_screens_drop_unconditional_mbti_and_reference_eye(self):
        for name in ("night_summary", "journal", "candidate_details"):
            block = screen(name)
            self.assertNotIn("자기소개 표시용 MBTI", block)
            self.assertTrue(
                ("eye_rows" in block) or ("casanova_eye" in block),
                name + " does not reference the eye gate")
            self.assertIn("eye_lock_text", block)
            self.assertNotIn("core.execute(", block)
            self.assertNotIn("SetVariable", block)

    def test_night_summary_and_journal_keep_visible_bar_behind_gate(self):
        night = screen("night_summary")
        self.assertIn("if row['visible']:", night)
        self.assertIn("bar value row['affection'] range 100 xsize 700 yalign .5", night)
        self.assertIn("나인기 유대", night)
        journal = screen("journal")
        self.assertIn("if row['visible']:", journal)
        self.assertIn("bar value row['affection'] range 100 xsize 530", journal)

    def test_candidate_details_reads_snapshot_eye(self):
        details = screen("candidate_details")
        self.assertIn("narrative_core.casanova_eye(snapshot, catalog, candidate['gameCastID'])", details)
        self.assertIn("MBTI (카사노바의 눈):", details)
        # same three pieces as night summary and journal (design: number + bar, stage name, MBTI)
        visible = details.split("if eye['visible']:", 1)[1].split("else:", 1)[0]
        self.assertIn("bar value eye['affection'] range 100", visible)
        self.assertIn("eye_stage_text(eye['affectionStage'])", visible)
        self.assertIn("id \"candidate_cancel\"", details)


if __name__ == "__main__":
    unittest.main(verbosity=2)

"""Source-level checks for PR12 PC visual novel UI only.

Run: python3 tests/phase8/test_pr12_ui_contract.py from phase3-year-runtime.
These checks do not substitute for Ren'Py lint or live click-through.
"""
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCREEN = (ROOT / "game/screens.rpy").read_text(encoding="utf-8")


def screen(name):
    match = re.search(r"^screen " + re.escape(name) + r"\([^\n]*\):", SCREEN, re.M)
    if not match:
        raise AssertionError("Missing screen: " + name)
    remainder = SCREEN[match.start():]
    next_screen = re.search(r"^screen [a-z_]+\(", remainder[match.end() - match.start():], re.M)
    return remainder if not next_screen else remainder[:match.end() - match.start() + next_screen.start()]


class PR12UIContract(unittest.TestCase):
    def test_core_screens_and_identity_preserved(self):
        for name in ("main_menu", "menu_backdrop", "player_setup", "story_stage", "say",
                     "route_choice", "calendar_card", "agenda", "night_summary",
                     "route_candidates", "ending_result", "pause_menu", "save",
                     "load", "file_slots", "history", "journal", "preferences", "gallery"):
            with self.subTest(screen=name):
                self.assertTrue(screen(name))
        say = screen("say")
        for token in ('id "who"', 'id "what"', 'id "window"', 'use scene_controls'):
            self.assertIn(token, say)

    def test_qa_separate_from_normal_title_and_setup(self):
        title = screen("main_menu")
        self.assertIn('if config.developer:', title)
        self.assertIn('id "developer_access"', title)
        self.assertIn('id "start_game"', title)
        self.assertIn('id "continue_game"', title)
        self.assertIn('action Function(continue_year)', title)
        setup = screen("player_setup")
        self.assertIn("default show_developer_options = False", setup)
        self.assertIn("if show_developer_options:", setup)
        self.assertIn("QA_INITIAL_PROFILES", setup)
        self.assertIn("QA_COMPARISONS", setup)
        for ident in ("name_edit", "player_name", "setup_mbti_", "setup_begin", "setup_restore_defaults"):
            self.assertIn(ident, setup)

    def test_choice_debounce_disabled_and_native_keyboard(self):
        choice = screen("route_choice")
        for token in ('choice_ready = False', 'timer .22', 'repeat_K_RETURN',
                      'sensitive row[\'enabled\'] and choice_ready',
                      'key str(i + 1) action Return(row[\'command\'])',
                      'action Return(row[\'command\'])'):
            self.assertIn(token, choice)
        self.assertIn("이전 선택에 따라 지금은 고를 수 없습니다.", choice)
        self.assertIn("persistent.show_numeric_outcomes", choice)

    def test_save_load_settings_and_replay_entrypoints(self):
        self.assertIn('use file_slots("기록 저장", True)', screen("save"))
        self.assertIn('use file_slots("기록 불러오기", False)', screen("load"))
        slots = screen("file_slots")
        self.assertIn('Function(save_native, slot, capture=False)', slots)
        self.assertIn('auto-lua-complete', slots)
        prefs = screen("preferences")
        for item in ("reduced_motion", "high_contrast", "text speed", "auto-forward time"):
            self.assertIn(item, prefs)
        self.assertIn('action Replay(', screen("gallery"))

    def test_presentation_only_and_no_ending_formula(self):
        ending = screen("ending_result")
        self.assertNotIn("호감 100이고", ending)
        self.assertNotIn("히든은 호감", ending)
        self.assertIn("ending_definition()", ending)
        # UI cleanup (2026-11-27): players see a plain ending name, never the "초안 (QA)" draft label.
        self.assertIn("player_ending_title(ending)", ending)
        self.assertNotIn("초안", ending)
        # State transitions and bonus scores remain owned by the reducer.
        for name in ("main_menu", "say", "route_choice", "ending_result"):
            snippet = screen(name)
            for forbidden in ("core.execute(", "apply_effect(", "run_state[", "year.json"):
                self.assertNotIn(forbidden, snippet)

    def test_portrait_safe_choice_layout_and_high_contrast(self):
        choice = screen("route_choice")
        # Scene-fill (2026-11-26): choices sit in the dialogue box grown upward; portraits stay put.
        self.assertIn('xpos 60 ypos 870 yanchor 1.0 xsize 1480', choice)
        self.assertIn('choice_box_layout(node, choices, persistent.text_size)', choice)
        self.assertIn('persistent.high_contrast', choice)
        self.assertNotIn('CHOICE  /', choice)
        say = screen("say")
        self.assertIn('if persistent.high_contrast:', say)
        self.assertIn('persistent.text_size', say)
        self.assertIn('id "dialogue_text_scroll"', say)


if __name__ == "__main__":
    unittest.main(verbosity=2)

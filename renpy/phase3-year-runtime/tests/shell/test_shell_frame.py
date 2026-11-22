"""Year play list, year screens, affection once, and save isolation.

Run from renpy/phase3-year-runtime:
  python tests/shell/test_shell_frame.py
"""
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "game"))
import narrative_loader
import p2_core as core
import p4_composition
import shell_frame

YEAR_PATH = ROOT / "game/data/year.json"
BUNDLE_PATH = ROOT / "game/data/narrative/annual-bundle.json"
SCREENS = ROOT / "game/screens.rpy"
SCRIPT = ROOT / "game/script.rpy"
OPTIONS = ROOT / "game/options.rpy"
VERSION_KEYS = tuple(core.VERSIONS)
BANNED_RECIPIENT = (
    "DEVELOPMENT QA",
    "PRIVATE DEVELOPMENT",
    "서사 모듈 검토",
    "QA 책장",
    "새얀 메인 룸",
    "개발 QA 기록의 책장",
    "이야기 이어 가기",
    "다음은 ",
)
RECIPIENT_SCREENS = (
    "main_menu",
    "say",
    "route_choice",
    "history",
    "scene_controls",
    "calendar_card",
    "journal",
)


def year_catalog():
    raw = json.loads(YEAR_PATH.read_text(encoding="utf-8"))
    bundle = json.loads(BUNDLE_PATH.read_text(encoding="utf-8"))
    return narrative_loader.build_annual_catalog(raw, bundle)


def screen_block(source, name):
    marker = "screen " + name
    start = source.index(marker)
    rest = source[start + 1:]
    nxt = rest.find("\nscreen ")
    return source[start: start + 1 + nxt] if nxt >= 0 else source[start:]


def walk_until(state, catalog, predicate, limit=500):
    for _ in range(limit):
        if predicate(state):
            return state
        mode = state["mode"]
        if mode == "calendar":
            command = core.command_for(state, "begin")
        elif mode == "story":
            node = core.current_node(state, catalog)
            if node["kind"] == "choice":
                option = next(
                    row for row in sorted(node["options"], key=lambda item: item.get("displayOrder", 0))
                    if core.evaluate(row.get("requires"), state, catalog)
                )
                command = core.command_for(state, "choose", option["id"])
            else:
                command = core.command_for(state, "advance")
        elif mode == "agenda":
            command = core.command_for(state, "rest")
        elif mode == "night":
            command = core.command_for(state, "next_day")
        else:
            raise AssertionError("walker stopped at mode " + str(mode))
        state, status = core.execute(state, catalog, command)
        if status != "Committed":
            raise AssertionError("walker expected Committed, got " + str(status))
    raise AssertionError("walk limit")


def at_choice(catalog, event_id):
    def predicate(state):
        if state["mode"] != "story":
            return False
        node = core.current_node(state, catalog)
        return node is not None and node["kind"] == "choice" and node.get("eventID") == event_id
    return predicate


class YearPlayListTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = json.loads(YEAR_PATH.read_text(encoding="utf-8"))
        cls.catalog = year_catalog()
        cls.shell = json.loads(shell_frame.TABLE_PATH.read_text(encoding="utf-8"))

    def test_title_year_door_reads_year_events_not_shell_placeholders(self):
        events = self.raw["events"]
        episodes = self.shell["episodes"]
        print("YEAR_EVENTS", len(events), "CATALOG", len(self.catalog["events"]))
        print("SHELL_EPISODES", len(episodes), "FIRST", episodes[0]["id"], episodes[0]["question"]["wording"])
        self.assertEqual(len(events), 51)
        self.assertEqual(len(self.catalog["events"]), 51)
        self.assertEqual(events[0]["id"], "p3.common.prologue")
        self.assertEqual(events[0]["title"], "기숙사 · 내일의 안내")
        ids = [event["id"] for event in events]
        self.assertIn("p3.saeyan.ending.happy", ids)
        self.assertIn("p3.saeyan.ending.hidden", ids)
        self.assertIn("p3.saeyan.ending.bad", ids)
        self.assertIn("p3.common.ending.early_close", ids)
        self.assertTrue(all(not event_id.startswith("shell.ep.") for event_id in ids))
        self.assertEqual(episodes[0]["id"], "shell.ep.01")
        self.assertEqual(episodes[0]["question"]["wording"], "자리표시 질문 1. 어떻게 답할까?")
        self.assertNotEqual(events[0]["id"], episodes[0]["id"])
        self.assertNotIn("자리표시 질문", events[0]["lines"][0]["text"])
        start = SCRIPT.read_text(encoding="utf-8").split("label start:", 1)[1].split("label narrative_loop:", 1)[0]
        self.assertIn("data/year.json", SCRIPT.read_text(encoding="utf-8"))
        self.assertNotIn("shell.ep.", start)
        self.assertNotIn("saeyan-shell-table", start)
        title = screen_block(SCREENS.read_text(encoding="utf-8"), "main_menu")
        self.assertIn("새얀 1년", title)
        self.assertIn('id "start_game"', title)
        self.assertIn('Function(activate_route, "saeyan")', title)
        self.assertIn('id "continue_game"', title)
        self.assertNotIn("shell.ep.", title)


class RecipientScreenTests(unittest.TestCase):
    def test_year_screens_return_choice_ids_and_omit_dev_doors(self):
        source = SCREENS.read_text(encoding="utf-8")
        script = SCRIPT.read_text(encoding="utf-8")
        for name in RECIPIENT_SCREENS:
            block = screen_block(source, name)
            for banned in BANNED_RECIPIENT:
                self.assertNotIn(banned, block, name + " contains " + banned)
            self.assertNotIn("apply_effect", block)
            self.assertNotIn("affection +=", block)
            self.assertNotIn("+= 5", block)
        choice = screen_block(source, "route_choice")
        self.assertIn("Return(row['command'])", choice)
        self.assertIn("당신의 선택", choice)
        self.assertIn('%02d" % (i + 1)', choice)
        self.assertIn('key str(i + 1) action Return(row[\'command\'])', choice)
        controls = screen_block(source, "scene_controls")
        for label in ("수첩", "대화 기록", "저장", "불러오기", "자동", "건너뛰기", "메뉴"):
            self.assertIn(label, controls)
        stage = screen_block(source, "story_stage")
        self.assertIn("current_date()", stage)
        history = screen_block(source, "history")
        self.assertIn("yinitial 1.0", history)
        self.assertIn("catalog['choiceIDs']", history)
        self.assertIn("Return()", screen_block(source, "menu_backdrop"))
        journal = screen_block(source, "journal")
        self.assertIn("호감", journal)
        self.assertIn("단서", journal)
        self.assertNotIn("호감", screen_block(source, "say"))
        prepare = script.split("def prepare_choices", 1)[1].split("def prepare_activities", 1)[0]
        self.assertIn("captured_command('choose', option['id'])", prepare)
        commit = script.split("def commit_captured", 1)[1].split("def prepare_choices", 1)[0]
        self.assertIn("narrative_core.execute", commit)
        self.assertIn("copy.deepcopy(run_state)", commit)
        self.assertNotIn("apply_effect", SCREENS.read_text(encoding="utf-8"))
        title = screen_block(source, "main_menu")
        self.assertNotIn('id "shell_main_room"', title)
        self.assertIn('font "fonts/GowunBatang-Regular.ttf"', source)
        self.assertIn('font "fonts/GowunDodum-Regular.ttf"', source)
        print("RECIPIENT_SCREENS", ",".join(RECIPIENT_SCREENS))

    def test_speaker_stays_large_above_the_text_window(self):
        view = p4_composition.compose(["actor.saeyan"], "saeyan", ["saeyan"], False, "campus_day", str)
        self.assertEqual(view["composition"], "closeup")
        self.assertGreaterEqual(view["actors"][0]["zoom"], 1.4)
        choice = p4_composition.compose(["actor.saeyan"], "saeyan", ["saeyan"], True, "campus_day", str)
        self.assertGreaterEqual(choice["actors"][0]["zoom"], 1.4)
        self.assertLess(choice["actors"][0]["x"] + 333 * choice["actors"][0]["zoom"], 875)
        x, y, w, h = choice["actors"][0]["faceSafe"]
        self.assertLess(y + h, 636)
        self.assertLess(x + w, 875)
        print("SPEAKER_ZOOM", view["actors"][0]["zoom"], choice["actors"][0]["zoom"])


class AffectionSaveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = year_catalog()

    def test_one_choice_apply_effect_once_retry_already_applied(self):
        state = core.new_run(
            self.catalog, "새내기", "year-play-once", "ENTJ",
            profile_id="approved.mbti", comparison="gte",
        )
        state = walk_until(state, self.catalog, at_choice(self.catalog, "p3.saeyan.meet"))
        node = core.current_node(state, self.catalog)
        option = next(row for row in node["options"] if row["id"] == "p3.saeyan.meet.choice.lake")
        before = core.affection(state, "cast.01")
        cursor_before = copy.deepcopy(state["cursor"])
        calls = []
        original = core.apply_effect

        def wrapped(target, effect, catalog, event):
            calls.append(copy.deepcopy(effect))
            return original(target, effect, catalog, event)

        core.apply_effect = wrapped
        try:
            command = core.command_for(state, "choose", option["id"])
            state, status = core.execute(state, self.catalog, command)
            affection_calls = [item for item in calls if item.get("kind") == "affection"]
            print("AFFECTION_ONCE", status, before, core.affection(state, "cast.01"), len(affection_calls))
            self.assertEqual(status, "Committed")
            self.assertEqual(len(affection_calls), 1)
            self.assertEqual(affection_calls[0]["amount"], 5)
            self.assertEqual(core.affection(state, "cast.01"), before + 5)
            self.assertNotEqual(state["cursor"]["nodeID"], cursor_before["nodeID"])
            snapshot = copy.deepcopy(state)
            calls.clear()
            again, retry_status = core.execute(state, self.catalog, command)
            print("AFFECTION_RETRY", retry_status, core.affection(again, "cast.01"), len(calls))
            self.assertEqual(retry_status, "AlreadyApplied")
            self.assertEqual(core.affection(again, "cast.01"), before + 5)
            self.assertEqual(calls, [])
            self.assertEqual(again["cursor"], snapshot["cursor"])
            self.assertEqual(again["revision"], snapshot["revision"])
        finally:
            core.apply_effect = original

    def test_save_restore_keeps_cursor_and_affection(self):
        state = core.new_run(
            self.catalog, "새내기", "year-play-save", "ENTJ",
            profile_id="approved.mbti", comparison="gte",
        )
        state = walk_until(state, self.catalog, at_choice(self.catalog, "p3.saeyan.meet"))
        command = core.command_for(state, "choose", "p3.saeyan.meet.choice.lake")
        state, status = core.execute(state, self.catalog, command)
        self.assertEqual(status, "Committed")
        saved = copy.deepcopy(state)
        saved_aff = core.affection(saved, "cast.01")
        saved_cursor = copy.deepcopy(saved["cursor"])
        saved_revision = saved["revision"]
        restored = copy.deepcopy(saved)
        print("SAVE_RESTORE", restored["cursor"]["nodeID"], core.affection(restored, "cast.01"), restored["revision"])
        self.assertEqual(core.affection(restored, "cast.01"), saved_aff)
        self.assertEqual(restored["cursor"], saved_cursor)
        self.assertEqual(restored["revision"], saved_revision)
        core.validate_state(restored, self.catalog)
        later, later_status = core.execute(copy.deepcopy(saved), self.catalog, command)
        self.assertEqual(later_status, "AlreadyApplied")
        self.assertEqual(core.affection(later, "cast.01"), saved_aff)

    def test_year_and_shell_slots_stay_apart(self):
        state = core.new_run(self.catalog, "검수", "year-compat-shell", profile_id="qa.initial.0")
        year_data = {
            "saeyan_year_candidate": "private-development-050",
            "year_versions": dict(core.VERSIONS),
            "year_contract_fingerprint": self.catalog["contractFingerprint"],
            "year_cast_identity": {cid: cast["canonicalMemberID"] for cid, cast in self.catalog["casts"].items()},
            "year_state_preflight": state,
            "narrative_route_key": "saeyan",
        }
        self.assertTrue(shell_frame.year_save_resumes_year(year_data, self.catalog, core.VERSIONS, VERSION_KEYS))
        self.assertNotIn(shell_frame.SHELL_SLOT, shell_frame.YEAR_SAVE_SLOTS)
        self.assertNotEqual(shell_frame.SHELL_SLOT, shell_frame.YEAR_RECOVERY_SLOT)
        sidecar = shell_frame.shell_slot_sidecar(shell_frame.new_shell_state(affection=20))
        sidecar.update(year_data)
        sidecar["year_state_preflight"] = None
        self.assertFalse(shell_frame.year_save_resumes_year(sidecar, self.catalog, core.VERSIONS, VERSION_KEYS))
        options = OPTIONS.read_text(encoding="utf-8")
        self.assertIn('define config.version = "0.6.1-private-development"', options)
        self.assertIn('define config.save_directory = "MiyeonsiSaeyanYear-050-private-development"', options)
        reading = (ROOT / "game/reading_ux.rpy").read_text(encoding="utf-8")
        self.assertNotIn(shell_frame.SHELL_SLOT, reading)
        continue_src = SCRIPT.read_text(encoding="utf-8")
        helper = continue_src.split("def year_continue_slot", 1)[1].split("def continue_year", 1)[0]
        self.assertIn("SHELL_SLOT", helper)
        self.assertIn("reading_save_slots", helper)
        print("SLOT_ISOLATION", shell_frame.SHELL_SLOT, "year_ok", True)


class EndingRuleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = year_catalog()
        cls.raw = json.loads(YEAR_PATH.read_text(encoding="utf-8"))
        cls.affection_event = next(
            event for event in cls.catalog["events"].values()
            if event.get("gameCastID") == "cast.01" and "cast.01" in event.get("effectTargets", [])
        )

    def test_october_80_and_approved_narrow_b(self):
        self.assertEqual(self.catalog["rules"]["candidateThreshold"], 80)
        route_id, route = next(iter(self.catalog["routes"].items()))

        def kind(aff, bond, identity):
            state = {
                "route": {"chosenRouteID": route_id, "chosenGameCastID": route["gameCastID"]},
                "completedEvents": [route["finaleEventID"]],
                "relationships": {route["gameCastID"]: {"affection": aff}},
                "flags": {"identity_revealed": identity},
                "buddy": {"bond": bond},
                "revision": 1,
                "ending": None,
            }
            return core.resolve_ending(state, self.catalog)["kind"]

        self.assertEqual(kind(100, 0, True), "happy")
        self.assertEqual(kind(100, 100, False), "hidden")
        self.assertEqual(kind(100, 0, False), "bad")
        self.assertEqual(kind(80, 100, False), "bad")
        print("ENDING_ORDER", "happy", "hidden", "bad")
        raw_ids = [event["id"] for event in self.raw["events"]]
        self.assertEqual(raw_ids[-4:], [
            "p3.saeyan.ending.happy",
            "p3.saeyan.ending.hidden",
            "p3.saeyan.ending.bad",
            "p3.common.ending.early_close",
        ])
        before = json.dumps(self.raw["endings"] if "endings" in self.raw else [event["id"] for event in self.raw["events"] if "ending" in event["id"]], ensure_ascii=False)
        self.assertIn("p3.saeyan.ending.happy", before)
        gate = core.new_run(self.catalog, "검수", "year-gate-80", profile_id="qa.initial.0")
        self.assertEqual(core.affection(gate, "cast.01"), 0)
        for _ in range(15):
            core.apply_effect(gate, {"kind": "affection", "gameCastID": "cast.01", "amount": 5}, self.catalog, self.affection_event)
        self.assertEqual(core.affection(gate, "cast.01"), 75)
        core.apply_effect(gate, {"kind": "affection", "gameCastID": "cast.01", "amount": 5}, self.catalog, self.affection_event)
        self.assertEqual(core.affection(gate, "cast.01"), 80)
        self.assertIsNone(gate["ending"])
        print("GATE_80", core.affection(gate, "cast.01"), self.catalog["rules"]["candidateThreshold"])


class ShellPlaceholderIsNotPlayListTests(unittest.TestCase):
    def test_placeholder_rows_stay_out_of_the_year_catalog(self):
        table = shell_frame.load_score_table(shell_frame.TABLE_PATH)
        catalog = year_catalog()
        self.assertEqual(table["episodes"][0]["question"]["wording"], "자리표시 질문 1. 어떻게 답할까?")
        self.assertEqual(len(table["episodes"]), 51)
        self.assertTrue(all(episode["id"].startswith("shell.ep.") for episode in table["episodes"]))
        self.assertTrue(all(not event_id.startswith("shell.") for event_id in catalog["events"]))
        print("PLACEHOLDER_NOT_PLAYLIST", table["episodes"][0]["id"], next(iter(catalog["events"])))


if __name__ == "__main__":
    unittest.main()

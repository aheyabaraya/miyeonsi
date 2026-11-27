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


ANNUAL_EVENT_COUNT = 51
# F84 (PR #47): the four common events m03/m05/m07/m10 are multi-beat events (they carry a
# beatChain) appended after the 51 annual events, so year.json lists 51 + 4 = 55 events.
# F16 common events (#47) plus the quick-ending events from the early-close exception route (#52).
MERGED_EVENT_IDS = ("p3.common.m03", "p3.common.m05", "p3.common.m07", "p3.common.m10",
                    "p3.lua.ending.quick", "p3.natsu.ending.quick")


def year_catalog():
    raw = json.loads(YEAR_PATH.read_text(encoding="utf-8"))
    bundle = json.loads(BUNDLE_PATH.read_text(encoding="utf-8"))
    return narrative_loader.build_annual_catalog(raw, bundle)


def annual_events(events):
    """The Saeyan year's own events: everything except the F84 merged multi-beat events."""
    return [event for event in events if not event.get("beatChain")]


def merged_events(events):
    return [event for event in events if event.get("beatChain")]


def screen_block(source, name):
    marker = "screen " + name
    start = source.index(marker)
    rest = source[start + 1:]
    nxt = rest.find("\nscreen ")
    return source[start: start + 1 + nxt] if nxt >= 0 else source[start:]


def saeyan_gain(option):
    return sum(
        effect["amount"] for effect in option.get("effects", [])
        if effect["kind"] == "affection" and effect["gameCastID"] == "cast.01"
    )


def walk_until(state, catalog, predicate, limit=2000, picks=None, keep_route_alive=False):
    """Walk with legal commands. Default pick = first enabled option by displayOrder.

    keep_route_alive=True picks the enabled option with the best Saeyan gain instead (first on
    ties). F85 (PR #47) turned the conclusion/departure rules on for every flow event, so
    first-option picks through the multi-beat events can make Saeyan depart after two bad
    conclusions and close the year (all_departed). Walks that must reach a later event
    use this policy.
    """
    picks = picks or {}
    for _ in range(limit):
        if predicate(state):
            return state
        mode = state["mode"]
        if mode == "calendar":
            command = core.command_for(state, "begin")
        elif mode == "story":
            node = core.current_node(state, catalog)
            if node["kind"] == "choice":
                event_id = node.get("eventID")
                if event_id in picks:
                    option = next(row for row in node["options"] if row["id"] == picks[event_id])
                    if not core.evaluate(option.get("requires"), state, catalog):
                        raise AssertionError("picked option not enabled: " + option["id"])
                else:
                    enabled = [
                        row for row in sorted(node["options"], key=lambda item: item.get("displayOrder", 0))
                        if core.evaluate(row.get("requires"), state, catalog)
                    ]
                    option = max(enabled, key=saeyan_gain) if keep_route_alive else enabled[0]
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
        self.assertEqual(len(annual_events(events)), ANNUAL_EVENT_COUNT)
        self.assertEqual([event["id"] for event in merged_events(events)], list(MERGED_EVENT_IDS))
        self.assertEqual(len(events), ANNUAL_EVENT_COUNT + len(MERGED_EVENT_IDS))
        self.assertEqual(len(self.catalog["events"]), len(events))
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
        self.assertNotIn("자리표시 질문", json.dumps(self.raw, ensure_ascii=False))
        start = SCRIPT.read_text(encoding="utf-8").split("label start:", 1)[1].split("label narrative_loop:", 1)[0]
        self.assertIn("data/year.json", SCRIPT.read_text(encoding="utf-8"))
        self.assertNotIn("shell.ep.", start)
        self.assertNotIn("saeyan-shell-table", start)
        title = screen_block(SCREENS.read_text(encoding="utf-8"), "main_menu")
        # The 2026-11-23 title refresh (e967584) renamed the door from 「새얀 1년」 to 「이야기 시작」;
        # it still starts the Saeyan route through activate_route below.
        self.assertIn("이야기 시작", title)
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
        # The scene-fill choice box (e93505a, PR #29; one design, F73/F79) dropped the 「당신의 선택」
        # heading: the prompt is on a plate above the box and options are numbered 1-9 without padding.
        self.assertIn('id "choice_prompt"', choice)
        self.assertIn("display_text(node['prompt'])", choice)
        self.assertIn('"%d" % (i + 1)', choice)
        self.assertIn('key str(i + 1) action Return(row[\'command\'])', choice)
        controls = screen_block(source, "scene_controls")
        for label in ("수첩", "대화 기록", "저장", "불러오기", "자동", "건너뛰기", "메뉴"):
            self.assertIn(label, controls)
        stage = screen_block(source, "story_stage")
        # Scene-fill (703961a, PR #29): the stage shows the date in the top-right info badge
        # (date, weather, clock, place); events without sceneInfo fall back to the calendar date.
        self.assertIn("scene_badge_text()", stage)
        motion = (ROOT / "game/motion.rpy").read_text(encoding="utf-8")
        badge = motion.split("def scene_badge_text", 1)[1].split("\n    def ", 1)[0]
        self.assertIn("narrative_core.date_for(run_state, catalog)", badge)
        history = screen_block(source, "history")
        self.assertIn("yinitial 1.0", history)
        self.assertIn("catalog['choiceIDs']", history)
        self.assertIn("Return()", screen_block(source, "menu_backdrop"))
        journal = screen_block(source, "journal")
        self.assertIn("호감", journal)
        self.assertIn("단서", journal)
        self.assertNotIn("호감", screen_block(source, "say"))
        stage = screen_block(source, "story_stage")
        self.assertIn("suppress_load_notify", stage)
        self.assertIn("clear_suppress_load_notify", stage)
        prepare = script.split("def prepare_choices", 1)[1].split("def prepare_activities", 1)[0]
        self.assertIn("captured_command('choose', option['id'])", prepare)
        commit = script.split("def commit_captured", 1)[1].split("def prepare_choices", 1)[0]
        self.assertIn("narrative_core.execute", commit)
        self.assertIn("copy.deepcopy(run_state)", commit)
        self.assertNotIn("apply_effect", SCREENS.read_text(encoding="utf-8"))
        title = screen_block(source, "main_menu")
        self.assertNotIn('id "shell_main_room"', title)
        self.assertIn('id "developer_access"', title)
        # F80 (#45): the developer door is labelled 「개발 도구」 (was 「개발 검수」) and sits behind
        # config.developer, so a release build never shows it.
        developer_part = title.rsplit("if config.developer:", 1)[1]
        self.assertIn('id "developer_access"', developer_part)
        self.assertIn("개발 도구", developer_part)
        self.assertIn('font "fonts/GowunBatang-Regular.ttf"', source)
        self.assertIn('font "fonts/GowunDodum-Regular.ttf"', source)
        options = OPTIONS.read_text(encoding="utf-8")
        for banned in ("DEVELOPMENT QA", "PRIVATE DEVELOPMENT", "새얀 메인 룸"):
            self.assertNotIn(banned, options)
        choice_block = script.split("elif scene_node['kind'] == 'choice':", 1)[1].split("else:", 1)[0]
        self.assertIn("renpy.notify", choice_block)
        self.assertIn("'Committed'", choice_block)
        self.assertLess(choice_block.index("'Committed'"), choice_block.index("renpy.notify"))
        after_load = script.split("label after_load:", 1)[1].split("label ", 1)[0]
        self.assertIn('Hide("notify")', after_load)
        self.assertIn("hide screen notify", after_load)
        self.assertIn("dismiss_load_toast()", after_load)
        self.assertIn('run_state["lastChanges"] = []', after_load)
        self.assertIn("suppress_load_notify = True", after_load)
        self.assertIn("config.after_load_callbacks.append(dismiss_load_toast)", script)
        play = (ROOT / "game/year_playtest.rpy").read_text(encoding="utf-8")
        self.assertIn('YEAR_PLAY_CONTINUE_TOAST', play)
        self.assertIn('get_screen("notify")', play)
        self.assertIn("assert toast is None", play)
        ending = screen_block(source, "ending_result")
        self.assertIn("player_ending_title(ending)", ending)
        self.assertNotIn("DEVELOPMENT QA", ending)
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
        lua_before = core.affection(state, "cast.04")
        declared = [effect for effect in option["effects"] if effect["kind"] == "affection"]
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
            # PR #25 (Lua guest appearance, ref-cast.md table): the 3/8 meet choice also scores
            # Lua (cast.04, lake = -5), so the option declares two affection effects. Each declared
            # effect applies exactly once; Saeyan (cast.01) gets exactly one +5.
            self.assertEqual(len(declared), 2)
            self.assertEqual(affection_calls, declared)
            saeyan_calls = [item for item in affection_calls if item["gameCastID"] == "cast.01"]
            self.assertEqual(len(saeyan_calls), 1)
            self.assertEqual(saeyan_calls[0]["amount"], 5)
            self.assertEqual(core.affection(state, "cast.01"), before + 5)
            self.assertEqual(core.affection(state, "cast.04"), lua_before - 5)
            self.assertNotEqual(state["cursor"]["nodeID"], cursor_before["nodeID"])
            snapshot = copy.deepcopy(state)
            calls.clear()
            again, retry_status = core.execute(state, self.catalog, command)
            print("AFFECTION_RETRY", retry_status, core.affection(again, "cast.01"), len(calls))
            self.assertEqual(retry_status, "AlreadyApplied")
            self.assertEqual(core.affection(again, "cast.01"), before + 5)
            self.assertEqual(core.affection(again, "cast.04"), lua_before - 5)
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
            "year_structure_fingerprint": self.catalog["structureFingerprint"],
            "year_cast_identity": {cid: cast["roleMBTI"] for cid, cast in self.catalog["casts"].items()},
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
        self.assertNotIn("DEVELOPMENT QA", options)
        self.assertNotIn("PRIVATE DEVELOPMENT", options)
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
        # The four endings close the annual list; F84 (#47) appends the merged events after them.
        raw_ids = [event["id"] for event in annual_events(self.raw["events"])]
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


Q1_LAKE = "p3.saeyan.meet.choice.lake"
Q1_LIBRARY = "p3.saeyan.meet.choice.library"
Q1_LATER = "p3.saeyan.meet.choice.later"
Q2_SOUND_LAKE = "p3.saeyan.project.choice.sound.lake"
Q2_ONE_LAKE = "p3.saeyan.project.choice.one.lake"
Q2_SOUND_LIBRARY = "p3.saeyan.project.choice.sound.library"
Q2_ONE_LIBRARY = "p3.saeyan.project.choice.one.library"
Q2_SOUND_LATER = "p3.saeyan.project.choice.sound.later"
Q2_ONE_LATER = "p3.saeyan.project.choice.one.later"
Q2_ALL = "p3.saeyan.project.choice.all"

Q2_ENABLED = {
    Q1_LAKE: {Q2_SOUND_LAKE, Q2_ONE_LAKE, Q2_ALL},
    Q1_LIBRARY: {Q2_SOUND_LIBRARY, Q2_ONE_LIBRARY, Q2_ALL},
    Q1_LATER: {Q2_SOUND_LATER, Q2_ONE_LATER, Q2_ALL},
}
Q1_DELTA = {Q1_LAKE: 5, Q1_LIBRARY: -5, Q1_LATER: 0}
Q2_DELTA = {
    Q2_SOUND_LAKE: 5, Q2_ONE_LAKE: 0,
    Q2_SOUND_LIBRARY: 5, Q2_ONE_LIBRARY: 0,
    Q2_SOUND_LATER: 5, Q2_ONE_LATER: 0,
    Q2_ALL: -5,
}
Q2_SNIPPET = {
    Q2_SOUND_LAKE: "호숫가에서 걷던 그 리듬으로",
    Q2_ONE_LAKE: "호수에서 찍은 그 한 장 제목은 같이 지을 수 있어",
    Q2_SOUND_LIBRARY: "책 읽는 자리는 다음에 하자",
    Q2_ONE_LIBRARY: "도서관은 다음에 두고, 오늘 한 장 제목만",
    Q2_SOUND_LATER: "아까 바로 헤어진 셈이니까",
    Q2_ONE_LATER: "아까 다음에 보자고 했으니까",
    Q2_ALL: "그냥 내가 다 해 볼게",
}
Q3_LINE = {
    Q1_LAKE: "p3.saeyan.showing.line.009",
    Q1_LIBRARY: "p3.saeyan.showing.line.010",
    Q1_LATER: "p3.saeyan.showing.line.011",
}
Q1Q2_PAIRS = [
    (q1, q2) for q1, enabled in Q2_ENABLED.items() for q2 in sorted(enabled)
]
# F85 (PR #47) turned the dropout rule on for the 51 annual events: two consecutive bad conclusions
# make the only route heroine (Saeyan) leave, and with nobody left the year closes
# (early_close, reason all_departed). A negative Q1 then a negative Q2 is exactly that case, so that
# pair ends at the end of the project event and never reaches Q3. Derived from the deltas above.
EARLY_CLOSE_PAIRS = {
    (q1, q2) for q1, q2 in Q1Q2_PAIRS if Q1_DELTA[q1] < 0 and Q2_DELTA[q2] < 0
}


class Q1Q2MatrixTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = year_catalog()

    def fresh(self, run_id):
        return core.new_run(
            self.catalog, "새내기", run_id, "ENTJ",
            profile_id="approved.mbti", comparison="gte",
        )

    def test_named_split_ids_keep_legal_amounts_and_fallback(self):
        node = self.catalog["nodes"]["p3.saeyan.project.decision"]
        ids = [row["id"] for row in node["options"]]
        self.assertEqual(len(annual_events(self.catalog["events"].values())), ANNUAL_EVENT_COUNT)
        self.assertTrue(all(event_id in self.catalog["events"] for event_id in MERGED_EVENT_IDS))
        self.assertIn("p3.common.prologue", self.catalog["events"])
        self.assertIn(Q2_SOUND_LAKE, ids)
        self.assertIn(Q2_ONE_LAKE, ids)
        self.assertIn(Q2_SOUND_LIBRARY, ids)
        self.assertIn(Q2_ALL, ids)
        self.assertTrue(any(row.get("requires") is None for row in node["options"]))
        for row in node["options"]:
            amounts = [effect["amount"] for effect in row.get("effects", []) if effect["kind"] == "affection"]
            self.assertTrue(amounts)
            self.assertTrue(all(amount in (-5, 0, 5) for amount in amounts), row["id"])
        print("Q2_OPTION_COUNT", len(ids), "Q1Q2_PAIRS", len(Q1Q2_PAIRS))

    def test_each_legal_q1_q2_pair_from_new_run(self):
        snippets = []
        self.assertGreaterEqual(len(Q1Q2_PAIRS), 6)
        self.assertLessEqual(len(Q1Q2_PAIRS), 9)
        self.assertEqual(EARLY_CLOSE_PAIRS, {(Q1_LIBRARY, Q2_ALL)})
        for q1, q2 in Q1Q2_PAIRS:
            with self.subTest(q1=q1, q2=q2):
                state = self.fresh("q1q2-" + q1.rsplit(".", 1)[-1] + "-" + q2.rsplit(".", 1)[-1])
                start_aff = core.affection(state, "cast.01")
                start_lua = core.affection(state, "cast.04")
                state = walk_until(state, self.catalog, at_choice(self.catalog, "p3.saeyan.meet"))
                meet = core.current_node(state, self.catalog)
                lake = next(row for row in meet["options"] if row["id"] == Q1_LAKE)
                library = next(row for row in meet["options"] if row["id"] == Q1_LIBRARY)
                later = next(row for row in meet["options"] if row["id"] == Q1_LATER)
                # Saeyan (cast.01) amounts are the original Q1 values. PR #25 adds guest heroine
                # Lua (cast.04) to this event with the opposite sign (ref-cast.md table), so each
                # option also declares one cast.04 affection effect.
                for option, saeyan_amount in ((lake, 5), (library, -5), (later, 0)):
                    for cast_id, amount in (("cast.01", saeyan_amount), ("cast.04", -saeyan_amount)):
                        self.assertEqual(
                            [effect["amount"] for effect in option["effects"]
                             if effect["kind"] == "affection" and effect["gameCastID"] == cast_id],
                            [amount],
                            (option["id"], cast_id),
                        )
                state, status = core.execute(state, self.catalog, core.command_for(state, "choose", q1))
                self.assertEqual(status, "Committed")
                self.assertEqual(core.affection(state, "cast.01"), start_aff + Q1_DELTA[q1])
                self.assertEqual(core.affection(state, "cast.04"), start_lua - Q1_DELTA[q1])
                project_state = walk_until(state, self.catalog, at_choice(self.catalog, "p3.saeyan.project"))
                project = core.current_node(project_state, self.catalog)
                enabled = {
                    row["id"] for row in project["options"]
                    if core.evaluate(row.get("requires"), project_state, self.catalog)
                }
                unmet = {row["id"] for row in project["options"]} - enabled
                self.assertEqual(enabled, Q2_ENABLED[q1])
                self.assertTrue(unmet)
                self.assertIn(q2, enabled)
                before = core.affection(project_state, "cast.01")
                gated_id = next(iter(unmet))
                with self.assertRaises(core.RuleError) as caught:
                    core.execute(project_state, self.catalog, core.command_for(project_state, "choose", gated_id))
                self.assertEqual(str(caught.exception), "ChoiceUnavailable")
                self.assertEqual(core.affection(project_state, "cast.01"), before)
                command = core.command_for(project_state, "choose", q2)
                state, status = core.execute(project_state, self.catalog, command)
                self.assertEqual(status, "Committed")
                self.assertEqual(core.affection(state, "cast.01"), before + Q2_DELTA[q2])
                response = core.current_node(state, self.catalog)
                self.assertEqual(response["kind"], "dialogue")
                self.assertIn(Q2_SNIPPET[q2], response["text"])
                snippets.append((q2, response["text"]))
                retry, retry_status = core.execute(state, self.catalog, command)
                self.assertEqual(retry_status, "AlreadyApplied")
                self.assertEqual(core.affection(retry, "cast.01"), before + Q2_DELTA[q2])
                if (q1, q2) in EARLY_CLOSE_PAIRS:
                    state = walk_until(retry, self.catalog, lambda s: s["mode"] == "ending",
                                       keep_route_alive=True)
                    self.assertEqual(state["ending"]["kind"], "early_close")
                    self.assertEqual(state["ending"]["reason"], "all_departed")
                    self.assertTrue(state["relationships"]["cast.01"]["flags"].get("dropped"))
                    self.assertNotIn("p3.saeyan.showing", state["completedEvents"])
                    continue
                state = walk_until(retry, self.catalog, at_choice(self.catalog, "p3.saeyan.showing"),
                                   keep_route_alive=True)
                shown = {row["id"] for row in state["transcript"]}
                self.assertIn(Q3_LINE[q1], shown)
                for other_q1, line_id in Q3_LINE.items():
                    if other_q1 != q1:
                        self.assertNotIn(line_id, shown)
                if Q2_DELTA[q2] == 5 and q2 != Q2_ALL:
                    self.assertIn("p3.saeyan.showing.line.012", shown)
                if q2 in (Q2_ONE_LAKE, Q2_ONE_LIBRARY, Q2_ONE_LATER, Q2_ALL):
                    self.assertNotIn("p3.saeyan.showing.line.012", shown)
        self.assertEqual(len(set(Q2_SNIPPET.values())), len(Q2_SNIPPET))
        self.assertEqual(len({text for _, text in snippets}), len(Q2_SNIPPET))
        print("Q1Q2_MATRIX", len(Q1Q2_PAIRS), "unique_responses", len({text for _, text in snippets}))


if __name__ == "__main__":
    unittest.main()

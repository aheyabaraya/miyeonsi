"""Shell score, episode list, main-room loop, and year-save compatibility.

Run from renpy/phase3-year-runtime:
  python tests/shell/test_shell_frame.py ScoreTests
  python tests/shell/test_shell_frame.py LoopTests
  python tests/shell/test_shell_frame.py ListTests
  python tests/shell/test_shell_frame.py SaveTests
"""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "game"))
import narrative_loader
import p2_core as core
import shell_frame

YEAR_PATH = ROOT / "game/data/year.json"
BUNDLE_PATH = ROOT / "game/data/narrative/annual-bundle.json"
VERSION_KEYS = tuple(core.VERSIONS)


def year_catalog():
    raw = json.loads(YEAR_PATH.read_text(encoding="utf-8"))
    bundle = json.loads(BUNDLE_PATH.read_text(encoding="utf-8"))
    return narrative_loader.build_annual_catalog(raw, bundle)


def affection_of(state):
    return state["relationships"]["cast.01"]["affection"]


def write_episode_list(path, count):
    """Temporary list for the shipped loader. The engine is not edited between counts."""
    episodes = []
    for number in range(1, count + 1):
        token = f"{number:02d}"
        episodes.append({
            "id": f"shell.ep.{token}",
            "question": {
                "id": f"shell.ep.{token}.q",
                "wording": f"임시 질문 {number}. 어떻게 답할까?",
                "choices": [
                    {"id": f"shell.ep.{token}.warm", "wording": "따뜻하게 답한다.", "score": 5, "affectionTarget": "cast.01"},
                    {"id": f"shell.ep.{token}.nod", "wording": "고개만 끄덕인다.", "score": 0, "affectionTarget": "cast.01"},
                    {"id": f"shell.ep.{token}.pass", "wording": "대답 없이 지나간다.", "score": -5, "affectionTarget": "cast.01"},
                ],
            },
        })
    payload = {
        "tableID": "shell.saeyan.episodes",
        "heroineID": "cast.01",
        "heroineName": "새얀",
        "episodes": episodes,
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def play_loaded_list(table):
    state = shell_frame.new_shell_state()
    for episode in table["episodes"]:
        plus = next(choice["id"] for choice in episode["question"]["choices"] if choice["score"] == 5)
        state = shell_frame.play_episode(state, table, plus)
        if state["mode"] != "main_room":
            raise AssertionError("episode did not return to the main room")
    return state


class ScoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.table = shell_frame.load_score_table(shell_frame.TABLE_PATH)

    def test_episodes_have_one_question_and_separate_fields(self):
        count = shell_frame.episode_count(self.table)
        print("SHIPPED_EPISODE_COUNT", count)
        self.assertEqual(count, 51)
        self.assertEqual(len(self.table["episodes"]), count)
        self.assertNotIn("questions", self.table)
        self.assertNotIn("bond", json.dumps(self.table))
        scores_seen = set()
        for episode in self.table["episodes"]:
            self.assertNotIn("score", episode)
            question = episode["question"]
            self.assertNotIn("score", question)
            self.assertIsInstance(question["wording"], str)
            self.assertEqual(len(question["choices"]), 3)
            for choice in question["choices"]:
                self.assertIsInstance(choice["wording"], str)
                self.assertIsInstance(choice["score"], int)
                self.assertIn(choice["score"], (-5, 0, 5))
                self.assertNotEqual(choice["wording"], choice["score"])
                self.assertNotIn("effects", choice)
                self.assertNotIn("bond", choice)
                self.assertNotIn("bondScore", choice)
                scores_seen.add(choice["score"])
            self.assertEqual({choice["score"] for choice in question["choices"]}, {-5, 0, 5})
        print("EPISODE_SHAPE", "one-question", "three-choices", "wording-score-separate", "scores", sorted(scores_seen))
        self.assertEqual(scores_seen, {-5, 0, 5})
        episode = shell_frame.begin_episode(shell_frame.new_shell_state(), self.table)
        view = shell_frame.current_question_view(episode, self.table)
        self.assertEqual(len(view["choices"]), 3)
        self.assertNotIn("score", view)
        self.assertNotIn("score", view["choices"][0])
        self.assertEqual(view["wording"], self.table["episodes"][0]["question"]["wording"])
        self.assertEqual(view["questionID"], self.table["episodes"][0]["question"]["id"])

    def test_floor_and_ceiling_use_the_shipped_transition(self):
        minus = shell_frame.shipped_choice_ids(self.table, -5)[0]
        plus = shell_frame.shipped_choice_ids(self.table, 5)[0]
        floor_state = shell_frame.begin_episode(shell_frame.new_shell_state(affection=0), self.table)
        floor_state = shell_frame.apply_choice(floor_state, self.table, minus)
        ceiling_state = shell_frame.begin_episode(shell_frame.new_shell_state(affection=100), self.table)
        ceiling_state = shell_frame.apply_choice(ceiling_state, self.table, plus)
        print("SCORE_FLOOR", affection_of(floor_state))
        print("SCORE_CEILING", affection_of(ceiling_state))
        self.assertEqual(affection_of(floor_state), 0)
        self.assertEqual(affection_of(ceiling_state), 100)
        self.assertEqual(floor_state["lastChanges"][-1]["amount"], 0)
        self.assertEqual(ceiling_state["lastChanges"][-1]["amount"], 0)
        self.assertEqual(floor_state["mode"], "main_room")
        self.assertEqual(ceiling_state["mode"], "main_room")

    def test_illegal_score_is_rejected_without_changing_state(self):
        start = shell_frame.new_shell_state(affection=40)
        episode = shell_frame.begin_episode(start, self.table)
        before_start = copy.deepcopy(start)
        before_episode = copy.deepcopy(episode)
        bad = copy.deepcopy(self.table)
        bad["episodes"][0]["question"]["choices"][0]["score"] = 10
        choice_id = bad["episodes"][0]["question"]["choices"][0]["id"]
        with self.assertRaises(core.RuleError):
            shell_frame.apply_choice(episode, bad, choice_id)
        self.assertEqual(start, before_start)
        self.assertEqual(episode, before_episode)
        print("SCORE_REJECTED", affection_of(episode))

    def test_reloaded_table_changes_the_applied_delta(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "table.json"
            path.write_text(shell_frame.TABLE_PATH.read_text(encoding="utf-8"), encoding="utf-8")
            first = shell_frame.load_score_table(path)
            choice = next(item for item in first["episodes"][0]["question"]["choices"] if item["score"] == 5)
            start = shell_frame.begin_episode(shell_frame.new_shell_state(affection=40), first)
            applied = shell_frame.apply_choice(start, first, choice["id"])
            self.assertEqual(applied["lastChanges"][-1]["amount"], choice["score"])
            raw = json.loads(path.read_text(encoding="utf-8"))
            raw["episodes"][0]["question"]["choices"][0]["score"] = 0
            self.assertEqual(raw["episodes"][0]["question"]["choices"][0]["id"], choice["id"])
            path.write_text(json.dumps(raw, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            second = shell_frame.load_score_table(path)
            applied_again = shell_frame.apply_choice(start, second, choice["id"])
            print("SCORE_RELOAD", affection_of(applied), affection_of(applied_again))
            self.assertNotEqual(affection_of(applied), affection_of(applied_again))
            self.assertEqual(applied_again["lastChanges"][-1]["amount"], 0)

    def test_screen_source_does_not_add_affection(self):
        source = (ROOT / "game/shell_screens.rpy").read_text(encoding="utf-8")
        for banned in ("+=", "min(", "max(", "apply_effect", "affection +", "+ 5", "- 5", "퀘스트", "가방", "inventory"):
            self.assertNotIn(banned, source)
        self.assertIsNone(__import__("re").search(r"(?<![A-Za-z])quest(?![A-Za-z])", source))
        self.assertIn("shell_frame.apply_choice", source)
        self.assertIn("shell_frame.main_room_view", source)
        self.assertIn("screen shell_main_room", source)
        self.assertEqual(source.count("screen shell_episode_question(question):"), 1)


class LoopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.table = shell_frame.load_score_table(shell_frame.TABLE_PATH)

    def test_one_choice_returns_to_the_main_room(self):
        plus = shell_frame.shipped_choice_ids(self.table, 5)[0]
        minus = shell_frame.shipped_choice_ids(self.table, -5)[0]
        fresh = shell_frame.play_episode(shell_frame.new_shell_state(), self.table, plus)
        view = shell_frame.main_room_view(fresh, self.table)
        high = shell_frame.play_episode(shell_frame.new_shell_state(affection=100), self.table, plus)
        high_view = shell_frame.main_room_view(high, self.table)
        low = shell_frame.play_episode(shell_frame.new_shell_state(affection=0), self.table, minus)
        low_view = shell_frame.main_room_view(low, self.table)
        print("SHELL_LOOP", view["mode"], view["affection"])
        print("SHELL_LOOP_CEILING", high_view["affection"])
        print("SHELL_LOOP_FLOOR", low_view["affection"])
        self.assertEqual(view["mode"], "main_room")
        self.assertEqual(view["affection"], affection_of(fresh))
        self.assertEqual(view["heroines"], ["새얀"])
        self.assertEqual(view["name"], "새얀")
        self.assertEqual(view["actions"], ["save", "episode"])
        self.assertEqual(view["episodeCount"], 51)
        self.assertIsNone(fresh["ending"])
        self.assertEqual(high_view["mode"], "main_room")
        self.assertEqual(high_view["affection"], 100)
        self.assertEqual(low_view["affection"], 0)
        self.assertEqual(len(fresh["choices"]), 1)

    def test_leave_does_not_change_affection(self):
        start = shell_frame.new_shell_state(affection=10)
        opened = shell_frame.begin_episode(start, self.table)
        left = shell_frame.leave_episode(opened)
        self.assertEqual(left["mode"], "main_room")
        self.assertEqual(affection_of(left), 10)
        self.assertEqual(left["choices"], [])
        self.assertIsNone(left["episodeIndex"])

    def test_title_keeps_the_year_entry_and_the_shell_adds_no_list(self):
        title = (ROOT / "game/screens.rpy").read_text(encoding="utf-8")
        routes = (ROOT / "game/route_catalogs.rpy").read_text(encoding="utf-8")
        self.assertIn('id "start_game"', title)
        self.assertIn('id "shell_main_room" action Start("shell_entry")', title)
        self.assertIn("새얀 · 한 해의 이야기", routes)
        self.assertIn("route_select_saeyan", routes)
        screen = (ROOT / "game/shell_screens.rpy").read_text(encoding="utf-8")
        for banned in ("서린", "여울", "화이", "이린", "레나", "나츠", "아리아", "카린", "유즈", "세이라", "시온", "루아", "퀘스트", "가방"):
            self.assertNotIn(banned, screen)
        self.assertNotIn("cast.02", (ROOT / "game/data/shell/saeyan-shell-table.json").read_text(encoding="utf-8"))


class ListTests(unittest.TestCase):
    def test_shorter_list_loads_and_plays(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "short.json"
            write_episode_list(path, 2)
            table = shell_frame.load_score_table(path)
            count = shell_frame.episode_count(table)
            print("LIST_SHORT", count)
            self.assertEqual(count, 2)
            self.assertEqual(count, len(json.loads(path.read_text(encoding="utf-8"))["episodes"]))
            finished = play_loaded_list(table)
            self.assertEqual(len(finished["choices"]), count)
            self.assertEqual(finished["mode"], "main_room")
            view = shell_frame.main_room_view(finished, table)
            self.assertEqual(view["episodeCount"], count)
            self.assertEqual(view["actions"], ["save"])
            with self.assertRaises(core.RuleError):
                shell_frame.begin_episode(finished, table)

    def test_longer_list_loads_and_plays(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "long.json"
            write_episode_list(path, 52)
            table = shell_frame.load_score_table(path)
            count = shell_frame.episode_count(table)
            print("LIST_LONG", count)
            self.assertEqual(count, 52)
            self.assertEqual(count, len(json.loads(path.read_text(encoding="utf-8"))["episodes"]))
            finished = play_loaded_list(table)
            self.assertEqual(len(finished["choices"]), count)
            self.assertEqual(finished["mode"], "main_room")
            view = shell_frame.main_room_view(finished, table)
            self.assertEqual(view["episodeCount"], count)
            self.assertNotEqual(count, 51)
            with self.assertRaises(core.RuleError):
                shell_frame.begin_episode(finished, table)


class SaveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.table = shell_frame.load_score_table(shell_frame.TABLE_PATH)
        cls.catalog = year_catalog()
        cls.affection_event = next(
            event for event in cls.catalog["events"].values()
            if event.get("gameCastID") == "cast.01" and "cast.01" in event.get("effectTargets", [])
        )

    def _year_save(self):
        state = core.new_run(self.catalog, "검수", "year-compat-shell", profile_id="qa.initial.0")
        return {
            "saeyan_year_candidate": "private-development-050",
            "year_versions": dict(core.VERSIONS),
            "year_contract_fingerprint": self.catalog["contractFingerprint"],
            "year_cast_identity": {cid: cast["canonicalMemberID"] for cid, cast in self.catalog["casts"].items()},
            "year_state_preflight": state,
            "narrative_route_key": "saeyan",
        }

    def test_year_save_resumes_the_year_and_shell_slot_is_separate(self):
        year_data = self._year_save()
        year_ok = shell_frame.year_save_resumes_year(year_data, self.catalog, core.VERSIONS, VERSION_KEYS)
        self.assertTrue(year_ok)
        print("YEAR_RESUME", "year")
        print("YEAR_SAVE_ACCEPTED", year_ok)
        played = shell_frame.play_episode(
            shell_frame.new_shell_state(affection=20),
            self.table,
            shell_frame.shipped_choice_ids(self.table, 5)[0],
        )
        slots = {name: {"kept": name} for name in list(shell_frame.YEAR_SAVE_SLOTS) + [shell_frame.YEAR_RECOVERY_SLOT]}
        before = copy.deepcopy(slots)
        record = shell_frame.save_shell(slots, played)
        for name, payload in before.items():
            self.assertEqual(slots[name], payload)
        self.assertNotIn(shell_frame.SHELL_SLOT, shell_frame.YEAR_SAVE_SLOTS)
        self.assertNotEqual(shell_frame.SHELL_SLOT, shell_frame.YEAR_RECOVERY_SLOT)
        shell_is_year = shell_frame.year_save_resumes_year(record, self.catalog, core.VERSIONS, VERSION_KEYS)
        self.assertFalse(shell_is_year)
        print("SHELL_SAVE_IS_YEAR", shell_is_year)
        restored = shell_frame.restore_shell(record)
        view = shell_frame.main_room_view(restored, self.table)
        print("SHELL_SAVE_AFFECTION", view["affection"], affection_of(played))
        self.assertEqual(view["mode"], "main_room")
        self.assertEqual(view["affection"], affection_of(played))
        self.assertEqual(affection_of(restored), affection_of(played))
        options = (ROOT / "game/options.rpy").read_text(encoding="utf-8")
        self.assertIn('define config.save_directory = "MiyeonsiSaeyanYear-050-private-development"', options)
        self.assertIn('define config.version = "0.6.1-private-development"', options)
        reading = (ROOT / "game/reading_ux.rpy").read_text(encoding="utf-8")
        for slot in shell_frame.YEAR_SAVE_SLOTS:
            self.assertIn("'" + slot + "'", reading)
        self.assertNotIn(shell_frame.SHELL_SLOT, reading)
        routes = (ROOT / "game/route_catalogs.rpy").read_text(encoding="utf-8")
        self.assertIn("year_save_resumes_year", routes)

    def test_title_entry_loads_the_shell_slot_gate(self):
        played = shell_frame.play_episode(
            shell_frame.new_shell_state(affection=20),
            self.table,
            shell_frame.shipped_choice_ids(self.table, 5)[0],
        )
        before = shell_frame.main_room_view(played, self.table)
        sidecar = shell_frame.shell_slot_sidecar(played)
        sidecar.update({
            "saeyan_year_candidate": "private-development-050",
            "year_versions": {},
            "year_date": None,
            "year_mode": None,
            "year_node": None,
            "year_revision": None,
            "year_contract_fingerprint": self.catalog["contractFingerprint"],
            "year_cast_identity": {
                cid: cast["canonicalMemberID"] for cid, cast in self.catalog["casts"].items()
            },
            "year_state_preflight": None,
            "narrative_route_key": "saeyan",
        })
        self.assertTrue(shell_frame.shell_slot_resumes_shell(sidecar))
        self.assertFalse(shell_frame.year_save_resumes_year(sidecar, self.catalog, core.VERSIONS, VERSION_KEYS))
        self.assertFalse(shell_frame.shell_slot_resumes_shell(self._year_save()))
        self.assertFalse(shell_frame.shell_slot_resumes_shell(None))
        restored = shell_frame.resume_shell_from_slot(sidecar)
        view = shell_frame.main_room_view(restored, self.table)
        print("SHELL_RESUME_AFFECTION", view["affection"], before["affection"])
        self.assertEqual(view["mode"], "main_room")
        self.assertEqual(view["affection"], before["affection"])
        self.assertEqual(affection_of(restored), before["affection"])
        self.assertEqual(view["heroines"], ["새얀"])
        screens = (ROOT / "game/shell_screens.rpy").read_text(encoding="utf-8")
        meta = screens.split("def shell_save_metadata", 1)[1].split("def shell_save_current", 1)[0]
        self.assertIn("data.update(shell_frame.shell_slot_sidecar(shell_state))", meta)
        entry = screens.split("label shell_entry:", 1)[1].split("label shell_main:", 1)[0]
        self.assertIn("shell_frame.shell_slot_resumes_shell(shell_slot_data)", entry)
        self.assertIn("renpy.load(shell_frame.SHELL_SLOT)", entry)
        self.assertLess(entry.index("shell_slot_resumes_shell"), entry.index("new_shell_state"))
        self.assertLess(entry.index("renpy.load(shell_frame.SHELL_SLOT)"), entry.index("new_shell_state"))
        self.assertNotIn("load_native", entry)
        after = screens.split("label shell_after_load:", 1)[1].split("label shell_probe:", 1)[0]
        self.assertIn("shell_frame.resume_shell_from_slot(renpy.slot_json(shell_frame.SHELL_SLOT))", after)
        script = (ROOT / "game/script.rpy").read_text(encoding="utf-8")
        load_native = script.split("def load_native", 1)[1].split("def recover_failed_load", 1)[0]
        self.assertIn("status != 'ready'", load_native)
        self.assertNotIn("shell_slot_resumes_shell", load_native)
        title = (ROOT / "game/screens.rpy").read_text(encoding="utf-8")
        self.assertIn('id "shell_main_room" action Start("shell_entry")', title)

    def test_locked_endings_and_year_effects_stay(self):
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
        gate = core.new_run(self.catalog, "검수", "shell-gate-80", profile_id="qa.initial.0")
        self.assertEqual(core.affection(gate, "cast.01"), 0)
        for _ in range(16):
            core.apply_effect(gate, {"kind": "affection", "gameCastID": "cast.01", "amount": 5}, self.catalog, self.affection_event)
        self.assertEqual(core.affection(gate, "cast.01"), 80)
        self.assertIsNone(gate["ending"])
        self.assertEqual(gate["mode"], "calendar")
        for _ in range(4):
            core.apply_effect(gate, {"kind": "affection", "gameCastID": "cast.01", "amount": 5}, self.catalog, self.affection_event)
        self.assertEqual(core.affection(gate, "cast.01"), 100)
        self.assertIsNone(gate["ending"])
        self.assertNotEqual(gate["mode"], "ending")
        print("YEAR_AT_100_MODE", gate["mode"], "ENDING", gate["ending"])
        raw = json.loads(YEAR_PATH.read_text(encoding="utf-8"))
        print("YEAR_EVENTS", len(self.catalog["events"]), len(raw["events"]))
        self.assertEqual(len(self.catalog["events"]), 51)
        self.assertEqual(len(raw["events"]), 51)
        self.assertEqual(self.catalog["rules"]["bondDeltas"], [-10, -5, 0, 5, 10])
        self.assertEqual(self.catalog["rules"]["affectionDeltas"], [-5, 0, 5])
        effect_count = 0
        library_amount = None
        for event in raw["events"]:
            for option in (event.get("choice") or {}).get("options") or []:
                for effect in option.get("effects") or []:
                    if effect.get("kind") == "affection":
                        effect_count += 1
                    if option.get("id") == "p3.saeyan.meet.choice.library" and effect.get("kind") == "affection":
                        library_amount = effect.get("amount")
        self.assertGreater(effect_count, 0)
        self.assertEqual(library_amount, -5)
        shell_text = shell_frame.TABLE_PATH.read_text(encoding="utf-8")
        self.assertNotIn("p3.saeyan", shell_text)
        self.assertNotIn('"effects"', shell_text)
        self.assertNotIn('"bond"', shell_text)
        self.assertNotIn("bondScore", shell_text)
        print("YEAR_AFFECTION_EFFECTS", effect_count)


if __name__ == "__main__":
    unittest.main(verbosity=2, buffer=False)

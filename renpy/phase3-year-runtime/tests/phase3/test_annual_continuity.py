"""One-heroine annual continuity checks against the actual reducer.

Run: cd renpy/phase3-year-runtime && python3 tests/phase3/test_annual_continuity.py
These tests advance legal RunState commands, but are NOT Ren'Py GUI tests.
"""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "game"), str(ROOT / "tests/phase3")]
import p2_core as core
import paths as p

MEET = "p3.saeyan.meet"
PROJECT = "p3.saeyan.project"
SHOWING = "p3.saeyan.showing"
PREF = MEET + ".choice."
CASES = {
    "lake": ("p3.saeyan.showing.line.009", 5),
    "library": ("p3.saeyan.showing.line.010", -5),
    "later": ("p3.saeyan.showing.line.011", 0),
}
PROJECT_CASES = ("sound", "one", "all")
EXPECTED_SCORE = {"sound": 5, "one": 0, "all": -5}


def choice_requirements(condition):
    """Traverse only authored condition forms; report missing choice references."""
    if condition is None:
        return
    kind = condition.get("kind")
    if kind in ("all", "any"):
        for child in condition["conditions"]:
            yield from choice_requirements(child)
    elif kind == "not":
        yield from choice_requirements(condition["condition"])
    elif kind == "choiceMade":
        yield condition["id"]


class AnnualContinuityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = json.loads((ROOT / "game/data/year.json").read_text())
        cls.bundle = json.loads((ROOT / "game/data/narrative/annual-bundle.json").read_text())
        cls.catalog = core.compile_catalog(cls.raw)
        # Memory/follow-up walkers pick deliberately bad options (e.g. library + all), which under the
        # F16 rules drop 새얀 after two bad conclusions in a row; they test callbacks, not departure.
        cls.memory_catalog = p.without_departures(cls.raw)

    def test_all_51_events_and_choice_references(self):
        events = self.raw["events"]
        # 51 draft events + 30 scene-fill events (22 beat choices x 3 options)
        self.assertEqual(len(events), 58)  # F16: 30 scene events merged into 4, + 2 quick endings (#52), + 1 heroine first meeting (event table)
        self.assertEqual(len({e["id"] for e in events}), 58)
        self.assertEqual(len(self.catalog["choiceIDs"]), 101 + 66 + 12 + 6)  # + 12 quick-ending choices (#52) + 2 beats x 3 (event table)
        self.assertEqual(len(self.raw["calendarEntries"]), 16)  # + scene-fill 2024-10-24 + heroine first meeting 2024-04-05 (event table)
        self.assertEqual(set(self.bundle["sourceEventIDs"]), {e["id"] for e in events})
        def choices(event):
            # F16 multi-beat events hold one choice per beat (beatChain).
            found = [event["choice"]] if event.get("choice") else []
            return found + [beat["choice"] for beat in event.get("beatChain", []) if beat.get("choice")]
        ids = {option["id"] for e in events for c in choices(e) for option in c["options"]}
        self.assertEqual(ids, self.catalog["choiceIDs"])
        for event in events:
            items = list(event.get("lines", [])) + list(event.get("after", []))
            for beat in event.get("beatChain", []):
                items += list(beat.get("lines", [])) + list(beat.get("after", []))
                for option in (beat.get("choice") or {}).get("options", []):
                    items += list(option.get("response", []))
            for c in choices(event):
                items += list(c["options"])
            for lines in event.get("reasonVariantLines", {}).values():
                items.extend(lines)
            for item in items:
                condition = item.get("condition", item.get("requires"))
                for ref in choice_requirements(condition):
                    with self.subTest(event=event["id"], condition=ref):
                        self.assertIn(ref, ids)
            for option in (o for c in choices(event) for o in c["options"]):
                for effect in option.get("effects", []):
                    if effect["kind"] == "affection":
                        self.assertIn(effect["amount"], (-5, 0, 5))

    def test_previous_choices_change_followup_and_memory(self):
        for first, (memory_id, first_delta) in CASES.items():
            for second in PROJECT_CASES:
                with self.subTest(first=first, second=second):
                    project_choice = (
                        PROJECT + ".choice.all" if second == "all" else
                        PROJECT + ".choice." + second + "." + first
                    )
                    run = p.LegalRun(
                        self.memory_catalog, "continuity-" + first + "-" + second,
                        initial=40, comparison="gte", schedule={},
                        outcome="bad", overrides={
                            MEET: PREF + first,
                            PROJECT: project_choice,
                        },
                        retain_choices=True,
                    )
                    run.run_until(lambda state: SHOWING in state["completedEvents"])
                    self.assertIn(MEET, run.choice_states)
                    self.assertIn(PROJECT, run.choice_states)
                    first_state = run.choice_states[MEET]
                    second_state = run.choice_states[PROJECT]
                    after_first = second_state["relationships"]["cast.01"]["affection"]
                    self.assertEqual(after_first, 40 + first_delta)
                    node = core.current_node(second_state, self.memory_catalog)
                    available = {
                        opt["id"] for opt in node["options"]
                        if core.evaluate(opt.get("requires"), second_state, self.memory_catalog)
                    }
                    expected = {
                        PROJECT + ".choice.all",
                        PROJECT + ".choice.sound." + first,
                        PROJECT + ".choice.one." + first,
                    }
                    self.assertEqual(available, expected)
                    transcript = set(run.event_transcripts[SHOWING])
                    self.assertIn(memory_id, transcript)
                    for other, (other_memory, _) in CASES.items():
                        if other != first:
                            self.assertNotIn(other_memory, transcript)
                    sound_line = "p3.saeyan.showing.line.012"
                    self.assertEqual(sound_line in transcript, second == "sound")
                    self.assertIn(PROJECT, run.state["completedEvents"])
                    self.assertIn(SHOWING, run.state["completedEvents"])
                    self.assertNotIn("자리표시 질문", str(run.event_transcripts))

    def test_one_full_year_for_each_ending_class(self):
        # Full reducer path, not a simulated clicked screen, for each legal ending.
        for outcome in ("happy", "hidden", "bad", "early_close"):
            with self.subTest(outcome=outcome):
                schedule = p.schedule_for(p.witness(40, "gte"))
                if outcome == "early_close":
                    schedule = {}
                elif outcome == "bad":
                    schedule = {date: [eid for eid in ids if not eid.startswith("p3.naingi.")]
                                for date, ids in schedule.items()}
                run = p.LegalRun(
                    self.catalog, "annual-ending-" + outcome,
                    initial=40, comparison="gte", schedule=schedule,
                    outcome=outcome,
                    main_policy="neutral" if outcome == "early_close" else "positive",
                    bond_policy="neutral" if outcome in ("early_close", "bad") else "positive",
                )
                state = run.finish()
                ending = "p3.common.ending.early_close" if outcome == "early_close" else "p3.saeyan.ending." + outcome
                self.assertEqual(state["ending"]["eventID"], ending)
                self.assertTrue(state["endingSeen"])
                if outcome != "early_close":
                    self.assertEqual(len(run.entered_dates), 16)  # + scene-fill 2024-10-24 + heroine first meeting 2024-04-05


if __name__ == "__main__":
    unittest.main(verbosity=2)

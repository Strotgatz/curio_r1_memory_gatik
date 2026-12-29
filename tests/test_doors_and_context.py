"""Tests for doors that change and for get_context(). Run from the repo root:

    python -m unittest discover tests -v
"""
import json
import unittest

from test_current_run import MOVE, TRACK, look, move, thing
from memory import Memory, load_events

QUERIES = {q["id"]: q["situation"] for q in json.loads((TRACK / "test_situations.json").read_text())}


def memory(events):
    mem = Memory(TRACK / "prior_experiences.json")
    for event in events:
        mem.add_event(event)
    return mem


class DoorTests(unittest.TestCase):
    def test_kit_door_is_locked_now_and_keeps_its_history(self):
        door = memory(load_events(TRACK / "current_run_door_changes.jsonl")).door_at("L1", "N")
        self.assertEqual((door.about["state"], door.source), ("locked", "step:9"))
        self.assertEqual([(h["step"], h["state"]) for h in door.history],
                         [(2, "locked"), (6, "open"), (8, "open"), (9, "locked")])

    def test_both_sides_are_one_door(self):
        mem = memory(load_events(TRACK / "current_run_door_changes.jsonl"))
        self.assertIs(mem.door_at("L1", "N"), mem.door_at("L4", "S"))

    def test_door_that_changes_three_times(self):
        mem = memory([move(1, "L1", "N", "L4"), move(2, "L4", "S", "L4", "door_locked"),
                      move(3, "L4", "S", "L1"), move(4, "L1", "N", "L1", "door_locked")])
        door = mem.door_at("L1", "N")
        self.assertEqual([h["state"] for h in door.history], ["open", "locked", "open", "locked"])
        self.assertEqual((door.supporting, door.counterexamples), (["step:2", "step:4"], ["step:1", "step:3"]))

    def test_locked_from_both_sides_then_crossed_becomes_one_door(self):
        mem = memory([move(1, "L1", "N", "L1", "door_locked"), move(2, "L4", "S", "L4", "door_locked"),
                      move(3, "L1", "N", "L4")])
        self.assertIs(mem.door_at("L1", "N"), mem.door_at("L4", "S"))
        self.assertEqual([h["step"] for h in mem.door_at("L1", "N").history], [1, 2, 3])

    def test_return_is_evidence_the_doors_were_open(self):
        back = {"step": 2, "location_id": "L1", "arrived_at": "L0", "action": {"action": "RETURN"},
                "outcome": {"status": "success", "hops": 1, "route": ["L1", "L0"]}}
        door = memory([move(1, "L0", "N", "L1"), back]).door_at("L0", "N")
        self.assertEqual([h["step"] for h in door.history], [1, 2])

    def test_walking_into_a_wall_is_not_a_door(self):
        self.assertIsNone(memory([move(1, "L0", "W", "L0", "no_doorway")]).door_at("L0", "W"))


class ContextTests(unittest.TestCase):
    def test_kit_conflict_names_both_sides(self):
        mem = memory(load_events(TRACK / "current_run_example.jsonl"))
        context = mem.get_context({"location_id": "L1", **QUERIES["q3_conflict"]})
        pairs = [(c["prior"]["id"], c["current"]["source"]) for c in context["conflicts"]]
        self.assertEqual(pairs, [("exp_001", "step:4"), ("exp_010", "step:4")])

    def test_kit_untried_exit_stays_unknown(self):
        mem = memory(load_events(TRACK / "current_run_example.jsonl"))
        unknowns = mem.get_context({"location_id": "L1", **QUERIES["q3_conflict"]})["unknowns"]
        self.assertEqual(unknowns, ["exit E of L1: seen but not tried, so it may be locked"])

    def test_old_failure_conflicts_when_the_door_is_open_now(self):
        mem = memory([move(1, "L1", "N", "L4")])
        context = mem.get_context({"location_id": "L1", **QUERIES["q3_conflict"]})
        self.assertEqual([c["prior"]["id"] for c in context["conflicts"]], ["exp_009"])

    def test_closet_with_a_cup_contradicts_the_old_note(self):
        """Gatik's case: a room has something the old notes say it never has."""
        context = memory([]).get_context({"location_id": "L9", "location_type": "closet",
                                          "visible": ["cup"], "mission": "find cup"})
        self.assertEqual([c["prior"]["id"] for c in context["conflicts"]], ["exp_018"])

    def test_simulator_observation_format(self):
        """Real observations have exit objects and detections, and no room type."""
        context = memory([]).get_context({"location_id": "L1", "exits": [{"direction": "E", "doorway": True}],
                                          "detections": [thing("plant")], "last_outcome": None})
        self.assertIn("exit E of L1: seen but not tried, so it may be locked", context["unknowns"])

    def test_missing_cup_is_listed_as_unknown(self):
        mem = memory([look(1, "L5", [thing("cup", "red")]), look(2, "L5", [])])
        self.assertTrue(any("red cup" in u for u in mem.get_context({"location_id": "L5"})["unknowns"]))


if __name__ == "__main__":
    unittest.main()

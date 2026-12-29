"""Tests for this-run memory: beliefs, visits, failures and the route. Run from the repo root:

    python -m unittest discover tests -v
"""
import sys
import unittest
from pathlib import Path

TRACK = Path(__file__).resolve().parents[1] / "round1" / "track1_memory"
sys.path.insert(0, str(TRACK / "starter"))
from memory import Memory, load_events  # noqa: E402

MOVE = "MOVE_TO_ADJACENT_LOCATION"


def look(step, room, observed, glimpses=None):
    return {"step": step, "location_id": room, "arrived_at": room, "observed": observed,
            "action": {"action": "EXPLORE"}, "outcome": {"status": "success", "glimpses": glimpses or {}}}


def move(step, room, direction, to, reason=None):
    outcome = {"status": "failed", "reason": reason} if reason else {"status": "success"}
    return {"step": step, "location_id": room, "arrived_at": to, "observed": [],
            "action": {"action": MOVE, "direction": direction}, "outcome": outcome}


def thing(label, color=None, hidden=False):
    return {"label": label, "attributes": {"color": color} if color else {}, "partially_visible": hidden}


class CurrentRunTests(unittest.TestCase):
    def memory(self, events):
        mem = Memory(TRACK / "prior_experiences.json")
        for event in events:
            mem.add_event(event)
        return mem

    def belief(self, mem, fact):
        found = [b for b in mem.beliefs if b.fact == fact]
        self.assertEqual(len(found), 1, f"{fact!r} in {[b.fact for b in mem.beliefs]}")
        return found[0]

    # ---- the kit's own run
    def test_kit_route_skips_the_locked_door(self):
        info = self.memory(load_events(TRACK / "current_run_example.jsonl")).get_start_information()
        self.assertEqual(info["start"], "L0")
        self.assertEqual(info["route"], ["L0", "L1", "L3", "L5", "L4", "L7", "L4"])

    def test_kit_failed_move_says_where_when_and_why(self):
        failed = self.memory(load_events(TRACK / "current_run_example.jsonl")).failed_actions()
        self.assertEqual([(f["step"], f["location_id"], f["direction"], f["reason"]) for f in failed],
                         [(4, "L1", "N", "door_locked")])

    def test_kit_visited_rooms(self):
        mem = self.memory(load_events(TRACK / "current_run_example.jsonl"))
        self.assertEqual(mem.visited(), ["L0", "L1", "L3", "L5", "L4", "L7"])

    def test_kit_repeat_sightings_make_one_belief(self):
        mem = self.memory(load_events(TRACK / "current_run_example.jsonl"))
        plant = self.belief(mem, "green plant is in L1")
        self.assertEqual((plant.source, plant.supporting), ("step:5", ["step:3", "step:4", "step:5"]))

    # ---- our own, harder cases
    def test_return_adds_every_room_it_crossed(self):
        """RETURN walks several rooms in one action. The route must not jump from L3 to L0."""
        back = {"step": 3, "location_id": "L3", "arrived_at": "L0", "observed": [],
                "action": {"action": "RETURN"},
                "outcome": {"status": "success", "hops": 2, "route": ["L3", "L1", "L0"]}}
        mem = self.memory([move(1, "L0", "N", "L1"), move(2, "L1", "W", "L3"), back])
        self.assertEqual(mem.get_start_information()["route"], ["L0", "L1", "L3", "L1", "L0"])

    def test_missing_cup_is_doubted_not_deleted(self):
        mem = self.memory([look(1, "L5", [thing("cup", "red")]), look(2, "L5", [])])
        cup = self.belief(mem, "red cup is in L5")
        self.assertEqual((cup.status, cup.confidence, cup.counterexamples), ("unknown", 0.45, ["step:2"]))

    def test_cup_that_comes_back_is_known_again(self):
        mem = self.memory([look(1, "L5", [thing("cup", "red")]), look(2, "L5", []),
                           look(3, "L5", [thing("cup", "red")])])
        cup = self.belief(mem, "red cup is in L5")
        self.assertEqual((cup.status, cup.confidence, cup.counterexamples), ("known", 0.9, ["step:2"]))

    def test_red_and_green_cups_stay_separate(self):
        mem = self.memory([look(1, "L5", [thing("cup", "red"), thing("cup", "green")])])
        self.belief(mem, "red cup is in L5")
        self.belief(mem, "green cup is in L5")

    def test_hidden_cup_gets_its_colour_later(self):
        """A half-hidden cup has no colour. Seeing it properly must not create a second cup."""
        mem = self.memory([look(1, "L5", [thing("cup", hidden=True)]), look(2, "L5", [thing("cup", "red")])])
        self.assertEqual([b.fact for b in mem.beliefs], ["red cup is in L5"])

    def test_leaving_a_room_does_not_make_its_objects_missing(self):
        mem = self.memory([look(1, "L5", [thing("cup", "red")]), look(2, "L4", [])])
        self.assertEqual(self.belief(mem, "red cup is in L5").status, "known")

    def test_colourless_cup_is_the_one_that_was_not_seen(self):
        """Red and green cups known. Next look: green, plus a half-hidden cup. The hidden one is red."""
        mem = self.memory([look(1, "L5", [thing("cup", "red"), thing("cup", "green")]),
                           look(2, "L5", [thing("cup", hidden=True), thing("cup", "green")])])
        self.assertEqual(sorted(b.fact for b in mem.beliefs), ["green cup is in L5", "red cup is in L5"])

    def test_same_when_the_green_cup_was_listed_first(self):
        """The order objects are listed in shouldn't matter."""
        mem = self.memory([look(1, "L5", [thing("cup", "green"), thing("cup", "red")]),
                           look(2, "L5", [thing("cup", hidden=True), thing("cup", "green")])])
        self.assertEqual(sorted(b.fact for b in mem.beliefs), ["green cup is in L5", "red cup is in L5"])

    def test_never_visited_room_is_none(self):
        self.assertIsNone(self.memory([look(1, "L0", [])]).last_seen_at("L9"))

    def test_nothing_happened_yet(self):
        mem = self.memory([])
        self.assertEqual((mem.visited(), mem.failed_actions(), mem.get_start_information()["route"]), ([], [], []))


if __name__ == "__main__":
    unittest.main()

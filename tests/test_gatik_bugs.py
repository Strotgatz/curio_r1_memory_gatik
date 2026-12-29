"""Tests for the three bugs in Gatik's bug report. Run from the repo root:

    python -m unittest discover tests -v
"""
import unittest

from test_current_run import look, move, thing
from test_doors_and_context import memory

CUP_MISSION = "find cup next to saucer"
LIVING_ROOM = {"location_type": "living_room", "visible": ["cup", "saucer"], "mission": CUP_MISSION}


class CrowdedOutTests(unittest.TestCase):
    """Bug 1: room type crowds out a note whose objects match well."""

    def ids(self, situation, k=3):
        return [exp["id"] for exp, _ in memory([]).retrieve(situation, k)]

    def test_living_room_with_cup_and_saucer_finds_the_success(self):
        self.assertIn("exp_003", self.ids(LIVING_ROOM))

    def test_the_best_match_is_never_replaced(self):
        """With k=1 there is no spare place to give away."""
        self.assertEqual(self.ids(LIVING_ROOM, k=1), ["exp_006"])

    def test_k_zero_returns_nothing(self):
        self.assertEqual(self.ids(LIVING_ROOM, k=0), [])


class FalseClashTests(unittest.TestCase):
    """Bug 2: a door in one kind of room clashed with a note about another kind."""

    def test_garage_door_does_not_clash_with_a_living_room_note(self):
        mem = memory([move(1, "L9", "N", "L9", "door_locked")])
        context = mem.get_context({"location_id": "L9", "location_type": "garage",
                                   "visible": ["sofa"], "mission": "find cup"})
        self.assertEqual(context["conflicts"], [])

    def test_living_room_door_still_clashes_with_a_living_room_note(self):
        mem = memory([move(1, "L3", "N", "L3", "door_locked")])
        context = mem.get_context({"location_id": "L3", "location_type": "living_room",
                                   "visible": ["sofa"], "mission": "find cup"})
        self.assertEqual([c["prior"]["id"] for c in context["conflicts"]], ["exp_021"])


class MovedCupTests(unittest.TestCase):
    """Bug 3: a cup seen in a second room was still certain in the first."""

    def beliefs(self, *events):
        return {b.fact: b for b in memory(events).beliefs}

    def test_older_sighting_is_doubted_and_kept(self):
        found = self.beliefs(look(1, "L5", [thing("cup", "red")]), look(2, "L4", [thing("cup", "red")]))
        old, new = found["red cup is in L5"], found["red cup is in L4"]
        self.assertEqual((old.status, old.confidence, old.counterexamples), ("unknown", 0.45, ["step:2"]))
        self.assertEqual((new.status, new.confidence), ("known", 0.9))

    def test_older_sighting_is_only_halved_once(self):
        """Looking at the cup in L4 again is not new evidence against L5."""
        red = [thing("cup", "red")]
        found = self.beliefs(look(1, "L5", red), look(2, "L4", red), look(3, "L4", red))
        self.assertEqual(found["red cup is in L5"].confidence, 0.45)

    def test_a_different_colour_is_a_different_cup(self):
        found = self.beliefs(look(1, "L5", [thing("cup", "red")]), look(2, "L4", [thing("cup", "green")]))
        self.assertEqual(found["red cup is in L5"].status, "known")

    def test_plants_in_two_rooms_are_both_known(self):
        found = self.beliefs(look(1, "L1", [thing("plant", "green")]), look(2, "L4", [thing("plant", "green")]))
        self.assertEqual(found["green plant is in L1"].status, "known")


if __name__ == "__main__":
    unittest.main()

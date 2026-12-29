"""Tests for Memory.retrieve(). Run from the repo root:

    python -m unittest discover tests -v
"""
import json
import sys
import unittest
from pathlib import Path

TRACK = Path(__file__).resolve().parents[1] / "round1" / "track1_memory"
sys.path.insert(0, str(TRACK / "starter"))
from memory import Memory  # noqa: E402

QUERIES = {q["id"]: q["situation"] for q in json.loads((TRACK / "test_situations.json").read_text())}


class RetrieveTests(unittest.TestCase):
    def setUp(self):
        self.mem = Memory(TRACK / "prior_experiences.json")

    def ids(self, situation, k=3):
        return [exp["id"] for exp, _ in self.mem.retrieve(situation, k)]

    # ---- the kit's own queries
    def test_q1_dining_room_examples_in_order(self):
        self.assertEqual(self.ids(QUERIES["q1_retrieve"]), ["exp_003", "exp_013", "exp_019"])

    def test_q2_glimpsed_fridge_recalls_the_kitchen_cue(self):
        self.assertEqual(self.ids(QUERIES["q2_kitchen_glimpse"])[0], "exp_022")

    def test_q3_tie_keeps_both_sides_of_the_north_door(self):
        self.assertEqual(self.ids(QUERIES["q3_conflict"]), ["exp_001", "exp_010", "exp_009"])

    def test_q4_lamp_hiding_a_cup(self):
        self.assertEqual(self.ids(QUERIES["q4_occlusion"]), ["exp_008"])

    def test_q5_garage_returns_nothing(self):
        self.assertEqual(self.ids(QUERIES["q5_unknown"]), [])

    def test_q6_works_without_visible_objects(self):
        self.assertIn("exp_009", self.ids(QUERIES["q6_door_now"]))

    # ---- our own, harder cases
    def test_cup_and_saucer_in_a_room_type_never_seen(self):
        """Room scores 0, so objects and mission must carry it past the cut-off."""
        found = self.ids({"location_type": "garage", "visible": ["cup", "saucer"],
                          "mission": "find cup next to saucer"})
        self.assertIn("exp_003", found)

    def test_same_but_cluttered(self):
        """Unrelated objects shouldn't hide a real cup-and-saucer match."""
        found = self.ids({"location_type": "garage", "visible": ["cup", "saucer", "car", "box"],
                          "mission": "find cup next to saucer"})
        self.assertIn("exp_003", found)

    def test_corridor_should_match_hallway(self):
        """A corridor is a hallway by another name, so hallway examples are relevant."""
        found = self.ids({"location_type": "corridor", "visible": ["plant", "doorway"],
                          "mission": "find cup"}, k=5)
        self.assertIn("exp_001", found)

    def test_doorway_alone_matches_nothing(self):
        """Nearly every room has a doorway, so it isn't evidence."""
        self.assertEqual(self.ids({"location_type": "garage", "visible": ["doorway"],
                                   "mission": "find cup"}), [])

    def test_empty_situation_returns_nothing(self):
        self.assertEqual(self.ids({}), [])

    def test_k_limits_results_and_scores_descend(self):
        result = self.mem.retrieve(QUERIES["q3_conflict"], k=2)
        self.assertEqual(len(result), 2)
        self.assertGreaterEqual(result[0][1], result[1][1])


if __name__ == "__main__":
    unittest.main()

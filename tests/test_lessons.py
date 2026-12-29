"""Tests for consolidate(), which turns repeated evidence into lessons. Run from the repo root:

    python -m unittest discover tests -v
"""
import unittest

from test_current_run import TRACK
from memory import Memory, load_events


class LessonTests(unittest.TestCase):
    def setUp(self):
        self.mem = Memory(TRACK / "prior_experiences.json")

    def lesson(self, room):
        found = [b for b in self.mem.consolidate() if b.about["room"] == room]
        return found[0] if found else None

    def keep_only(self, *ids):
        self.mem.prior = [e for e in self.mem.prior if e["id"] in ids]

    def test_kitchen_lesson_has_no_counterexample(self):
        kitchen = self.lesson("kitchen")
        self.assertEqual(kitchen.supporting, ["exp_002", "exp_022"])
        self.assertEqual((kitchen.counterexamples, kitchen.confidence), ([], 0.7))

    def test_cup_and_saucer_lesson_keeps_its_counterexamples(self):
        dining = self.lesson("dining_room")
        self.assertEqual(dining.supporting, ["exp_003", "exp_013", "exp_019"])
        self.assertEqual((dining.counterexamples, dining.confidence), (["exp_008", "exp_014"], 0.54))

    def test_fridge_glimpsed_in_this_run_does_not_count(self):
        """Step 3 glimpsed a fridge in a room we never entered, so nobody confirmed what it is."""
        for event in load_events(TRACK / "current_run_example.jsonl"):
            self.mem.add_event(event)
        kitchen = self.lesson("kitchen")
        self.assertEqual(kitchen.about["not_counted"], ["step:3"])

    def test_one_experience_is_not_enough_however_often_it_was_seen(self):
        self.keep_only("exp_003")      # seen 5 times, but only one experience
        self.assertIsNone(self.lesson("dining_room"))

    def test_two_experiences_with_too_few_sightings_are_not_enough(self):
        self.keep_only("exp_013", "exp_019")      # one sighting each
        self.assertIsNone(self.lesson("dining_room"))

    def test_a_counter_alone_is_not_a_kitchen_sign(self):
        self.keep_only("exp_004", "exp_014")      # kitchens where only a counter was listed
        self.assertIsNone(self.lesson("kitchen"))

    def test_lessons_are_persistent_and_inferred(self):
        for lesson in self.mem.consolidate():
            self.assertEqual((lesson.persistence, lesson.kind, lesson.status),
                             ("persistent", "inferred", "inferred"))

    def test_running_twice_does_not_duplicate_lessons(self):
        self.mem.consolidate()
        self.mem.consolidate()
        self.assertEqual(len([b for b in self.mem.beliefs if b.persistence == "persistent"]), 2)


if __name__ == "__main__":
    unittest.main()

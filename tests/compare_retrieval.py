"""Compare ways of scoring retrieval on the same cases. Changes nothing in memory.py.

    python tests/compare_retrieval.py

A "find" case passes if the expected experience is in the top 3.
A "nothing" case passes if nothing is returned.
"""
import json
import sys
from pathlib import Path

TRACK = Path(__file__).resolve().parents[1] / "round1" / "track1_memory"
sys.path.insert(0, str(TRACK / "starter"))
import memory  # noqa: E402

Q = {q["id"]: q["situation"] for q in json.loads((TRACK / "test_situations.json").read_text())}
CUP = "find cup next to saucer"


def place(room, visible, mission, glimpses=None):
    return {"location_type": room, "visible": visible, "mission": mission, "glimpses": glimpses or {}}


# name -> (how to compare objects, cut-off, objects to ignore)
VERSIONS = {
    "overlap, cut-off 0.35 (first version)": (memory._overlap, 0.35, set()),
    "overlap, cut-off 0.30": (memory._overlap, 0.30, set()),
    "coverage, cut-off 0.35": (memory._coverage, 0.35, set()),
    "coverage, cut-off 0.35, no doorways (chosen)": (memory._coverage, 0.35, {"doorway"}),
}

# (group, name, situation, expected id or None for "nothing")
CASES = [
    ("kit", "q1 dining room", Q["q1_retrieve"], "exp_003"),
    ("kit", "q2 kitchen glimpse", Q["q2_kitchen_glimpse"], "exp_022"),
    ("kit", "q3 conflict", Q["q3_conflict"], "exp_001"),
    ("kit", "q4 occlusion", Q["q4_occlusion"], "exp_008"),
    ("kit", "q5 garage", Q["q5_unknown"], None),
    ("kit", "q6 door now", Q["q6_door_now"], "exp_009"),
    ("own", "garage, cup+saucer", place("garage", ["cup", "saucer"], CUP), "exp_003"),
    ("own", "  + 1 other object", place("garage", ["cup", "saucer", "car"], CUP), "exp_003"),
    ("own", "  + 2 other objects", place("garage", ["cup", "saucer", "car", "box"], CUP), "exp_003"),
    ("own", "  + 5 other objects",
     place("garage", ["cup", "saucer", "car", "box", "bike", "ladder", "bucket"], CUP), "exp_003"),
    ("own", "cluttered bedroom, desk+lamp",
     place("bedroom", ["desk", "lamp", "bed", "rug", "chair"], CUP), "exp_008"),
    ("own", "porch, kitchen glimpsed",
     place("porch", ["bench", "plant"], "avoid kitchen", {"E": ["counter", "fridge", "stove"]}), "exp_022"),
    ("own", "garage, only a doorway", place("garage", ["doorway"], "find cup"), None),
    ("own", "garage, car+doorway", place("garage", ["car", "doorway"], "find cup"), None),
    ("own", "garage, car+sofa", place("garage", ["car", "sofa"], "find cup"), None),
    ("own", "balcony, different mission", place("balcony", ["plant", "doorway"], "find keys"), None),
    ("own", "laundry, only a lamp", place("laundry", ["lamp"], "find cup"), None),
    # Situations chosen by Gatik after the scoring was picked. The agent set the expected answers before running these.
    ("gatik", "living room, cup+saucer", place("living_room", ["cup", "saucer"], CUP), "exp_003"),
    ("gatik", "living room, sees nothing", place("living_room", [], "find cup"), "exp_021"),
    ("gatik", "sees nothing, new room type", place("garage", [], "find cup"), None),
    ("gatik", "living room, new mission", place("living_room", ["sofa"], "water the plants"), "exp_021"),
    ("gatik", "closet that has a cup", place("closet", ["cup"], "find cup"), "exp_018"),
]


def run(version, situation):
    compare, cutoff, ignored = version
    mem = memory.Memory(TRACK / "prior_experiences.json")

    def score(now, past):
        room = 1.0 if now.get("location_type") == past["location_type"] else 0.0
        objects = compare(memory._objects(now) - ignored, memory._objects(past) - ignored)
        mission = memory._overlap(memory._mission_words(now), memory._mission_words(past))
        return round(memory.W_ROOM * room + memory.W_OBJECTS * objects + memory.W_MISSION * mission, 3)

    mem._score = score
    saved = memory.CUTOFF, memory.IGNORED_OBJECTS
    memory.CUTOFF, memory.IGNORED_OBJECTS = cutoff, ignored
    try:
        return [(exp["id"], s) for exp, s in mem.retrieve(situation)]
    finally:
        memory.CUTOFF, memory.IGNORED_OBJECTS = saved


def main():
    for name, version in VERSIONS.items():
        print(f"\n=== {name}")
        tally = {}
        for group, case, situation, expected in CASES:
            found = run(version, situation)
            ok = (not found) if expected is None else expected in [i for i, _ in found]
            kind = "nothing" if expected is None else "find"
            for key in ((group, "all"), ("total", kind), ("total", "all")):
                good, n = tally.get(key, (0, 0))
                tally[key] = (good + ok, n + 1)
            shown = ", ".join(f"{i} {s:.2f}" for i, s in found) or "nothing"
            print(f"  {'pass' if ok else 'FAIL'}  {case:30} want {expected or 'nothing':8} got {shown}")
        print("  " + " | ".join(f"{a} {b}: {g}/{n}" for (a, b), (g, n) in tally.items()))


if __name__ == "__main__":
    main()

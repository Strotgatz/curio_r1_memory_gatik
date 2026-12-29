"""Scores the whole Memory track, then turns features off and scores it again (ablations).

    python tests/metrics.py        prints the tables and writes tests/results.md

Every check has one right answer and counts as pass or fail. Many were written after we had seen how the system
behaved, and two were corrected after a first run: conflicts no longer depend on list order, and cups are scored
separately for number and colour. So use the totals to compare versions, not as an accuracy score.
"kit" checks use the supplied data. "own" checks are scenarios we wrote, including Gatik's.
Features are switched off from here, so memory.py never changes.
"""
from contextlib import contextmanager
from pathlib import Path

from compare_retrieval import CASES
from test_current_run import MOVE, TRACK, look, move, thing
import memory
from memory import Memory, load_events

EXAMPLE, DOORS = "current_run_example.jsonl", "current_run_door_changes.jsonl"
HALLWAY = {"location_id": "L1", "location_type": "hallway", "visible": ["plant", "doorway"], "mission": "find cup"}


def build(events):
    mem = Memory(TRACK / "prior_experiences.json")
    for event in load_events(TRACK / events) if isinstance(events, str) else events:
        mem.add_event(event)
    return mem


# ------------------------------------------------------------------ helpers used by the checks
def finds(situation, expected):
    found = [exp["id"] for exp, _ in build([]).retrieve(situation)]
    return not found if expected is None else expected in found


def door_history(events, room, direction):
    door = build(events).door_at(room, direction)
    return [(h["step"], h["state"]) for h in door.history] if door else []


def door_state(events, room, direction):
    history = door_history(events, room, direction)
    return history[-1][1] if history else "unknown"


def conflicts(events, observation):
    """Sorted, because a conflict counts as found wherever it is in the list."""
    return sorted((c["prior"]["id"], c["current"]["source"])
                  for c in build(events).get_context(observation)["conflicts"])


def cups(events):
    """(colour, status) of every cup we believe in."""
    return sorted((b.about["color"] or "?", b.status) for b in build(events).beliefs
                  if b.about.get("type") == "object" and b.about["label"] == "cup")


def lesson(room):
    return [(b.confidence, b.supporting, b.counterexamples)
            for b in build(EXAMPLE).consolidate() if b.about["room"] == room]


def lessons_at(observation):
    context = build([]).get_context({"location_id": "L1", **observation})
    return [(b["about"]["room"], b["applies_to"]) for b in context["lessons"]]


def route(events):
    return build(events).get_start_information()["route"]


RETURN_HOME = {"step": 3, "location_id": "L3", "arrived_at": "L0", "observed": [], "action": {"action": "RETURN"},
               "outcome": {"status": "success", "hops": 2, "route": ["L3", "L1", "L0"]}}
THERE_AND_BACK = [move(1, "L0", "N", "L1"), move(2, "L1", "W", "L3"), RETURN_HOME]
RED, GREEN, HIDDEN = thing("cup", "red"), thing("cup", "green"), thing("cup", hidden=True)
CLOSET = {"location_id": "L9", "location_type": "closet", "visible": ["cup"], "mission": "find cup"}

# (metric, group, name, function that returns True when the answer is right)
CHECKS = [("finds the right experience" if want else "returns nothing when it should",
           "kit" if group == "kit" else "own", name.strip(), lambda s=situation, w=want: finds(s, w))
          for group, name, situation, want in CASES]
CHECKS += [
    ("doors", "kit", "L1 north: locked, open, open, locked",
     lambda: door_history(DOORS, "L1", "N") == [(2, "locked"), (6, "open"), (8, "open"), (9, "locked")]),
    ("doors", "kit", "same door asked from L4 is locked now", lambda: door_state(DOORS, "L4", "S") == "locked"),
    ("doors", "own", "changes three times", lambda: [s for _, s in door_history(
        [move(1, "L1", "N", "L4"), move(2, "L4", "S", "L4", "door_locked"), move(3, "L4", "S", "L1"),
         move(4, "L1", "N", "L1", "door_locked")], "L1", "N")] == ["open", "locked", "open", "locked"]),
    ("doors", "own", "locked from the far side after crossing", lambda: door_state(
        [move(1, "L1", "N", "L4"), move(2, "L4", "S", "L4", "door_locked")], "L1", "N") == "locked"),
    ("doors", "own", "RETURN shows a door is open",
     lambda: [n for n, _ in door_history(THERE_AND_BACK, "L0", "N")] == [1, 3]),
    ("doors", "own", "a wall is not a door",
     lambda: door_state([move(1, "L0", "W", "L0", "no_doorway")], "L0", "W") == "unknown"),
    ("conflicts", "kit", "q3: north worked before, locked now",
     lambda: conflicts(EXAMPLE, HALLWAY) == [("exp_001", "step:4"), ("exp_010", "step:4")]),
    ("conflicts", "own", "north failed before, open now",
     lambda: conflicts([move(1, "L1", "N", "L4")], HALLWAY) == [("exp_009", "step:1")]),
    ("conflicts", "own", "closet has a cup",
     lambda: conflicts([], CLOSET) == [("exp_018", "current observation")]),
    ("conflicts", "own", "garage door is not a living room door", lambda: conflicts(
        [move(1, "L9", "N", "L9", "door_locked")],
        {"location_id": "L9", "location_type": "garage", "visible": ["sofa"], "mission": "find cup"}) == []),
    ("route and failures", "kit", "example route",
     lambda: route(EXAMPLE) == ["L0", "L1", "L3", "L5", "L4", "L7", "L4"]),
    ("route and failures", "kit", "door-changes route", lambda: route(DOORS) == ["L0", "L1", "L3", "L1", "L4", "L1"]),
    ("route and failures", "kit", "failed moves", lambda: [f["step"] for f in build(EXAMPLE).failed_actions()
                                                           + build(DOORS).failed_actions()] == [4, 2, 9]),
    ("route and failures", "own", "RETURN adds every room", lambda: route(THERE_AND_BACK) == ["L0", "L1", "L3", "L1", "L0"]),
    ("lessons", "kit", "kitchen", lambda: lesson("kitchen") == [(0.7, ["exp_002", "exp_022"], [])]),
    ("lessons", "kit", "dining room", lambda: lesson("dining_room")
     == [(0.54, ["exp_003", "exp_013", "exp_019"], ["exp_008", "exp_014"])]),
    ("lessons", "own", "fridge through a doorway brings the kitchen lesson",
     lambda: lessons_at({"glimpses": {"E": ["fridge"]}}) == [("kitchen", "through exit E")]),
    ("lessons", "own", "cup here, saucer next door: no lesson",
     lambda: lessons_at({"visible": ["cup"], "glimpses": {"E": ["saucer"]}}) == []),
]


# Object checks are scored twice, so losing a colour's name isn't mistaken for losing track of a cup.
CUPS = [
    ("kit", "one red cup in the example run", EXAMPLE, [("red", "known")]),
    ("own", "red cup swapped for a green one", [look(1, "L5", [RED]), look(2, "L5", [GREEN])],
     [("green", "known"), ("red", "unknown")]),
    ("own", "red and green, then red vanishes", [look(1, "L5", [RED, GREEN]), look(2, "L5", [GREEN])],
     [("green", "known"), ("red", "unknown")]),
    ("own", "hidden cup turns out red", [look(1, "L5", [HIDDEN]), look(2, "L5", [RED])], [("red", "known")]),
    ("own", "hidden cup listed before green", [look(1, "L5", [GREEN, RED]), look(2, "L5", [HIDDEN, GREEN])],
     [("green", "known"), ("red", "known")]),
    ("own", "red cup in L5, later in L4", [look(1, "L5", [RED]), look(2, "L4", [RED])],
     [("red", "known"), ("red", "unknown")]),
]
for group, name, events, want in CUPS:
    CHECKS.append(("objects: right number and status", group, name + " (number)", lambda e=events, w=want:
                   sorted(status for _, status in cups(e)) == sorted(status for _, status in w)))
    CHECKS.append(("objects: right colour", group, name + " (colour)", lambda e=events, w=want: cups(e) == w))


# ------------------------------------------------------------------ ways to turn features off
def no_cutoff():
    memory.CUTOFF = 0.0


def no_glimpses():
    memory._objects = lambda situation: set(situation.get("visible", [])) - memory.IGNORED_OBJECTS


def count_doorways():
    memory.IGNORED_OBJECTS = set()


def separate_doors():
    shared = Memory._get_door
    Memory._get_door = lambda self, room, direction, beyond=None: shared(self, room, direction)


def no_colour():
    original = Memory._remember_object
    Memory._remember_object = lambda self, item, *rest: original(self, {**item, "attributes": {}}, *rest)


FEATURES = {"cut-off": no_cutoff, "glimpses": no_glimpses, "ignoring doorways": count_doorways,
            "shared doors": separate_doors, "colour": no_colour}


@contextmanager
def without(*names):
    saved = (memory.CUTOFF, memory._objects, memory.IGNORED_OBJECTS, Memory._get_door, Memory._remember_object)
    try:
        for name in names:
            FEATURES[name]()
        yield
    finally:
        (memory.CUTOFF, memory._objects, memory.IGNORED_OBJECTS, Memory._get_door, Memory._remember_object) = saved


def score(*off):
    with without(*off):
        return [bool(check()) for _, _, _, check in CHECKS]


def tally(results, metric=None, group=None):
    picked = [ok for ok, (m, g, _, _) in zip(results, CHECKS) if metric in (None, m) and group in (None, g)]
    return f"{sum(picked)}/{len(picked)}" if picked else "-"


def main():
    metrics = list(dict.fromkeys(m for m, _, _, _ in CHECKS))
    full = score()
    out = ["# Results", "", "Made by `python tests/metrics.py`. Each number is checks passed out of checks run.", "",
           "## Full version", "", "| metric | kit | own |", "|---|---|---|"]
    out += [f"| {m} | {tally(full, m, 'kit')} | {tally(full, m, 'own')} |" for m in metrics]
    out += [f"| **total** | **{tally(full, None, 'kit')}** | **{tally(full, None, 'own')}** |", "", "Failing: "
            + "; ".join(name for ok, (_, _, name, _) in zip(full, CHECKS) if not ok), ""]

    runs = {"nothing (full version)": full, **{name: score(name) for name in FEATURES}, "all five": score(*FEATURES)}
    out += ["## Ablations", "", "| turned off | kit | own | total | " + " | ".join(metrics) + " |",
            "|" + "---|" * (4 + len(metrics))]
    out += [f"| {name} | {tally(r, None, 'kit')} | {tally(r, None, 'own')} | {tally(r)} | "
            + " | ".join(tally(r, m) for m in metrics) + " |" for name, r in runs.items()]
    out += ["", "## What changed", ""]
    for name, results in list(runs.items())[1:]:
        broke = [c[2] for c, a, b in zip(CHECKS, full, results) if a and not b]
        fixed = [c[2] for c, a, b in zip(CHECKS, full, results) if b and not a]
        out.append(f"- **{name}** broke {len(broke)}: {'; '.join(broke) or 'nothing'}"
                   + (f". It also fixed {len(fixed)}: {'; '.join(fixed)}" if fixed else ""))
    text = "\n".join(out) + "\n"
    Path(__file__).with_name("results.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()

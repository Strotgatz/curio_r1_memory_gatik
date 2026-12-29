# Agent memory: write-up

**Track 1, Memory.** Our agent keeps everything it sees, records where each fact came from, and trusts the current
run when an old memory disagrees. It uses no model, only plain Python.

## How it works

Memory has two layers, combined only when `get_context()` answers a question. **Prior experience** is 22 examples from
earlier houses, never edited. **The current run** is a full event log plus beliefs about objects, glimpses and doors,
each with its source step and confidence. Doors also keep their full history.

**Finding old memories.** Each one scores 0.5 for the same room type, up to 0.3 for objects (the share of the past
scene in view now) and up to 0.2 for mission wording. We drop anything below 0.35 and return the top 3.

**Doors and conflicts.** Both sides of a doorway are one belief, and its history keeps every attempt. In the kit's
door-changes run, step 6 replaced "locked" with "open", and step 9 replaced it with "locked" again. In the example run,
two old records say going north worked, but L1's north door was locked at step 4. `get_context()` shows both sides with
their sources and says to trust this run.

**Lessons.** A lesson needs 3 sightings from 2 experiences. Its confidence is 0.7 times the share that agree: "a fridge,
stove or sink means a kitchen" gets 0.70 (7 of 7). "A cup next to a saucer means a dining room" gets only 0.54, because
2 of 9 sightings were in other rooms.

## Results

| Checks passed | Kit | Ours |
|---|---|---|
| Right experience in the top 3 | 5/5 | 10/10 |
| Returns nothing when it should | 1/1 | 4/6 |
| Doors and conflicts | 3/3 | 7/7 |
| Route, failures and lessons | 5/5 | 3/3 |
| Objects: number, status and colour | 2/2 | 10/10 |
| **Total** | **16/16** | **34/36** |

Run `python tests/metrics.py` to reproduce these numbers and the ablations. The full tables are in `tests/results.md`.

These totals compare versions; they are not an accuracy score. We wrote our own checks, many after seeing how the system
behaved, and corrected two after a first run. One broken feature can also fail several checks.

## Ablation: what each feature adds

We turned features off one at a time and reran all 52 checks. With everything on, 50 pass.

- **Without the score cut-off, 45 pass.** Memory loses its way to say "I don't know": "returns nothing when it should"
  falls from 5/7 to 0/7.
- **Without shared doors, 45 pass.** Door checks fall from 6/6 to 1/6, and the agent calls a locked door open.
- **Counting doorways as evidence, 48 pass.** No kit check catches this one.
- **Without glimpses, 49 pass; without colour, 42.** With all five off, 31 pass. One kit check fails only then, so
  testing one feature at a time can hide a weakness.

## Three failures we fixed

1. **Clutter hid a good match.** A garage with a cup, saucer, car and box returned nothing, because every extra object
   lowered the score. It should have returned the cup-and-saucer memory. We now divide by the past scene's objects only.
2. **A doorway counted as evidence.** A garage with only a doorway in view returned three hallway and corridor memories.
   It should have returned nothing, because nearly every room has a doorway. We now ignore doorways.
3. **Room type drowned out the best clue.** A living room with a cup and saucer returned three living room memories,
   because room type counts most. It should have included the memory about that pair. A memory sharing two objects now
   takes the last of the three places.

`FAILURES.md` has all eight failures we logged.

## What still doesn't work

- **Old memories never surface in the simulator.** Raw observations lack room type and mission, so scores top out at
  0.30, below the cut-off. In 200 observations, no old notes or conflicts came back, though 99 brought back a lesson
  (`python tests/simulator_check.py`). A good fix changes how missions are scored, so we report this rather than patch it.
- **Room types must match exactly.** Corridor and hallway count as unrelated.
- **Scenes with one object match too easily.** This causes our two failing checks: a sofa in a garage recalls living
  rooms, and a plant on a balcony recalls a hallway.

**Next,** we would remember the mission and guess the room type from our lessons, require more than one matching object
when room types differ, and lower a door's confidence as its last attempt ages.

# Agent memory: write-up

Track 1, Memory. The agent forgets nothing it saw, says where each fact came from, and trusts this run over
old stories when they disagree. No model is used, only plain Python.

## Design

**Two layers, stored apart.** They are only brought together when `get_context()` answers a question.

- **Prior experience** (`self.prior`) is the list of 22 examples from earlier houses. It is never edited.
- **Current run** is stored twice. `self.events` is the full log, in order. `self.beliefs` is what we conclude
  from it: one record per object, glimpse or door, with its source step, confidence, status and history.

Lessons from `consolidate()` are also beliefs, but they are marked `persistent` and `inferred`, and their
sources are experience IDs instead of steps.

**Ranking a match.** Each experience gets a score from 0 to 1:

    0.5 x same room type + 0.3 x objects + 0.2 x mission

*Objects* is the share of the past scene that is in view now, including things glimpsed through doorways.
Doorways themselves are ignored. *Mission* is shared words divided by all words. Anything below 0.35 is
dropped, and ties go to the most recent. If a note outside the top 3 shares at least two objects with the scene, it
takes the last place, so room type can't crowd out a strong object match.

**Doors.** Both sides of a doorway are one belief. In the door-changes run, L1's north door was locked at step 2.
**Step 6 replaced that belief with open, and step 9 replaced it with locked.** All attempts stay in the
history, including step 8, when the robot came back through the same door from the other side.

**Conflicts.** In the example run, `exp_001` and `exp_010` say going north worked, but north from L1 was locked at
step 4. `get_context()` returns each old record next to the current failure, with both sources, and says to
trust this run. Doors are only compared between rooms of the same type.

**Lessons.** A lesson needs at least 3 sightings from at least 2 experiences. Its confidence is 0.7 times the share
of sightings that agree. "A fridge, stove or sink means a kitchen" gets 0.70 (7 of 7). "A cup next to a saucer
means a dining room" gets 0.54 (7 of 9), because `exp_008` saw one in a study and `exp_014` in a kitchen. `get_context()` returns a lesson when its cue is in the room
or was glimpsed through a doorway, and says which.

## Results

Each number is checks passed out of checks run. Every check has one right answer. `python tests/metrics.py`
produces all of them, and the full tables are in `tests/results.md`.

| metric | kit | own |
|---|---|---|
| finds the right experience in the top 3 | 5/5 | 10/10 |
| returns nothing when it should | 1/1 | 4/6 |
| doors | 2/2 | 4/4 |
| conflicts | 1/1 | 3/3 |
| route and failures | 3/3 | 1/1 |
| lessons | 2/2 | 2/2 |
| objects: right number and status | 1/1 | 5/5 |
| objects: right colour | 1/1 | 5/5 |
| **total** | **16/16** | **34/36** |

We wrote our own checks, many after seeing how the system behaved. We corrected two after a first run, because one
depended on list order and one mixed up a cup's number and colour. One broken feature can also fail several related
checks. Treat the totals as a way to compare versions, not as an accuracy score.

## Ablation

We turned features off one at a time and ran the same 52 checks.

| turned off | total | main change |
|---|---|---|
| nothing | 50/52 | |
| cut-off | 45/52 | "returns nothing when it should" falls from 5/7 to 0/7 |
| shared doors | 45/52 | door checks fall from 6/6 to 1/6 |
| ignoring doorways | 48/52 | a garage showing only a doorway brings back hallway memories |

- **Cut-off:** finding the right experience didn't change (15/15). The cut-off doesn't improve good matches. It is
  what lets memory say "I don't know".
- **Shared doors:** with each side stored separately, the robot misses step 8, and asking about the door from L4 gives
  an out-of-date answer: open, when it was locked at step 9.
- **Ignoring doorways:** no kit check fails without it, so the kit alone would not have shown us the problem.

We also turned off glimpses (49/52), colour (42/52) and all five together (31/52). The kit's kitchen glimpse
query survives each single ablation but fails with all five off, so testing one feature at a time can hide a
weakness.

## Three failures

`FAILURES.md` has all eight that we logged.

1. **Clutter hid a good match (fixed).** Input: a garage with a cup, saucer, car and box. Memory returned nothing,
   but should have returned `exp_003`, the cup next to a saucer. We divided shared objects by *all* objects, so
   each extra one lowered the score. Now we divide by the past scene's objects only.
2. **A doorway counted as evidence (fixed).** Input: a garage with only a doorway in view. Memory returned three
   hallway and corridor experiences at 0.50, but should have returned nothing. Nearly every room has a doorway,
   so we now ignore them.
3. **Room type drowned out the best clue (fixed).** Input: a living room with a cup and a saucer. Memory returned
   three living room experiences, led by one saying a living room cup was the wrong one. It should have included
   `exp_003`. Room type is worth 0.5, so every living room memory beat it. Now a note sharing two or more objects
   takes the last place. A match on a single object can still be crowded out.

## Limitation

**Raw simulator observations never retrieve an old note.** They include neither a room type nor the mission, so the
highest possible score is 0.30, below our 0.35 cut-off. In 200 simulator observations, memory returned no old notes and
no conflicts. This run's memory and the lessons still worked: 99 of the 200 brought back a lesson
(`python tests/simulator_check.py`). We chose to report this rather than fix it, because a good fix changes how
missions are scored.

Room types must also match exactly, so `corridor` and `hallway` are strangers to each other.

Two of our own checks still fail. A past scene with one object matches too easily, so a sofa in a garage brings back
living room memories, and a plant on a balcony brings back a hallway one.

## What we would try next

1. Make retrieval work in the simulator: remember the mission, compare only its key words, and guess the room type from
   our own lessons (a fridge suggests a kitchen, at 0.70).
2. Ask for more than one matching object before trusting a past scene from a different room type.
3. Lower a door's confidence as its last attempt gets older. It currently stays at 0.9.

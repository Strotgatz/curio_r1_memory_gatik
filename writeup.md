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
dropped, and ties go to the most recent.

**Doors.** Both sides of a doorway are one belief. In the door-changes run, L1's north door was locked at step 2.
**Step 6 replaced that belief with open, and step 9 replaced it with locked.** All attempts stay in the
history, including step 8, when the robot came back through the same door from the other side.

**Conflicts.** In the example run, `exp_001` and `exp_010` say going north worked, but north from L1 was locked at
step 4. `get_context()` returns each old record next to the current failure, with both sources, and says to
trust this run.

**Lessons.** A lesson needs at least 3 sightings from at least 2 experiences. Its confidence is 0.7 times the share
of sightings that agree. "A fridge, stove or sink means a kitchen" gets 0.70 (7 of 7). "A cup next to a saucer
means a dining room" gets 0.54 (7 of 9), because `exp_008` saw one in a study and `exp_014` in a kitchen.

## Results

Each number is checks passed out of checks run. Every check has one right answer. `python tests/metrics.py`
produces all of them, and the full tables are in `tests/results.md`.

| metric | kit | own |
|---|---|---|
| finds the right experience in the top 3 | 5/5 | 9/10 |
| returns nothing when it should | 1/1 | 4/6 |
| doors | 2/2 | 4/4 |
| conflicts | 1/1 | 2/2 |
| route and failures | 3/3 | 1/1 |
| lessons | 2/2 | - |
| objects: right number and status | 1/1 | 4/4 |
| objects: right colour | 1/1 | 4/4 |
| **total** | **16/16** | **28/31** |

We wrote our own checks, some after seeing how the system behaved, and one broken feature can fail several
related checks. Treat the totals as a way to compare versions, not as an accuracy score.

## Ablation

We turned features off one at a time and ran the same 47 checks.

| turned off | total | main change |
|---|---|---|
| nothing | 44/47 | |
| cut-off | 39/47 | "returns nothing when it should" falls from 5/7 to 0/7 |
| shared doors | 39/47 | door checks fall from 6/6 to 1/6 |
| ignoring doorways | 42/47 | a garage showing only a doorway brings back hallway memories |

- **Cut-off:** finding the right experience didn't change (14/15). The cut-off doesn't improve good matches. It is
  what lets memory say "I don't know".
- **Shared doors:** with each side stored separately, the robot misses step 8, and asking about the door from L4 gives
  an out-of-date answer: open, when it was locked at step 9.
- **Ignoring doorways:** no kit check fails without it, so the kit alone would not have shown us the problem.

We also turned off glimpses (43/47), colour (38/47) and all five together (27/47). The kit's kitchen glimpse
query survives each single ablation but fails with all five off, so testing one feature at a time can hide a
weakness.

## Three failures

`FAILURES.md` has all four that we logged.

1. **Clutter hid a good match (fixed).** Input: a garage with a cup, saucer, car and box. Memory returned nothing,
   but should have returned `exp_003`, the cup next to a saucer. We divided shared objects by *all* objects, so
   each extra one lowered the score. Now we divide by the past scene's objects only.
2. **A doorway counted as evidence (fixed).** Input: a garage with only a doorway in view. Memory returned three
   hallway and corridor experiences at 0.50, but should have returned nothing. Nearly every room has a doorway,
   so we now ignore them.
3. **Room type drowns out the best clue (not fixed).** Input: a living room with a cup and a saucer. Memory returned
   three living room experiences, led by one saying a living room cup was the wrong one. It should have included
   `exp_003`. Room type is worth 0.5, so any living room memory beats it. The same cup and saucer in a garage does
   find it.

## Limitation

Room types must match exactly, so `corridor` and `hallway` are strangers to each other. The simulator's
observations also give a room ID but no room type. Without a type, the largest part of the score is always zero.

## What we would try next

1. Guess the room type from what is in view, using our own lessons: a fridge suggests a kitchen, at 0.70.
2. Reserve one of the three results for the best object match in a different room type, to fix failure 3.
3. Lower a door's confidence as its last attempt gets older. It currently stays at 0.9.

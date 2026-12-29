# Decisions

## 1. Room type counts most when matching past experiences (29 December 2026)
- Chose: a weighted score where room type counts most, then visible objects, then the mission.
- Why:
  - It gave the clearest gap between a real match and an irrelevant one. With weights of
    0.5 / 0.3 / 0.2, the weakest real query's best match scored 0.70 and the garage query
    (`q5_unknown`) scored 0.20, a gap of 0.50.
  - Room type is the clearest formal data we have: one label per experience, and all six
    supplied queries include it. `q6_door_now` lists no visible objects at all.
  - Objects repeat across rooms, so they don't identify a place well. Cups appear in the dining
    room, kitchen and living room. A cup with a saucer appears in both the dining room (`exp_003`)
    and the kitchen (`exp_014`), and the kitchen one was the wrong answer.
- Considered and rejected:
  - Objects first (gap 0.30).
  - Mission first (gap 0.20), because 11 of the 22 experiences share the mission "find cup".
- Limits: the top match was the same under all three orders for five of the six queries (all six
  once glimpses count, see decision 2), so this mainly makes the cut-off safer. Room names must match exactly, so `corridor` and `hallway` count
  as different.

## 2. Objects glimpsed through a doorway count fully (29 December 2026)
- Chose: treat glimpsed objects the same as objects visible in the current room.
- Why: they are the best clue about what is next. In `q2_kitchen_glimpse`, counting them moves the
  most useful experience (`exp_022`, a fridge or stove through a doorway means a kitchen) from 4th to 1st.
- Considered and rejected: ignoring glimpses, because `exp_022` then misses the top 3.
- Limits: the score can't tell "in this room" from "in the next room".
- Update after the ablations: once doorways are ignored (decision 4), `q2_kitchen_glimpse` finds `exp_022`
  even without glimpses. Glimpses still help when the current room type is new to us, such as a kitchen
  seen from a porch.

## 3. Weights, cut-off and tie rule for retrieval (29 December 2026)
- Chose: weights of 0.5 room, 0.3 objects, 0.2 mission. Cut-off 0.35. On a tie, most recent first.
- Why:
  - The cut-off drops the garage query (0.20) and the weak matches in `q1_retrieve` (0.28 and below),
    but lets a cup and saucer in a never-seen room type through (0.40).
  - In `q3_conflict`, `exp_007`, `exp_009` and `exp_010` tie at 0.85 for two places. Most recent first
    keeps both the locked (`exp_009`) and open (`exp_010`) sightings of the north door.
- Considered and rejected: a 0.45 cut-off, because it drops the cup and saucer case. Breaking ties by
  most often observed. Breaking ties by ID, because it drops `exp_010`.
- Limits: with a car and a box also in view, the cup and saucer case falls to 0.32 and is lost.
  `test_same_but_cluttered` failed because of this until decision 4. The scores in this entry are from
  before decision 4.

## 4. Compare objects by coverage, and ignore doorways (29 December 2026)
- Chose: divide shared objects by the past scene's objects only, and don't count `doorway` as an object.
  The mission still uses overlap (shared words divided by all words).
- Why:
  - Clutter no longer hides a good match. On the first 17 cases this passed 15, against 10 before.
  - Nearly every room has a doorway, so seeing one says nothing about the room. Rooms with nothing
    else in view will be common.
- Considered and rejected:
  - Lowering the cut-off to 0.30: 12 of 17, and it still fails with five unrelated objects in view.
  - Coverage while still counting doorways: 13 of 17.
- Limits: a past scene with a single object matches too easily (a sofa in a garage brings back living
  room experiences). The cases are our own, so the totals are not an unbiased score.

## 5. How this-run memory forms beliefs (29 December 2026)
- Chose:
  - One belief per object per room. Seeing it again updates the belief and adds the step to its sources.
  - Confidence is 0.9 for a clear sighting, 0.5 for a partly hidden object and 0.6 for a doorway glimpse.
    Partly hidden started at 0.6. Gatik lowered it, because without a colour we often can't tell which
    object it is.
  - If we are in the room and don't see an object we saw there before, its status becomes `unknown`, its
    confidence halves and the step is kept as a counterexample.
  - The route comes only from successful moves. `RETURN` adds every room it crossed.
- Why: a missing object may have moved, be hidden, or have been missed, so deleting the belief would claim
  more than we know. Keeping every source step lets someone check any belief against the log.
- Considered and rejected: one belief per sighting (three identical plant beliefs in the example run), and
  deleting an object when it isn't seen.
- Limits: the confidence numbers are hand-picked, not measured. If an event is missing from the log, the
  route can put two rooms side by side that don't connect; `segments` lists only transitions that happened.

## 6. Both sides of a doorway are one door (29 December 2026)
- Chose: one belief per door, shared by the rooms on both sides once the robot has crossed it. The newest
  attempt sets the current state, and every attempt stays in the history.
- Why: in the door-changes run, L1's north door is locked (step 2), open (step 6) and locked (step 9). At
  step 8 the robot walks south from L4 into L1, which shows the same door was still open one step before
  it locked.
- Which event replaced a belief: step 6 replaced locked with open, and step 9 replaced open with locked.
- When an old experience and this run disagree, `get_context()` returns both with their sources, and its
  explanation says to trust this run.
- Considered and rejected: a separate history for each room and direction, because it misses step 8.
- Limits: it assumes that leaving north means the way back is south. A door's confidence stays at 0.9
  however long ago it was tried.

## 7. What counts as evidence for a lesson (29 December 2026)
- Chose:
  - A lesson needs at least 3 sightings in total, from at least 2 separate experiences.
  - A room glimpsed in this run but never entered counts neither for nor against. It is listed under
    `not_counted`. Past experiences count when their record names the room, as `exp_022` does.
  - Confidence is 0.7 times the share of sightings that agree, so a lesson never goes above 0.7.
  - Two lessons: a fridge, stove or sink means a kitchen (0.70, 7 of 7 sightings agree), and a cup next to
    a saucer means a dining room (0.54, 7 of 9 agree). The counterexamples are `exp_008` in a study and
    `exp_014` in a kitchen.
- Why: requiring two experiences stops one repeated event from becoming a rule, which would give false
  positives. The second lesson was added because the kitchen lesson has no counterexample to show.
- Considered and rejected:
  - Counting only separate experiences, which ignores how often each one was seen.
  - Counting only sightings, because `exp_003` alone (seen 5 times) would make a lesson.
  - Taking 0.025 off for each counterexample (dining room 0.65). The penalty was picked to land in a
    range we wanted; the share of sightings is easier to defend.
- Corrected after Gatik's code check: the first version left out `exp_022` and added "counter" as a
  kitchen sign to make up the evidence. That bent the rule to get the result, so both were undone.
- Limits:
  - The two cues are written by hand. `consolidate()` checks them; it doesn't discover new ones.
  - `exp_008` and `exp_013` mention the cup and saucer only in their text, so they are listed by hand.
  - Rooms in the current run have IDs but no types, so this run can't confirm or weaken a lesson.

## 8. Three changes from Gatik's bug report (29 December 2026)
- Chose:
  - Give the last of the top results to the best note outside them that shares at least two objects with
    the current scene.
  - Report a door conflict only when the old room and this room are the same type.
  - When a cup, mug or saucer of the same colour turns up in another room, doubt the older sighting.
- Why: each one fixes a wrong answer we could reproduce (failures 3, 5 and 6). The first took the retrieval
  cases from 19 to 20 of 22, and no other case's results changed.
- Changed while checking: the first rule applies only when at least two results are asked for. Without that,
  asking for one result threw away the best match.
- Considered and rejected: deleting the older cup sighting, because there could be two red cups. Doubting every
  kind of object, because a green plant in two rooms is probably two plants.
- Limits: the simulator gives no room type, so there the door rule reports no conflicts at all.

## 9. Lessons appear in `get_context()` when their cue is in sight (29 December 2026)
- Chose: a separate `lessons` list. Each lesson says where it applies: this room, or through a named exit.
- Why: a lesson is only useful if whoever asks memory for help can see it. Gatik found that nobody could.
- Considered and rejected:
  - Returning every lesson every time, because most would have nothing to do with the room.
  - Putting them in `prior` or `current_run`, because that would mix the layers.
- Also decided: leave the simulator problem (failure 8) unfixed and document it, because a proper fix means
  changing how missions are scored.

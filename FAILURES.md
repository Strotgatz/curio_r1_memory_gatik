# Failures

The brief asks for at least three. The numbers come from
`python tests/compare_retrieval.py`.

## 1. Extra objects in a room hide a good match (found 29 December 2026)
- Input: a garage with a cup, saucer, car and box in view. Mission: "find cup next to saucer".
- What the first version did: returned nothing. `exp_003` (cup next to saucer on a dining table) scored 0.32,
  below the 0.35 cut-off.
- What it should have done: returned `exp_003`. It scores 0.40 with only the cup and saucer in view,
  and they are still there.
- Why: `_overlap` divides shared objects by all objects in both scenes, so every unrelated object
  lowers the score.
- What we tried, on the first 17 cases (6 from the kit, 11 of our own, before failure 3's were added):

  | version | finds the right experience | returns nothing when it should | total |
  |---|---|---|---|
  | first version: overlap, cut-off 0.35 | 8/11 | 2/6 | 10/17 |
  | overlap, cut-off 0.30 | 10/11 | 2/6 | 12/17 |
  | coverage, cut-off 0.35 | 11/11 | 2/6 | 13/17 |

  Coverage divides shared objects by the past scene's objects only. The lower cut-off still fails
  with five unrelated objects in view.
- Fixed: yes, by switching to coverage (decision 4).
- Caught by: `test_same_but_cluttered` in `tests/test_retrieve.py`.

## 2. A doorway counts as evidence (found 29 December 2026)
- Input: a garage with only a doorway in view. Mission: "find cup".
- What it did: returned `exp_017`, `exp_010` and `exp_009`, all at 0.50. They are corridor and hallway
  experiences.
- What it should have done: returned nothing. We have no experience of garages, and nearly every room
  has a doorway.
- Why: `doorway` was scored like any other object, so it matched past scenes where it was the only
  object listed.
- Fixed: yes, by ignoring doorways (decision 4).
- Caught by: the "nothing" cases in `tests/compare_retrieval.py`, added while comparing fixes for failure 1.

## 3. The room type drowns out the best clue (found 29 December 2026)
- Input: a living room with a cup and a saucer in view. Mission: "find cup next to saucer".
- What it did: returned `exp_006` (0.80), `exp_020` (0.63) and `exp_021` (0.63). `exp_006` says a living
  room cup was the wrong one because it had no saucer, but this one does.
- What it should have done: included `exp_003`, the success with a cup next to a saucer.
- Why: room type is worth 0.5, so all three living room experiences outrank `exp_003` (0.40). The same
  cup and saucer in a garage does find it, because no garage experiences compete.
- Fixed: yes, with the rule from Gatik's bug report (decision 8). If a note outside the top 3 shares at
  least two objects with the current scene, it takes the last place.
- Caught by: a situation Gatik chose after the scoring was settled.

## 4. A half-hidden cup created a duplicate (found 29 December 2026)
- Input: a room with a green cup and a red cup. On the next look, a half-hidden cup with no colour is
  listed before the green one.
- What it did: matched the hidden cup to the green belief, then made a second "green cup" belief and
  doubted the red one.
- What it should have done: kept two cups, and matched the hidden one to the red cup.
- Why: objects were matched in the order they were listed, so the one with the least information chose first.
- Fixed: yes, by matching objects with a known colour first. If every cup is half-hidden, it still guesses.
- Caught by: `test_same_when_the_green_cup_was_listed_first` in `tests/test_current_run.py`.

## 5. False clashes between different kinds of room (reported by Gatik, 29 December 2026)
- Input: a garage with a sofa in view and a locked north door.
- What it did: reported a conflict with `exp_021`, a note about a living room's north door.
- What it should have done: reported no conflict. The two doors have nothing to do with each other.
- Why: the sofa was enough to retrieve the note, and the conflict check compared only the direction.
- Fixed: yes, by comparing doors only when the room type is the same.
- Caught by: Gatik's bug report. Now covered by `tests/test_gatik_bugs.py`.

## 6. A red cup certain to be in two rooms (reported by Gatik, 29 December 2026)
- Input: a red cup seen in L5 at step 1, then a red cup seen in L4 at step 2.
- What it did: kept both beliefs as `known` with confidence 0.9.
- What it should have done: doubted the older sighting, but kept it, because there could be two red cups.
- Why: objects were only compared within one room.
- Fixed: yes. The older belief becomes `unknown` and its confidence halves. This applies only to cups, mugs
  and saucers whose colour is known, because large things like plants don't get carried around.
- Caught by: Gatik's bug report. Now covered by `tests/test_gatik_bugs.py`.

## 7. Lessons never reached `get_context()` (found by Gatik, 29 December 2026)
- Input: a hallway with a fridge glimpsed through the east doorway.
- What it did: `get_context()` said nothing about the kitchen lesson.
- What it should have done: returned the lesson and said it applies to the room through the east exit.
- Why: `consolidate()` stores lessons without a room, and `get_context()` returned only beliefs tied to the
  current room. Demo 8 calls `consolidate()` directly, and we had never tested the two together.
- Fixed: yes. `get_context()` now has a `lessons` list, holding only lessons whose cue is in this room or was
  glimpsed through one of its doorways (decision 9).
- Caught by: Gatik reading the code. Now covered by `tests/test_lessons.py`.

## 8. Raw simulator observations never retrieve an old note (found by Gatik, 29 December 2026)
- Input: 200 observations straight from the kit's simulator (`python tests/simulator_check.py`).
- What it did: returned an old note for 0 of 200. The best score was 0.30, below the 0.35 cut-off.
- What it should have done: returned a note when a familiar scene was in view.
- Why: the simulator sends neither a room type (worth 0.5) nor the mission (worth 0.2), so objects can add at
  most 0.30. Our README wrongly said that matching there used the mission.
- Fixed: no. The README and write-up now say so. In a quick trial, adding the simulator's own long mission
  sentence raised the best score only to 0.355, so a proper fix also needs a room type and a better way to
  compare missions.
- Caught by: Gatik, by adding up the weights.

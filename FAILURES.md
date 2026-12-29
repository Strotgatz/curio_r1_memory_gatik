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
- Fixed: no. This is the cost of decision 1.
- Caught by: a situation Gatik chose after the scoring was settled.

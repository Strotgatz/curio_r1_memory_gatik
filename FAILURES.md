# Failures

The brief asks for at least three. The numbers for failure 1 come from
`python tests/compare_retrieval.py`.

## 1. Extra objects in a room hide a good match (found 29 December 2026)
- Input: a garage with a cup, saucer, car and box in view. Mission: "find cup next to saucer".
- What it did: returned nothing. `exp_003` (cup next to saucer on a dining table) scored 0.32,
  below the 0.35 cut-off.
- What it should have done: returned `exp_003`. It scores 0.40 with only the cup and saucer in view,
  and they are still there.
- Why: `_overlap` divides shared objects by all objects in both scenes, so every unrelated object
  lowers the score.
- What we tried, on 17 cases (6 from the kit, 11 of our own):

  | version | finds the right experience | returns nothing when it should | total |
  |---|---|---|---|
  | current: overlap, cut-off 0.35 | 8/11 | 2/6 | 10/17 |
  | overlap, cut-off 0.30 | 10/11 | 2/6 | 12/17 |
  | coverage, cut-off 0.35 | 11/11 | 2/6 | 13/17 |

  Coverage divides shared objects by the past scene's objects only. The lower cut-off still fails
  with five unrelated objects in view.
- Fixed: not yet. Fixes tested, none applied to `memory.py`.
- Caught by: `test_same_but_cluttered` in `tests/test_retrieve.py`.

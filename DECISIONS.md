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
  `test_same_but_cluttered` fails because of this.

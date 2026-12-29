# Results

Made by `python tests/metrics.py`. Each number is checks passed out of checks run.

## Full version

| metric | kit | own |
|---|---|---|
| finds the right experience | 5/5 | 10/10 |
| returns nothing when it should | 1/1 | 4/6 |
| doors | 2/2 | 4/4 |
| conflicts | 1/1 | 3/3 |
| route and failures | 3/3 | 1/1 |
| lessons | 2/2 | 2/2 |
| objects: right number and status | 1/1 | 5/5 |
| objects: right colour | 1/1 | 5/5 |
| **total** | **16/16** | **34/36** |

Failing: garage, car+sofa; balcony, different mission

## Ablations

| turned off | kit | own | total | finds the right experience | returns nothing when it should | doors | conflicts | route and failures | lessons | objects: right number and status | objects: right colour |
|---|---|---|---|---|---|---|---|---|---|---|---|
| nothing (full version) | 16/16 | 34/36 | 50/52 | 15/15 | 5/7 | 6/6 | 4/4 | 4/4 | 4/4 | 6/6 | 6/6 |
| cut-off | 15/16 | 30/36 | 45/52 | 15/15 | 0/7 | 6/6 | 4/4 | 4/4 | 4/4 | 6/6 | 6/6 |
| glimpses | 16/16 | 33/36 | 49/52 | 14/15 | 5/7 | 6/6 | 4/4 | 4/4 | 4/4 | 6/6 | 6/6 |
| ignoring doorways | 16/16 | 32/36 | 48/52 | 15/15 | 3/7 | 6/6 | 4/4 | 4/4 | 4/4 | 6/6 | 6/6 |
| shared doors | 14/16 | 31/36 | 45/52 | 15/15 | 5/7 | 1/6 | 4/4 | 4/4 | 4/4 | 6/6 | 6/6 |
| colour | 15/16 | 27/36 | 42/52 | 15/15 | 5/7 | 6/6 | 4/4 | 4/4 | 4/4 | 4/6 | 0/6 |
| all five | 11/16 | 20/36 | 31/52 | 14/15 | 0/7 | 1/6 | 4/4 | 4/4 | 4/4 | 4/6 | 0/6 |

## What changed

- **cut-off** broke 5: q5 garage; garage, only a doorway; garage, car+doorway; laundry, only a lamp; sees nothing, new room type
- **glimpses** broke 1: porch, kitchen glimpsed
- **ignoring doorways** broke 2: garage, only a doorway; garage, car+doorway
- **shared doors** broke 5: L1 north: locked, open, open, locked; same door asked from L4 is locked now; changes three times; locked from the far side after crossing; RETURN shows a door is open
- **colour** broke 8: one red cup in the example run (colour); red cup swapped for a green one (number); red cup swapped for a green one (colour); red and green, then red vanishes (colour); hidden cup turns out red (colour); hidden cup listed before green (colour); red cup in L5, later in L4 (number); red cup in L5, later in L4 (colour)
- **all five** broke 19: q2 kitchen glimpse; q5 garage; garage, only a doorway; garage, car+doorway; laundry, only a lamp; sees nothing, new room type; L1 north: locked, open, open, locked; same door asked from L4 is locked now; changes three times; locked from the far side after crossing; RETURN shows a door is open; one red cup in the example run (colour); red cup swapped for a green one (number); red cup swapped for a green one (colour); red and green, then red vanishes (colour); hidden cup turns out red (colour); hidden cup listed before green (colour); red cup in L5, later in L4 (number); red cup in L5, later in L4 (colour)

# Results

Made by `python tests/metrics.py`. Each number is checks passed out of checks run.

## Full version

| metric | kit | own |
|---|---|---|
| finds the right experience | 5/5 | 9/10 |
| returns nothing when it should | 1/1 | 4/6 |
| doors | 2/2 | 4/4 |
| conflicts | 1/1 | 2/2 |
| route and failures | 3/3 | 1/1 |
| lessons | 2/2 | - |
| objects: right number and status | 1/1 | 4/4 |
| objects: right colour | 1/1 | 4/4 |
| **total** | **16/16** | **28/31** |

Failing: garage, car+sofa; balcony, different mission; living room, cup+saucer

## Ablations

| turned off | kit | own | total | finds the right experience | returns nothing when it should | doors | conflicts | route and failures | lessons | objects: right number and status | objects: right colour |
|---|---|---|---|---|---|---|---|---|---|---|---|
| nothing (full version) | 16/16 | 28/31 | 44/47 | 14/15 | 5/7 | 6/6 | 3/3 | 4/4 | 2/2 | 5/5 | 5/5 |
| cut-off | 15/16 | 24/31 | 39/47 | 14/15 | 0/7 | 6/6 | 3/3 | 4/4 | 2/2 | 5/5 | 5/5 |
| glimpses | 16/16 | 27/31 | 43/47 | 13/15 | 5/7 | 6/6 | 3/3 | 4/4 | 2/2 | 5/5 | 5/5 |
| ignoring doorways | 15/16 | 26/31 | 41/47 | 14/15 | 3/7 | 6/6 | 2/3 | 4/4 | 2/2 | 5/5 | 5/5 |
| shared doors | 14/16 | 25/31 | 39/47 | 14/15 | 5/7 | 1/6 | 3/3 | 4/4 | 2/2 | 5/5 | 5/5 |
| colour | 15/16 | 23/31 | 38/47 | 14/15 | 5/7 | 6/6 | 3/3 | 4/4 | 2/2 | 4/5 | 0/5 |
| all five | 10/16 | 16/31 | 26/47 | 13/15 | 0/7 | 1/6 | 2/3 | 4/4 | 2/2 | 4/5 | 0/5 |

## What changed

- **cut-off** broke 5: q5 garage; garage, only a doorway; garage, car+doorway; laundry, only a lamp; sees nothing, new room type
- **glimpses** broke 1: porch, kitchen glimpsed
- **ignoring doorways** broke 3: garage, only a doorway; garage, car+doorway; q3: north worked before, locked now
- **shared doors** broke 5: L1 north: locked, open, open, locked; same door asked from L4 is locked now; changes three times; locked from the far side after crossing; RETURN shows a door is open
- **colour** broke 6: one red cup in the example run (colour); red cup swapped for a green one (number); red cup swapped for a green one (colour); red and green, then red vanishes (colour); hidden cup turns out red (colour); hidden cup listed before green (colour)
- **all five** broke 18: q2 kitchen glimpse; q5 garage; garage, only a doorway; garage, car+doorway; laundry, only a lamp; sees nothing, new room type; L1 north: locked, open, open, locked; same door asked from L4 is locked now; changes three times; locked from the far side after crossing; RETURN shows a door is open; q3: north worked before, locked now; one red cup in the example run (colour); red cup swapped for a green one (number); red cup swapped for a green one (colour); red and green, then red vanishes (colour); hidden cup turns out red (colour); hidden cup listed before green (colour)

# AI use

| agent and model | what I used it for | which files / parts |
|---|---|---|
| Claude Code (desktop app), Claude Opus 5.6 | Writing the code and tests, running comparisons, drafting the decision and failure logs | `round1/track1_memory/starter/memory.py`, `tests/`, `DECISIONS.md`, `FAILURES.md` |

How you split the work before handing it to the agent:

TODO (Gatik)

One thing the agent got wrong, and how you caught it:

When a room had a green cup and a red cup, and the next look showed a half-hidden cup before the green one,
the agent's code matched the hidden cup to the green one and invented a second green cup. A test the agent
wrote caught it, not me: `test_same_when_the_green_cup_was_listed_first`. The fix was to match cups with a
known colour first. See failure 4 in `FAILURES.md`.

One part you wrote or rewrote fully yourself, and why:

`_doubt_other_rooms()` in `memory.py`. I found that a red cup seen in L5 and later in L4 was believed to be
definitely in both. I wrote the function to lower the confidence of the older sighting but keep it, because
there could be two red cups. I limited it to cups, mugs and saucers so that a plant in two rooms isn't doubted.
The agent pasted it in and tested it.

If you used a mock instead of a real model (Decision track), say which behaviour you tested without one:

Not applicable. This is the Memory track and it uses no model.

## Changes I made after checking the agent's work

| change | what happened to it |
|---|---|
| Lessons: put `exp_022` back, removed "counter" as a kitchen sign, and used 0.7 x 7/9 for the confidence | The agent had bent my evidence rule to get a result. It made the edits I asked for. |
| Retrieval: a note sharing two or more objects takes the last place | From my bug report. The agent tested it, put it in, and limited it to two or more results. |
| Conflicts: compare doors only between rooms of the same type | From my bug report. The agent tested it and put it in unchanged. |
| Moved cup: doubt the older sighting of a cup seen in another room | From my bug report, where it was untested. The agent tested it and put it in unchanged. |

I wrote the bug report myself, including the code for the three fixes in it.

# AI use

| agent and model | what I used it for | which files / parts |
|---|---|---|
| Claude Code (desktop app), Claude Opus 5.6 | Writing the code and tests, running comparisons, drafting the decision and failure logs | `round1/track1_memory/starter/memory.py`, `tests/`, `DECISIONS.md`, `FAILURES.md` |

How you split the work before handing it to the agent:

One piece at a time: retrieval, then this run's memory, then doors and conflicts, then lessons, then testing. At
each step I made the design decision and the agent wrote the code. I came up with test situations of my own, and
the agent wrote the rest of the tests. I corrected it when it was overfitting, and ran its code myself when I
thought it had made a mistake. The code for three bug fixes is mine.

One thing the agent got wrong, and how you caught it:

It overfitted a lesson. My evidence rule left "a fridge or stove means a kitchen" short of evidence, so the agent
added "counter" as a kitchen sign to make it pass. I saw in my code check that this bent the rule to get the result
we wanted, and had it removed. The agent had also misread my rule and left out `exp_022`. With that back, the
lesson passes fairly. See decision 7 in `DECISIONS.md`.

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
| Overclaim: `metrics.py` said every expected answer was written before running | I noticed that the write-up said something different. The write-up was right, so the agent corrected `metrics.py` and made the write-up clearer. |
| Lessons: make them reach `get_context()` | I found that nothing returned them. The agent confirmed it and I had it fixed. |
| Simulator: old notes are never retrieved | I worked out that the score can't pass 0.30. The agent confirmed it, and I chose to document it instead of fixing it. |

I wrote the bug report myself, including the code for the three fixes in it.

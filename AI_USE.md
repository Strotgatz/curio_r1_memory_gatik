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

TODO (Gatik)

If you used a mock instead of a real model (Decision track), say which behaviour you tested without one:

Not applicable. This is the Memory track and it uses no model.

# Development log

The entries for 27 and 28 December were written on 29 December, from memory.

## 2026-12-27
- Did: read the task and got the files. I started a bit late because I saw the email late. Chose the Memory
  track, because the other two looked too complex for me.
- Next: think about how to test it.

## 2026-12-28
- Did: ran the kit in Google Colab, using a copy in Google Drive, to see what happened. Thought of a few
  tests to try.
- Next: set up the project on my own computer and start building.

## 2026-12-29
- Did:
  - Moved from Colab to my own computer: installed Python and Git, made the repository and committed the untouched kit.
  - Built the whole track with an AI agent (Claude Code). I made the design decisions and it wrote most of the
    code: retrieval, this-run memory, doors and conflicts, then lessons.
  - Came up with test situations for the agent to run, including a living room with a cup and a saucer, seeing
    nothing at all, a new mission, and a closet that has a cup.
  - Checked the code. I had the agent undo a kitchen cue that bent my evidence rule, then wrote a bug report
    with code for three fixes.
  - Found that `metrics.py` and the write-up disagreed about when the checks were written. The agent had
    overclaimed in `metrics.py`, so I had it corrected.
  - Found that lessons never reached `get_context()` (fixed) and that raw simulator observations never retrieve an
    old note (documented, not fixed).
  - Ran five ablations and drafted the write-up with the agent.
- Broke / got stuck on:
  - Git wasn't recognised in the terminal until I refreshed its path.
  - Extra objects in a room hid good matches, and doorways brought back junk.
  - The living room test failed because room type counted too much. My fix is in.
  - A red cup seen in two rooms was believed to be definitely in both. My fix is in.
- Next: README, setup notes, screen recording, chat logs, and a test from a fresh clone.

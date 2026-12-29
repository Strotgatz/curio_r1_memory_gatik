# Curio Round 1: Memory

Track 1, by Gatik. A memory for a robot exploring a simulated house. It recalls useful examples from earlier
houses, remembers what happened in this run, and shows both when they disagree. It uses plain Python and no model.

**Screen recording:** [watch on Google Drive](https://drive.google.com/file/d/1KlpWh7lUVUgqXxwfk975NtLk2YK7NfkE/view?usp=sharing)

## Run it

Needs Python 3.10 or newer. Built and tested with Python 3.12.10 on Windows 11.

```bash
git clone https://github.com/Strotgatz/curio_r1_memory_gatik
cd curio_r1_memory_gatik
python -m pip install -r requirements.txt
python smoke_test.py
```

**Demos**, run from the track folder. This rewrites `outputs/demo_*.json`:

```bash
cd round1/track1_memory
python starter/run_demos.py
cd ../..
```

**Tests and numbers**, run from the repository root:

```bash
python -m unittest discover tests
python tests/metrics.py
python tests/compare_retrieval.py
python tests/simulator_check.py
```

`metrics.py` prints every number in the write-up, including the ablations, and saves them to `tests/results.md`.
`compare_retrieval.py` compares four ways of scoring a match. `simulator_check.py` feeds raw simulator observations
to memory and counts what comes back.

## Where things are

| path | what it is |
|---|---|
| `round1/track1_memory/starter/memory.py` | The memory. All of our code for the track is here. |
| `round1/track1_memory/outputs/` | Output of the 8 required demos |
| `tests/` | Our own scenarios and the scripts that compute the numbers |
| `writeup.md` | Design, results, ablation, failures and what we would try next |
| `DECISIONS.md` | Each design decision, with the alternatives we rejected |
| `FAILURES.md` | Eight failures: the input, what went wrong, why, and whether it is fixed |
| `DEVLOG.md` | Dated log |
| `AI_USE.md`, `agent/` | How the AI agent was used, its setup and the chat logs |
| `docs/KIT_README.md` | The kit's original README |

The rest is the kit, unchanged.

## Interface changes

Nothing was renamed or removed. These fields were added:

- `get_start_information()` also returns `segments`: each successful move with its direction and source step.
- `get_context()` also returns `lessons`: lasting lessons whose cue is in sight, and where each one applies.
- `Belief` has two more fields: `about` (what the fact is about) and `history` (every attempt at a door).

`get_context()` still returns the four agreed lists. `prior`, `current_run` and `conflicts` hold dictionaries, and
`unknowns` holds sentences.

## What remains incomplete

All 8 demos work. Known limits:

- 2 of our own 36 checks fail. A past scene with only one object matches too easily, so a sofa in a garage
  brings back living room memories.
- Room types must match exactly, so `corridor` and `hallway` count as different.
- Raw simulator observations never retrieve an old note. They include neither a room type nor the mission, so
  the highest possible score is 0.30, below the 0.35 cut-off. Conflicts are not reported there either. This run's
  memory and lessons still work.
- `consolidate()` checks two cues written by hand. It doesn't discover new ones.

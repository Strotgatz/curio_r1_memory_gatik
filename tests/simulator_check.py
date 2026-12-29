"""Feeds raw simulator observations to memory and counts what comes back. Run from the repo root:

    python tests/simulator_check.py

The robot wanders at random for 40 actions in the practice house, 5 times with fixed seeds.
"""
import random
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "round1" / "track1_memory" / "starter")]
from curio_env import CurioEnv, FakeVision  # noqa: E402
from memory import Memory, _as_situation  # noqa: E402


def main():
    total = old_notes = conflicts = lessons = 0
    best = 0.0
    with tempfile.TemporaryDirectory() as folder:
        for seed in range(5):
            env = CurioEnv(ROOT / "layouts" / "practice.json", run_dir=f"{folder}/{seed}", seed=seed)
            vision = FakeVision(env, noise="clean", seed=seed)
            chance = random.Random(seed)
            mem = Memory(ROOT / "round1" / "track1_memory" / "prior_experiences.json")
            obs = env.reset()
            for turn in range(40):
                seen = vision.detect(obs["image"])
                observation = {**obs, "detections": seen}
                context = mem.get_context(observation)
                total += 1
                old_notes += bool(context["prior"])
                conflicts += bool(context["conflicts"])
                lessons += bool(context.get("lessons"))
                best = max([best] + [mem._score(_as_situation(observation), e["situation"]) for e in mem.prior])
                action = {"action": "EXPLORE"} if turn % 2 == 0 else {
                    "action": "MOVE_TO_ADJACENT_LOCATION", "direction": chance.choice(obs["exits"])["direction"]}
                new = env.step(action)
                mem.add_event({"step": new["step"], "location_id": obs["location_id"], "observed": seen,
                               "action": action, "outcome": new["last_outcome"], "arrived_at": new["location_id"]})
                obs = new
            env.close()
    print(f"observations: {total}\nbest retrieval score: {best}\nreturned an old note: {old_notes}"
          f"\nreported a conflict: {conflicts}\nreturned a lesson: {lessons}")


if __name__ == "__main__":
    main()

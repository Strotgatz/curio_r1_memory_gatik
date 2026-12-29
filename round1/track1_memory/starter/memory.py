"""Track 1 starter. Loading, storage and the interface are done. The thinking is yours.

Replace every `raise NotImplementedError`. You may change anything, as long as the three
Round 2 functions (add_event, get_context, get_start_information) keep their inputs and outputs.
"""
import json
import re
from dataclasses import dataclass, field, asdict
from pathlib import Path

# Retrieval settings. The reasons are in DECISIONS.md, decisions 1 to 4.
W_ROOM, W_OBJECTS, W_MISSION = 0.5, 0.3, 0.2
CUTOFF = 0.35
FILLER_WORDS = {"to", "the", "a", "do", "not", "next"}
IGNORED_OBJECTS = {"doorway"}   # nearly every room has one, so it says nothing about the room


def _overlap(a, b):
    """Shared items divided by all items: 0 = nothing in common, 1 = identical."""
    return len(a & b) / len(a | b) if a | b else 0.0


def _coverage(now, past):
    """Share of the past scene that is here now. Extra objects here don't lower it."""
    return len(now & past) / len(past) if past else 0.0


def _objects(situation):
    """Objects in this room plus objects glimpsed through doorways, counted equally."""
    found = set(situation.get("visible", []))
    for seen_through_door in situation.get("glimpses", {}).values():
        found |= set(seen_through_door)
    return found - IGNORED_OBJECTS


def _mission_words(situation):
    return set(re.findall(r"[a-z]+", situation.get("mission", "").lower())) - FILLER_WORDS


@dataclass
class Belief:
    """One remembered fact, with where it came from (provenance)."""
    fact: str                      # e.g. "door N of L1 is locked"
    location: str | None           # e.g. "L1"
    source: str                    # step number ("step:9") or experience id ("exp_001")
    observed_at: int | str         # step number, or a date for prior experiences
    confidence: float              # 0 to 1
    status: str = "known"          # known | unknown | inferred | contradicted
    kind: str = "observed"         # observed | inferred
    persistence: str = "temporary" # persistent (e.g. "kitchens have fridges") | temporary (e.g. "door locked now")
    supporting: list = field(default_factory=list)   # sources that agree
    counterexamples: list = field(default_factory=list)


class Memory:
    def __init__(self, prior_path):
        self.prior = json.loads(Path(prior_path).read_text())
        self.events = []      # current-run events, in order
        self.beliefs = []     # Belief objects, built from events and consolidation

    # ------------------------------------------------------------ prior layer
    def retrieve(self, situation, k=3):
        """Return up to k relevant prior experiences as [(experience, score), ...].
        Return [] when nothing is relevant (test q5_unknown)."""
        scored = [(exp, self._score(situation, exp["situation"])) for exp in self.prior]
        relevant = [pair for pair in scored if pair[1] >= CUTOFF]
        # Best score first. On a tie, the most recently seen first (ISO dates sort as text).
        relevant.sort(key=lambda pair: (pair[1], pair[0]["last_seen"]), reverse=True)
        return relevant[:k]

    def _score(self, now, past):
        """Weighted similarity between two situations, from 0 to 1."""
        room = 1.0 if now.get("location_type") == past["location_type"] else 0.0
        objects = _coverage(_objects(now), _objects(past))
        mission = _overlap(_mission_words(now), _mission_words(past))
        total = W_ROOM * room + W_OBJECTS * objects + W_MISSION * mission
        return round(total, 3)   # rounding stops tiny float errors from breaking ties

    # ------------------------------------------------------- current-run layer
    def add_event(self, event):
        self.events.append(event)
        self._update_beliefs(event)

    def _update_beliefs(self, event):
        """TODO: turn an event into Beliefs with provenance. Mark older beliefs it contradicts.
        Left empty so the starter runs. Fill it in."""
        pass

    def visited(self):
        raise NotImplementedError

    def last_seen_at(self, location_id):
        raise NotImplementedError

    def failed_actions(self):
        raise NotImplementedError

    def get_start_information(self):
        """-> {"start": "L0", "route": ["L0", "L1", ...]}"""
        raise NotImplementedError

    # ------------------------------------------------------------- both layers
    def get_context(self, current_observation):
        """-> {"prior": [...], "current_run": [...], "conflicts": [...], "unknowns": [...]}
        unknowns: what memory has no evidence about (a curiosity signal)."""
        raise NotImplementedError

    def consolidate(self, min_support=3):
        """Turn repeated observations into a cautious lesson (a persistent Belief).
        Keep the supporting sources. A counterexample lowers confidence, it doesn't delete."""
        raise NotImplementedError

    def save(self, path):
        Path(path).write_text(json.dumps({"events": self.events,
                                          "beliefs": [asdict(b) for b in self.beliefs]}, indent=2))


def load_events(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]

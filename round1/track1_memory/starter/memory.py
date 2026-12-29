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

# How sure one sighting makes us. The reasons are in DECISIONS.md, decision 5.
SEEN_CLEARLY, SEEN_PARTLY, GLIMPSED = 0.9, 0.6, 0.6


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
    about: dict = field(default_factory=dict)        # added: what the fact is about, for lookups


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
        """Turn one event into beliefs about this run, each with its source step."""
        room, step = event["location_id"], event["step"]
        if "observed" in event:      # no "observed" field means we didn't look, not that it's empty
            seen_now = []
            # Match objects with a known colour first, so a half-hidden one can't take their belief.
            for thing in sorted(event["observed"], key=lambda t: "color" not in t.get("attributes", {})):
                sure = SEEN_PARTLY if thing.get("partially_visible") else SEEN_CLEARLY
                seen_now.append(self._remember_object(thing, room, step, sure, seen_now))
            self._doubt_missing_objects(room, step, seen_now)
        for direction, labels in event["outcome"].get("glimpses", {}).items():
            for label in labels:
                self._remember_glimpse(label, direction, room, step)

    def _remember_object(self, thing, room, step, confidence, seen_now):
        """Update the belief about this object, or start a new one. Returns the belief."""
        label, color = thing["label"], thing.get("attributes", {}).get("color")
        matches = [b for b in self._beliefs_about("object", room)
                   if b.about["label"] == label
                   and (color is None or b.about["color"] in (None, color))
                   and not any(b is other for other in seen_now)]
        if matches:
            belief = matches[0]
            belief.about["color"] = belief.about["color"] or color
            self._see_again(belief, step, confidence)
        else:
            belief = self._new_belief({"type": "object", "label": label, "color": color},
                                      room, step, confidence)
        name = f"{belief.about['color']} {label}" if belief.about["color"] else label
        belief.fact = f"{name} is in {room}"
        return belief

    def _doubt_missing_objects(self, room, step, seen_now):
        """We are in the room but don't see something we saw here before.
        It may have moved, be hidden, or have been missed, so doubt it instead of deleting it."""
        for belief in self._beliefs_about("object", room):
            if not any(belief is other for other in seen_now):
                belief.status = "unknown"
                belief.confidence = round(belief.confidence / 2, 3)
                belief.counterexamples.append(f"step:{step}")

    def _remember_glimpse(self, label, direction, room, step):
        for belief in self._beliefs_about("glimpse", room):
            if belief.about["label"] == label and belief.about["direction"] == direction:
                self._see_again(belief, step, GLIMPSED)
                return
        belief = self._new_belief({"type": "glimpse", "label": label, "direction": direction},
                                  room, step, GLIMPSED)
        belief.fact = f"{label} seen through the {direction} doorway of {room}"

    def _beliefs_about(self, kind_of_thing, room):
        return [b for b in self.beliefs
                if b.about.get("type") == kind_of_thing and b.location == room]

    def _new_belief(self, about, room, step, confidence):
        belief = Belief(fact="", location=room, source=f"step:{step}", observed_at=step,
                        confidence=confidence, supporting=[f"step:{step}"], about=about)
        self.beliefs.append(belief)
        return belief

    def _see_again(self, belief, step, confidence):
        """Point the belief at the latest sighting. Older sightings stay in supporting."""
        belief.source, belief.observed_at = f"step:{step}", step
        belief.confidence, belief.status = confidence, "known"
        belief.supporting.append(f"step:{step}")

    def visited(self):
        """Rooms we have been in, in the order we first entered them."""
        rooms = []
        for event in self.events:
            rooms += [event["location_id"], event.get("arrived_at", event["location_id"])]
        return list(dict.fromkeys(rooms))     # removes repeats, keeps the order

    def last_seen_at(self, location_id):
        """The latest observation made in a room, or None if we have never looked there."""
        for event in reversed(self.events):
            if event["location_id"] == location_id and "observed" in event:
                return {"location_id": location_id, "source": f"step:{event['step']}",
                        "step": event["step"], "observed": event["observed"]}
        return None

    def failed_actions(self):
        """Every action that didn't work: where, when, what and why."""
        return [{"step": e["step"], "source": f"step:{e['step']}", "location_id": e["location_id"],
                 **e["action"], "reason": e["outcome"].get("reason", "not given")}
                for e in self.events if e["outcome"]["status"] != "success"]

    def get_start_information(self):
        """-> {"start": "L0", "route": ["L0", "L1", ...], "segments": [...]}
        segments is an added field: each successful transition with its source step."""
        if not self.events:
            return {"start": None, "route": [], "segments": []}
        start, segments = self.events[0]["location_id"], []
        for event in self.events:
            if event["outcome"]["status"] != "success":
                continue
            # RETURN crosses several rooms in one action and lists them in outcome["route"].
            rooms = event["outcome"].get("route") or [event["location_id"],
                                                      event.get("arrived_at", event["location_id"])]
            for here, there in zip(rooms, rooms[1:]):
                if here != there:
                    segments.append({"from": here, "to": there, "source": f"step:{event['step']}",
                                     "direction": event["action"].get("direction")})
        return {"start": start, "route": [start] + [s["to"] for s in segments], "segments": segments}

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

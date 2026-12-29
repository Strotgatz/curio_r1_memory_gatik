"""Track 1, Memory: recalls earlier experiences and remembers what happened in this run.

Built on the kit's starter. The reasons behind each part are in DECISIONS.md.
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
SEEN_CLEARLY, SEEN_PARTLY, GLIMPSED = 0.9, 0.5, 0.6
MOVABLE = {"cup", "mug", "saucer"}      # small things that could be carried to another room
OPPOSITE = {"N": "S", "S": "N", "E": "W", "W": "E"}

# Lessons consolidate() looks for. The reasons are in DECISIONS.md, decision 7.
# cue: every group needs at least one of its objects in view.
# read_by_hand: experiences whose text describes the cue although "visible" doesn't list it.
LESSONS = [
    {"room": "kitchen", "fact": "a room with a fridge, stove or sink is usually a kitchen",
     "cue": [{"fridge", "stove", "sink"}], "read_by_hand": set()},
    {"room": "dining_room", "fact": "a cup next to a saucer usually means a dining room",
     "cue": [{"cup", "mug"}, {"saucer"}], "read_by_hand": {"exp_008", "exp_013"}},
]
MIN_EXPERIENCES = 2
LESSON_CONFIDENCE = 0.7      # the most a lesson can have; counterexamples lower it
PASSAGES = {"hallway", "corridor"}      # objects listed here were seen through a doorway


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


def _as_situation(observation):
    """Turn an observation into the shape retrieve() compares. Accepts the kit's test situations
    (visible, glimpses) and simulator observations (detections, last_outcome.glimpses)."""
    return {"location_type": observation.get("location_type"),
            "visible": observation.get("visible") or [d["label"] for d in observation.get("detections", [])],
            "glimpses": observation.get("glimpses")
                        or (observation.get("last_outcome") or {}).get("glimpses", {}),
            "mission": observation.get("mission", "")}


def _has_cue(objects, rule):
    return all(objects & group for group in rule["cue"])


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
    history: list = field(default_factory=list)      # added: every observation of a door, in order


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
        top = relevant[:k]
        # Room type counts most, so it can crowd out a note whose objects match well.
        # Give the last place to the best note outside the top k that shares 2 or more objects.
        # With k below 2 the last place is also the first, so the best match stays.
        for pair in relevant[k:] if k >= 2 else []:
            if len(_objects(situation) & _objects(pair[0]["situation"])) >= 2:
                return top[:-1] + [pair]
        return top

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
        self._update_doors(event)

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
        self._doubt_other_rooms(belief, step)
        return belief

    def _doubt_other_rooms(self, seen, step):
        """The same kind of cup is now in another room. It may have moved, or there may be two,
        so doubt the older sighting instead of deleting it."""
        label, color = seen.about["label"], seen.about["color"]
        if label not in MOVABLE or color is None:
            return
        for old in self.beliefs:
            if (old.about.get("type") == "object" and old.location != seen.location
                    and old.about["label"] == label and old.about["color"] == color
                    and old.status == "known"):
                old.status = "unknown"
                old.confidence = round(old.confidence / 2, 3)
                old.counterexamples.append(f"step:{step}")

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

    # Doors. One belief per door, shared by the rooms on both sides (DECISIONS.md, decision 6).
    def _update_doors(self, event):
        """Only trying a door tells us its state: getting through means open, door_locked means locked."""
        action, outcome = event["action"], event["outcome"]
        room, step, direction = event["location_id"], event["step"], action.get("direction")
        if outcome["status"] == "success" and "route" in outcome:            # RETURN: several doors
            for here, there in zip(outcome["route"], outcome["route"][1:]):
                door = self._door_between(here, there)
                if door:
                    self._record_door(door, step, "open", here, self._side(door, here))
        elif action["action"] != "MOVE_TO_ADJACENT_LOCATION":
            return
        elif outcome["status"] == "success":
            door = self._get_door(room, direction, event["arrived_at"])
            self._record_door(door, step, "open", room, direction)
        elif outcome.get("reason") == "door_locked":
            self._record_door(self._get_door(room, direction), step, "locked", room, direction)

    def _doors(self):
        return [b for b in self.beliefs if b.about.get("type") == "door"]

    def door_at(self, room, direction):
        """The belief about the door on this side of this room, or None if we never tried it."""
        for door in self._doors():
            if door.about["sides"].get(room) == direction:
                return door
        return None

    def _door_between(self, here, there):
        for door in self._doors():
            if here in door.about["sides"] and there in door.about["sides"]:
                return door
        return None

    def _side(self, door, room):
        return door.about["sides"][room]

    def _get_door(self, room, direction, beyond=None):
        """Find or start the belief for a door. Crossing it reveals the room on the other side."""
        door = self.door_at(room, direction)
        other = self.door_at(beyond, OPPOSITE[direction]) if beyond else None
        if door is None and other is None:
            door = Belief(fact="", location=room, source="", observed_at=0, confidence=0.0,
                          about={"type": "door", "sides": {}})
            self.beliefs.append(door)
        elif door is None:
            door = other
        elif other is not None and other is not door:    # tried from both sides before crossing
            door.history = sorted(door.history + other.history, key=lambda h: h["step"])
            self.beliefs = [b for b in self.beliefs if b is not other]
        door.about["sides"][room] = direction
        if beyond:
            door.about["sides"][beyond] = OPPOSITE[direction]
        return door

    def _record_door(self, door, step, state, room, direction):
        """Add an observation. The newest one sets the current state; the old ones stay in history."""
        door.history.append({"step": step, "source": f"step:{step}", "state": state,
                             "tried_from": room, "direction": direction})
        door.about["state"] = state
        door.source, door.observed_at, door.confidence = f"step:{step}", step, SEEN_CLEARLY
        door.supporting = [h["source"] for h in door.history if h["state"] == state]
        door.counterexamples = [h["source"] for h in door.history if h["state"] != state]
        (first, side), *others = door.about["sides"].items()
        door.fact = f"door {side} of {first} is {state}"
        if others:
            door.fact += f" (same door as {others[0][1]} of {others[0][0]})"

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
        """-> {"prior": [...], "current_run": [...], "conflicts": [...], "unknowns": [...], "lessons": [...]}
        unknowns: what memory has no evidence about (a curiosity signal).
        lessons is an added field: lasting lessons whose cue we can see from here."""
        room = current_observation["location_id"]
        situation = _as_situation(current_observation)
        prior = [{"id": exp["id"], "source": exp["id"], "score": score, "environment": exp["environment"],
                  "action": exp["action"], "outcome": exp["outcome"], "lesson": exp["lesson"],
                  "last_seen": exp["last_seen"], "tags": exp["tags"],
                  "location_type": exp["situation"]["location_type"]}
                 for exp, score in self.retrieve(situation)]
        here = [b for b in self.beliefs if b.location == room or room in b.about.get("sides", {})]
        return {"prior": prior, "current_run": [asdict(b) for b in here],
                "conflicts": self._conflicts(prior, room, situation),
                "unknowns": self._unknowns(prior, here, room, current_observation),
                "lessons": self._lessons_here(room, situation)}

    def _lessons_here(self, room, situation):
        """Lessons whose cue is in this room, or was glimpsed through one of its doorways."""
        places = {"this room": set(situation["visible"])}
        for direction, labels in situation["glimpses"].items():
            places.setdefault(f"through exit {direction}", set()).update(labels)
        for belief in self._beliefs_about("glimpse", room):      # glimpses from earlier steps
            places.setdefault(f"through exit {belief.about['direction']}", set()).add(belief.about["label"])
        rules = {rule["room"]: rule for rule in LESSONS}
        # Each place is checked separately: a cup here and a saucer next door are not side by side.
        return [{**asdict(lesson), "applies_to": place}
                for lesson in self.consolidate() for place, objects in places.items()
                if _has_cue(objects, rules[lesson.about["room"]])]

    def _conflicts(self, prior, room, situation):
        """Old experiences that disagree with this run. Both sides are returned with their sources."""
        conflicts = []
        for old in prior:
            # 1. The old move worked but the door is locked now, or the other way round.
            door = self.door_at(room, old["action"].get("direction"))
            same_room_type = old["location_type"] == situation["location_type"]
            if same_room_type and door and (old["outcome"] == "success") != (door.about["state"] == "open"):
                conflicts.append({
                    "about": f"door {old['action']['direction']} of {room}", "prior": old,
                    "current": {"fact": door.fact, "source": door.source, "history": door.history},
                    "explanation": f"{old['id']} went {old['action']['direction']} in {old['environment']}: "
                                   f"{old['outcome']}. In this run, at {door.source}, the door here was "
                                   f"{door.about['state']}. Trust this run for this door."})
            # 2. The old note calls this kind of room a dead end, but what we want is in view.
            wanted = _mission_words(situation) & _objects(situation)
            if "dead_end" in old["tags"] and old["location_type"] == situation["location_type"] and wanted:
                conflicts.append({
                    "about": f"{', '.join(sorted(wanted))} in {room}", "prior": old,
                    "current": {"fact": f"{', '.join(sorted(wanted))} in view in {room}",
                                "source": "current observation"},
                    "explanation": f"{old['id']} calls this kind of room a dead end, but "
                                   f"{', '.join(sorted(wanted))} is in view now. Trust what is in view."})
        return conflicts

    def _unknowns(self, prior, here, room, observation):
        unknowns = []
        exits = {e["direction"] if isinstance(e, dict) else e for e in observation.get("exits", [])}
        for event in self.events:      # EXPLORE lists every doorway of the room it was used in
            if event["location_id"] == room:
                exits |= set(event["outcome"].get("glimpses", {}))
        for direction in sorted(exits):
            if self.door_at(room, direction) is None:
                unknowns.append(f"exit {direction} of {room}: seen but not tried, so it may be locked")
        if not exits:
            unknowns.append(f"which exits {room} has: we have no list, only the doors we tried")
        unknowns += [f"where the object is now: '{b.fact}' was last true at {b.source}, "
                     f"doubted at {b.counterexamples[-1]}" for b in here if b.status == "unknown"]
        if not prior:
            unknowns.append("no earlier experience is relevant enough here")
        return unknowns

    def consolidate(self, min_support=3):
        """Turn repeated observations into a cautious lesson (a persistent Belief).
        Keep the supporting sources. A counterexample lowers confidence, it doesn't delete.
        min_support counts sightings, which must also come from MIN_EXPERIENCES experiences."""
        self.beliefs = [b for b in self.beliefs if b.about.get("type") != "lesson"]   # rebuild
        lessons = []
        for rule in LESSONS:
            support, against, not_counted = [], [], []
            for exp in self.prior:
                if not self._shows_cue(exp, rule):
                    continue
                room = self._room_with_cue(exp)
                if room is None:
                    not_counted.append(exp["id"])
                elif room == rule["room"]:
                    support.append(exp)
                else:
                    against.append(exp)
            # A room glimpsed in this run counts neither for nor against: nobody has confirmed what it is.
            not_counted += [f"step:{e['step']}" for e in self.events
                            if any(_has_cue(set(labels), rule)
                                   for labels in e["outcome"].get("glimpses", {}).values())]
            sightings = sum(exp["times_observed"] for exp in support)
            if sightings < min_support or len(support) < MIN_EXPERIENCES:
                continue
            opposing = sum(exp["times_observed"] for exp in against)
            confidence = round(LESSON_CONFIDENCE * sightings / (sightings + opposing), 2)
            lessons.append(Belief(
                fact=rule["fact"], location=None, source=", ".join(exp["id"] for exp in support),
                observed_at=max(exp["last_seen"] for exp in support), confidence=confidence,
                status="inferred", kind="inferred", persistence="persistent",
                supporting=[exp["id"] for exp in support],
                counterexamples=[exp["id"] for exp in against],
                about={"type": "lesson", "room": rule["room"], "sightings": sightings,
                       "not_counted": not_counted,
                       "explanation": f"{sightings} sightings in {len(support)} experiences agree, {opposing} "
                                      f"disagree: {LESSON_CONFIDENCE} x {sightings}/{sightings + opposing}"
                                      f" = {confidence}"}))
        self.beliefs += lessons
        return lessons

    def _shows_cue(self, exp, rule):
        return exp["id"] in rule["read_by_hand"] or _has_cue(set(exp["situation"]["visible"]), rule)

    def _room_with_cue(self, exp):
        """The type of room the objects were in, or None if the record doesn't say."""
        room = exp["situation"]["location_type"]
        if room not in PASSAGES:
            return room
        for tag in exp["tags"]:      # e.g. exp_002 and exp_022 are tagged "kitchen", the room seen
            if any(tag == rule["room"] for rule in LESSONS):
                return tag
        return None

    def save(self, path):
        Path(path).write_text(json.dumps({"events": self.events,
                                          "beliefs": [asdict(b) for b in self.beliefs]}, indent=2))


def load_events(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]

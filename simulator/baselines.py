"""Simple allocation rules, only for comparing with our method (PC only, not for the ESP32).

All of them have the same two operations as the other algorithms (update_state, allocate),
so the simulation uses them in exactly the same way.
"""
import random

from allocation import Allocator, DEFAULT_DOOR_DWELL_S, LowestAddedTime, NearestElevator


class RoundRobin(Allocator):
    """Takes the elevators in turn, whatever they are doing."""

    def __init__(self, config, door_dwell_s=DEFAULT_DOOR_DWELL_S):
        Allocator.__init__(self, config, door_dwell_s)
        self._turn = 0

    def _choose(self, request, candidates):
        chosen = candidates[self._turn % len(candidates)]
        self._turn += 1
        return chosen


class LeastLoaded(Allocator):
    """The elevator with the fewest passengers assigned (waiting and inside)."""

    def _choose(self, request, candidates):
        best = candidates[0]
        for m in candidates:   # sorted by id, so a tie keeps the smaller id
            if len(m.waiting) + len(m.onboard) < len(best.waiting) + len(best.onboard):
                best = m
        return best


class RandomChoice(Allocator):
    """A random elevator (the same every run, because it uses the seed)."""

    def __init__(self, config, door_dwell_s=DEFAULT_DOOR_DWELL_S):
        Allocator.__init__(self, config, door_dwell_s)
        self._random = random.Random(config["seed"])

    def _choose(self, request, candidates):
        return self._random.choice(candidates)


# name -> allocator class
EXTRA = {
    "round_robin": RoundRobin,
    "least_loaded": LeastLoaded,
    "random": RandomChoice,
}
ALL = {
    "nearest": NearestElevator,
    "round_robin": EXTRA["round_robin"],
    "least_loaded": EXTRA["least_loaded"],
    "random": EXTRA["random"],
    "lowest": LowestAddedTime,
}

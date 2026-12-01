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


class ShabbatAllocator(Allocator):
    """For a "Shabbat elevator": the elevators ignore the requests and go up and down,
    stopping at every floor. The contract still needs an answer, so we name the elevator
    that will reach the passenger's floor first and later pass the destination.
    Use it with Simulation(..., sweep=True)."""

    def __init__(self, config, door_dwell_s=DEFAULT_DOOR_DWELL_S):
        Allocator.__init__(self, config, door_dwell_s)
        self._stops = {}

    def update_state(self, state):
        self._stops[state["elevator_id"]] = list(state["queue"])
        Allocator.update_state(self, state)

    def _choose(self, request, candidates):
        src, dst = request["src"], request["dst"]
        best, best_stops = candidates[0], None
        for m in candidates:
            stops = self._stops.get(m.id, [])
            for i, floor in enumerate(stops):
                if floor == src and dst in stops[i + 1:]:
                    arrival = i + 1 + stops[i + 1:].index(dst)   # stops until the passenger gets out
                    if best_stops is None or arrival < best_stops:
                        best, best_stops = m, arrival
                    break
        return best


# name -> (allocator class, does the building run in Shabbat mode)
EXTRA = {
    "round_robin": (RoundRobin, False),
    "least_loaded": (LeastLoaded, False),
    "random": (RandomChoice, False),
    "shabbat": (ShabbatAllocator, True),
}
ALL = {
    "nearest": (NearestElevator, False),
    "round_robin": EXTRA["round_robin"],
    "least_loaded": EXTRA["least_loaded"],
    "random": EXTRA["random"],
    "shabbat": EXTRA["shabbat"],
    "lowest": (LowestAddedTime, False),
}

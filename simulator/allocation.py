"""Allocation algorithms: which elevator serves each request.

All the allocation rules have the same two operations, so they can be swapped:
    update_state(state)  - an ElevatorState dict from the contract
    allocate(request)    - a Request dict from the contract; returns a Response dict

The algorithm only sees what the contract gives it, so it keeps its own model of
every elevator (direction, who is waiting, who is inside).
Written to also run on MicroPython (ESP32): no dataclasses, typing or file access.
"""
from motion import travel_time
from route_planner import IDLE, RoutePlanner, trip_direction

DEFAULT_DOOR_DWELL_S = 3.0   # same default as settings.DOOR_DWELL_S
# The algorithm is not told a passenger's weight before they board, so it assumes this one
DEFAULT_PASSENGER_KG = 75.0


def parse_floors(floors):
    """The contract allows a range {"min", "max"} or a list of floors."""
    if isinstance(floors, dict):
        return set(range(floors["min"], floors["max"] + 1))
    return set(floors)


class ElevatorModel:
    """What the algorithm believes about one elevator."""

    def __init__(self, config):
        self.id = config["id"]
        self.floors = parse_floors(config["floors"])
        self.max_speed = config["max_speed_floors_per_s"]
        self.acceleration = config["acceleration_floors_per_s2"]
        self.max_persons = config["max_persons"]
        self.max_weight_kg = config["max_weight_kg"]
        self.door_open_s = config["door_open_s"]
        self.door_close_s = config["door_close_s"]
        self.boarding_mean_s = config["boarding_time_s"]["mean"]

        self.time = 0.0
        self.floor = config["initial_floor"]
        self.direction = IDLE
        self.waiting = []    # (request_id, src, dst): assigned, not yet inside
        self.onboard = []    # (request_id, dst)
        self.load_kg = None  # the last reading of the weight sensor, if the elevator reports one

    def serves(self, src, dst):
        return src in self.floors and dst in self.floors


class Allocator:
    """Shared part: keeps the models. Subclasses decide in _choose."""

    def __init__(self, config, door_dwell_s=DEFAULT_DOOR_DWELL_S, passenger_kg=DEFAULT_PASSENGER_KG):
        self.door_dwell_s = door_dwell_s
        self.passenger_kg = passenger_kg
        elevators = config["building"]["elevators"]
        self.models = {e["id"]: ElevatorModel(e) for e in elevators}

    def update_state(self, state):
        """Corrects the model from a report. Reports older than the last one are ignored.

        The report has no direction and no passenger list, so we infer them:
        - a waiting passenger whose src left the queue got in (or was refused, see persons)
        - an inside passenger whose dst left the queue got out
        """
        model = self.models.get(state["elevator_id"])
        if model is None:
            raise ValueError("unknown elevator " + str(state["elevator_id"]))
        if state["time_s"] < model.time:
            return
        model.time = state["time_s"]
        model.floor = state["floor"]
        queue = state["queue"]

        still_waiting = []
        for p in model.waiting:
            if p[1] in queue:
                still_waiting.append(p)
            elif p[2] in queue:
                model.onboard.append((p[0], p[2]))
        model.waiting = still_waiting
        model.onboard = [p for p in model.onboard if p[1] in queue]

        # A passenger who was refused (elevator full) is not inside.
        persons = state.get("persons")
        if persons is not None and len(model.onboard) > persons:
            model.onboard = model.onboard[:persons]
        if state.get("load_kg") is not None:
            model.load_kg = state["load_kg"]

        # The direction depends only on this report, never on earlier ones, so a lost
        # report or a restarted device gives the same answer.
        if not queue:
            model.direction = IDLE
        elif queue[0] != model.floor:
            model.direction = trip_direction(model.floor, queue[0])
        elif len(queue) > 1:
            model.direction = trip_direction(model.floor, queue[1])   # at a stop: toward the next one
        else:
            model.direction = IDLE

    def allocate(self, request):
        src, dst = request["src"], request["dst"]
        if src == dst:
            raise ValueError("src and dst must be different")
        candidates = [self.models[i] for i in sorted(self.models)
                      if self.models[i].serves(src, dst)]
        if not candidates:
            raise ValueError("no elevator serves both floors")
        chosen = self._choose(request, candidates)
        chosen.waiting.append((request["request_id"], src, dst))
        return {"request_id": request["request_id"], "elevator_id": chosen.id}

    def _load_now(self, m):
        """The weight inside now: the sensor's reading, or a guess from the number of persons."""
        if m.load_kg is not None:
            return m.load_kg
        return len(m.onboard) * self.passenger_kg

    def _choose(self, request, candidates):
        raise NotImplementedError


class NearestElevator(Allocator):
    """Baseline: the elevator whose current floor is closest to src.

    Elevators that are expected to be full (as many assigned passengers as seats)
    are skipped, as the problem definition requires. If all are, we consider all.
    """

    def _choose(self, request, candidates):
        with_room = [m for m in candidates
                     if len(m.waiting) + len(m.onboard) < m.max_persons
                     and self._load_now(m) + self.passenger_kg * (len(m.waiting) + 1) <= m.max_weight_kg]
        candidates = with_room or candidates
        best = candidates[0]
        for m in candidates:   # candidates are sorted by id, so a tie keeps the smaller id
            if abs(m.floor - request["src"]) < abs(best.floor - request["src"]):
                best = m
        return best


class LowestAddedTime(Allocator):
    """Our method: cost = time of the new passenger + delay added to the others."""

    def _choose(self, request, candidates):
        new = (request["request_id"], request["src"], request["dst"])
        with_room = []
        all_options = []
        for m in candidates:
            cost, route_time, fits = self._cost(m, new)
            all_options.append((cost + route_time, m))   # if full: also wait for room
            if fits:
                with_room.append((cost, m))
        options = with_room or all_options
        best_cost, best = options[0]
        for cost, m in options:
            if cost < best_cost:
                best_cost, best = cost, m
        return best

    def _cost(self, m, new):
        before, _, _, _ = self._simulate(m, m.waiting, m.onboard)
        after, route_time, peak, peak_load = self._simulate(m, m.waiting + [new], m.onboard)
        delay = 0.0
        for request_id in before:
            delay += after.get(request_id, route_time) - before[request_id]
        # Does it fit? Both limits count: the number of persons and the weight
        fits = peak <= m.max_persons and peak_load <= m.max_weight_kg
        return after.get(new[0], route_time) + delay, route_time, fits

    def _simulate(self, m, waiting, onboard):
        """Walks along the LOOK route and estimates the times.

        Returns (dropoff time of each request, total route time, most persons inside,
        and the most weight inside, in kg).
        Times are in seconds from now. Because the report does not say how far the
        elevator is into its trip, it is treated as starting from rest at its floor.
        """
        queue = RoutePlanner.order_stops(
            m.floor, m.direction,
            [(src, dst) for _, src, dst in waiting],
            [dst for _, dst in onboard])
        waiting = list(waiting)
        inside = list(onboard)
        peak = len(inside)
        load = self._load_now(m)
        per_person = load / len(inside) if inside else self.passenger_kg
        peak_load = load
        dropoffs = {}
        t = 0.0
        floor = m.floor
        for i, stop in enumerate(queue):
            t += travel_time(stop - floor, m.max_speed, m.acceleration)
            floor = stop
            t += m.door_open_s   # per the contract, pickup and dropoff happen when the doors open

            leaving = [p for p in inside if p[1] == stop]
            boarding = [p for p in waiting if p[1] == stop and p[2] in queue[i + 1:]]
            for p in leaving:
                dropoffs[p[0]] = t
            inside = [p for p in inside if p[1] != stop]
            for p in boarding:
                waiting.remove(p)
                inside.append((p[0], p[2]))
            peak = max(peak, len(inside))
            load += self.passenger_kg * len(boarding) - per_person * len(leaving)
            peak_load = max(peak_load, load)

            t += (len(leaving) + len(boarding)) * m.boarding_mean_s
            t += self.door_dwell_s + m.door_close_s
        return dropoffs, t, peak, peak_load

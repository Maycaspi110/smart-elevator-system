"""ONE FILE for wokwi.com (ESP32, MicroPython): the algorithm and a demo. Made by make_wokwi_file.py."""

# ===== motion.py =====
"""Elevator motion: constant acceleration, maximum speed, constant deceleration."""
import math


def travel_time(distance_floors, max_speed, acceleration):
    """Seconds needed to travel the distance, starting and ending at rest."""
    distance = abs(distance_floors)
    if distance == 0:
        return 0.0

    # Distance needed to reach maximum speed and stop again
    full_speed_distance = max_speed ** 2 / acceleration

    if distance >= full_speed_distance:
        return distance / max_speed + max_speed / acceleration

    # Short trip: the elevator starts braking before reaching maximum speed
    return 2 * math.sqrt(distance / acceleration)


def braking_start_time(distance_floors, max_speed, acceleration):
    """Seconds after departure when braking starts, for a trip of this length."""
    distance = abs(distance_floors)
    if distance >= max_speed ** 2 / acceleration:
        return distance / max_speed
    return math.sqrt(distance / acceleration)


def distance_covered(elapsed, distance_floors, max_speed, acceleration):
    """Floors covered after `elapsed` seconds of a trip of this length."""
    distance = abs(distance_floors)
    total = travel_time(distance, max_speed, acceleration)
    if elapsed >= total:
        return distance
    brake = braking_start_time(distance, max_speed, acceleration)
    if elapsed > brake:  # braking mirrors acceleration
        return distance - 0.5 * acceleration * (total - elapsed) ** 2
    time_to_full_speed = max_speed / acceleration
    if elapsed <= time_to_full_speed:
        return 0.5 * acceleration * elapsed ** 2
    return (0.5 * acceleration * time_to_full_speed ** 2
            + max_speed * (elapsed - time_to_full_speed))

# ===== route_planner.py =====
"""The LOOK rule: decides in which order an elevator makes its stops."""

UP = 1
DOWN = -1
IDLE = 0


def trip_direction(src, dst):
    return UP if dst > src else DOWN


class RoutePlanner:
    @staticmethod
    def order_stops(current_floor, direction, waiting, onboard):
        """Returns the list of floors in the order the elevator stops at them.

        waiting: list of (src, dst) for passengers not yet picked up
        onboard: list of destination floors of passengers inside
        """
        waiting = list(waiting)
        onboard = list(onboard)
        floor = current_floor
        queue = []

        # An idle elevator starts toward the first passenger in its lists
        if direction == IDLE and (onboard or waiting):
            target = onboard[0] if onboard else waiting[0][0]
            if target != floor:
                direction = trip_direction(floor, target)
            elif waiting:
                direction = trip_direction(*waiting[0])
            else:
                direction = UP

        while waiting or onboard:
            # Stops ahead: drop-offs, and pickups going the same way
            ahead = [f for f in onboard if (f - floor) * direction >= 0]
            ahead += [src for src, dst in waiting
                      if trip_direction(src, dst) == direction
                      and (src - floor) * direction >= 0]

            if ahead:
                floor = min(ahead, key=lambda f: abs(f - floor))
            else:
                # Passengers further ahead who want to go the other way
                turn = [src for src, dst in waiting
                        if trip_direction(src, dst) != direction
                        and (src - floor) * direction > 0]
                direction = -direction
                if not turn:
                    continue
                # Go to the farthest one, which is where the elevator turns around.
                # direction was already flipped: new UP means the lowest floor.
                floor = min(turn) if direction == UP else max(turn)

            # Drop off, then pick up passengers going in this direction
            onboard = [f for f in onboard if f != floor]
            still_waiting = []
            for src, dst in waiting:
                if src == floor and trip_direction(src, dst) == direction:
                    onboard.append(dst)
                else:
                    still_waiting.append((src, dst))
            waiting = still_waiting

            if not queue or queue[-1] != floor:
                queue.append(floor)

        return queue

# ===== allocation.py =====
"""Allocation algorithms: which elevator serves each request.

All the allocation rules have the same two operations, so they can be swapped:
    update_state(state)  - an ElevatorState dict from the contract
    allocate(request)    - a Request dict from the contract; returns a Response dict

The algorithm only sees what the contract gives it, so it keeps its own model of
every elevator (direction, who is waiting, who is inside).
Written to also run on MicroPython (ESP32): no dataclasses, typing or file access.
"""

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

# ===== node.py =====
"""The brain that runs on the ESP32 (and, for tests, on the PC).

It receives messages from the simulator as dicts (JSON) and answers with dicts.
Written for MicroPython: no dataclasses, typing or file access.

Messages (our own addition; the contract does not define messages between the
simulator and a device):
    {"type": "config", "algorithm": "lowest" or "nearest", "door_dwell_s": 3.0, "config": <SimulationConfig>}
        -> {"type": "ok"}
    {"type": "request", "states": [<ElevatorState>, ...], "request": <Request>}
        -> {"type": "response", "request_id": "R1", "elevator_id": "E1"}      (a contract Response)
    anything wrong -> {"type": "error", "message": "..."}
"""

ALGORITHMS = {"lowest": LowestAddedTime, "nearest": NearestElevator}


class Node:
    def __init__(self):
        self.algorithm = None

    def handle(self, message):
        try:
            kind = message.get("type")
            if kind == "config":
                cls = ALGORITHMS[message.get("algorithm", "lowest")]
                self.algorithm = cls(message["config"], message.get("door_dwell_s", 3.0))
                return {"type": "ok"}
            if self.algorithm is None:
                return {"type": "error", "message": "send the config first"}
            if kind == "request":
                # The states are what happened since the last request
                for state in message.get("states", []):
                    self.algorithm.update_state(state)
                response = self.algorithm.allocate(message["request"])
                return {"type": "response", "request_id": response["request_id"],
                        "elevator_id": response["elevator_id"]}
            return {"type": "error", "message": "unknown message type " + str(kind)}
        except Exception as error:     # a bad message must not stop the board
            return {"type": "error", "message": str(error)}

# ===== demo.py =====
"""Offline demo: the allocation algorithm running on the ESP32, with no network.

Good for the free online simulator (wokwi.com, an ESP32 with MicroPython): upload this file as
main.py, together with allocation.py, motion.py, route_planner.py and node.py. It prints the
decision for a few requests. The numbers are small examples.
"""


def elevator(id, initial_floor):
    return {"id": id, "floors": {"min": -2, "max": 20}, "initial_floor": initial_floor,
            "max_weight_kg": 1000, "max_persons": 13, "door_open_s": 2.0, "door_close_s": 2.5,
            "max_speed_floors_per_s": 0.8, "acceleration_floors_per_s2": 0.3,
            "boarding_time_s": {"mean": 1.2, "std": 0.3, "min": 0.3}}


config = {"seed": 1, "building": {"name": "Demo", "floors": {"min": -2, "max": 20},
                                  "elevators": [elevator("E1", 0), elevator("E2", 10)]}}

node = Node()
print(node.handle({"type": "config", "algorithm": "lowest", "config": config}))

# E1 is at floor 3, going up with 2 passengers to floor 20. E2 is idle at floor 10.
node.algorithm.models["E1"].onboard = [("X1", 20), ("X2", 20)]
states = [{"elevator_id": "E1", "time_s": 1.0, "floor": 3, "queue": [20], "persons": 2},
          {"elevator_id": "E2", "time_s": 1.0, "floor": 10, "queue": []}]

for request_id, src, dst in (("R1", 5, 6), ("R2", 0, 12), ("R3", 12, 0)):
    request = {"request_id": request_id, "time_s": 2.0, "src": src, "dst": dst}
    print(request, "->", node.handle({"type": "request", "states": states, "request": request}))
    states = []

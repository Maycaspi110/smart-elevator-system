"""A simulated elevator: movement, doors and passengers."""
import math

from motion import braking_start_time, distance_covered, travel_time
from route_planner import DOWN, IDLE, UP, RoutePlanner, trip_direction

EPSILON = 1e-9


def parse_floors(floors):
    """The contract allows a range {"min", "max"} or a list of floors."""
    if isinstance(floors, dict):
        return set(range(floors["min"], floors["max"] + 1))
    return set(floors)


class Elevator:
    # door_state values
    CLOSED = "closed"
    OPENING = "opening"
    OPEN = "open"
    CLOSING = "closing"

    def __init__(self, config, door_dwell_s):
        """config: one elevator from the contract JSON."""
        self.id = config["id"]
        self.floors = parse_floors(config["floors"])
        self.max_speed = config["max_speed_floors_per_s"]
        self.acceleration = config["acceleration_floors_per_s2"]
        self.max_persons = config["max_persons"]
        self.max_weight_kg = config["max_weight_kg"]
        self.door_open_s = config["door_open_s"]
        self.door_close_s = config["door_close_s"]
        self.boarding_time = config["boarding_time_s"]
        self.door_dwell_s = door_dwell_s

        self.time = 0.0
        self.current_floor = config["initial_floor"]
        self.direction = IDLE
        self.door_state = self.CLOSED
        self.target = None          # floor we are moving to, or None
        self.waiting = []           # assigned passengers not yet inside
        self.onboard = []
        self.load_kg = 0.0
        self.parking = False        # driving to a waiting floor, with no passengers
        self.sweep = False          # "Shabbat mode": stops at every floor, up and down, all the time

        self._start_floor = self.current_floor
        self._elapsed = 0.0         # time since departure
        self._timer = 0.0           # time left for the current door or transfer step
        self._transfer = None       # (kind, passenger) now passing through the door
        self._dwelling = False
        self._opened_at = 0.0       # when the doors last finished opening

    def _boarding(self):
        """The passenger now walking in (already off the waiting list, not yet inside)."""
        return self._transfer[1] if self._transfer and self._transfer[0] == "board" else None

    @property
    def persons(self):
        # Someone walking in already counts, as a person sensor would see them
        return len(self.onboard) + (1 if self._boarding() else 0)

    def is_idle(self):
        """No passengers and doors closed. Driving to a waiting floor counts as idle."""
        return ((self.target is None or self.parking) and self.door_state == self.CLOSED
                and not self.waiting and not self.onboard)

    def position(self):
        """Exact position in floors (a fraction while moving). The contract reports whole floors."""
        if self.target is None:
            return float(self.current_floor)
        distance = abs(self.target - self._start_floor)
        covered = distance_covered(self._elapsed, distance, self.max_speed, self.acceleration)
        sign = 1 if self.target > self._start_floor else -1
        return self._start_floor + sign * covered

    def go_park(self, floor):
        """Idle elevator drives to a waiting floor. Returns False if it cannot or need not."""
        if not self.is_idle() or self.parking or floor not in self.floors:
            return False
        if floor == self.current_floor:
            return False
        self.direction = trip_direction(self.current_floor, floor)
        self._start_floor = self.current_floor
        self._elapsed = 0.0
        self.target = floor
        self.parking = True
        return True

    def is_overloaded(self):
        return self.load_kg > self.max_weight_kg

    def start_sweep(self):
        """Shabbat mode: ignore what passengers need, and go up and down stopping at every floor."""
        self.sweep = True
        if self.direction == IDLE:
            self.direction = UP
        if self.target is None and self.door_state == self.CLOSED:
            self._start_next()

    def _sweep_floors(self):
        return sorted(self.floors)

    def _sweep_queue(self):
        """The next stops of the sweep: every floor, up to the end, then back."""
        floors = self._sweep_floors()
        floor = self.target if self.target is not None else self.current_floor
        direction = self.direction if self.direction != IDLE else UP
        stops = [floor]
        for _ in range(2 * len(floors) - 1):
            i = floors.index(floor)
            if (direction == UP and i == len(floors) - 1) or (direction == DOWN and i == 0):
                direction = -direction
            floor = floors[i + direction]
            stops.append(floor)
        return stops

    def _sweep_next(self):
        floors = self._sweep_floors()
        i = floors.index(self.current_floor)
        direction = self.direction if self.direction != IDLE else UP
        if (direction == UP and i == len(floors) - 1) or (direction == DOWN and i == 0):
            direction = -direction
        self.direction = direction
        self._start_floor = self.current_floor
        self._elapsed = 0.0
        self.target = floors[i + direction]

    def queue(self):
        """The stops in the order the elevator plans to make them."""
        if self.sweep:
            return self._sweep_queue()
        floor = self.current_floor
        if self.target is not None:
            floor = self._first_stoppable_floor()
        inside = [p.dst for p in self.onboard]
        if self._boarding():
            inside.append(self._boarding().dst)    # otherwise the queue is empty for a moment
        return RoutePlanner.order_stops(
            floor, self.direction,
            [(p.src, p.dst) for p in self.waiting], inside)

    def state(self):
        """ElevatorState, as defined in the contract."""
        return {"elevator_id": self.id, "time_s": self.time,
                "floor": self.current_floor, "queue": self.queue(),
                "persons": self.persons, "load_kg": self.load_kg}

    def add_request(self, passenger):
        if passenger.src not in self.floors or passenger.dst not in self.floors:
            raise ValueError(f"{self.id} does not serve this trip")
        passenger.elevator_id = self.id
        self.waiting.append(passenger)

        if self.target is not None:
            if not self.sweep:      # a sweeping elevator does not change its route
                self._retarget()
        elif self.door_state == self.CLOSED:
            self._start_next()
        elif (self.door_state == self.CLOSING
              and passenger.src == self.current_floor
              and trip_direction(passenger.src, passenger.dst) == self.direction):
            self._open_door()

    def step(self, dt):
        """Advances dt seconds. Returns a list of (time, event, passenger, floor).

        Events: PICKUP, DROPOFF, and FULL (the passenger could not get in).
        """
        events = []
        end = self.time + dt
        while end - self.time > EPSILON:
            if self.target is not None:
                self._move(end - self.time)
            elif self.door_state == self.CLOSED:
                self.time = end     # idle
            else:
                used = min(self._timer, end - self.time)
                self.time += used
                self._timer -= used
                if self._timer <= EPSILON:
                    self._door_step_done(events)
        self.time = end
        return events

    # --- movement ---

    def _move(self, available):
        distance = abs(self.target - self._start_floor)
        total = travel_time(distance, self.max_speed, self.acceleration)
        used = min(total - self._elapsed, available)
        self._elapsed += used
        self.time += used
        sign = 1 if self.target > self._start_floor else -1
        if total - self._elapsed <= EPSILON:
            self.current_floor = self.target
            self.target = None
            if self.parking:
                # Nobody to let in or out, so the doors stay closed. If someone called
                # on the way, plan the route from here.
                self.parking = False
                self.direction = IDLE
                self._start_next()
            else:
                self._open_door()
        else:
            covered = distance_covered(self._elapsed, distance,
                                       self.max_speed, self.acceleration)
            # The contract reports the last whole floor passed
            self.current_floor = self._start_floor + sign * math.floor(covered + EPSILON)

    def _can_stop_at(self, floor):
        """True if the current trip can still be changed to end at this floor."""
        sign = 1 if self.target > self._start_floor else -1
        new_distance = (floor - self._start_floor) * sign
        if new_distance <= 0:
            return False
        shorter = min(new_distance, abs(self.target - self._start_floor))
        limit = braking_start_time(shorter, self.max_speed, self.acceleration)
        return self._elapsed <= limit + EPSILON

    def _first_stoppable_floor(self):
        sign = 1 if self.target > self._start_floor else -1
        floor = self._start_floor + sign
        while floor != self.target and not self._can_stop_at(floor):
            floor += sign
        return floor

    def _retarget(self):
        best = self.queue()[0]
        if best != self.target and self._can_stop_at(best):
            self.target = best
        elif self.parking and best != self.target:
            # An elevator cannot turn around in mid-trip: stop at the first floor
            # it can, then plan the route from there.
            self.target = self._first_stoppable_floor()

    def _start_next(self):
        if self.sweep:
            self._sweep_next()
            return
        stops = self.queue()
        if not stops:
            self.direction = IDLE
            return
        floor = stops[0]
        if floor == self.current_floor:
            if self.direction == IDLE:
                here = [p for p in self.waiting if p.src == floor]
                self.direction = trip_direction(here[0].src, here[0].dst)
            self._open_door()
        else:
            self.direction = trip_direction(self.current_floor, floor)
            self._start_floor = self.current_floor
            self._elapsed = 0.0
            self.target = floor

    # --- doors and passengers ---

    def _open_door(self):
        self.door_state = self.OPENING
        self._timer = self.door_open_s

    def _door_step_done(self, events):
        if self.door_state == self.OPENING:
            self.door_state = self.OPEN
            self._opened_at = self.time
            # Per the contract, DROPOFF is when the doors open
            for p in self.onboard:
                if p.dst == self.current_floor:
                    p.dropoff_time_s = self.time
                    events.append((self.time, "DROPOFF", p, self.current_floor))
            self._next_transfer(events)
        elif self.door_state == self.OPEN:
            if self._transfer:
                self._finish_transfer(events)
                self._next_transfer(events)
            elif self._dwelling and self._eligible():
                self._next_transfer(events)
            else:
                self.door_state = self.CLOSING
                self._timer = self.door_close_s
        else:  # CLOSING
            self.door_state = self.CLOSED
            self._start_next()

    def _update_direction(self):
        """Keeps the direction if there is more to do ahead, otherwise turns."""
        floor, d = self.current_floor, self.direction
        ahead = any((p.dst - floor) * d > 0 for p in self.onboard)
        ahead = ahead or any((p.src - floor) * d > 0 for p in self.waiting)
        here = [trip_direction(p.src, p.dst) for p in self.waiting if p.src == floor]
        if not ahead and d not in here and (here or self.waiting):
            self.direction = -d

    def _eligible(self):
        """Passengers on this floor who can get in now."""
        if self.sweep:
            floors = self._sweep_floors()
            if self.current_floor == floors[-1]:      # at the end of the sweep the only way is back
                self.direction = DOWN
            elif self.current_floor == floors[0]:
                self.direction = UP
        else:
            self._update_direction()
        return [p for p in self.waiting
                if p.src == self.current_floor
                and trip_direction(p.src, p.dst) == self.direction]

    def _transfer_time(self, passenger):
        t = self.boarding_time
        return max(t["min"], t["mean"] + t["std"] * passenger.boarding_z)

    def _begin(self, kind, passenger):
        self._transfer = (kind, passenger)
        self._timer = self._transfer_time(passenger)

    def _next_transfer(self, events):
        """Passengers pass one at a time: first out, then in."""
        if self._transfer:          # an overloaded passenger is on the way out
            return
        self._dwelling = False
        leaving = [p for p in self.onboard if p.dst == self.current_floor]
        if leaving:
            self._begin("leave", leaving[0])
            return
        for p in self._eligible():
            self.waiting.remove(p)
            if self.persons >= self.max_persons:
                events.append((self.time, "FULL", p, self.current_floor))
                continue
            self._begin("board", p)
            return
        # No one to pass: wait before closing
        self._dwelling = True
        self._timer = self.door_dwell_s

    def _finish_transfer(self, events):
        kind, p = self._transfer
        self._transfer = None
        if kind == "board":
            self.onboard.append(p)
            self.load_kg += p.weight_kg
            if self.is_overloaded():
                # The last one in leaves again
                self._begin("overload", p)
            else:
                # Per the contract, PICKUP is when the doors open. A passenger who
                # called while they were already open is picked up at the call time.
                p.pickup_time_s = max(self._opened_at, p.time_s)
                events.append((p.pickup_time_s, "PICKUP", p, self.current_floor))
        else:
            self.onboard.remove(p)
            self.load_kg -= p.weight_kg
            if kind == "overload":
                events.append((self.time, "FULL", p, self.current_floor))

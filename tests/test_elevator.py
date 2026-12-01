import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "simulator"))

from elevator import Elevator
from passenger import Passenger

E1 = {"id": "E1", "floors": {"min": -2, "max": 20}, "initial_floor": 0,
      "max_weight_kg": 1000, "max_persons": 13, "door_open_s": 2.0,
      "door_close_s": 2.5, "max_speed_floors_per_s": 0.8,
      "acceleration_floors_per_s2": 0.3,
      "boarding_time_s": {"mean": 1.2, "std": 0.3, "min": 0.3}}


def run(elevator, calls, until=300.0, dt=0.1):
    """Sends each passenger at their call time and collects the events."""
    events = []
    calls = sorted(calls, key=lambda p: p.time_s)
    while elevator.time < until:
        if calls and calls[0].time_s <= elevator.time + dt:
            events += elevator.step(calls[0].time_s - elevator.time)
            elevator.add_request(calls.pop(0))
        else:
            events += elevator.step(dt)
    return events


class TestElevator(unittest.TestCase):
    def test_matches_the_contract_example_without_dwell(self):
        p = Passenger("R1", 3.10, 0, 7)
        run(Elevator(E1, door_dwell_s=0), [p])
        self.assertAlmostEqual(p.pickup_time_s, 5.10, places=2)
        self.assertAlmostEqual(p.dropoff_time_s, 22.22, places=2)

    def test_dwell_adds_its_time(self):
        p = Passenger("R1", 3.10, 0, 7)
        run(Elevator(E1, door_dwell_s=3), [p])
        self.assertAlmostEqual(p.dropoff_time_s, 25.22, places=2)

    def test_stops_on_the_way_for_a_new_call(self):
        first = Passenger("R1", 0, 0, 9)
        second = Passenger("R2", 8, 5, 9)
        run(Elevator(E1, 3), [first, second])
        self.assertLess(second.pickup_time_s, first.dropoff_time_s)

    def test_call_in_other_direction_is_served_on_the_way_back(self):
        first = Passenger("R1", 0, 0, 8)
        second = Passenger("R2", 8, 5, 1)
        run(Elevator(E1, 3), [first, second])
        self.assertGreater(second.pickup_time_s, first.dropoff_time_s)
        self.assertIsNotNone(second.dropoff_time_s)

    def test_does_not_stop_when_it_is_too_late_to_brake(self):
        first = Passenger("R1", 0, 0, 7)
        late = Passenger("R2", 15, 5, 9)   # the elevator is already next to floor 5
        run(Elevator(E1, 3), [first, late])
        self.assertGreater(late.pickup_time_s, first.dropoff_time_s)

    def test_too_many_persons(self):
        calls = [Passenger(f"R{i}", 0, 0, 5) for i in range(3)]
        events = run(Elevator({**E1, "max_persons": 2}, 3), calls)
        self.assertEqual([e[1] for e in events].count("FULL"), 1)
        self.assertEqual([e[1] for e in events].count("DROPOFF"), 2)

    def test_overweight_passenger_leaves(self):
        calls = [Passenger(f"R{i}", 0, 0, 5, weight_kg=80) for i in range(2)]
        elevator = Elevator({**E1, "max_weight_kg": 100}, 3)
        events = run(elevator, calls)
        self.assertEqual([e[1] for e in events].count("FULL"), 1)
        self.assertEqual([e[1] for e in events].count("DROPOFF"), 1)
        self.assertEqual(elevator.load_kg, 0)


class TestParking(unittest.TestCase):
    """An idle elevator drives to a waiting floor, with the doors closed."""

    def test_drives_to_the_waiting_floor_and_stays_closed(self):
        e = Elevator(E1, 3)
        e.current_floor = e._start_floor = 10
        self.assertTrue(e.go_park(0))
        self.assertTrue(e.is_idle())               # driving to a waiting floor counts as idle
        events = e.step(100)
        self.assertEqual((e.current_floor, e.door_state, events), (0, e.CLOSED, []))
        self.assertFalse(e.parking)
        self.assertEqual(e.position(), 0.0)

    def test_not_when_it_has_work_or_is_already_there(self):
        e = Elevator(E1, 3)
        self.assertFalse(e.go_park(0))             # already at floor 0
        e.add_request(Passenger("R1", 0, 5, 9))
        self.assertFalse(e.go_park(0))             # it has a passenger to fetch
        self.assertFalse(Elevator(E1, 3).go_park(99))   # not one of its floors

    def test_a_call_on_the_way_is_served(self):
        e = Elevator(E1, 3)
        e.go_park(20)
        e.step(10)
        p = Passenger("R1", 10, 8, 12)
        e.add_request(p)
        events = e.step(200)
        self.assertEqual(p.pickup_time_s is not None and p.dropoff_time_s is not None, True)
        self.assertEqual([x[1] for x in events], ["PICKUP", "DROPOFF"] if events[0][1] == "PICKUP" else ["DROPOFF", "PICKUP"])
        self.assertEqual((p.dropoff_time_s > p.pickup_time_s, e.current_floor), (True, 12))

    def test_a_call_behind_it_is_served_after_it_can_stop(self):
        """It cannot turn around in mid-trip, so it stops further on and comes back."""
        e = Elevator(E1, 3)
        e.go_park(20)
        e.step(10)                                  # already well above floor 3
        p = Passenger("R1", 10, 3, 1)
        e.add_request(p)
        self.assertTrue(e.target > 3)               # still going up first
        e.step(300)
        self.assertGreater(p.pickup_time_s, 10)
        self.assertGreater(p.dropoff_time_s, p.pickup_time_s)
        self.assertEqual((e.current_floor, e.is_idle()), (1, True))

    def test_position_is_fractional_while_moving(self):
        e = Elevator(E1, 3)
        e.go_park(10)
        e.step(5)
        self.assertTrue(0 < e.position() < 10)
        self.assertEqual(e.current_floor, int(e.position()))


class TestReports(unittest.TestCase):
    def test_the_queue_is_never_empty_while_a_passenger_is_on_the_way(self):
        """While a passenger walks in they are on neither list, but the report must still show them."""
        e = Elevator(E1, 3)
        p = Passenger("R1", 0, 0, 7)
        e.add_request(p)
        saw_boarding = False
        while p.dropoff_time_s is None:
            e.step(0.05)
            if p.dropoff_time_s is None:
                self.assertTrue(e.state()["queue"], "empty queue at t=%.2f" % e.time)
            if e._transfer and e._transfer[0] == "board":
                saw_boarding = True
                self.assertEqual(e.persons, 1)          # the person sensor already sees them
        self.assertTrue(saw_boarding)


if __name__ == "__main__":
    unittest.main()
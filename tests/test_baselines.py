import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "simulator"))

from baselines import ALL, LeastLoaded, RandomChoice, RoundRobin, ShabbatAllocator
from elevator import Elevator
from passenger import Passenger
from simulation import Simulation

E = {"floors": {"min": 0, "max": 10}, "max_weight_kg": 1000, "max_persons": 13,
     "door_open_s": 2.0, "door_close_s": 2.0, "max_speed_floors_per_s": 1.0,
     "acceleration_floors_per_s2": 1.0, "boarding_time_s": {"mean": 1.0, "std": 0.0, "min": 0.3}}


def config(*ids_and_floors):
    elevators = [dict(E, id=i, initial_floor=f) for i, f in ids_and_floors]
    return {"seed": 3, "building": {"name": "T", "floors": {"min": 0, "max": 10}, "elevators": elevators}}


def request(request_id, src, dst, time_s=0.0):
    return {"request_id": request_id, "time_s": time_s, "src": src, "dst": dst}


class TestSimpleRules(unittest.TestCase):
    def test_round_robin_takes_turns(self):
        a = RoundRobin(config(("E1", 0), ("E2", 5)))
        answers = [a.allocate(request("R%d" % i, 1, 2))["elevator_id"] for i in range(4)]
        self.assertEqual(answers, ["E1", "E2", "E1", "E2"])

    def test_least_loaded_balances_and_ties_go_to_the_smaller_id(self):
        a = LeastLoaded(config(("E2", 5), ("E1", 0)))
        answers = [a.allocate(request("R%d" % i, 1, 2))["elevator_id"] for i in range(4)]
        self.assertEqual(answers, ["E1", "E2", "E1", "E2"])

    def test_random_is_the_same_every_run(self):
        first = [RandomChoice(config(("E1", 0), ("E2", 5))).allocate(request("R1", 1, 2))["elevator_id"]
                 for _ in range(3)]
        self.assertEqual(len(set(first)), 1)
        a, b = RandomChoice(config(("E1", 0), ("E2", 5))), RandomChoice(config(("E1", 0), ("E2", 5)))
        self.assertEqual([a.allocate(request("R%d" % i, 1, 2))["elevator_id"] for i in range(10)],
                         [b.allocate(request("R%d" % i, 1, 2))["elevator_id"] for i in range(10)])

    def test_every_rule_answers_in_contract_format_and_checks_floors(self):
        for name, (cls, _) in ALL.items():
            with self.subTest(name):
                a = cls(config(("E1", 0)))
                self.assertEqual(a.allocate(request("R1", 1, 2)), {"request_id": "R1", "elevator_id": "E1"})
                with self.assertRaises(ValueError):
                    a.allocate(request("R2", 3, 3))


class TestSweepElevator(unittest.TestCase):
    """The "Shabbat elevator": up and down, stopping at every floor."""

    def make(self, initial=0):
        e = Elevator(dict(E, id="E1", initial_floor=initial), door_dwell_s=1.0)
        e.start_sweep()
        return e

    def run_and_record_stops(self, e, seconds):
        stops, last = [], None
        t = 0.0
        while t < seconds:
            e.step(0.1)
            t += 0.1
            if e.door_state == e.OPEN and e.current_floor != last:
                stops.append(e.current_floor)
                last = e.current_floor
            if e.door_state == e.CLOSED:
                last = None
        return stops

    def test_stops_at_every_floor_up_then_down(self):
        stops = self.run_and_record_stops(self.make(0), 400)
        self.assertEqual(stops[:20], list(range(1, 11)) + list(range(9, -1, -1)))

    def test_works_when_it_starts_at_the_top(self):
        stops = self.run_and_record_stops(self.make(10), 200)
        self.assertEqual(stops[:4], [9, 8, 7, 6])

    def test_a_passenger_gets_a_ride_in_the_right_direction(self):
        e = self.make(0)
        p = Passenger("R1", 0, 4, 7)
        e.add_request(p)
        for _ in range(6000):
            e.step(0.1)
            if p.dropoff_time_s is not None:
                break
        self.assertIsNotNone(p.dropoff_time_s)
        self.assertGreater(p.pickup_time_s, 0)
        self.assertGreater(p.dropoff_time_s, p.pickup_time_s)

    def test_a_passenger_going_down_waits_for_the_downward_pass(self):
        e = self.make(0)
        p = Passenger("R1", 0, 7, 2)
        e.add_request(p)
        for _ in range(8000):
            e.step(0.1)
            if p.dropoff_time_s is not None:
                break
        # The elevator passes floor 7 going up first (about 60 s), so the pickup is after the top
        self.assertGreater(p.pickup_time_s, 80)

    def test_at_the_top_floor_a_passenger_can_go_down(self):
        e = self.make(0)
        p = Passenger("R1", 0, 10, 3)
        e.add_request(p)
        for _ in range(8000):
            e.step(0.1)
            if p.dropoff_time_s is not None:
                break
        self.assertIsNotNone(p.dropoff_time_s)

    def test_the_queue_shows_the_coming_stops(self):
        e = self.make(0)
        e.step(1.0)
        q = e.queue()
        self.assertEqual(q[:3], [1, 2, 3])
        self.assertEqual(len(q), 22)


class TestShabbatSimulation(unittest.TestCase):
    def test_everyone_arrives_and_the_run_ends(self):
        cfg = config(("E1", 0), ("E2", 10))
        requests = [request("R1", 2, 8, 5), request("R2", 9, 1, 8), request("R3", 5, 6, 20)]
        sim = Simulation(cfg, requests, ShabbatAllocator(cfg), door_dwell_s=1.0, sweep=True)
        sim.run()
        self.assertEqual(sim.summary()["passengers"], 3)
        self.assertEqual(len([r for r in sim.rows if r["event"] == "DROPOFF"]), 3)

    def test_the_allocator_prefers_the_elevator_that_gets_there_first(self):
        cfg = config(("E1", 0), ("E2", 10))
        sim = Simulation(cfg, [request("R1", 9, 10, 1)], ShabbatAllocator(cfg), door_dwell_s=1.0, sweep=True)
        sim.run()
        # E2 starts at the top and goes down. A passenger at 9 going up (to 10) needs an upward pass.
        # E1 comes up from the bottom and gets to floor 9 and then 10 long before E2's next upward pass.
        self.assertEqual([r["elevator_id"] for r in sim.rows if r["event"] == "ASSIGN"], ["E1"])


if __name__ == "__main__":
    unittest.main()

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "simulator"))

from baselines import ALL, LeastLoaded, RandomChoice, RoundRobin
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
        for name, cls in ALL.items():
            with self.subTest(name):
                a = cls(config(("E1", 0)))
                self.assertEqual(a.allocate(request("R1", 1, 2)), {"request_id": "R1", "elevator_id": "E1"})
                with self.assertRaises(ValueError):
                    a.allocate(request("R2", 3, 3))


if __name__ == "__main__":
    unittest.main()

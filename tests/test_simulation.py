import copy
import csv
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "simulator"))

from allocation import LowestAddedTime, NearestElevator
import json

from simulation import (OUTPUT_COLUMNS, Simulation, check_config, load_requests,
                        parking_floor, period_at, save_gui_data, save_output)

E1 = {"id": "E1", "floors": {"min": -2, "max": 20}, "initial_floor": 0,
      "max_weight_kg": 1000, "max_persons": 13, "door_open_s": 2.0,
      "door_close_s": 2.5, "max_speed_floors_per_s": 0.8,
      "acceleration_floors_per_s2": 0.3,
      "boarding_time_s": {"mean": 1.2, "std": 0.3, "min": 0.3}}


def config(*elevators, seed=1):
    return {"seed": seed, "building": {"name": "T", "floors": {"min": -2, "max": 20},
                                       "elevators": list(elevators)}}


def req(request_id, time_s, src, dst):
    return {"request_id": request_id, "time_s": time_s, "src": src, "dst": dst}


def simulate(cfg, requests, algorithm=LowestAddedTime, dwell=0.0):
    sim = Simulation(cfg, requests, algorithm(cfg), door_dwell_s=dwell)
    sim.run()
    return sim


def events_of(sim, request_id):
    return [(r["event"], r["time_s"], r["floor"]) for r in sim.rows
            if r["request_id"] == request_id]


class TestSimulation(unittest.TestCase):
    def test_matches_the_contract_example(self):
        # std 0: every passenger takes exactly the mean time, as in the contract example
        steady = dict(E1, boarding_time_s={"mean": 1.2, "std": 0.0, "min": 0.3})
        sim = simulate(config(steady), [req("R1", 3.10, 0, 7)])
        self.assertEqual([e[0] for e in events_of(sim, "R1")],
                         ["ASSIGN", "PICKUP", "DROPOFF"])
        assign, pickup, dropoff = events_of(sim, "R1")
        self.assertAlmostEqual(assign[1], 3.10, places=2)
        self.assertAlmostEqual(pickup[1], 5.10, places=2)
        self.assertAlmostEqual(dropoff[1], 22.22, places=2)
        self.assertEqual((assign[2], pickup[2], dropoff[2]), (0, 0, 7))

    def test_three_rows_for_every_request_and_everyone_arrives(self):
        requests = [req("R1", 1, 0, 5), req("R2", 2, 3, -1), req("R3", 2.5, 10, 0),
                    req("R4", 40, 0, 20)]
        for algorithm in (NearestElevator, LowestAddedTime):
            with self.subTest(algorithm.__name__):
                sim = simulate(config(E1), requests, algorithm)
                self.assertEqual(len(sim.rows), 12)
                self.assertEqual(sim.summary()["passengers"], 4)

    def test_rows_are_sorted_by_time(self):
        sim = simulate(config(E1), [req("R1", 1, 0, 5), req("R2", 2, 3, -1)])
        times = [r["time_s"] for r in sim.rows]
        self.assertEqual(times, sorted(times))

    def test_same_seed_gives_the_same_result(self):
        requests = [req("R1", 1, 0, 5), req("R2", 2, 3, -1), req("R3", 2.5, 10, 0)]
        first = simulate(config(E1, seed=7), requests).rows
        second = simulate(config(E1, seed=7), requests).rows
        self.assertEqual(first, second)

    def test_full_elevator_repeats_the_call_with_a_new_id(self):
        small = dict(E1, max_persons=1)
        sim = simulate(config(small), [req("R1", 1, 0, 5), req("R2", 1, 0, 5)])
        ids = {r["request_id"] for r in sim.rows}
        self.assertEqual(ids, {"R1", "R2", "R2.1"})
        # The refused call has an ASSIGN row only. The new id is served normally.
        self.assertEqual([e[0] for e in events_of(sim, "R2")], ["ASSIGN"])
        self.assertEqual([e[0] for e in events_of(sim, "R2.1")],
                         ["ASSIGN", "PICKUP", "DROPOFF"])
        self.assertEqual(sim.summary()["repeated_calls"], 1)
        self.assertEqual(sim.summary()["passengers"], 2)

    def test_time_is_measured_from_the_first_call(self):
        small = dict(E1, max_persons=1)
        sim = simulate(config(small), [req("R1", 1, 0, 5), req("R2", 1, 0, 5)])
        repeated = [p for p in sim.passengers if p.request_id == "R2.1"][0]
        self.assertAlmostEqual(repeated.first_call_time_s, 1.0)
        self.assertGreater(repeated.time_s, 1.0)
        self.assertAlmostEqual(repeated.total_time(),
                               repeated.dropoff_time_s - 1.0)

    def test_dropoff_never_before_pickup(self):
        requests = [req("R%d" % i, i * 1.5, i % 5, 10 + i % 7) for i in range(1, 15)]
        sim = simulate(config(E1), requests)
        for p in sim.passengers:
            self.assertLess(p.pickup_time_s, p.dropoff_time_s)
            self.assertGreaterEqual(p.pickup_time_s, p.time_s)

    def test_two_elevators_with_different_floors(self):
        e2 = dict(E1, id="E2", floors=[0, 10, 11, 12], initial_floor=10)
        sim = simulate(config(E1, e2), [req("R1", 1, 0, 12), req("R2", 1, -2, 3)])
        used = {r["request_id"]: r["elevator_id"] for r in sim.rows}
        self.assertIn(used["R1"], ("E1", "E2"))
        self.assertEqual(used["R2"], "E1")    # E2 does not stop at -2

    def test_output_file_format(self):
        sim = simulate(config(E1), [req("R1", 3.10, 0, 7)])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "output.csv"
            save_output(sim.rows, path)
            lines = path.read_text(encoding="utf-8").splitlines()
            self.assertEqual(lines[0], ",".join(OUTPUT_COLUMNS))
            self.assertEqual(lines[1], "R1,3.10,0,7,E1,ASSIGN,0")
            self.assertEqual(len(lines), 4)

    def test_gui_data_is_valid_javascript_with_json(self):
        cfg = config(E1)
        sim = simulate(cfg, [req("R1", 3.10, 0, 7)])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "gui" / "data.js"
            save_gui_data(cfg, {"lowest": sim.rows}, path)
            text = path.read_text(encoding="utf-8")
            self.assertTrue(text.startswith("window.SIM_DATA = "))
            data = json.loads(text[len("window.SIM_DATA = "):].rstrip().rstrip(";"))
            self.assertEqual(data["config"], cfg)
            self.assertEqual(len(data["runs"]["lowest"]), 3)

    def test_requests_file_is_read(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "requests.csv"
            path.write_text("request_id,time_s,src,dst\nR1,3.10,0,7\n", encoding="utf-8")
            self.assertEqual(load_requests(path), [req("R1", 3.1, 0, 7)])

    def test_request_nobody_serves_is_rejected(self):
        with self.assertRaises(ValueError):
            Simulation(config(dict(E1, floors=[0, 1])), [req("R1", 1, 0, 7)],
                       LowestAddedTime(config(dict(E1, floors=[0, 1]))))

    def test_request_with_same_floors_is_rejected(self):
        with self.assertRaises(ValueError):
            Simulation(config(E1), [req("R1", 1, 3, 3)], LowestAddedTime(config(E1)))


class TestParking(unittest.TestCase):
    MORNING = {"E1": {"morning_peak": "lobby", "regular": None, "evening_peak": "upper"}}

    def sim(self, requests, parking, cfg=None):
        cfg = cfg or config(E1)
        sim = Simulation(cfg, requests, LowestAddedTime(cfg), door_dwell_s=0.0,
                         parking=parking, park_after_idle_s=5)
        sim.run()
        return sim

    def test_parking_floor_choices(self):
        floors = range(-2, 21)
        self.assertEqual(parking_floor("lobby", floors, 0), 0)
        self.assertEqual(parking_floor("upper", floors, 0), 15)   # middle of the upper half
        self.assertIsNone(parking_floor(None, floors, 0))
        self.assertIsNone(parking_floor("lobby", [5, 6], 0))      # no lobby among its floors

    def test_period_by_time(self):
        self.assertEqual(period_at(10), "morning_peak")
        self.assertEqual(period_at(1500), "regular")
        self.assertEqual(period_at(3000), "evening_peak")
        self.assertIsNone(period_at(99999))

    def test_goes_down_to_the_lobby_in_the_morning(self):
        sim = self.sim([req("R1", 3.10, 5, 12)], self.MORNING)
        sim._advance_to(sim.time + 6)       # run() ends when all are idle; give it 5 idle seconds
        e = sim.elevators["E1"]
        self.assertTrue(e.parking)
        self.assertEqual(e.target, 0)

    def test_goes_up_in_the_evening(self):
        sim = self.sim([req("R1", 2500, 5, 0)], self.MORNING)
        sim._advance_to(sim.time + 6)
        e = sim.elevators["E1"]
        self.assertTrue(e.parking)
        self.assertEqual(e.target, 15)

    def test_stays_in_the_regular_period_and_without_a_policy(self):
        for parking in (self.MORNING, {}):
            sim = self.sim([req("R1", 1500, 5, 12)], parking)
            sim._advance_to(sim.time + 30)
            self.assertFalse(sim.elevators["E1"].parking)
            self.assertEqual(sim.elevators["E1"].current_floor, 12)

    def test_waits_before_leaving(self):
        # It is idle for less than 5 seconds when the run ends, so it has not left yet
        sim = Simulation(config(E1), [req("R1", 3.10, 5, 12)], LowestAddedTime(config(E1)),
                         door_dwell_s=0.0, parking=self.MORNING, park_after_idle_s=5)
        sim.run()
        # run() stops as soon as it is idle: the policy needs 5 s of idleness first
        self.assertEqual(sim.elevators["E1"].current_floor, 12)
        sim._advance_to(sim.time + 6)
        self.assertTrue(sim.elevators["E1"].parking)

    def test_a_request_while_driving_to_the_lobby_is_served(self):
        sim = self.sim([req("R1", 3.10, 5, 12), req("R2", 45, 8, 10)], self.MORNING)   # at 45 s it is driving down
        self.assertEqual(sim.summary()["passengers"], 2)
        self.assertEqual(len([r for r in sim.rows if r["event"] == "DROPOFF"]), 2)

    def test_tracks_are_recorded_for_the_gui(self):
        sim = self.sim([req("R1", 3.10, 0, 7)], {})
        track = sim.tracks["E1"]
        self.assertEqual(track[0], [0.0, 0.0])
        self.assertEqual(max(pos for _, pos in track), 7.0)
        times = [t for t, _ in track]
        self.assertEqual(times, sorted(times))


class TestConfigChecks(unittest.TestCase):
    def check(self, change):
        cfg = copy.deepcopy(config(E1))
        change(cfg["building"])
        with self.assertRaises(ValueError):
            check_config(cfg)

    def test_example_config_is_valid(self):
        check_config(config(E1))

    def test_duplicate_elevator_ids(self):
        self.check(lambda b: b["elevators"].append(copy.deepcopy(E1)))

    def test_elevator_floor_outside_the_building(self):
        self.check(lambda b: b["elevators"][0].update(floors={"min": 0, "max": 99}))

    def test_initial_floor_not_served(self):
        self.check(lambda b: b["elevators"][0].update(floors=[1, 2], initial_floor=0))

    def test_range_with_max_below_min(self):
        self.check(lambda b: b["elevators"][0].update(floors={"min": 5, "max": 1}))

    def test_boarding_min_above_mean(self):
        self.check(lambda b: b["elevators"][0]["boarding_time_s"].update(min=5))

    def test_lobby_not_in_building(self):
        self.check(lambda b: b.update(metadata={"lobby_floor": 99}))


if __name__ == "__main__":
    unittest.main()

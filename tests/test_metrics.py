import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "simulator"))

from allocation import LowestAddedTime
from metrics import check_rows, compute_metrics, load_output
from simulation import Simulation, save_output


def row(request_id, time_s, event, src=0, dst=7, elevator="E1"):
    floor = dst if event == "DROPOFF" else src
    return {"request_id": request_id, "time_s": time_s, "src": src, "dst": dst,
            "elevator_id": elevator, "event": event, "floor": floor}


CONTRACT_EXAMPLE = [row("R1", 3.10, "ASSIGN"), row("R1", 5.10, "PICKUP"), row("R1", 22.22, "DROPOFF")]


class TestMetrics(unittest.TestCase):
    def test_contract_example(self):
        m = compute_metrics(CONTRACT_EXAMPLE)
        self.assertAlmostEqual(m["per_request"]["avg_wait_s"], 2.00)
        self.assertAlmostEqual(m["per_request"]["avg_ride_s"], 17.12)
        self.assertAlmostEqual(m["per_request"]["avg_total_s"], 19.12)
        self.assertEqual(m["per_passenger"]["passengers"], 1)

    def test_a_repeated_call_is_one_passenger_measured_from_the_first_call(self):
        rows = CONTRACT_EXAMPLE + [
            row("R2", 1.0, "ASSIGN"),                                   # refused: nothing else
            row("R2.1", 20.0, "ASSIGN"), row("R2.1", 25.0, "PICKUP"), row("R2.1", 40.0, "DROPOFF")]
        m = compute_metrics(rows)
        self.assertEqual(m["repeated_calls"], 1)
        # by request id: R2.1 counts as a call that started at 20
        self.assertEqual(m["per_request"]["finished"], 2)
        # by passenger: R2 and R2.1 are one passenger, measured from t = 1.0
        self.assertEqual(m["per_passenger"]["passengers"], 2)
        self.assertAlmostEqual(m["per_passenger"]["max_total_s"], 39.0)
        self.assertAlmostEqual(m["per_passenger"]["avg_wait_s"], (2.0 + 24.0) / 2)

    def test_ids_without_the_suffix_convention_are_separate_passengers(self):
        rows = [row("A", 1, "ASSIGN"), row("A", 5, "PICKUP"), row("A", 9, "DROPOFF"),
                row("B.9", 2, "ASSIGN"), row("B.9", 6, "PICKUP"), row("B.9", 10, "DROPOFF")]
        self.assertEqual(compute_metrics(rows)["per_passenger"]["passengers"], 2)

    def test_a_passenger_who_never_arrived_is_counted(self):
        m = compute_metrics(CONTRACT_EXAMPLE + [row("R5", 8.0, "ASSIGN")])
        self.assertEqual(m["per_passenger"]["unfinished"], 1)
        self.assertEqual(m["per_passenger"]["passengers"], 1)

    def test_passengers_per_elevator(self):
        rows = CONTRACT_EXAMPLE + [row("R2", 4, "ASSIGN", elevator="E2"),
                                   row("R2", 6, "PICKUP", elevator="E2"),
                                   row("R2", 9, "DROPOFF", elevator="E2")]
        self.assertEqual(compute_metrics(rows)["per_passenger"]["per_elevator"], {"E1": 1, "E2": 1})

    def test_empty_file(self):
        m = compute_metrics([])
        self.assertEqual((m["calls"], m["per_passenger"]["passengers"]), (0, 0))
        self.assertIsNone(m["per_request"]["avg_total_s"])


class TestCheckRows(unittest.TestCase):
    def test_a_good_file_has_no_problems(self):
        self.assertEqual(check_rows(CONTRACT_EXAMPLE), [])

    def test_dropoff_before_pickup(self):
        rows = [row("R1", 3, "ASSIGN"), row("R1", 9, "PICKUP"), row("R1", 5, "DROPOFF")]
        self.assertTrue(any("DROPOFF before PICKUP" in p for p in check_rows(rows)))

    def test_pickup_before_assign(self):
        rows = [row("R1", 3, "ASSIGN"), row("R1", 2, "PICKUP")]
        self.assertTrue(any("PICKUP before ASSIGN" in p for p in check_rows(rows)))

    def test_missing_assign_and_duplicate_and_unknown_event(self):
        self.assertTrue(any("no ASSIGN" in p for p in check_rows([row("R1", 3, "PICKUP")])))
        self.assertTrue(any("twice" in p for p in check_rows([row("R1", 3, "ASSIGN")] * 2)))
        self.assertTrue(any("unknown event" in p for p in check_rows([row("R1", 3, "BOARD")])))

    def test_wrong_floor(self):
        bad = row("R1", 3, "ASSIGN")
        bad["floor"] = 4
        self.assertTrue(any("not at the src floor" in p for p in check_rows([bad])))


class TestAgainstTheSimulation(unittest.TestCase):
    """The numbers from the file must match what the simulator measured in memory."""

    E1 = {"id": "E1", "floors": {"min": 0, "max": 20}, "initial_floor": 0,
          "max_weight_kg": 1000, "max_persons": 1, "door_open_s": 2.0, "door_close_s": 2.0,
          "max_speed_floors_per_s": 1.0, "acceleration_floors_per_s2": 1.0,
          "boarding_time_s": {"mean": 1.0, "std": 0.3, "min": 0.3}}

    def run_simulation(self):
        cfg = {"seed": 3, "building": {"name": "T", "floors": {"min": 0, "max": 20},
                                       "elevators": [self.E1]}}
        requests = [{"request_id": "R1", "time_s": 1.0, "src": 0, "dst": 9},
                    {"request_id": "R2", "time_s": 1.0, "src": 0, "dst": 9},   # refused: capacity 1
                    {"request_id": "R3", "time_s": 5.0, "src": 4, "dst": 2}]
        sim = Simulation(cfg, requests, LowestAddedTime(cfg), parking={})
        sim.run()
        return sim

    def test_rows_match_the_simulator(self):
        sim = self.run_simulation()
        self.assertEqual(sim.summary()["repeated_calls"], 1)       # the case we want to cover
        self.assertEqual(check_rows(sim.rows), [])
        p = compute_metrics(sim.rows)["per_passenger"]
        s = sim.summary()
        self.assertEqual(p["passengers"], s["passengers"])
        self.assertAlmostEqual(p["avg_wait_s"], s["avg_wait_s"])
        self.assertAlmostEqual(p["avg_total_s"], s["avg_total_s"])
        self.assertAlmostEqual(p["max_total_s"], s["max_total_s"])

    def test_through_the_csv_file(self):
        sim = self.run_simulation()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "output.csv"
            save_output(sim.rows, path)
            p = compute_metrics(load_output(path))["per_passenger"]
        # the file keeps two decimals, so allow a small rounding difference
        self.assertAlmostEqual(p["avg_total_s"], sim.summary()["avg_total_s"], delta=0.02)


if __name__ == "__main__":
    unittest.main()

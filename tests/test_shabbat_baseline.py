import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "simulator"))

from baselines import ALL
from shabbat_baseline import evaluate_against_shabbat, filter_candidates, run_shabbat_baseline
from simulation import Simulation

E = {"floors": {"min": 0, "max": 10}, "max_weight_kg": 1000, "max_persons": 13,
     "door_open_s": 2.0, "door_close_s": 2.0, "max_speed_floors_per_s": 1.0,
     "acceleration_floors_per_s2": 1.0, "boarding_time_s": {"mean": 1.0, "std": 0.0, "min": 0.3}}
CONFIG = {"seed": 3, "building": {"name": "T", "floors": {"min": 0, "max": 10}, "elevators": [
    dict(E, id="E1", initial_floor=0), dict(E, id="E2", initial_floor=5)]}}
REQUESTS = [{"request_id": "R%d" % i, "time_s": 10.0 * i, "src": s, "dst": d}
            for i, (s, d) in enumerate([(0, 7), (3, 1), (5, 9), (8, 2), (0, 4)])]


class TestShabbatBaseline(unittest.TestCase):
    def test_serves_every_request_with_positive_times(self):
        s = run_shabbat_baseline(CONFIG, REQUESTS)
        self.assertEqual((s["served"], s["unserved"]), (5, 0))
        self.assertGreater(s["avg_wait_s"], 0)
        self.assertGreater(s["avg_total_s"], s["avg_wait_s"])
        self.assertGreaterEqual(s["max_total_s"], s["avg_total_s"])

    def test_gate_rejects_worse_accepts_better_and_tie(self):
        shabbat = {"avg_total_s": 100.0}
        results = {"worse": {"avg_total_s": 100.1}, "better": {"avg_total_s": 60.0},
                   "tie": {"avg_total_s": 100.0}}
        verdicts = evaluate_against_shabbat(results, shabbat)
        self.assertFalse(verdicts["worse"]["accepted"])
        self.assertTrue(verdicts["better"]["accepted"])
        self.assertTrue(verdicts["tie"]["accepted"])
        self.assertEqual(filter_candidates(results, shabbat), ["better", "tie"])

    def test_existing_algorithms_pass_the_gate(self):
        shabbat = run_shabbat_baseline(CONFIG, REQUESTS)
        results = {}
        for name in ("nearest", "lowest"):
            sim = Simulation(CONFIG, REQUESTS, ALL[name](CONFIG), parking={})
            sim.run()
            results[name] = sim.summary()
        self.assertEqual(filter_candidates(results, shabbat), ["nearest", "lowest"])


if __name__ == "__main__":
    unittest.main()

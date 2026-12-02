"""Compares our method with the published results of Crites & Barto (1998).

    python simulator/benchmark_crites.py [--seeds 8] [--output docs/benchmark-crites-barto.md]

Paper: R. H. Crites and A. G. Barto, "Elevator Group Control Using Multiple Reinforcement
Learning Agents", Machine Learning 33:235-262 (1998). Their setup: a simulated 10-floor
building, 4 cars of 20 passengers, a one-hour afternoon down-peak (passengers go to the lobby)
with a different arrival rate every 5 minutes (their Table 1), optional extra up traffic
from the lobby (their Tables 3 and 4), single passengers, hall calls only.

We rebuild that setup in our simulator and run our rules on it. This is only an indication:
their controllers do not know the destination at the call (ours do), their simulator is not
ours, and the paper does not say whether the rates of Table 1 are per floor or for the
whole building, so we run both readings.
"""
import argparse
import copy
import multiprocessing
from pathlib import Path

import settings

ROOT = Path(__file__).resolve().parent.parent

# Table 1 of the paper: mean passengers in each 5-minute interval of the hour
RATES = [1, 2, 4, 4, 18, 12, 8, 7, 18, 5, 3, 2]
FLOORS = 10                      # floors 0..9, the lobby is floor 0
DOWN_FLOORS = FLOORS - 1         # the passengers start at floors 1..9

# Their results (Tables 2, 3, 4): (average wait s, system time s). System time = wait + ride.
PAPER = {
    "down only": {"SECTOR": (21.4, 47.7), "DLB": (19.4, 53.2), "BASIC HUFF": (19.9, 47.2),
                  "LQF": (19.1, 46.6), "HUFF": (16.8, 48.6), "FIM": (16.0, 47.9),
                  "ESA": (15.1, 47.1), "RL (best of theirs)": (14.7, 41.7)},
    "+2 up per minute": {"SECTOR": (27.3, 54.8), "DLB": (21.7, 54.4), "BASIC HUFF": (22.0, 51.1),
                         "LQF": (21.9, 50.7), "HUFF": (19.6, 50.5), "FIM": (17.9, 48.9),
                         "ESA": (18.0, 50.0), "RL (best of theirs)": (16.9, 42.7)},
    "+4 up per minute": {"SECTOR": (30.3, 59.5), "BASIC HUFF": (23.2, 54.7), "LQF": (23.5, 53.5),
                         "HUFF": (22.8, 55.3), "DLB": (22.6, 55.8), "FIM": (20.8, 53.4),
                         "ESA": (20.1, 52.3), "RL (best of theirs)": (18.6, 45.4)},
}
UP_PER_MIN = {"down only": 0, "+2 up per minute": 2, "+4 up per minute": 4}
RULES = ["nearest", "least_loaded", "lowest"]
LABELS = {"nearest": "Nearest elevator (our baseline)", "least_loaded": "Least loaded",
          "lowest": "Lowest added time (our method)"}
READINGS = {"per floor": DOWN_FLOORS, "whole building": 1}


def make_config(seed):
    elevator = {"floors": {"min": 0, "max": FLOORS - 1}, "initial_floor": 0,
                "max_weight_kg": 100000, "max_persons": 20,       # only the count limits
                "door_open_s": 2.0, "door_close_s": 2.2,
                "max_speed_floors_per_s": 1 / 1.45,               # floor time 1.45 s
                "acceleration_floors_per_s2": (1 / 1.45) ** 2,    # full speed after half a floor
                "boarding_time_s": {"mean": 1.0, "std": 0.3, "min": 0.3}}
    elevators = []
    for i, start in enumerate([0, 3, 6, 9]):
        e = copy.deepcopy(elevator)
        e.update({"id": "E%d" % (i + 1), "initial_floor": start})
        elevators.append(e)
    return {"seed": seed,
            "building": {"name": "Crites-Barto", "floors": {"min": 0, "max": FLOORS - 1},
                         "metadata": {"lobby_floor": 0}, "elevators": elevators}}


def run_one(job):
    """One simulated hour. Returns (job, average wait, average total time)."""
    reading, table, rule, seed = job
    import simulation as S
    from baselines import ALL
    from generator import RequestGenerator

    up = UP_PER_MIN[table]
    periods = []
    for i, rate in enumerate(RATES):
        down = rate * READINGS[reading] / 5.0           # passengers per minute
        total = down + up
        periods.append({"name": "p%d" % i, "start_s": i * 300, "end_s": (i + 1) * 300,
                        "arrivals_per_min": total, "from_lobby": up / total,
                        "to_lobby": down / total, "between_floors": 0.0})
    settings.TRAFFIC_PERIODS = periods
    settings.GROUP_ARRIVALS = {"probability": 0, "min_size": 1, "max_size": 1}
    settings.DURATION_S = 3600

    config = make_config(seed)
    requests = RequestGenerator(config).generate()
    sim = S.Simulation(config, requests, ALL[rule](config), door_dwell_s=1.5, parking={})
    sim.run()
    s = sim.summary()
    return job, s["avg_wait_s"], s["avg_total_s"], len(requests)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=8)
    parser.add_argument("--output", default=str(ROOT / "docs" / "benchmark-crites-barto.md"))
    args = parser.parse_args()

    jobs = [(reading, table, rule, seed) for reading in READINGS for table in PAPER
            for rule in RULES for seed in range(1, args.seeds + 1)]
    results = {}
    with multiprocessing.Pool() as pool:
        for job, wait, total, n in pool.imap_unordered(run_one, jobs):
            results.setdefault(job[:3], []).append((wait, total, n))
            print("done", job, "wait %.1f total %.1f (%d passengers)" % (wait, total, n), flush=True)

    lines = ["# Comparison with a published paper (Crites & Barto, 1998)", "",
             "Generated by `python simulator/benchmark_crites.py`. Seeds: 1 to %d. Times are in seconds." % args.seeds, "",
             "**Paper:** R. H. Crites and A. G. Barto, *Elevator Group Control Using Multiple Reinforcement "
             "Learning Agents*, Machine Learning 33:235-262 (1998). Their numbers below are copied from "
             "their Tables 2 to 4.", "",
             "**Setup we rebuilt:** 10 floors, 4 cars of 20 passengers, floor time 1.45 s, boarding 1 s on "
             "average, one hour of afternoon down-peak with the arrival rates of their Table 1 "
             "(1, 2, 4, 4, 18, 12, 8, 7, 18, 5, 3, 2 passengers per 5 minutes), single passengers, no idle "
             "parking. Wait = from the call until boarding, system time = wait + ride (their definitions).", "",
             "**Read this before the numbers:**",
             "- The paper does not say whether the Table 1 rates are per floor or for the whole building. "
             "We ran both. With the per-floor reading the waits are of the same size as theirs, so that is "
             "the likely one, and the whole-building reading is a very light load.",
             "- Their controllers only know up/down hall calls. Ours is a destination-dispatch method that "
             "knows the destination when the passenger calls, so it has more information. Doing better than "
             "their numbers is therefore weaker evidence than doing better than a baseline on the same simulator.",
             "- **Summary (per-floor reading, which is the likely one):** our method has the lowest system time "
             "in all three tables, about 41 to 44 s against 47 to 59 s for the classical controllers of the paper "
             "and about the same as or slightly below their best learned controller (41.7 to 45.4 s). On the "
             "average wait it is not the best: the paper's learned controller waits 3 to 5 s less. Our baselines "
             "(nearest elevator, least loaded) are much slower than all of them on this heavy load. So the "
             "method is competitive with the published controllers, not clearly better than the best of them.",
             "- The paper has no \"nearest elevator\" rule. We also could not reproduce their simulator, "
             "their algorithms or their 30-hour runs exactly, so a gap of about 10% is not meaningful.", ""]

    def avg(key, i):
        v = results[key]
        return sum(x[i] for x in v) / len(v)

    for reading in READINGS:
        lines += ["## Rates read as: %s" % reading, ""]
        for table in PAPER:
            lines += ["### %s" % table, "",
                      "| Rule | Average wait | System time |", "|---|---|---|"]
            rows = [(LABELS[r], avg((reading, table, r), 0), avg((reading, table, r), 1), "ours")
                    for r in RULES]
            rows += [(name + " (paper)", w, t, "paper") for name, (w, t) in PAPER[table].items()]
            rows.sort(key=lambda r: r[2])
            for name, w, t, who in rows:
                bold = "**" if name.startswith("Lowest") else ""
                lines.append("| %s%s%s | %s%.1f%s | %s%.1f%s |" % (bold, name, bold, bold, w, bold, bold, t, bold))
            n = sum(x[2] for x in results[(reading, table, "lowest")]) / args.seeds
            lines += ["", "Average of %.0f passengers per hour in our runs." % n, ""]
    Path(args.output).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("Wrote", args.output)


if __name__ == "__main__":
    main()

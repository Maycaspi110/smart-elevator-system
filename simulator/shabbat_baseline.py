"""Extra: a "Shabbat elevator" worst-case baseline, and a gate that rejects anything worse.

A Shabbat elevator ignores all calls: it goes up and down all day and stops at every floor it
serves. A passenger gets in at the first stop at the source floor and out at the first later
stop at the destination floor. No algorithm should be slower than this, so any allocation rule
with a larger average total time is rejected automatically (a tie is accepted).

Standalone: it does not change the simulator or the algorithms. Simplifications: unlimited
capacity, and a stop lasts door_open_s + door_close_s (boarding is added once, at pick-up).

    python -m simulator.shabbat_baseline
"""
import bisect
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from allocation import parse_floors
from motion import travel_time

METRICS = ("avg_wait_s", "avg_total_s", "max_total_s")


def _stops(elevator, horizon_s):
    """[(arrival_time_s, floor)] of one elevator that goes up and down forever."""
    floors = sorted(parse_floors(elevator["floors"]))
    i, step, t = floors.index(elevator["initial_floor"]), 1, 0.0
    dwell = elevator["door_open_s"] + elevator["door_close_s"]
    stops = [(t, floors[i])]
    while t < horizon_s and len(floors) > 1:
        if not 0 <= i + step < len(floors):
            step = -step
        j = i + step
        t += dwell + travel_time(floors[j] - floors[i], elevator["max_speed_floors_per_s"],
                                 elevator["acceleration_floors_per_s2"])
        stops.append((t, floors[j]))
        i = j
    return stops


def run_shabbat_baseline(config, requests):
    """Same summary keys as Simulation.summary(), plus served and unserved."""
    elevators = config["building"]["elevators"]
    horizon = max([r["time_s"] for r in requests], default=0) + 3600
    timelines = [(e, _stops(e, horizon)) for e in elevators]
    waits, totals, unserved = [], [], 0
    for r in requests:
        best = None
        for e, stops in timelines:
            times = [s[0] for s in stops]
            i = bisect.bisect_left(times, r["time_s"])
            while i < len(stops) and stops[i][1] != r["src"]:
                i += 1
            j = i + 1
            while j < len(stops) and stops[j][1] != r["dst"]:
                j += 1
            if j >= len(stops):
                continue                    # this elevator does not serve the trip
            pickup = stops[i][0] + e["door_open_s"] + e["boarding_time_s"]["mean"]
            dropoff = stops[j][0] + e["door_open_s"]
            if best is None or dropoff < best[1]:
                best = (pickup, dropoff)
        if best is None:
            unserved += 1
        else:
            waits.append(best[0] - r["time_s"])
            totals.append(best[1] - r["time_s"])
    n = len(totals)
    return {"served": n, "unserved": unserved,
            "avg_wait_s": sum(waits) / n if n else 0.0,
            "avg_total_s": sum(totals) / n if n else 0.0,
            "max_total_s": max(totals, default=0.0)}


def evaluate_against_shabbat(results, shabbat_summary, metric="avg_total_s"):
    """results: {name: summary}. Strictly worse (larger) than the Shabbat elevator: rejected."""
    limit = shabbat_summary[metric]
    return {name: {"value": s[metric], "limit": limit, "accepted": s[metric] <= limit}
            for name, s in results.items()}


def filter_candidates(results, shabbat_summary, metric="avg_total_s"):
    """The names that pass the gate."""
    verdicts = evaluate_against_shabbat(results, shabbat_summary, metric)
    return [name for name, v in verdicts.items() if v["accepted"]]


def main():
    from baselines import ALL
    from simulation import CONFIG_PATH, REQUESTS_PATH, Simulation, load_requests
    config = json.loads(Path(CONFIG_PATH).read_text(encoding="utf-8"))
    requests = load_requests(REQUESTS_PATH)
    shabbat = run_shabbat_baseline(config, requests)
    results = {}
    for name, cls in ALL.items():
        sim = Simulation(config, requests, cls(config), parking={})
        sim.run()
        results[name] = sim.summary()
    verdicts = evaluate_against_shabbat(results, shabbat)
    print("%-14s %13s %13s  %s" % ("algorithm", "avg total (s)", "limit (s)", "result"))
    print("%-14s %13.1f %13s  worst-case baseline" % ("shabbat", shabbat["avg_total_s"], "-"))
    for name, v in verdicts.items():
        print("%-14s %13.1f %13.1f  %s" % (name, v["value"], v["limit"],
                                          "PASS" if v["accepted"] else "REJECTED"))


if __name__ == "__main__":
    main()

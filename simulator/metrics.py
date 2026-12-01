"""Computes the metrics from an output.csv file alone (no need to run the simulation).

    python simulator/metrics.py [output.csv]

Contract definitions (section 12):
    wait  = PICKUP  - ASSIGN
    ride  = DROPOFF - PICKUP
    total = DROPOFF - ASSIGN    <- the metric the algorithm tries to minimize

A passenger who could not get in calls again with a new request_id. The contract does not
say how to link the two ids. In our simulator the new id is the old one plus ".1", ".2"...
(R7, R7.1). We use that to measure a passenger from the first call, as the problem
definition says. Files that use other ids still work: every id is then one passenger.
"""
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVENTS = ("ASSIGN", "PICKUP", "DROPOFF")
REPEAT_ID = re.compile(r"^(.*)\.(\d+)$")


def load_output(path):
    with open(path, newline="", encoding="utf-8") as file:
        return [{"request_id": r["request_id"], "time_s": float(r["time_s"]),
                 "src": int(r["src"]), "dst": int(r["dst"]), "elevator_id": r["elevator_id"],
                 "event": r["event"], "floor": int(r["floor"])}
                for r in csv.DictReader(file)]


def check_rows(rows):
    """Returns a list of problems found in the rows (empty if the file is fine)."""
    problems = []
    seen = {}
    for r in rows:
        if r["event"] not in EVENTS:
            problems.append("%s: unknown event %s" % (r["request_id"], r["event"]))
            continue
        if r["event"] in seen.setdefault(r["request_id"], {}):
            problems.append("%s: %s appears twice" % (r["request_id"], r["event"]))
        seen[r["request_id"]][r["event"]] = r
    for request_id, events in seen.items():
        if "ASSIGN" not in events:
            problems.append("%s: no ASSIGN row" % request_id)
        if "DROPOFF" in events and "PICKUP" not in events:
            problems.append("%s: DROPOFF without PICKUP" % request_id)
        if "PICKUP" in events and events["PICKUP"]["time_s"] < events.get("ASSIGN", events["PICKUP"])["time_s"]:
            problems.append("%s: PICKUP before ASSIGN" % request_id)
        if "DROPOFF" in events and "PICKUP" in events \
                and events["DROPOFF"]["time_s"] < events["PICKUP"]["time_s"]:
            problems.append("%s: DROPOFF before PICKUP" % request_id)
        for kind, floor_of in (("ASSIGN", "src"), ("PICKUP", "src"), ("DROPOFF", "dst")):
            if kind in events and events[kind]["floor"] != events[kind][floor_of]:
                problems.append("%s: %s is not at the %s floor" % (request_id, kind, floor_of))
    return problems


def _average(values):
    return sum(values) / len(values) if values else None


def compute_metrics(rows):
    calls = {}
    for r in rows:
        calls.setdefault(r["request_id"], {})[r["event"]] = r

    # 1. Per request id, exactly as the contract defines it
    done = {i: c for i, c in calls.items() if "ASSIGN" in c and "PICKUP" in c and "DROPOFF" in c}
    refused = [i for i, c in calls.items() if "ASSIGN" in c and "PICKUP" not in c]
    waits = [c["PICKUP"]["time_s"] - c["ASSIGN"]["time_s"] for c in done.values()]
    rides = [c["DROPOFF"]["time_s"] - c["PICKUP"]["time_s"] for c in done.values()]
    totals = [c["DROPOFF"]["time_s"] - c["ASSIGN"]["time_s"] for c in done.values()]

    # 2. Per passenger, measured from the first call (R7 and R7.1 are one passenger)
    groups = {}
    for request_id, c in calls.items():
        match = REPEAT_ID.match(request_id)
        base = match.group(1) if match and match.group(1) in calls else request_id
        groups.setdefault(base, []).append(c)
    p_waits, p_totals, unfinished = [], [], 0
    per_elevator = {}
    for attempts in groups.values():
        first = min(c["ASSIGN"]["time_s"] for c in attempts if "ASSIGN" in c)
        last = [c for c in attempts if "DROPOFF" in c]
        if not last:
            unfinished += 1
            continue
        final = last[0]
        p_waits.append(final["PICKUP"]["time_s"] - first)
        p_totals.append(final["DROPOFF"]["time_s"] - first)
        elevator = final["DROPOFF"]["elevator_id"]
        per_elevator[elevator] = per_elevator.get(elevator, 0) + 1

    return {
        "calls": len(calls),
        "repeated_calls": len(refused),
        "per_request": {"finished": len(done), "avg_wait_s": _average(waits),
                        "avg_ride_s": _average(rides), "avg_total_s": _average(totals)},
        "per_passenger": {"passengers": len(p_totals), "unfinished": unfinished,
                          "avg_wait_s": _average(p_waits), "avg_total_s": _average(p_totals),
                          "max_total_s": max(p_totals) if p_totals else None,
                          "per_elevator": dict(sorted(per_elevator.items()))},
    }


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "output.csv"
    rows = load_output(path)
    problems = check_rows(rows)
    print("File:", path)
    if problems:
        print("Problems found (%d):" % len(problems))
        for problem in problems[:20]:
            print("  -", problem)
    m = compute_metrics(rows)
    r, p = m["per_request"], m["per_passenger"]
    print("\nBy request id (contract definition):")
    print("  requests with all three events: %d (calls without PICKUP: %d)"
          % (r["finished"], m["repeated_calls"]))
    print("  avg wait %.1f s, avg ride %.1f s, avg total %.1f s"
          % (r["avg_wait_s"], r["avg_ride_s"], r["avg_total_s"]))
    print("\nBy passenger, from the first call (R7 and R7.1 are one passenger):")
    print("  passengers: %d (not arrived: %d)" % (p["passengers"], p["unfinished"]))
    print("  avg wait %.1f s, avg total %.1f s, longest total %.1f s"
          % (p["avg_wait_s"], p["avg_total_s"], p["max_total_s"]))
    print("  passengers per elevator:", p["per_elevator"])


if __name__ == "__main__":
    main()

"""An experiment: can small changes to our cost formula make the method faster?

    python simulator/tune_cost.py

Our cost is: time of the new passenger + delay to the others. Here we try
    cost = time of the new passenger + alpha * delay to the others + beta * (number of new stops)
with a few values of alpha and beta (3 seeds, the example building, idle parking off).
Result (see docs/testing-strategy.md): the differences are under 1%, so we kept the simple formula.
"""
import copy
import json

import simulation as S
from allocation import LowestAddedTime
from generator import RequestGenerator
from route_planner import RoutePlanner


def tuned(alpha, beta):
    class Tuned(LowestAddedTime):
        def _cost(self, m, new):
            cost, route_time, peak = LowestAddedTime._cost(self, m, new)
            if alpha == 1.0 and beta == 0:
                return cost, route_time, peak
            before, _, _ = self._simulate(m, m.waiting, m.onboard)
            after, _, _ = self._simulate(m, m.waiting + [new], m.onboard)
            delay = sum(after.get(r, route_time) - before[r] for r in before)
            new_time = after.get(new[0], route_time)
            inside = [d for _, d in m.onboard]
            stops_before = RoutePlanner.order_stops(
                m.floor, m.direction, [(s, d) for _, s, d in m.waiting], inside)
            stops_after = RoutePlanner.order_stops(
                m.floor, m.direction, [(s, d) for _, s, d in m.waiting + [new]], inside)
            new_stops = max(0, len(stops_after) - len(stops_before))
            return new_time + alpha * delay + beta * new_stops, route_time, peak
    return Tuned


def main():
    with open(S.CONFIG_PATH, encoding="utf-8") as file:
        base = json.load(file)
    seeds = [1, 2, 3]
    data = {}
    for seed in seeds:
        config = copy.deepcopy(base)
        config["seed"] = seed
        data[seed] = (config, RequestGenerator(config).generate())

    print("alpha  beta  avg total  avg wait   (total per seed)")
    for alpha, beta in [(1.0, 0), (1.5, 0), (2.0, 0), (1.0, 5), (1.0, 10), (1.5, 5), (2.0, 10)]:
        totals, waits = [], []
        for seed in seeds:
            config, requests = data[seed]
            sim = S.Simulation(config, requests, tuned(alpha, beta)(config), parking={})
            sim.run()
            summary = sim.summary()
            totals.append(summary["avg_total_s"])
            waits.append(summary["avg_wait_s"])
        print("%5.1f %5d %10.1f %9.1f   %s" % (alpha, beta, sum(totals) / 3, sum(waits) / 3,
                                               [round(t, 1) for t in totals]), flush=True)


if __name__ == "__main__":
    main()

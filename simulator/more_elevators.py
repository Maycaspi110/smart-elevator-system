"""Does our method stay the best with 2, 3 and 4 elevators?

    python simulator/more_elevators.py

The elevators are identical and stop at every floor. 2 seeds, idle parking off. About 4 minutes.
"""
import copy
import json

import simulation as S
from baselines import ALL
from experiments import elevator
from generator import RequestGenerator

RULES = ["nearest", "least_loaded", "round_robin", "lowest"]
SEEDS = [1, 2]
STARTS = {2: [0, 10], 3: [0, 7, 14], 4: [0, 5, 10, 15]}     # where the elevators start


def main():
    with open(S.CONFIG_PATH, encoding="utf-8") as file:
        example = json.load(file)
    base = example["building"]["elevators"][0]

    print("elevators  rule            avg wait  avg total  repeated")
    for count, starts in STARTS.items():
        config = copy.deepcopy(example)
        config["building"]["elevators"] = [elevator(base, "E%d" % (i + 1), floor, 0.8, 0.3)
                                           for i, floor in enumerate(starts)]
        results = {rule: [] for rule in RULES}
        for seed in SEEDS:
            run_config = copy.deepcopy(config)
            run_config["seed"] = seed
            requests = RequestGenerator(run_config).generate()
            for rule in RULES:
                cls, sweep = ALL[rule]
                sim = S.Simulation(run_config, requests, cls(run_config), parking={}, sweep=sweep)
                sim.run()
                results[rule].append(sim.summary())
        for rule in RULES:
            v = results[rule]
            print("%9d  %-14s %8.1f %10.1f %9.1f" % (
                count, rule, sum(s["avg_wait_s"] for s in v) / len(v),
                sum(s["avg_total_s"] for s in v) / len(v),
                sum(s["repeated_calls"] for s in v) / len(v)), flush=True)
        best_other = min(sum(s["avg_total_s"] for s in v) / len(v)
                         for rule, v in results.items() if rule != "lowest")
        ours = sum(s["avg_total_s"] for s in results["lowest"]) / len(SEEDS)
        print("           ours is %.0f%% faster than the best other rule" %
              (100 * (best_other - ours) / best_other), flush=True)


if __name__ == "__main__":
    main()

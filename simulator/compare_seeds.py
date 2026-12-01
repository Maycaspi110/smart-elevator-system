"""Runs both algorithms on several seeds, with idle parking off and on, and prints the averages.

    python simulator/compare_seeds.py [--seeds 1 2 3 4]

Each seed gives a different set of requests (the generator uses the seed) and different
passengers. About 40 seconds per seed.
"""
import argparse
import copy
import json

from generator import RequestGenerator
from simulation import ALGORITHMS, CONFIG_PATH, run_algorithm


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default=str(CONFIG_PATH))
    parser.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3, 4])
    args = parser.parse_args()

    with open(args.config, encoding="utf-8") as file:
        base = json.load(file)

    results = {}    # (algorithm, parking) -> list of summaries, one per seed
    for seed in args.seeds:
        config = copy.deepcopy(base)
        config["seed"] = seed
        requests = RequestGenerator(config).generate()
        for parking_name, parking in (("off", {}), ("on", None)):
            for name in ALGORITHMS:
                summary = run_algorithm(name, config, requests, parking).summary()
                results.setdefault((name, parking_name), []).append(summary)
        print("seed %d done (%d requests)" % (seed, len(requests)), flush=True)

    print("\n%-9s %-8s %10s %12s %12s" % ("algorithm", "parking", "repeated", "avg wait (s)", "avg total (s)"))
    for (name, parking_name), summaries in results.items():
        n = len(summaries)
        print("%-9s %-8s %10.1f %12.1f %12.1f" % (
            name, parking_name,
            sum(s["repeated_calls"] for s in summaries) / n,
            sum(s["avg_wait_s"] for s in summaries) / n,
            sum(s["avg_total_s"] for s in summaries) / n))
    print("\nAvg total time per seed:")
    for (name, parking_name), summaries in results.items():
        print("  %-9s %-4s %s" % (name, parking_name, [round(s["avg_total_s"], 1) for s in summaries]))


if __name__ == "__main__":
    main()

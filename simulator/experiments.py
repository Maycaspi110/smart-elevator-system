"""Compares all the allocation rules, in several buildings, on several seeds.

    python simulator/experiments.py [--seeds 1 2 3] [--output docs/experiments.md]

Rules: nearest (baseline), round robin, least loaded, random, "Shabbat elevator"
(goes up and down stopping at every floor, ignoring requests), and ours (lowest added time).
Buildings: the example building, two identical elevators, and one fast + one slow elevator.
Idle parking is off here, so that only the allocation rule is compared.
Takes several minutes (about 10 seconds per run).
"""
import argparse
import copy
import json
from pathlib import Path

from baselines import ALL
from generator import RequestGenerator
from simulation import CONFIG_PATH, Simulation

ROOT = Path(__file__).resolve().parent.parent
LABELS = {"nearest": "המעלית הקרובה (בסיס להשוואה)", "round_robin": "לסירוגין (round robin)",
          "least_loaded": "הכי פחות עמוסה", "random": "אקראית",
          "shabbat": "מעלית שבת (עוצרת בכל קומה)", "lowest": "תוספת הזמן הנמוכה ביותר (השיטה שלנו)"}


def elevator(base, elevator_id, initial_floor, speed, acceleration):
    e = copy.deepcopy(base)
    e.update({"id": elevator_id, "floors": {"min": -2, "max": 20}, "initial_floor": initial_floor,
              "max_speed_floors_per_s": speed, "acceleration_floors_per_s2": acceleration})
    return e


def scenarios(example):
    base = example["building"]["elevators"][0]       # E1 of the example
    def building(*elevators):
        config = copy.deepcopy(example)
        config["building"]["elevators"] = list(elevators)
        return config
    return {
        "מבנה הדוגמה (E1 עוצרת בכל הקומות, E2 מהירה יותר אבל מדלגת על קומות)": example,
        "שתי מעליות זהות": building(elevator(base, "E1", 0, 0.8, 0.3),
                                    elevator(base, "E2", 10, 0.8, 0.3)),
        "מעלית מהירה ומעלית איטית (אותן קומות)": building(elevator(base, "E1", 0, 0.4, 0.15),
                                                          elevator(base, "E2", 10, 1.6, 0.6)),
    }


def run(rule, config, requests):
    cls, sweep = ALL[rule]
    sim = Simulation(config, requests, cls(config), parking={}, sweep=sweep)
    sim.run()
    return sim.summary()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default=str(CONFIG_PATH))
    parser.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    parser.add_argument("--output", default=str(ROOT / "docs" / "experiments.md"))
    args = parser.parse_args()

    with open(args.config, encoding="utf-8") as file:
        example = json.load(file)

    lines = ["# ניסויים: השיטה שלנו מול כללים אחרים", "",
             "המסמך נוצר אוטומטית על ידי `python simulator/experiments.py`. הזמנים בשניות, נמדדים מהקריאה "
             "הראשונה ועד ההגעה ליעד, ומחושבים כממוצע על הנוסעים ועל ה-seeds %s. החנייה של מעלית פנויה כבויה." % args.seeds, ""]
    for name, base_config in scenarios(example).items():
        print("\n== " + name, flush=True)
        totals = {rule: [] for rule in ALL}
        for seed in args.seeds:
            config = copy.deepcopy(base_config)
            config["seed"] = seed
            requests = RequestGenerator(config).generate()
            for rule in ALL:
                totals[rule].append(run(rule, config, requests))
            print("  seed %d done (%d requests)" % (seed, len(requests)), flush=True)

        rows = []
        for rule, summaries in totals.items():
            n = len(summaries)
            rows.append((rule, sum(s["avg_wait_s"] for s in summaries) / n,
                         sum(s["avg_total_s"] for s in summaries) / n,
                         sum(s["repeated_calls"] for s in summaries) / n,
                         [round(s["avg_total_s"], 1) for s in summaries]))
        rows.sort(key=lambda r: r[2])
        best_other = min(r[2] for r in rows if r[0] != "lowest")
        ours = [r for r in rows if r[0] == "lowest"][0]

        lines += ["## " + name, "", "| כלל | המתנה ממוצעת | זמן כולל ממוצע | קריאות חוזרות | זמן כולל בכל seed |",
                  "|---|---|---|---|---|"]
        for rule, wait, total, repeated, per_seed in rows:
            mark = "**" if rule == "lowest" else ""
            lines.append("| %s%s%s | %s%.1f%s | %s%.1f%s | %.1f | %s |" % (
                mark, LABELS[rule], mark, mark, wait, mark, mark, total, mark, repeated, per_seed))
        verdict = ("השיטה שלנו המהירה ביותר: מהירה ב-%.0f%% מהטובה ביותר מבין האחרות."
                   % (100 * (best_other - ours[2]) / best_other)) if ours[2] <= best_other else \
                  "השיטה שלנו לא המהירה ביותר כאן: הכלל הטוב ביותר מבין האחרים מהיר ב-%.0f%%." % (
                      100 * (ours[2] - best_other) / ours[2])
        lines += ["", verdict, ""]
        print("  " + verdict, flush=True)
        for rule, wait, total, repeated, _ in rows:
            print("  %-42s wait %7.1f  total %7.1f  repeated %5.1f" % (LABELS[rule], wait, total, repeated), flush=True)

    Path(args.output).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\nWrote", args.output)


if __name__ == "__main__":
    main()

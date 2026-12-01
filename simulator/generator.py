"""Request generator: creates requests.csv from the config JSON and settings.py."""
import csv
import json
import random
from pathlib import Path

import settings

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config" / "example.config.json"
OUTPUT_PATH = ROOT / "requests.csv"


def parse_floors(floors):
    """The contract allows a range {"min", "max"} or a list of floors."""
    if isinstance(floors, dict):
        return set(range(floors["min"], floors["max"] + 1))
    return set(floors)


class RequestGenerator:
    def __init__(self, config):
        self.random = random.Random(config["seed"])
        building = config["building"]
        floors = sorted(parse_floors(building["floors"]))
        served = [parse_floors(e["floors"]) for e in building["elevators"]]
        lobby = building.get("metadata", {}).get("lobby_floor", 0)

        # All trips that at least one elevator can serve
        trips = [(src, dst) for src in floors for dst in floors
                 if src != dst and any(src in s and dst in s for s in served)]
        self.trips = {
            "from_lobby": [t for t in trips if t[0] == lobby],
            "to_lobby": [t for t in trips if t[1] == lobby],
            "between_floors": [t for t in trips if lobby not in t],
        }

    def _choose_trip(self, period):
        kinds = [k for k in self.trips if self.trips[k] and period[k] > 0]
        if not kinds:
            raise ValueError("No possible trips for period " + period["name"])
        weights = [period[k] for k in kinds]
        kind = self.random.choices(kinds, weights=weights)[0]
        return self.random.choice(self.trips[kind])

    def _group_size(self):
        group = settings.GROUP_ARRIVALS
        if self.random.random() < group["probability"]:
            return self.random.randint(group["min_size"], group["max_size"])
        return 1

    def generate(self):
        """Returns a list of requests sorted by time."""
        requests = []
        for period in settings.TRAFFIC_PERIODS:
            end = min(period["end_s"], settings.DURATION_S)
            rate_per_s = period["arrivals_per_min"] / 60
            time = period["start_s"]
            while True:
                # Random gap between arrivals (exponential distribution)
                time += self.random.expovariate(rate_per_s)
                time_s = round(time, 2)
                if time_s >= end:
                    break
                src, dst = self._choose_trip(period)
                for _ in range(self._group_size()):
                    requests.append({
                        "request_id": f"R{len(requests) + 1:04d}",
                        "time_s": time_s,
                        "src": src,
                        "dst": dst,
                    })
        return requests


def save_csv(requests, path):
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=["request_id", "time_s", "src", "dst"])
        writer.writeheader()
        for request in requests:
            writer.writerow({**request, "time_s": f"{request['time_s']:.2f}"})


def main():
    with open(CONFIG_PATH, encoding="utf-8") as file:
        config = json.load(file)
    requests = RequestGenerator(config).generate()
    save_csv(requests, OUTPUT_PATH)
    print(f"Created {len(requests)} requests in {OUTPUT_PATH.name}")


if __name__ == "__main__":
    main()
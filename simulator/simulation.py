"""The simulation: runs the clock, sends requests to an algorithm, and records the results."""
import argparse
import csv
import json
import random
from pathlib import Path

import settings
from allocation import LowestAddedTime, NearestElevator, parse_floors
from elevator import Elevator
from passenger import Passenger

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config" / "example.config.json"
REQUESTS_PATH = ROOT / "requests.csv"
OUTPUT_PATH = ROOT / "output.csv"
GUI_DATA_PATH = ROOT / "gui" / "data.js"

OUTPUT_COLUMNS = ["request_id", "time_s", "src", "dst", "elevator_id", "event", "floor"]
ALGORITHMS = {"nearest": NearestElevator, "lowest": LowestAddedTime}
MAX_EXTRA_TIME_S = 4 * 3600   # stop if elevators are still busy this long after the last request


def check_config(config):
    """The rules the JSON schema cannot check (contract, section 13)."""
    building = config["building"]
    building_floors = parse_floors(building["floors"])
    if not building_floors:
        raise ValueError("the building has no floors")
    lobby = building.get("metadata", {}).get("lobby_floor")
    if lobby is not None and lobby not in building_floors:
        raise ValueError("lobby_floor is not a floor of the building")
    ids = set()
    for e in building["elevators"]:
        if e["id"] in ids:
            raise ValueError("duplicate elevator id " + e["id"])
        ids.add(e["id"])
        floors = parse_floors(e["floors"])
        if not floors:
            raise ValueError(e["id"] + " has no floors (max < min?)")
        if not floors <= building_floors:
            raise ValueError(e["id"] + " has floors that are not in the building")
        if e["initial_floor"] not in floors:
            raise ValueError(e["id"] + ": initial_floor is not one of its floors")
        if e["boarding_time_s"]["min"] > e["boarding_time_s"]["mean"]:
            raise ValueError(e["id"] + ": boarding min is larger than mean")


def check_requests(config, requests):
    served = [parse_floors(e["floors"]) for e in config["building"]["elevators"]]
    for r in requests:
        if r["src"] == r["dst"]:
            raise ValueError(r["request_id"] + ": src and dst are the same")
        if not any(r["src"] in s and r["dst"] in s for s in served):
            raise ValueError(r["request_id"] + ": no elevator serves this trip")


def load_requests(path):
    with open(path, newline="", encoding="utf-8") as file:
        return [{"request_id": row["request_id"], "time_s": float(row["time_s"]),
                 "src": int(row["src"]), "dst": int(row["dst"])}
                for row in csv.DictReader(file)]


def save_output(rows, path):
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=OUTPUT_COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow({**row, "time_s": f"{row['time_s']:.2f}"})


def save_gui_data(config, runs, path, tracks=None, summaries=None, weights=None):
    """Writes what the GUI page needs: the config, the output rows of each algorithm,
    and (for the 3D view) where each elevator was over time.

    A .js file, not .json, so the page also works when opened straight from the disk.
    """
    data = {"config": config, "runs": runs, "tracks": tracks or {}, "summaries": summaries or {},
            "weights": weights or {}}
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as file:
        file.write("window.SIM_DATA = " + json.dumps(data) + ";\n")


def period_at(time_s):
    """Name of the traffic period (from settings.py) at this time, or None."""
    for period in settings.TRAFFIC_PERIODS:
        if period["start_s"] <= time_s < period["end_s"]:
            return period["name"]
    return None


def parking_floor(mode, floors, lobby):
    """Where an idle elevator waits. mode: "lobby", "upper" or None (stay where it is)."""
    floors = sorted(floors)
    if mode == "lobby":
        return lobby if lobby in floors else None
    if mode == "upper":
        upper = floors[len(floors) // 2:]      # the upper half of its floors
        return upper[len(upper) // 2]          # the middle of it
    return None


class Simulation:
    def __init__(self, config, requests, algorithm,
                 door_dwell_s=settings.DOOR_DWELL_S, dt=0.1,
                 parking=None, park_after_idle_s=settings.PARK_AFTER_IDLE_S, sweep=False):
        """parking: {elevator_id: {period_name: "lobby" / "upper" / None}}.
        None means settings.IDLE_PARKING. Use {} so that elevators always stay where they are.
        sweep: "Shabbat mode", every elevator goes up and down stopping at every floor, all the time."""
        check_config(config)
        check_requests(config, requests)
        self.algorithm = algorithm
        self.dt = dt
        self.time = 0.0
        self.parking = settings.IDLE_PARKING if parking is None else parking
        self.park_after_idle_s = park_after_idle_s
        self.lobby = config["building"].get("metadata", {}).get("lobby_floor", 0)
        self._idle_since = {}
        self._tick = 0
        self.sweep = sweep
        self.elevators = {e["id"]: Elevator(e, door_dwell_s)
                          for e in config["building"]["elevators"]}
        if sweep:
            for e in self.elevators.values():
                e.start_sweep()
        self.rows = []
        self.passengers = []     # every passenger object, including repeated calls
        self._refusals = {}      # original request_id -> number of repeated calls
        self._refused = []       # (passenger, elevator) refused, calling again after the doors close
        # For the GUI: [time, position] samples of every elevator (it holds between samples that are equal)
        self.tracks = {i: [[0.0, float(e.current_floor)]] for i, e in self.elevators.items()}
        self._last_pos = {i: float(e.current_floor) for i, e in self.elevators.items()}
        self._was_moving = {i: False for i in self.elevators}

        # Weights and boarding speeds come from the seed only, so every algorithm
        # gets exactly the same passengers.
        rng = random.Random(config["seed"] + 1)
        w = settings.PASSENGER_WEIGHT_KG
        self.requests = sorted(requests, key=lambda r: (r["time_s"], r["request_id"]))
        self._first_passengers = []
        for r in self.requests:
            weight = max(w["min"], rng.gauss(w["mean"], w["std"]))
            self._first_passengers.append(
                Passenger(r["request_id"], r["time_s"], r["src"], r["dst"],
                          weight_kg=weight, boarding_z=rng.gauss(0, 1)))

    def run(self):
        """Runs until everyone arrived. Returns the output rows."""
        self._report_states()
        for p in self._first_passengers:
            self._advance_to(p.time_s)
            self._assign(p, p.time_s)
        last_call = self.time
        while not self._all_idle() or self._refused:
            if self.time > last_call + MAX_EXTRA_TIME_S:
                raise RuntimeError("elevators did not finish serving the passengers")
            self._advance_to(self.time + self.dt)
        self.rows.sort(key=lambda r: (r["time_s"], r["request_id"]))
        return self.rows

    # --- the clock ---

    def _all_idle(self):
        if self.sweep:       # the elevators never stop moving: we are done when nobody is left
            return not any(e.waiting or e.onboard or e._transfer for e in self.elevators.values())
        return all(e.is_idle() for e in self.elevators.values())

    def _advance_to(self, target):
        while target - self.time > 1e-9:
            step = min(self.dt, target - self.time)
            events = []
            for e in self.elevators.values():
                events += e.step(step)
            self.time += step
            self._tick += 1
            self._report_states()
            self._handle(events)
            self._repeat_calls()
            self._park_idle_elevators()
            self._record_tracks(step)

    def _park_idle_elevators(self):
        """An elevator with nothing to do for a few seconds drives to its waiting floor.
        A new request makes it go there instead (see Elevator.add_request)."""
        if self.sweep:
            return
        for e in self.elevators.values():
            policy = self.parking.get(e.id)
            if not policy:
                continue
            if not e.is_idle() or e.parking:
                self._idle_since[e.id] = None
                continue
            if self._idle_since.get(e.id) is None:
                self._idle_since[e.id] = self.time
            elif self.time - self._idle_since[e.id] >= self.park_after_idle_s:
                floor = parking_floor(policy.get(period_at(self.time)), e.floors, self.lobby)
                if floor is not None:
                    e.go_park(floor)

    def _record_tracks(self, step):
        for i, e in self.elevators.items():
            pos = round(e.position(), 3)
            track = self.tracks[i]
            moving = pos != self._last_pos[i]
            if moving and not self._was_moving[i]:
                track.append([round(self.time - step, 2), self._last_pos[i]])   # it stood until now
            if moving and self._tick % 5 == 0:
                track.append([round(self.time, 2), pos])
            if not moving and self._was_moving[i]:
                track.append([round(self.time, 2), pos])                        # it just stopped
            self._was_moving[i] = moving
            self._last_pos[i] = pos

    def _report_states(self):
        for e in self.elevators.values():
            self.algorithm.update_state(e.state())

    def _handle(self, events):
        for time, kind, p, floor in events:
            if kind == "FULL":
                self._refused.append((p, self.elevators[p.elevator_id]))
            else:
                self._row(p, kind, time, floor)

    def _repeat_calls(self):
        """A refused passenger calls again with a new request_id, once the doors have closed.

        (While the doors are open they would be refused again and again.)
        """
        waiting = []
        for p, elevator in self._refused:
            if elevator.door_state == Elevator.CLOSED:
                self._assign(self._repeat_call(p, self.time), self.time)
            else:
                waiting.append((p, elevator))
        self._refused = waiting

    def _repeat_call(self, p, time):
        original = p.request_id.split(".")[0]
        self._refusals[original] = self._refusals.get(original, 0) + 1
        again = Passenger("%s.%d" % (original, self._refusals[original]), time,
                          p.src, p.dst, p.weight_kg, p.boarding_z)
        again.first_call_time_s = p.first_call_time_s   # time is measured from the first call
        return again

    def _assign(self, p, time):
        self.passengers.append(p)
        response = self.algorithm.allocate(
            {"request_id": p.request_id, "time_s": time, "src": p.src, "dst": p.dst})
        elevator = self.elevators[response["elevator_id"]]
        elevator.add_request(p)    # raises if the elevator does not stop at src and dst
        self._row(p, "ASSIGN", time, p.src)

    def _row(self, p, event, time, floor):
        self.rows.append({"request_id": p.request_id, "time_s": time, "src": p.src,
                          "dst": p.dst, "elevator_id": p.elevator_id,
                          "event": event, "floor": floor})

    # --- results ---

    def weights(self):
        """{request_id: weight in kg} of every passenger (for the GUI)."""
        return {p.request_id: round(p.weight_kg, 1) for p in self.passengers}

    def summary(self):
        """Average times in seconds, measured from each passenger's first call."""
        arrived = [p for p in self.passengers if p.dropoff_time_s is not None]
        totals = [p.total_time() for p in arrived]
        waits = [p.pickup_time_s - p.first_call_time_s for p in arrived]
        return {"passengers": len(arrived),
                "repeated_calls": sum(self._refusals.values()),
                "avg_wait_s": sum(waits) / len(waits),
                "avg_total_s": sum(totals) / len(totals),
                "max_total_s": max(totals)}


def run_algorithm(name, config, requests, parking=None):
    sim = Simulation(config, requests, ALGORITHMS[name](config), parking=parking)
    sim.run()
    return sim


def main():
    parser = argparse.ArgumentParser(description="Compare the allocation algorithms.")
    parser.add_argument("--config", default=str(CONFIG_PATH))
    parser.add_argument("--requests", default=str(REQUESTS_PATH))
    parser.add_argument("--output", default=str(OUTPUT_PATH),
                        help="where to write output.csv (our method)")
    parser.add_argument("--esp", metavar="HOST:PORT",
                        help="also run our method on the ESP32 (or a pretend one) and check "
                             "that it makes the same decisions")
    args = parser.parse_args()

    with open(args.config, encoding="utf-8") as file:
        config = json.load(file)
    requests = load_requests(args.requests)

    print("%-9s %-12s %10s %9s %12s %13s %13s" %
          ("algorithm", "idle parking", "passengers", "repeated",
           "avg wait (s)", "avg total (s)", "max total (s)"))
    runs, tracks, summaries, weights = {}, {}, {}, {}
    for parking_name, parking in (("off", {}), ("on", None)):
        for name in ALGORITHMS:
            sim = run_algorithm(name, config, requests, parking)
            s = sim.summary()
            print("%-9s %-12s %10d %9d %12.1f %13.1f %13.1f" %
                  (name, parking_name, s["passengers"], s["repeated_calls"],
                   s["avg_wait_s"], s["avg_total_s"], s["max_total_s"]))
            if parking_name == "on":       # the files show the configured behavior
                runs[name], tracks[name], summaries[name] = sim.rows, sim.tracks, s
                weights.update(sim.weights())
                if name == "lowest":
                    save_output(sim.rows, args.output)
    # The other rules, only for the GUI (the experiments are in experiments.py)
    from baselines import ALL as RULES
    for name, (cls, sweep) in RULES.items():
        if name not in runs:
            sim = Simulation(config, requests, cls(config), sweep=sweep)
            sim.run()
            runs[name], tracks[name], summaries[name] = sim.rows, sim.tracks, sim.summary()
            weights.update(sim.weights())
            print("%-12s (for the GUI) avg wait %.1f s, avg total %.1f s" %
                  (name, summaries[name]["avg_wait_s"], summaries[name]["avg_total_s"]))
    save_gui_data(config, runs, GUI_DATA_PATH, tracks, summaries, weights)
    print("Wrote", args.output, "and", GUI_DATA_PATH)
    if args.esp:
        from esp_link import RemoteAllocator
        host, port = args.esp.rsplit(":", 1)
        remote = RemoteAllocator(config, host, int(port))
        sim = Simulation(config, requests, remote)
        sim.run()
        remote.close()
        print("On the ESP32: %d requests answered. Same result as on the PC: %s" %
              (remote.requests_sent, sim.rows == runs["lowest"]))


if __name__ == "__main__":
    main()

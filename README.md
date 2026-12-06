# Smart Elevator System

Assignment 3 in the Introduction to Software Engineering course (Ariel University): an end-to-end elevator allocation system. A simulator of a building with elevators, an algorithm that decides which elevator serves each request, a graphical display (GUI), and the algorithm also runs on an ESP32.

Passengers use **destination dispatch**: they enter their destination floor before they get in, and the system picks the elevator. The goal is to minimize the average time from the call until arrival at the destination.

## Demo (GUI)
**[Open the demo in your browser](https://maycaspi110.github.io/smart-elevator-system/)** (a page served directly from GitHub Pages, nothing to install).

What you see: a 3D building that shows two allocation rules side by side, on the same passengers. A menu above each building lets you choose a rule (five rules), with a short explanation of its behavior below it. People wait on a floor with their destination floor above their head, and each elevator shows its number of passengers and its weight. The "Compare all rules" button shows a summary table.

If the link does not open, you can run it on your computer: `python simulator/open_gui.py` (opens `gui/index.html` in the browser).

**Note:** the comparison table in the GUI covers a single hour only (seed 42), and there the "least loaded" rule is almost equal to our method (77.7 vs 78.8 seconds). The fair comparison is the averages over several seeds and buildings, in the "Results" section below.

![Example from the assignment: three algorithms side by side](docs/images/example.png)

*Example from the assignment: three allocation methods on the same building. We built a comparison of the same kind, for five methods.*

## How it works

```mermaid
flowchart LR
    G[Request generator] -- requests.csv --> S[Simulator]
    S -- Request --> A[Allocation algorithm]
    A -- "Response: request_id + elevator_id" --> S
    S -- ElevatorState --> A
    S -- output.csv --> R[Results / GUI]
```

1. The generator creates `requests.csv` from the configuration file (JSON) and its seed.
2. When a request's time comes, the simulator sends it to the algorithm.
3. The algorithm answers which elevator to use. The allocation is final.
4. The simulator moves the elevators, opens doors, and lets passengers in and out.
5. The simulator reports the state of the elevators to the algorithm, which corrects its internal model.

## Our method in brief
For each request, the algorithm **simulates** what would happen in each elevator if it took the passenger, and picks the one that adds the least time:

**cost = the new passenger's time + the delay it causes to passengers already on their way**

Example (from the test in `tests/test_allocation.py`): two elevators that stop at all floors. E1 is at floor 3 on its way to floor 20 with two passengers, and E2 is idle at floor 10. A new passenger wants to go from floor 5 to floor 6.

| Elevator | New passenger | Delay to others | Cost |
|---|---|---|---|
| E1 | Arrives quickly (it is close) | Both passengers are delayed by an extra stop | High (about 64 s) |
| E2 | A bit slower | None | **Low (about 23 s)** |

- **The baseline (nearest elevator)** sends to E1.
- **Our method** sends to E2, because it adds less total time.

This exact case is in `tests/test_allocation.py`. Full details: [docs/allocation-method.md](docs/allocation-method.md).

This is how to use the algorithm (with the contract's example file):

```python
from allocation import LowestAddedTime

algorithm = LowestAddedTime(config)          # config: the contract's JSON dictionary
algorithm.update_state({"elevator_id": "E1", "time_s": 1.0, "floor": 0, "queue": []})
algorithm.allocate({"request_id": "R1", "time_s": 2.0, "src": 5, "dst": 6})
# -> {"request_id": "R1", "elevator_id": "E1"}   (in the example building only E1 stops at floors 5 and 6)
```

### Capacity: weight and number of passengers
The contract has both `max_weight_kg` and `max_persons`. The elevator is full when either one reaches its maximum. **The real limit is weight:** the elevator weighs those who enter, and if they exceed it, the last one to enter gets out and calls again. Before boarding, the algorithm does not know how much a passenger weighs, so it estimates the room by the number of passengers, and if the elevator reports its weight (`load_kg`), also by weight, assuming 75 kg per passenger. In the example: 13 passengers of about 70 kg are about 910 kg, under 1000, so the passenger count reaches its limit first, and weight almost never decides.

## Results
Average total time (seconds, from the first call until arrival), in three buildings, averaged over 3 seeds. **Our method is the fastest in all of them:**

| Rule | Example building | Two identical elevators | Fast and slow elevator |
|---|---|---|---|
| **Lowest added time (ours)** | **73.3** | **70.8** | **65.6** |
| Nearest elevator (baseline) | 101.1 | 83.4 | 95.5 |
| Least loaded | 80.2 | 85.6 | 93.3 |
| Round robin | 123.1 | 88.0 | 103.1 |
| Random | 125.4 | 92.1 | 107.8 |

In addition, averaged over 4 seeds in the example building, ours versus the baseline with parking of an idle elevator:

| Method | Average wait (s) | Average total time (s) | Repeated calls |
|---|---|---|---|
| Nearest elevator | 60.3 | 100.4 | 2.2 |
| **Ours** | **41.0** | **71.7** | **0** |

That is about 29% faster. Parking an idle elevator made almost no difference (less than a second), and changing the cost formula did not give a convincing improvement. Summary: [docs/results.md](docs/results.md). The experiments and full numbers: [docs/testing-strategy.md](docs/testing-strategy.md) and [docs/experiments.md](docs/experiments.md).

## The algorithm on ESP32
The same algorithm runs on an ESP32 with MicroPython: in the free online Wokwi simulator (the console at the bottom right shows the decisions) and on a physical ESP32-C6-Zero over WiFi. Details and instructions: [esp32/README.md](esp32/README.md).

![The algorithm running on ESP32 with MicroPython in the Wokwi simulator](docs/images/wokwi-esp32-run.png)

![Full simulation against the physical ESP32-C6: 232 requests answered, same result as on the PC](docs/images/esp32-real-board-run.png)

![The board's own console in Thonny: one line per decision](docs/images/esp32-board-console.png)

The WiFi link was first tested against a mock board on the computer. We also ran it on a **physical board**: an ESP32-C6-Zero with MicroPython v1.29.0, connected over WiFi (a phone hotspot at 2.4 GHz) to the simulation on a PC. All 232 requests of the hour were answered by the board, and the output was identical to the run on the PC. Each decision took 70 ms on average (median 45 ms, 95% under 221 ms, longest 403 ms), including the WiFi round trip.

## Project structure

| Path | Contents |
|---|---|
| `docs/CONTRACT.md` | The class's shared contract (the JSON formats). We did not change it |
| `docs/problem.md` | Definition of the optimization problem |
| `docs/high-level-design.md` | Components, data flow, sensors |
| `docs/low-level-design.md` | Classes and their public methods |
| `docs/allocation-method.md` | The allocation method |
| `docs/testing-strategy.md` | How we test, and the experiments we ran |
| `docs/results.md` | Summary of the results |
| `docs/benchmark-crites-barto.md` | Comparison with the published results of Crites & Barto (1998), on a rebuilt version of their setup |
| `docs/comparison-with-paper-4.md` | The closest paper (deep reinforcement learning against Nearest, Round Robin, Idle-Wait): how it differs from our method, and how we do against the same rules |
| `docs/comparison-with-paper-2.md` | Summary of one of the assignment's papers, how our approach differs, and a comparison |
| `docs/related-work.md` | The papers listed in the assignment: what we could verify and how they relate to our method |
| `docs/light-load-parking.md` | Does parking an idle elevator help when the building is quiet (related to one of those papers) |
| `docs/experiments.md` | Our method versus four other rules, in three buildings (generated automatically) |
| `config/example.config.json` | Example building and elevators (per the contract) |
| `simulator/generator.py` | Creates `requests.csv` |
| `simulator/settings.py` | Our additions that are not in the contract (example values) |
| `simulator/motion.py` | Acceleration, speed and deceleration calculations |
| `simulator/route_planner.py` | Stop order according to LOOK |
| `simulator/passenger.py`, `simulator/elevator.py` | The simulated elevator and passengers |
| `simulator/allocation.py` | The two allocation methods: the baseline and our method |
| `simulator/baselines.py` | Simple rules for comparison (round robin, least loaded, random) |
| `simulator/simulation.py` | Runs the clock, sends requests, writes `output.csv` and `gui/data.js` |
| `simulator/metrics.py` | Computes metrics from `output.csv` only |
| `simulator/benchmark_crites.py` | Rebuilds the Crites & Barto setup and compares our rules with their published tables |
| `simulator/light_load_parking.py` | Parking of idle elevators under light load, writes `docs/light-load-parking.md` |
| `simulator/experiments.py` | Compares all the rules in three buildings and writes `docs/experiments.md` |
| `simulator/compare_seeds.py`, `more_elevators.py`, `tune_cost.py` | Experiments: several seeds, several elevators, cost tuning |
| `simulator/esp_link.py` | The computer's side of the link to the ESP32 |
| `simulator/open_gui.py` | Opens the GUI in the browser |
| `esp32/README.md` | How to run the algorithm on an ESP32: Wokwi, a mock board, a physical board |
| `esp32/` | What runs on the ESP32 (server, brain, demo) and instructions |
| `gui/` | The 3D display (`index.html`, data, the three.js library) |
| `tests/` | 107 automated tests |

## Running
Requires Python 3. From the project folder (on Windows you can use `py` instead of `python`):

```
python simulator/generator.py       # creates requests.csv
python simulator/simulation.py      # runs the rules on the same requests, writes output.csv and gui/data.js (about two minutes)
python simulator/open_gui.py        # opens the GUI in the browser
python simulator/metrics.py         # metrics from output.csv only
python simulator/compare_seeds.py   # several seeds, parking on and off (about three minutes)
python simulator/experiments.py     # all the rules, three buildings (about a quarter of an hour)
python esp32/server.py              # mock ESP32 (in another window)...
python simulator/simulation.py --esp 127.0.0.1:8266   # ...and the simulation queries it
python -m unittest discover tests   # the tests
```

If the GUI opens as text instead of a page, it was opened in an editor and not in a browser. In PyCharm: right-click `gui/index.html`, then Open in, then Browser.

## Our additions to the contract (`simulator/settings.py`)
The contract was not changed. Everything the class did not define and that we need is in `simulator/settings.py`. These are example values that we added (not agreed in class), and they can be changed freely.

| Setting | Meaning |
|---|---|
| `DURATION_S` | For how long new requests are generated (seconds) |
| `DOOR_DWELL_S` | The door closes after this many seconds with no one passing through (simulates the door sensor) |
| `PASSENGER_WEIGHT_KG` | Passenger weight, random (mean, standard deviation, minimum). Simulates the weight sensor |
| `GROUP_ARRIVALS` | Some arrivals are groups (2 to 4 people) with the same source and destination floor |
| `TRAFFIC_PERIODS` | Traffic over time: morning peak (going up from the lobby), a regular period, evening peak (going down to the lobby), with arrivals per minute |
| `PARK_AFTER_IDLE_S` | An idle elevator (doors closed, nothing to do) waits this long, then goes to its waiting floor |
| `IDLE_PARKING` | For each elevator and each period: `"lobby"`, `"upper"` (the middle of the upper half of its floors) or `None` (stays). Now: E1 in the lobby in the morning and upstairs in the evening, E2 stays |

Parking is behavior of the elevator, not of the algorithm (the contract has no message that moves an elevator without a request), so it is the same for every allocation rule. The algorithm does not see these settings, except for `DOOR_DWELL_S`, which it uses as an estimate (default 3 s).

## Design decisions
- **Two elevators in the example.** We tested 2, 3 and 4 elevators: more elevators speed up all the rules, but our method stays the fastest by a similar margin (16% to 24%, see experiment 9 in [docs/testing-strategy.md](docs/testing-strategy.md)). So the number of elevators does not change the conclusion, and we kept the example small.
- **Python,** written in a style that also suits ESP32 with MicroPython.
- **The contract was not changed** (the class's original version). Our additions are only in `settings.py`.
- **The algorithm does not receive** future requests, nor the passengers' weight in advance.
- **A passenger who could not get in** sends a new request with a new `request_id`. The algorithm sees it as a separate request, and the simulator keeps the link and measures from the first call.

## Status against the assignment items

| # | Item | Where |
|---|---|---|
| 1 | Repo | GitHub |
| 2 | Definition of the optimization problem | `docs/problem.md` |
| 3 | High-level design | `docs/high-level-design.md` |
| 4 | Low-level design | `docs/low-level-design.md` |
| 5 | Allocation method | `docs/allocation-method.md`, `simulator/allocation.py` |
| 6 | Simulation parameters in JSON (agreed in class) | `docs/CONTRACT.md`, `config/example.config.json`, and our additions in `simulator/settings.py` |
| 7 | Request list by time, and a generator | `simulator/generator.py`, `requests.csv` |
| 8 | Full simulation and GUI | `simulator/simulation.py`, `gui/` |
| 9 | Testing strategy | `docs/testing-strategy.md`, `tests/` |
| 10 | Simulator output in the same format, with a row for each stop | `output.csv` (contract format) |
| 11 | The algorithm on ESP32 | `esp32/` (MicroPython demo in Wokwi, a mock board, and a physical ESP32-C6 over WiFi) |
| 12 | Summary of the results | `docs/results.md`, `docs/related-work.md`, `docs/comparison-with-paper-4.md`, `docs/comparison-with-paper-2.md`, `docs/benchmark-crites-barto.md` |

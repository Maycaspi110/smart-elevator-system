# Smart Elevator System

Course assignment 3 (Introduction to Software Engineering, Ariel University):
an end-to-end smart elevator system. A simulator, an allocation algorithm that decides
which elevator serves each request, and later an ESP32 that runs the same algorithm.

Passengers use **destination dispatch**: they enter the target floor before boarding,
and the system picks the elevator. The goal is to minimize the average time from the call
until arriving at the destination.

![Example of an elevator simulation: three algorithms side by side](docs/images/example.png)

*Example from the assignment: three allocation methods compared on the same building. We build the same kind of comparison, for our two methods.*

## How it works

```mermaid
flowchart LR
    G[Request Generator] -- requests.csv --> S[Simulator]
    S -- Request --> A[Allocation Algorithm]
    A -- Response: request_id + elevator_id --> S
    S -- ElevatorState --> A
    S -- output.csv --> R[Results / GUI]
```

1. The generator creates `requests.csv` from the config JSON and its seed.
2. When a request's time arrives, the simulator sends it to the algorithm.
3. The algorithm answers with the elevator to use. The assignment is final.
4. The simulator moves the elevators, opens doors, and moves passengers in and out.
5. The simulator reports elevator states to the algorithm, which corrects its own model.

## Example

An office building. E1 is near the passenger (floor 0) but carries 3 people to floor 20.
E2 is idle at floor 15. A new passenger wants to go from floor 5 to floor 6.

| Elevator | New passenger | Delay to others | Cost |
|---|---|---|---|
| E1 | fast: it is close | 3 people wait for an extra stop | high |
| E2 | slower: farther away | none | **lower** |

- **Baseline (nearest)** picks E1.
- **Our method (lowest added time)** picks E2, because it adds less total time.

This exact case is in `tests/test_allocation.py`.

```python
from allocation import LowestAddedTime

algorithm = LowestAddedTime(config)          # config: the contract's JSON, as a dict
algorithm.update_state({"elevator_id": "E1", "time_s": 1.0, "floor": 0, "queue": [20]})
algorithm.allocate({"request_id": "R1", "time_s": 2.0, "src": 5, "dst": 6})
# -> {"request_id": "R1", "elevator_id": "E2"}
```

## Project structure

| Path | Content |
|---|---|
| `docs/CONTRACT.md` | The shared class contract (JSON formats). Not changed by us |
| `docs/problem.md` | The optimization problem |
| `docs/high-level-design.md` | Components, data flow, sensors |
| `docs/low-level-design.md` | Classes and their public methods |
| `docs/allocation-method.md` | The allocation method |
| `docs/testing-strategy.md` | How we test, and the experiments we ran |
| `docs/results.md` | Short summary of the results |
| `docs/experiments.md` | Our method against five other rules, in three buildings (generated) |
| `config/example.config.json` | Example building and elevators |
| `simulator/generator.py` | Creates `requests.csv` |
| `simulator/settings.py` | Our additions that are not in the contract (example values) |
| `simulator/motion.py` | Acceleration, speed and braking calculations |
| `simulator/route_planner.py` | Stop order by the LOOK rule |
| `simulator/passenger.py`, `simulator/elevator.py` | The simulated elevator and passengers |
| `simulator/allocation.py` | The two allocation algorithms |
| `simulator/simulation.py` | Runs the clock, sends requests, writes `output.csv` and `gui/data.js` |
| `simulator/metrics.py` | Computes the metrics from an `output.csv` file alone |
| `simulator/compare_seeds.py` | Compares the algorithms on several seeds |
| `simulator/baselines.py` | Simple rules to compare with (round robin, least loaded, random, Shabbat elevator) |
| `simulator/more_elevators.py` | Checks our method with 2, 3 and 4 elevators |
| `simulator/tune_cost.py` | An experiment: tuning our cost formula (did not help) |
| `simulator/experiments.py` | Compares all the rules in three buildings: writes `docs/experiments.md` |
| `simulator/esp_link.py` | PC side of the ESP32 link: asks the board for each decision |
| `esp32/` | What runs on the ESP32 (server, brain, demo) and how to use it: see `esp32/README.md` |
| `gui/index.html` | 3D replay of both algorithms side by side in the browser |
| `tests/` | Unit tests |

## Running

Python 3 is needed. From the project folder:

```
python simulator/generator.py     # creates requests.csv
python simulator/simulation.py    # runs both algorithms on the same requests, writes output.csv
python simulator/metrics.py       # metrics from output.csv alone
python simulator/compare_seeds.py # several seeds, parking on and off (about 3 minutes)
python simulator/experiments.py   # all the rules, three buildings (about 15 minutes)
python esp32/server.py            # a pretend ESP32 (in another terminal)...
python simulator/simulation.py --esp 127.0.0.1:8266   # ...and the simulation asking it
python -m unittest discover tests
```

The simulation prints a comparison table (passengers, repeated calls, average wait and total time) and writes `output.csv` for our method. It takes about 20 seconds.

**GUI:** run `python simulator/open_gui.py`. It opens `gui/index.html` in your default web browser (and runs the simulation first if there is no data yet). No server is needed.
If you prefer to open the file yourself: it must open in a *browser* (Chrome, Edge...). In PyCharm, right-click `gui/index.html`, then *Open in*, then *Browser*. If it opens as text, it was opened in an editor, not a browser. It shows a 3D building (three.js, MIT license, included in `gui/lib`) and replays two allocation rules side by side on the same requests (the baseline and ours at first). The menu above each building lets you pick any of the six rules: nearest, ours, least loaded, round robin, random, or the Shabbat elevator. The **Compare all** button shows the numbers of all of them. The table in the GUI is for one hour (seed 42, idle parking on). In that one hour "least loaded" is about as good as ours (77.7 against 78.8 seconds). The fair comparison is the average over several seeds and buildings, in `docs/experiments.md`, where ours is the fastest in all three buildings. People wait at their floor with their destination above their head. There are play/pause, speed and a time slider. `gui/flat.html` is a simpler 2D version. Run the simulation again to refresh its data (`gui/data.js`).

(On Windows, use `py` if `python` is not found.)

## Status

| Step | State |
|---|---|
| Repo, problem definition, designs | Done |
| Request generator | Done |
| Elevator (motion, doors, load) | Done |
| Allocation algorithms (baseline and ours) | Done |
| Simulation and `output.csv` | Done |
| GUI (`gui/index.html`) | Done |
| ESP32 (`esp32/`) | The algorithm ran on MicroPython in the Wokwi simulator; the WiFi link was tested against a pretend board; not run on a physical board yet |
| Results | Planned |

## Our additions to the contract (`simulator/settings.py`)
The contract is not changed. Everything the class did not define, and we need, is in `simulator/settings.py`. These are example values, not agreed with the class, and can be changed freely.

| Setting | Meaning |
|---|---|
| `DURATION_S` | How long new requests are created (seconds) |
| `DOOR_DWELL_S` | The door closes after this many seconds with no one passing through it (simulates the door sensor) |
| `PASSENGER_WEIGHT_KG` | Passenger weight, random (mean, std, min). Simulates the load sensor |
| `GROUP_ARRIVALS` | Some arrivals are groups (2-4 people) with the same source and destination |
| `TRAFFIC_PERIODS` | Traffic over time: morning peak (up from the lobby), regular, evening peak (down to the lobby), with arrivals per minute |
| `PARK_AFTER_IDLE_S` | An idle elevator (doors closed, nothing to do) waits this long, then drives to its waiting floor |
| `IDLE_PARKING` | Per elevator and per traffic period: `"lobby"`, `"upper"` (middle of the upper half of its floors) or `None` (stays). Now: E1 goes to the lobby in the morning and up in the evening, E2 stays |

Idle parking is a behavior of the elevator, not of the algorithm (the contract has no message that moves an elevator without a request), so it is the same for both algorithms.
The algorithm never sees these settings, except `DOOR_DWELL_S`, which it uses as an estimate (default 3 s).

## The algorithm on an ESP32
The same algorithm running on an ESP32 with MicroPython (in the free Wokwi online simulator). The console at the bottom right shows the decisions. Details and steps: [esp32/README.md](esp32/README.md).

![The algorithm running on an ESP32 with MicroPython in the Wokwi simulator](docs/images/wokwi-esp32-run.png)

## Results so far (full summary: [docs/results.md](docs/results.md))
Average total time (seconds) of five other rules against ours, in three buildings (3 seeds). Ours is the fastest in all of them:

| Rule | Example building | Two identical elevators | One fast, one slow |
|---|---|---|---|
| **Lowest added time (ours)** | **71.9** | **70.1** | **65.6** |
| Nearest elevator (baseline) | 101.6 | 82.8 | 97.1 |
| Least loaded | 80.2 | 85.6 | 93.3 |
| Round robin | 123.1 | 88.0 | 103.1 |
| Random | 125.4 | 92.1 | 107.8 |
| Shabbat elevator | 490.5 | 520.7 | 463.6 |

The table below is the baseline against ours with idle parking, over 4 seeds in the example building:
Average over 4 seeds (about 260 requests each), the example building with 2 elevators:

| Algorithm | Idle parking | Avg wait (s) | Avg total time (s) | Repeated calls |
|---|---|---|---|---|
| Nearest (baseline) | off | 60.2 | 101.2 | 1.2 |
| Lowest added time (ours) | off | 40.6 | 71.4 | 0 |
| Nearest (baseline) | on | 59.8 | 100.2 | 1.5 |
| Lowest added time (ours) | on | 41.0 | 71.7 | 0 |

Our method is about 28% faster in total time, on every seed we ran. Idle parking made almost no difference here (under 1 second either way), probably because the elevators are rarely idle during the peaks. These are early numbers: one building and one traffic pattern.

## Design decisions
- **Two elevators in the example.** We checked 2, 3 and 4 elevators: more elevators make every rule faster, but our method stays the fastest by a similar margin (17% to 24%, see `docs/testing-strategy.md`, experiment 9). So the number of elevators does not change the conclusion, and we keep the example small with two.
- **Capacity: weight is the real limit, the number of persons is an estimate.** The contract gives both `max_weight_kg` and `max_persons`. The elevator is full when either one is reached. The elevator measures the weight (as people walk in), and if it is over the limit the last person leaves and calls again. The algorithm never knows a passenger's weight before they board, so it estimates the free room from the number of persons. In our example, 13 persons of about 70 kg is 910 kg, below the 1000 kg limit, so the number of persons is reached first and weight rarely decides.
- Python, written to also run on the ESP32 with MicroPython.
- The contract is not changed. Our additions are only in `settings.py`.
- The algorithm never receives future requests or passenger weights.
- If a passenger cannot get in, a new request with a new `request_id` is sent. The simulator keeps the link and measures from the first call.

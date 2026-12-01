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
| `config/example.config.json` | Example building and elevators |
| `simulator/generator.py` | Creates `requests.csv` |
| `simulator/settings.py` | Our additions that are not in the contract (example values) |
| `simulator/motion.py` | Acceleration, speed and braking calculations |
| `simulator/route_planner.py` | Stop order by the LOOK rule |
| `simulator/passenger.py`, `simulator/elevator.py` | The simulated elevator and passengers |
| `simulator/allocation.py` | The two allocation algorithms |
| `simulator/simulation.py` | Runs the clock, sends requests, writes `output.csv` and `gui/data.js` |
| `gui/index.html` | 3D replay of both algorithms side by side in the browser |
| `tests/` | Unit tests |

## Running

Python 3 is needed. From the project folder:

```
python simulator/generator.py     # creates requests.csv
python simulator/simulation.py    # runs both algorithms on the same requests, writes output.csv
python -m unittest discover tests
```

The simulation prints a comparison table (passengers, repeated calls, average wait and total time) and writes `output.csv` for our method. It takes about 20 seconds.

**GUI:** open `gui/index.html` in a browser (double click, no server needed). It shows a 3D building (three.js, MIT license, included in `gui/lib`) and replays the baseline and our method side by side on the same requests. People wait at their floor with their destination above their head. There are play/pause, speed and a time slider. `gui/flat.html` is a simpler 2D version. Run the simulation again to refresh its data (`gui/data.js`).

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
| ESP32 | Planned |
| Results | Planned |

## Design decisions
- Python, written to also run on the ESP32 with MicroPython.
- The contract is not changed. Our additions are only in `settings.py`.
- The algorithm never receives future requests or passenger weights.
- If a passenger cannot get in, a new request with a new `request_id` is sent. The simulator keeps the link and measures from the first call.

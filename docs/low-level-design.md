# Low-Level Design

The files are in `simulator/` (code and code comments are in English, as usual). The data passed between components follows [CONTRACT.md](CONTRACT.md).

## Main classes

```mermaid
classDiagram
    class Simulation {
        +run()
        +summary()
        +weights()
    }
    class Elevator {
        +add_request(passenger)
        +step(dt)
        +state()
        +queue()
        +go_park(floor)
    }
    class Passenger
    class RoutePlanner {
        +order_stops(...)$
    }
    class Allocator {
        +update_state(state)
        +allocate(request)
    }
    class ElevatorModel
    class NearestElevator
    class LowestAddedTime
    class RoundRobin
    class LeastLoaded
    class RandomChoice
    class RemoteAllocator {
        +update_state(state)
        +allocate(request)
        +close()
    }
    class Node {
        +handle(message)
    }
    class RequestGenerator {
        +generate()
    }
    Simulation o-- Elevator
    Simulation --> Allocator : asks
    Simulation --> RemoteAllocator : or asks
    Elevator o-- Passenger
    Elevator ..> RoutePlanner
    Allocator o-- ElevatorModel
    Allocator ..> RoutePlanner
    Allocator <|-- NearestElevator
    Allocator <|-- LowestAddedTime
    Allocator <|-- RoundRobin
    Allocator <|-- LeastLoaded
    Allocator <|-- RandomChoice
    RemoteAllocator ..> Node : WiFi
    Node o-- Allocator
    RequestGenerator ..> Simulation : requests.csv
```

## generator.py
`RequestGenerator(config)` creates the list of requests from the config file (the `seed`, floors and elevators) and from `settings.py` (traffic periods, groups). `generate()` returns a time-sorted list of requests `{request_id, time_s, src, dst}`, and `save_csv(requests, path)` writes them to `requests.csv` in the contract format. Only trips that at least one elevator serves are chosen (rule 6 in the contract). The same config file with the same `seed` always gives the same requests.

## motion.py (functions)
| Function | Purpose |
|---|---|
| `travel_time(distance_floors, max_speed, acceleration)` | Seconds for a trip that starts and ends at rest |
| `braking_start_time(distance_floors, max_speed, acceleration)` | How many seconds after departure braking begins |
| `distance_covered(elapsed, distance_floors, max_speed, acceleration)` | How many floors the elevator has covered after `elapsed` seconds |

## route_planner.py
`RoutePlanner.order_stops(current_floor, direction, waiting, onboard)` returns the stop floors in LOOK order.
- `waiting`: list of `(src, dst)` for passengers not yet picked up
- `onboard`: list of destination floors of passengers already in the elevator
- `direction`: `UP`, `DOWN` or `IDLE`

## passenger.py
`Passenger(request_id, time_s, src, dst, weight_kg, boarding_z)`: the simulator's view of a passenger. The algorithm does not see it.
`total_time()` measures from the first call, even if the call was repeated.

## elevator.py
`Elevator(config, door_dwell_s)`: a simulated elevator.
| Method | Purpose |
|---|---|
| `add_request(passenger)` | Assigns a passenger to this elevator |
| `step(dt)` | Advances `dt` seconds. Returns events `(time, "PICKUP" / "DROPOFF" / "FULL", passenger, floor)` |
| `state()` | Returns `ElevatorState` (a dict), including `persons` and `load_kg` |
| `queue()` | The planned stops, in LOOK order. Also includes a passenger who is in the middle of boarding, so the queue is never briefly empty |
| `is_idle()`, `is_overloaded()` | State checks. Driving to a parking floor counts as "idle" |
| `go_park(floor)` | An idle elevator drives to a waiting floor with its doors closed. A new request makes it drive to that request, and if the request is behind it, it stops at the first possible floor and then turns back |
| `position()` | Exact position in floors (fractional while moving), for the GUI |

## allocation.py
All allocation rules (the two methods here, and the three rules in `baselines.py`) have the same two operations, so they can be swapped. All of them take the contract's config dict in the constructor.
| Class | Purpose |
|---|---|
| `Allocator` | Base class. Holds one `ElevatorModel` per elevator |
| `NearestElevator` | Baseline for comparison: the elevator nearest to `src` (that is not expected to be full) |
| `LowestAddedTime` | Our method: the lowest cost (new passenger's time + delay to others) |

| Method | Purpose |
|---|---|
| `update_state(state)` | Receives an `ElevatorState` and corrects the model |
| `allocate(request)` | Receives a `Request`, returns a `Response`, and records the assignment |

`ElevatorModel` has `floor`, `direction`, `waiting` (a list of `(request_id, src, dst)`), `onboard` (a list of `(request_id, dst)`), `load_kg` (the latest weight-sensor reading, if any) and `max_weight_kg`.

How the model is inferred, since `ElevatorState` has no direction and no passenger list:
- The direction is set from the current report only: from the first stop in `queue` (and if the elevator is already there, from the stop after it). An empty queue means idle.
- A waiting passenger whose `src` has left the queue is considered to have boarded.
- A passenger on board whose `dst` has left the queue is considered to have exited.
- If `persons` is reported and is lower than what the model counts, the extras were rejected (the elevator is full).
- A report older than the latest one is ignored.

The estimate: the LOOK route is scanned stop by stop, and at each stop we compute travel, door opening, boarding and exiting by the average, waiting, and closing. Along with this, the number of passengers and the weight are tracked (assuming 75 kg for each boarding passenger). If either exceeds its maximum, the elevator is considered full.
Simplifications: an elevator is considered to start from rest at the last reported floor (the report does not say how far along its trip it is). If all suitable elevators are expected to be full, the cost also includes the time until the elevator finishes its route.

## simulation.py
`Simulation(config, requests, algorithm, door_dwell_s, dt=0.1, parking=None, park_after_idle_s=5)`
- `parking` is `{elevator_id: {period_name: "lobby" / "upper" / None}}` (default: `settings.IDLE_PARKING`; `{}` means every elevator stays where it is). An idle elevator drives to its waiting floor after `park_after_idle_s` seconds.

| Method | Purpose |
|---|---|
| `run()` | Advances time in steps of `dt`, reports each elevator's state to the algorithm, sends each request at its time, and returns the rows of `output.csv` |
| `summary()` | Number of passengers, repeated calls, average wait, average total time and maximum total time |
| `weights()` | Each passenger's weight (for the GUI) |

Additional functions: `parking_floor`, `period_at`, `save_gui_data` (writes `gui/data.js`), `check_config`, `check_requests` (the rules of section 13 in the contract), `load_requests`, `save_output`.

- Passenger weights and boarding speed are drawn from `seed + 1`, so every algorithm gets exactly the same passengers.
- A passenger who failed to board calls again with a new id (`R7.1`, `R7.2`...), after the doors have closed. The old id keeps only its `ASSIGN` row. Times are measured from the first call.

## baselines.py, experiments.py and related files
- `baselines.py`: `RoundRobin`, `LeastLoaded` and `RandomChoice`, with the same `update_state` and `allocate` (PC only, not for the ESP32).
- `experiments.py`: runs all the rules on three building setups and writes `docs/experiments.md`.
- `benchmark_crites.py`: rebuilds the setup of Crites & Barto (1998), runs our rules on it and writes `docs/benchmark-crites-barto.md`.
- `light_load_parking.py`: parking of idle elevators at light load, writes `docs/light-load-parking.md`.
- `more_elevators.py`: tests 2, 3 and 4 elevators. `tune_cost.py`: an experiment tuning the cost formula. `compare_seeds.py`: several seeds, with and without parking.

## metrics.py
Reads `output.csv` and computes metrics without running the simulation: `load_output(path)`, `check_rows(rows)` (finds a DROPOFF before PICKUP, a missing ASSIGN, a row on the wrong floor...), `compute_metrics(rows)`.
It offers two views: by request id (the definition in the contract, `total = DROPOFF - ASSIGN`), and by passenger, from the first call. A repeated call (`R7`, `R7.1`) is joined according to our simulator's id convention. Ids that do not follow it are treated as separate passengers.

## gui/index.html
A static page, with no server. It reads `gui/data.js` (the config, the `output.csv` rows for each rule, elevator positions over time, passenger weights and summary numbers) and redraws the building at every moment.
- A menu above each building selects the allocation rule, and a short explanation of the rule's movement appears below the menu.
- Each elevator shows its passenger count and weight (kg), and turns red when it is full by either measure.
- The "Compare all rules" button shows a summary table.
- `#l=random&r=lowest` in the URL selects rules, `#t=300` opens at second 300, and `#compare` opens the table.

## esp32/ and esp_link.py
See `esp32/README.md`. `Node.handle(message) -> dict` is the brain (config, request, error). `serve(handler, host, port)` is a TCP server with one JSON line per message (the same code runs on the board and on the PC). `RemoteAllocator(config, host, port)` is the PC side: it has `update_state` and `allocate` like the local algorithms, so `Simulation` uses it with no change. It remembers a report that changed (floor, queue, passenger count or weight) and sends it with the next request. `close()` closes the connection, and `requests_sent` counts how many requests were sent.

## What has not been done yet
BLE (only WiFi was implemented), other boards and other networks. The WiFi link was tested on a physical ESP32-C6-Zero.

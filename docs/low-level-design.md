# Low-Level Design

Files are in `simulator/`. Data passed between components follows [CONTRACT.md](CONTRACT.md).

## motion.py (functions)
| Function | Purpose |
|---|---|
| `travel_time(distance_floors, max_speed, acceleration)` | Seconds for a trip that starts and ends at rest |
| `braking_start_time(distance_floors, max_speed, acceleration)` | Seconds after departure when braking starts |
| `distance_covered(elapsed, distance_floors, max_speed, acceleration)` | Floors covered after `elapsed` seconds |

## route_planner.py
`RoutePlanner.order_stops(current_floor, direction, waiting, onboard)` returns the stop floors in LOOK order.
- `waiting`: list of `(src, dst)` for passengers not yet picked up
- `onboard`: list of destination floors of passengers inside
- `direction`: `UP`, `DOWN` or `IDLE`

## passenger.py
`Passenger(request_id, time_s, src, dst, weight_kg, boarding_z)`: the simulator's view of a passenger. The algorithm never sees it.
`total_time()` measures from the first call, even if the request was repeated.

## elevator.py
`Elevator(config, door_dwell_s)`: a simulated elevator.
| Method | Purpose |
|---|---|
| `add_request(passenger)` | Assigns a passenger to this elevator |
| `step(dt)` | Advances `dt` seconds. Returns events `(time, "PICKUP" / "DROPOFF" / "FULL", passenger, floor)` |
| `state()` | Returns an `ElevatorState` dict |
| `queue()` | The planned stops, in LOOK order |
| `is_idle()`, `is_overloaded()` | Status checks. Driving to a waiting floor counts as idle |
| `go_park(floor)` | An idle elevator drives to a waiting floor with the doors closed. A new request makes it go there instead, stopping at the first floor it can if the request is behind it |
| `position()` | Exact position in floors (a fraction while moving), for the GUI |

## allocation.py
Both algorithms have the same two operations, so they can be swapped. Both take the contract's config dict in the constructor.
| Class | Role |
|---|---|
| `Allocator` | Base class. Keeps one `ElevatorModel` per elevator |
| `NearestElevator` | Baseline: the elevator closest to `src` |
| `LowestAddedTime` | Our method: lowest (new passenger's time + delay to others) |

| Method | Purpose |
|---|---|
| `update_state(state)` | Takes an `ElevatorState` dict and corrects the model |
| `allocate(request)` | Takes a `Request` dict, returns a `Response` dict, and records the assignment |

`ElevatorModel` holds `floor`, `direction`, `waiting` (list of `(request_id, src, dst)`) and `onboard` (list of `(request_id, dst)`).

How the model is inferred, because `ElevatorState` has no direction and no passenger list:
- Direction comes from the first stop in `queue`. An empty queue means idle.
- A waiting passenger whose `src` left the queue is now inside.
- An inside passenger whose `dst` left the queue got out.
- If `persons` is reported and is lower than the model's count, the extra passengers were refused (elevator full).
- A report older than the last one is ignored.

Known simplifications of the estimate: an elevator is treated as starting from rest at its reported floor (the report does not say how far into the trip it is), and boarding uses the mean time.
If every suitable elevator is expected to be full, the cost also includes the time until the elevator finishes its route.

## simulation.py
`Simulation(config, requests, algorithm, door_dwell_s, dt=0.1, parking=None, park_after_idle_s=5)`
`parking` is `{elevator_id: {period_name: "lobby" / "upper" / None}}` (default: `settings.IDLE_PARKING`; `{}` means every elevator stays where it is). Idle elevators drive to their waiting floor after `park_after_idle_s` seconds.
| Method | Purpose |
|---|---|
| `run()` | Advances time in steps of `dt`, reports every elevator's state to the algorithm, sends each request when its time arrives, and returns the `output.csv` rows |
| `summary()` | Number of passengers, repeated calls, average wait, average total time, maximum total time |

Other functions: `parking_floor`, `period_at`, `save_gui_data` (writes `gui/data.js` for the GUI, with the elevators' positions over time), `check_config`, `check_requests` (the contract's section 13 rules), `load_requests`, `save_output`.

- Passenger weights and boarding speeds are drawn from `seed + 1`, so every algorithm gets the same passengers.
- A passenger who cannot get in calls again with a new id (`R7.1`, `R7.2`...), once the doors have closed. The old id keeps only its `ASSIGN` row. Times are measured from the first call.

## baselines.py and experiments.py
`baselines.py`: `RoundRobin`, `LeastLoaded`, `RandomChoice` and `ShabbatAllocator`, with the same `update_state` and `allocate` as the other algorithms (PC only, not for the ESP32). `experiments.py` runs all the rules in three buildings and writes `docs/experiments.md`.

**Shabbat mode:** `Elevator.start_sweep()` makes an elevator ignore what its passengers need and go up and down, stopping at every floor. `Simulation(..., sweep=True)` uses it for every elevator. A passenger gets in only when the elevator is going in their direction. `ShabbatAllocator` names the elevator that will reach the passenger's floor first and then pass the destination.

## metrics.py
Reads an `output.csv` and computes the metrics without running the simulation: `load_output(path)`, `check_rows(rows)` (finds a DROPOFF before a PICKUP, a missing ASSIGN, a row on the wrong floor...), `compute_metrics(rows)`.
It reports two views: by request id (the contract's definition, `total = DROPOFF - ASSIGN`) and by passenger, measured from the first call. A repeated call (`R7`, `R7.1`) is linked by the id convention of our simulator. Ids that do not follow it are treated as separate passengers.

## gui/index.html
A static page, no server. It reads `gui/data.js` (the config, the `output.csv` rows of every rule, the elevators' positions over time, and the summary numbers). Each building has a menu to pick the rule, and the **Compare all** button shows the summary table. `#l=shabbat&r=lowest` in the address picks the rules, and `#compare` opens the table and redraws the building at any time. It rebuilds the elevator movement from the stops in the rows, using the same motion formulas as `motion.py`.

## esp32/ and esp_link.py
See `esp32/README.md`. `Node.handle(message) -> dict` is the brain (config, request, error), `serve(handler, host, port)` is a one-JSON-line-per-message TCP server (the same code runs on the board and on the PC), and `RemoteAllocator(config, host, port)` is the PC side: it has `update_state` and `allocate`, like the local algorithms, so `Simulation` uses it without any change.

## Still to build
Running on real hardware.

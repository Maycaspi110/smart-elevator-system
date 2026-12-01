# High-Level Design

## Components
| Component | Responsibility |
|---|---|
| Request Generator | Creates the file of time-based requests in advance, according to the simulation settings. |
| Simulator | Runs the virtual building: advances time, sends each request when its time arrives, moves elevators, operates doors, moves passengers in and out, and records results. |
| Allocation Algorithm | Decides which elevator serves each request, aiming to minimize the average time to destination, including edge cases. |
| GUI | Displays what happens in the simulation. |
| Communication | Connects the simulator on the PC to the ESP32 over WiFi or BLE. |

## Data Flow
```
Request Generator -> Simulator <-> Allocation Algorithm (on the PC or on the ESP32)
                         |
                         v
                        GUI
```

1. The algorithm receives the building and elevator configuration once, at the start.
2. The simulator reports elevator states to the algorithm.
3. When a request's time arrives, the simulator sends it to the algorithm.
4. The algorithm returns the request_id and the chosen elevator_id.
5. The simulator moves the elevator, and the GUI shows it.

The algorithm never receives future requests.

## Stop Order
We use LOOK: an elevator keeps its direction until there are no more requests ahead, then turns around.
The stop order follows floor positions and direction, not the order in which requests were made.
The contract's `queue` field lists the stops in the order the elevator will make them, but does not define how to order them. We order it by LOOK.
Both our simulator and our algorithm apply this rule.

## Running on the PC and on the ESP32
The same allocation method is developed and tested on the PC first, and then runs on the ESP32.

## To Clarify with the Class
- The contract's response contains no stop order. How should simulators and algorithms from different teams agree on it?

## Sensors (on the real elevator, ESP32)
- **Door obstruction:** an infrared beam (or a light curtain) across the doorway. While the beam is blocked, the door does not close and the dwell timer restarts. In the simulator this is `door_dwell_s`: the door closes only after that many seconds with no one passing.
- **Load:** load cells under the cabin floor, read through an HX711 amplifier connected to the ESP32. The ESP32 sums the readings, subtracts the empty-cabin weight, and reports `load_kg`. If it is above `max_weight_kg`, the last passenger leaves and sends a new request. In the simulator, each passenger has a random weight (`PASSENGER_WEIGHT_KG` in settings.py), and the elevator adds it when the passenger boards.
- The contract has no field for the door sensor. It only affects timing, which the algorithm learns from `ElevatorState`.

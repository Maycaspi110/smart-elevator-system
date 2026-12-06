# High-Level Design

## Components
| Component | Role |
|---|---|
| Request generator | Creates the request file in advance, ordered by time, according to the simulation settings. |
| Simulator | Runs the virtual building: advances time, sends each request at its time, moves elevators, operates doors, lets passengers in and out, and records results. |
| Allocation algorithm | Decides which elevator serves each request, to minimize the average time to the destination, including edge cases. |
| GUI | Shows what happens in the simulation. |
| Communication | Connects the simulator on the computer to the ESP32 over WiFi (BLE was not implemented). |

## Data flow
```
Request generator -> Simulator <-> Allocation algorithm (on the computer or on the ESP32)
                        |
                        v
                       GUI
```

1. The algorithm receives, once at the start of the run, the building and elevator settings.
2. The simulator reports the state of the elevators to the algorithm.
3. When a request's time comes, the simulator sends it to the algorithm.
4. The algorithm returns the `request_id` and the chosen `elevator_id`.
5. The simulator moves the elevator, and the GUI displays it.

The algorithm never receives future requests.

## Destination dispatch
In a destination dispatch system the passenger enters the destination floor before getting in (on a panel at the floor, with a card or in an app). So every request already includes both `src` and `dst`, and the system can group passengers going to similar floors into the same elevator and save stops. In our case the grouping follows from the cost: a passenger whose destination is already a stop on an elevator's route adds almost no time to it.

## Stop order
We use the LOOK method: an elevator keeps going in the same direction until no one is waiting ahead of it, and then turns around.
The order of stops is determined by the floors' positions and the direction, not by the order in which the requests were made.
The contract's `queue` field shows the stops in the order in which the elevator will perform them, but the contract does not say how to order them. We order them by LOOK.
Both the simulator and our algorithm use the same rule.

## Running on the computer and on the ESP32
The allocation method is developed and tested first on the computer, and then runs on the ESP32. The code is identical: the algorithm does not depend on the simulator, so it can be copied to the board as it is (see `esp32/README.md`).

## Sensors (in a real elevator, on the ESP32)
- **Speed and position:** an encoder on the motor, or a floor sensor at each floor. From this the ESP32 computes the last floor the elevator passed and reports it in `floor`. In the simulator this is `Elevator.position()` and `motion.py` (constant acceleration, constant speed and deceleration).
- **Door obstruction:** an infrared beam (or a light curtain) across the doorway. As long as the beam is blocked, the door does not close and the timer restarts. In the simulator this is `door_dwell_s`: the door closes only after a few seconds with no one passing through.
- **Weight:** weight sensors under the cabin floor, read through an HX711 amplifier connected to the ESP32. The ESP32 sums the readings, subtracts the empty cabin's weight and reports `load_kg`. If it is greater than `max_weight_kg`, the last one to enter gets out and sends a new request. In the simulator each passenger has a random weight (`PASSENGER_WEIGHT_KG` in `settings.py`), and the elevator adds it when the passenger enters.
- **Vibrations:** an accelerometer on the cabin, used for safety and maintenance (detecting a fault in the doors, the rails or the motor). It does not affect which elevator is chosen, the contract has no field for it, and we did not simulate it.
- The contract has no field for the door sensor. It affects only timing, and the algorithm learns about it from `ElevatorState`.

## Point to clarify in class
- The contract's answer (`Response`) does not include a stop order. How are simulators and algorithms of different teams supposed to agree on it?

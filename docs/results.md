# Results

Short summary of the assignment (item 12). The ESP32 part is not done yet, so this covers the allocation method and the simulator.

## What we built
- A request generator, a simulator (elevators with motion, doors, boarding and weight), and two allocation methods with the same interface.
- **Baseline:** the nearest elevator that is not expected to be full.
- **Our method:** the elevator with the lowest cost, where cost = the time of the new passenger + the delay the new stops add to the passengers already assigned to that elevator.
- A 3D GUI that plays both methods side by side on the same passengers, and a script that computes the metrics from `output.csv` alone.

## Setup
The example building: floors -2 to 20, two elevators (E1 stops everywhere, E2 skips floors 1 to 9 and the basement). One simulated hour: a morning peak (mostly up from the lobby), a regular period, and an evening peak (mostly down to the lobby). About 240 to 300 requests per run, some of them groups of 2 to 4 people. Idle parking is on: E1 waits at the lobby in the morning and in the upper half in the evening. Details: `simulator/settings.py`.

## Main result
Average of 4 seeds (each seed gives different requests and passengers). Times in seconds, measured from the first call to arriving at the destination.

| Method | Avg wait | Avg total time | Repeated calls (per run) |
|---|---|---|---|
| Nearest elevator (baseline) | 63.5 | 104.6 | 3.8 |
| **Lowest added time (ours)** | **42.4** | **73.9** | **0** |

Our method is about **30% faster** in total time and about 33% faster in waiting. It was better on every seed (total time 68 to 77 s, against 101 to 109 s for the baseline). To reproduce: `python simulator/compare_seeds.py`.

## What we learned
1. **Choosing by distance is not enough.** The nearest elevator may be on its way to a high floor with passengers, and stopping for a short hop delays all of them. Our cost includes that delay, so a short hop goes to a free elevator, and a passenger going the same way as a busy elevator is grouped with it.
2. **Capacity matters.** Without a check for expected full elevators, many passengers were refused and had to call again. Even the baseline needed this check to be reasonable.
3. **The building must match the traffic.** With the first example traffic (10 arrivals a minute at the peaks) two elevators could not keep up, and every method was very slow. We lowered the traffic in `settings.py`. Under heavier traffic (7 a minute) our method stayed stable (4 repeated calls against 314 for the baseline, before the baseline fix).
4. **Idle parking did not help.** We tried the lobby in the morning and the upper half in the evening. The difference was under one second, probably because the elevators are almost never idle during the peaks. We kept it as a realistic behavior.

All the experiments, with numbers, are in [testing-strategy.md](testing-strategy.md).

## Limits
- One building, one traffic pattern, and four seeds. The 30% is a good indication, not a guarantee for other buildings.
- The algorithm decides once per request and never changes its mind. A later request can make an earlier choice look worse.
- The time estimate treats a moving elevator as if it started from rest at its last reported floor, and uses the average boarding time.
- Passenger weights are random values we invented (`settings.py`), not measurements.
- The algorithm was written to run on MicroPython, but we have not run it on an ESP32 yet.

## Still to do
- The ESP32: run the allocation on the board and connect it to the simulator (WiFi or BLE).
- Try other buildings (three or more elevators) and other traffic patterns.

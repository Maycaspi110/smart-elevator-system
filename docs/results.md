# Results

Short summary of the assignment (item 12). The algorithm ran on MicroPython in a free online ESP32 simulator, and the WiFi link was tested against a pretend board on the PC (see `esp32/README.md`). It has not been run on a physical board.

## What we built
- A request generator, a simulator (elevators with motion, doors, boarding and weight), and two allocation methods with the same interface.
- **Baseline:** the nearest elevator that is not expected to be full.
- **Our method:** the elevator with the lowest cost, where cost = the time of the new passenger + the delay the new stops add to the passengers already assigned to that elevator.
- A 3D GUI that plays both methods side by side on the same passengers, a script that computes the metrics from `output.csv` alone, and the ESP32 side: a small server that runs our method and answers the simulator over WiFi.

## Setup
The example building: floors -2 to 20, two elevators (we also checked 3 and 4 elevators: more elevators make every rule faster, but ours stays the fastest by a similar margin, so two are enough for the example) (E1 stops everywhere, E2 skips floors 1 to 9 and the basement). One simulated hour: a morning peak (mostly up from the lobby), a regular period, and an evening peak (mostly down to the lobby). About 240 to 300 requests per run, some of them groups of 2 to 4 people. Idle parking is on: E1 waits at the lobby in the morning and in the upper half in the evening. Details: `simulator/settings.py`.

## Main result
Average of 4 seeds (each seed gives different requests and passengers). Times in seconds, measured from the first call to arriving at the destination.

| Method | Avg wait | Avg total time | Repeated calls (per run) |
|---|---|---|---|
| Nearest elevator (baseline) | 59.8 | 100.2 | 1.5 |
| **Lowest added time (ours)** | **41.0** | **71.7** | **0** |

Our method is about **28% faster** in total time and about 31% faster in waiting. It was better on every seed (total time 69 to 75 s, against 98 to 103 s for the baseline). To reproduce: `python simulator/compare_seeds.py`.

## What we learned
1. **Choosing by distance is not enough.** The nearest elevator may be on its way to a high floor with passengers, and stopping for a short hop delays all of them. Our cost includes that delay, so a short hop goes to a free elevator, and a passenger going the same way as a busy elevator is grouped with it.
2. **Capacity matters.** Without a check for expected full elevators, many passengers were refused and had to call again. Even the baseline needed this check to be reasonable.
3. **The building must match the traffic.** With the first example traffic (10 arrivals a minute at the peaks) two elevators could not keep up, and every method was very slow. We lowered the traffic in `settings.py`. Under heavier traffic (7 a minute) our method stayed stable (4 repeated calls against 314 for the baseline, before the baseline fix).
4. **Idle parking did not help.** We tried the lobby in the morning and the upper half in the evening. The difference was under one second, probably because the elevators are almost never idle during the peaks. We kept it as a realistic behavior.
5. **Testing the ESP32 path found two real bugs** in how the algorithm follows the elevators (see the end of the experiments section in [testing-strategy.md](testing-strategy.md)). Both are fixed, and the numbers above were measured after the fixes.

## Our method against other rules
We also compared it with round robin, least loaded, random, and a "Shabbat elevator" (stops at every floor, up and down, ignoring requests), in three buildings (3 seeds). Average total time in seconds:

| Rule | Example building | Two identical elevators | One fast, one slow |
|---|---|---|---|
| **Lowest added time (ours)** | **71.9** | **70.1** | **65.6** |
| Nearest elevator (baseline) | 101.6 | 82.8 | 97.1 |
| Least loaded | 80.2 | 85.6 | 93.3 |
| Round robin | 123.1 | 88.0 | 103.1 |
| Random | 125.4 | 92.1 | 107.8 |
| Shabbat elevator | 490.5 | 520.7 | 463.6 |

Ours is the fastest in all three. The gap is the largest (30%) when one elevator is fast and the other slow, because our method uses each elevator's own speed in its estimate. More: [experiments.md](experiments.md). (The GUI's comparison table is for one hour only, and there "least loaded" is about as good as ours, 77.7 against 78.8 seconds. The averages over seeds and buildings above are the fair comparison.)

All the experiments, with numbers, are in [testing-strategy.md](testing-strategy.md).

## Limits
- One building, one traffic pattern, and four seeds. The 30% is a good indication, not a guarantee for other buildings.
- The algorithm decides once per request and never changes its mind. A later request can make an earlier choice look worse.
- The time estimate treats a moving elevator as if it started from rest at its last reported floor, and uses the average boarding time.
- Passenger weights are random values we invented (`settings.py`), not measurements.
- The algorithm ran on MicroPython v1.21.0 in the Wokwi ESP32 simulator and made the same three decisions as on the PC. The network part (the server that talks to the simulation) was tested only against a pretend board on the PC. We have not run anything on a physical ESP32.

## Still to do
- Run it on a physical ESP32 (steps in `esp32/README.md`).
- Try other buildings (three or more elevators) and other traffic patterns.

# Testing Strategy

## What we want to be sure of
1. **Each part is correct on its own:** motion, stop order, the elevator, the allocation methods.
2. **The parts work together:** a full simulation serves every passenger, meets the contract, and gives the same result for the same seed.
3. **Our method is really better** than other methods, and we know by how much, over more than one run.
4. **Edge cases do not crash or hang:** full elevators, no suitable elevator, equal costs, rejected passengers.

## The levels

| Level | What | Where |
|---|---|---|
| Unit tests | One module at a time, with small hand-built cases. Expected values were computed by hand or taken from the contract | `tests/test_motion.py`, `test_route_planner.py`, `test_elevator.py`, `test_allocation.py` |
| Integration tests | The whole simulation: requests go in, `output.csv` rows come out | `tests/test_simulation.py`, `test_esp.py` |
| Contract tests | The rules the JSON schema does not check (section 13 in the contract) are checked in code, and each has a test | `check_config`, `check_requests` in `simulation.py` |
| Experiments | The same requests are run with different methods and settings, to compare numbers (not pass or fail) | The "Experiments" section below |

To run all the tests: `python -m unittest discover tests` (currently 107, all passing).

## Test inventory

| File | Count | What it checks |
|---|---|---|
| `test_motion.py` | 4 | No movement, a long trip (reaches maximum speed), a short trip (does not), going down takes the same as going up |
| `test_route_planner.py` | 7 | LOOK order: by floors and not by press order, pickup on the way, opposite direction on the way back, turning around at the last request, the farthest first, a request behind the elevator, no requests |
| `test_elevator.py` | 13 | The contract example (pickup at 5.10, dropoff at 22.22), door dwell time, a call on the way, a call in the opposite direction, "too late to brake", too many passengers, a passenger who exceeds the weight, parking (driving with doors closed, a call on the way, a call behind the elevator, fractional position), and that the reported queue is never empty while a passenger is on the way |
| `test_allocation.py` | 29 | Both methods: response format per the contract, only elevators that stop at both floors, no suitable elevator, `src == dst`, equal cost picks the smaller id, unknown elevator. Baseline: the nearest, skips an elevator expected to be full. Ours: the example from the method document, no delay when no one is affected, an elevator moving away, a full elevator, all full, a short hop versus grouping. **Weight:** a light load does not stop the nearest, a heavy load makes an elevator count as full even with few passengers, and also without a sensor (estimated from the passenger count). The model: a waiting passenger moving to onboard, dropoff, a rejected passenger, direction from the queue, old reports |
| `test_metrics.py` | 13 | Metrics from `output.csv`: the contract example, a repeated call counts as one passenger, ids without our convention, a passenger who did not arrive, passengers per elevator, an empty file, the file checker (dropoff before pickup, missing `ASSIGN`, wrong floor...), and agreement with the simulator's own numbers, also through the csv file |
| `test_esp.py` | 9 | The ESP32 brain (config, request, response per the contract, errors returned and not thrown), and over a real network connection to a simulated board: request and response, errors, unchanged reports are not resent, invalid input, and **a full simulation that gives exactly the same rows as on the PC** |
| `test_baselines.py` | 4 | The comparison rules (round robin takes turns, least loaded balances, random is the same every run, all answer in the contract format) |
| `test_simulation.py` | 28 | The contract example end to end, three rows per request, sorted rows, the same seed gives the same rows, a full elevator causes a new call with a new id, time measured from the first call, pickup before dropoff, two elevators with different floors, the format of the output and GUI files, invalid requests, all the config rules, parking by time of day |

## Edge cases we tested on purpose
- **No elevator serves the trip** (the floors do not match): a clear error message.
- **Equal cost:** always the smaller id, so the same state always gives the same decision.
- **Full elevator:** avoided when another has room. If all are full, we still respond.
- **A rejected passenger:** a new request id, linked to the first, measured from the first call.
- **A call while the elevator is parked or on its way to park:** it is handled, even when it is behind the elevator (an elevator cannot turn around mid-trip).
- **Old state reports** are not counted.
- **The same seed, the same result,** so every comparison between algorithms is fair.
- **Weight:** a heavy load makes an elevator count as full even when the passenger count is low.

## Experiments
These are not pass-or-fail tests. We ran them to make decisions and to verify that our method is better. Numbers are in seconds, averaged over passengers.

Experiments 1 to 3 were run on an early version of the simulator, before the fixes listed at the end of this section. The conclusions held, but the exact numbers moved slightly. Experiments 4 to 10 were run on the final version.

### 1. Is the "nearest elevator" method enough?
The original example load (10 arrivals per minute at peaks, 601 passengers):

| Method | Repeated calls | Average wait | Average total time |
|---|---|---|---|
| Nearest | 1347 | 968 | 1048 |
| Ours | 113 | 144 | 200 |

Both were too slow, because the load was greater than two elevators could carry (the elevators could not keep up and queues grew). **Decision:** lower the example load in `settings.py` (4 arrivals per minute at peaks and 2 in the regular period).

### 2. Why were there repeated calls?
All 113 rejections were because the elevator was full by passenger count (never by weight). The baseline method sent passengers to elevators that were already full. **Decision:** the baseline now skips an elevator that is expected to be full, as stated in the problem definition.

| Method (231 requests) | Repeated calls | Average wait | Average total time |
|---|---|---|---|
| Nearest, before the fix | 43 | 120.2 | 177.7 |
| Nearest, after the fix | 3 | 61.9 | 105.2 |
| Ours | 0 | 40.2 | 73.5 |

### 3. A heavier load (7 arrivals per minute at peaks, 368 requests)
Measured before the baseline fix above:

| Method | Repeated calls | Average wait | Average total time |
|---|---|---|---|
| Nearest | 314 | 332.5 | 403.6 |
| Ours | 4 | 61.9 | 102.6 |

Our method stays stable when the building is busy.

### 4. Does parking an idle elevator help?
We tried: after 5 seconds with nothing to do, E1 drives to the lobby in the morning and to the middle of the upper half in the evening. E2 stays. Average over 4 seeds (about 260 requests each):

| Method | Parking | Average wait | Average total time |
|---|---|---|---|
| Nearest | Off | 60.8 | 101.2 |
| Nearest | On | 60.3 | 100.4 |
| Ours | Off | 41.5 | 72.4 |
| Ours | On | 41.0 | 71.7 |

**Result: it did not help** (the difference is under a second in every direction). Probably because at peak hours the elevators are almost never idle. We kept it as realistic behavior that can be turned off in `settings.py`, and we report that it made no difference.

### 5. Is our method better over more than one run?
Total time, 4 different seeds (parking on):

| Seed | 1 | 2 | 3 | 4 | Average |
|---|---|---|---|---|---|
| Nearest | 100.2 | 102.5 | 97.2 | 101.6 | 100.4 |
| Ours | 69.3 | 74.7 | 71.4 | 71.4 | 71.7 |

Better in every seed, by about 29% (with parking off the numbers are almost identical).

### 6. Does it avoid delaying passengers for a short hop?
Two elevators that stop at all floors. E1 is on floor 3 going up with two passengers to floor 20. E2 is idle on floor 10. A new passenger wants to go from floor 5 to floor 6.

| Method | Chooses | Why |
|---|---|---|
| Nearest | E1 | It is closer |
| Ours | E2 | E1's cost = 64 seconds (two passengers are delayed by the stops), E2's cost = 23 seconds |

If E2 is very far (floor 55), a passenger going from 5 to 20 is assigned to E1, because they share its last stop and add only one stop. Both cases are tests in `test_allocation.py`.

### 7. Is our method really the best? More rules and different setups
We compared it to four other ways of choosing an elevator, on three building setups, over 3 seeds (`python simulator/experiments.py`, full tables in [experiments.md](experiments.md)). The other rules: **round robin** (the elevators take turns), **least loaded** (the one with the fewest passengers), **random**, and **nearest** (the baseline). Average total time in seconds, parking off:

| Rule | Example building | Two identical elevators | Fast and slow elevator |
|---|---|---|---|
| **Lowest added time (ours)** | **73.3** | **70.8** | **65.6** |
| Nearest elevator (baseline) | 101.1 | 83.4 | 95.5 |
| Least loaded | 80.2 | 85.6 | 93.3 |
| Round robin | 123.1 | 88.0 | 103.1 |
| Random | 125.4 | 92.1 | 107.8 |

Our method is the fastest in all three setups: by 9%, 15% and 30% over the best of the others. The largest gap is when there is a fast elevator and a slow one, because our method knows each elevator's speed (it estimates the time from that elevator's own motion), while the simple rules treat them as equal.

### 8. Can we speed up our method by tuning the cost?
Our cost is the new passenger's time plus the delay to others. We tried giving the delay a larger weight (alpha) and adding a penalty for each new stop (beta, in seconds), to account for passengers who have not called yet (`python simulator/tune_cost.py`; 3 seeds, example building, parking off):

| alpha | beta | Average total time |
|---|---|---|
| 1.0 | 0 (the current method) | 73.3 |
| 1.5 | 0 | 73.9 |
| 2.0 | 0 | 73.7 |
| 1.0 | 5 | 72.6 |
| 1.0 | 10 | 71.4 |
| 1.5 | 5 | 73.3 |
| 2.0 | 10 | 71.7 |

**Result: no convincing improvement.** The differences are up to about 3%, and the same method's time varies between seeds by 4 to 7 seconds (for example 68 to 77). With 3 seeds that is not enough to conclude that a stop penalty helps. We kept the simple formula. To get a bigger improvement we would need a different kind of idea, not a different weight.

### 9. Does the number of elevators matter?
We ran four rules with 2, 3 and 4 identical elevators (`python simulator/more_elevators.py`; 2 seeds, parking off). Average total time in seconds:

| Elevators | Nearest | Least loaded | Round robin | **Ours** | Ours vs. the best of the others |
|---|---|---|---|---|---|
| 2 | 84.3 | 84.4 | 88.2 | **71.2** | 16% faster |
| 3 | 67.7 | 62.4 | 62.7 | **47.7** | 24% faster |
| 4 | 68.1 | 49.8 | 51.5 | **40.3** | 19% faster |

**Result:** more elevators speed everyone up, but our method remains the best, with a similar gap (16% to 24%). So the number of elevators in the example (2) does not affect the conclusion.

### 10. Does the ESP32 give the same answers as the PC?
We ran the whole simulation twice: once with the algorithm on the PC, and once with it queried over a real network connection to a simulated board (the same server code that runs on the board). The output rows are **identical**: 232 requests answered, the same result. This is also an automated test (`test_esp.py`). Later we repeated the run against a physical ESP32-C6-Zero over WiFi: the same 232 requests, the same output, 70 ms per decision on average (see `esp32/README.md`).

### Problems the tests exposed
- **A passenger "disappeared" from the algorithm's memory.** While a passenger boards the elevator, they are neither in the waiting list nor in the on-board list, so the elevator briefly reported an empty queue and the algorithm forgot them. We found this because the run on the ESP32 (which skips repeated reports) did not match the run on the PC, and the ESP32 was the one that was right. **Fix:** the report now also includes someone who is boarding, and the person count.
- **The direction depended on history.** The same report (floor 7, queue [7, 13]) gave a different direction depending on earlier reports. **Fix:** the direction is set from the current report only, so a lost report or a restarted board gives the same answer.
- **Endless repeated calls:** a rejected passenger called again immediately, to the same full elevator with its doors open, and was rejected again and again. **Fix:** the new call is sent only after the doors have closed.
- **A cropped panel in the GUI:** the left panel was measured before the right one was added. **Fix:** we measure after the page is built and on every window resize.
- **Boarding time:** the contract example (5.10 and 22.22) matches only when boarding time has no randomness, so the test uses `std = 0`.

## What has not been tested yet, and known limitations
- **Only one physical board:** the algorithm and the WiFi server ran on an ESP32-C6-Zero (MicroPython v1.29.0) over a phone hotspot, with output identical to the PC and 70 ms on average per decision. We did not try other boards, other networks, or BLE.
- **The GUI** was checked with screenshots and not with automated tests.
- **One traffic pattern,** and one building height. We tried 2, 3 and 4 elevators, and a fast and a slow elevator, but not other building sizes.
- **The algorithm's estimate** treats a moving elevator as if it started from rest at the last reported floor, and uses the average boarding time and the assumption of 75 kg per passenger. It is an estimate, so the choice is not always the best one.
- **Weight:** passenger weights are random (average 70 kg), with no children. So weight almost never decides before the passenger count. We tested the logic in unit tests, but not in an experiment with very light and very heavy passengers.
- **Ideas we did not test:** holding the doors in the lobby to fill the elevator; predicting the next requests by time of day; parking for E2 too; a smarter parking floor; elevators that serve only some of the floors (we decided that all elevators serve all floors, and the algorithm decides).

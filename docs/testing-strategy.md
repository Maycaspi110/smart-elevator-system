# Testing Strategy

## What we want to be sure of
1. **Each part is correct on its own:** motion, stop order, the elevator, the allocation methods.
2. **The parts work together:** a full simulation serves every passenger, follows the contract, and gives the same result for the same seed.
3. **Our method really is better than the baseline,** and we know by how much, on more than one run.
4. **Edge cases do not crash or loop forever:** full elevators, no suitable elevator, equal costs, passengers that are refused.

## Levels

| Level | What | Where |
|---|---|---|
| Unit tests | One module at a time, with small hand-made cases. Expected values are worked out by hand or taken from the contract | `tests/test_motion.py`, `test_route_planner.py`, `test_elevator.py`, `test_allocation.py` |
| Integration tests | The whole simulation: requests in, `output.csv` rows out | `tests/test_simulation.py` |
| Contract checks | The rules the JSON schema cannot check (section 13 of the contract) are checked in code, and each one has a test | `check_config`, `check_requests` in `simulation.py` |
| Experiments | The same requests run through different methods and settings, to compare numbers (not pass or fail) | section "Experiments" below |

Run all tests: `python -m unittest discover tests` (currently 111, all passing).

## Test inventory

| File | Tests | What it covers |
|---|---|---|
| `test_motion.py` | 4 | No movement, a long trip (reaches max speed), a short trip (never reaches it), down equals up |
| `test_route_planner.py` | 7 | LOOK order: by floor and not by button order, pickup on the way, other direction on the way back, turning at the last request, farthest caller first, a caller behind, no requests |
| `test_elevator.py` | 13 | The contract's example (pickup 5.10, dropoff 22.22), door dwell time, a call on the way, a call in the other direction, "too late to brake", too many persons, overweight passenger, idle parking (drive with closed doors, a call on the way, a call behind it, fractional position), and that the reported queue is never empty while a passenger is on the way |
| `test_allocation.py` | 25 | Both algorithms: contract format of the response, only elevators that stop at both floors, no suitable elevator, `src == dst`, equal cost picks the smallest id, unknown elevator. Baseline: nearest, skips an elevator expected to be full. Ours: the example from `allocation-method.md`, no delay when nobody is affected, an elevator moving away, a full elevator, all full, short hop vs. grouping. Model: waiting to inside, dropoff, refused passenger, direction from the queue, older reports ignored |
| `test_metrics.py` | 13 | The metrics computed from `output.csv`: the contract example, a repeated call counted as one passenger, ids without our suffix convention, a passenger who never arrived, passengers per elevator, an empty file, the file checker (DROPOFF before PICKUP, missing ASSIGN, wrong floor...), and agreement with the simulator's own numbers, also through the csv file |
| `test_esp.py` | 9 | The ESP32 brain (config, request, contract response, errors returned and not raised), and over a real network connection to a pretend ESP32: request and response, errors, unchanged states not sent again, garbage input, and **a full simulation that gives exactly the same rows as on the PC** |
| `test_baselines.py` | 12 | The comparison rules (round robin takes turns, least loaded balances, random is the same every run, all answer in the contract format) and the "Shabbat elevator": it stops at every floor up and down, also when it starts at the top, a passenger gets a ride in the right direction, and the allocator picks the elevator that gets there first |
| `test_simulation.py` | 28 | The contract example end to end, three rows per request, sorted rows, same seed gives the same rows, a full elevator makes a new call with a new id, time measured from the first call, pickup before dropoff, two elevators with different floors, output and GUI file formats, invalid requests, every config rule, idle parking by time of day |

## Edge cases we test on purpose
- **No elevator serves the trip** (floors do not match): a clear error.
- **Equal cost:** always the smaller id, so the same state gives the same decision.
- **A full elevator:** avoided when another has room; if all are full, we still answer.
- **A refused passenger:** a new request id, linked to the first one, measured from the first call.
- **A call while the elevator is parked or driving to park:** it is served, even when it is behind the elevator (the elevator cannot turn around in mid-trip).
- **Old state reports** are ignored.
- **Same seed, same result,** so any comparison between algorithms is fair.

## Experiments
These are not pass or fail tests. We ran them to decide things and to check that our method is better. Numbers are in seconds, averaged over passengers.

Experiments 1 to 3 were run on an earlier version of the simulator, before the two fixes listed at the end of this section. The conclusions held, but the exact numbers moved a little (experiments 4 and 5 were rerun after the fixes).

### 1. Is the baseline "nearest" enough?
Original example traffic (10 arrivals per minute at the peaks, 601 passengers):

| Method | Repeated calls | Avg wait | Avg total |
|---|---|---|---|
| Nearest | 1347 | 968 | 1048 |
| Ours | 113 | 144 | 200 |

Both were far too slow, because the traffic was more than two elevators can carry (the elevators could not keep up and queues grew). **Decision:** lower the example traffic in `settings.py` (4 arrivals per minute at the peaks, 2 in the regular period).

### 2. Why were there repeated calls?
All 113 refusals were because the elevator was full by number of persons (never by weight). The baseline sent passengers to elevators that were already full. **Decision:** the baseline now skips an elevator that is expected to be full, as the problem definition says.

| Method (231 requests) | Repeated calls | Avg wait | Avg total |
|---|---|---|---|
| Nearest, before the fix | 43 | 120.2 | 177.7 |
| Nearest, after the fix | 3 | 61.9 | 105.2 |
| Ours | 0 | 40.2 | 73.5 |

### 3. Heavier traffic (7 arrivals per minute at the peaks, 368 requests)
Measured before the baseline fix above:

| Method | Repeated calls | Avg wait | Avg total |
|---|---|---|---|
| Nearest | 314 | 332.5 | 403.6 |
| Ours | 4 | 61.9 | 102.6 |

Our method stays stable when the building is busy.

### 4. Does idle parking help?
We tried it: after 5 seconds with nothing to do, E1 goes to the lobby in the morning and to the middle of the upper half in the evening. E2 stays. Average of 4 seeds (about 260 requests each):

| Method | Parking | Avg wait | Avg total |
|---|---|---|---|
| Nearest | off | 60.2 | 101.2 |
| Nearest | on | 59.8 | 100.2 |
| Ours | off | 40.6 | 71.4 |
| Ours | on | 41.0 | 71.7 |

**Result: it did not help** (under one second either way, and very slightly worse for our method). Probably because during the peaks the elevators are almost never idle. We kept it as a realistic behavior, switchable in `settings.py`, and report that it made no difference.

### 5. Is our method better on more than one run?
Total time, 4 different seeds:

| Seed | 1 | 2 | 3 | 4 | Average |
|---|---|---|---|---|---|
| Nearest | 100.8 | 102.5 | 97.7 | 99.8 | 100.2 |
| Ours | 69.3 | 74.7 | 71.4 | 71.4 | 71.7 |

Better on every seed, by about 28% (parking on; with parking off the numbers are almost the same).

### 6. Does it avoid delaying passengers for a short hop?
E1 is at floor 3 going up with two passengers to floor 20. E2 is idle at floor 10. A new passenger wants 5 to 6.

| Method | Chooses | Why |
|---|---|---|
| Nearest | E1 | It is closer |
| Ours | E2 | Cost E1 = 64 s (two passengers delayed by the stops), cost E2 = 23 s |

If E2 is far away (floor 55), a passenger going 5 to 20 is given to E1, because it shares E1's last stop and adds only one stop. Both cases are tests in `test_allocation.py`.

### 7. Is our method really the best? More rules, and different buildings
We compared it with five other ways to choose an elevator, in three buildings, on 3 seeds (`python simulator/experiments.py`, full tables in [experiments.md](experiments.md)). The other rules are: **round robin** (the elevators in turn), **least loaded** (the one with the fewest passengers), **random**, and a **Shabbat elevator** (the elevators ignore the requests, and go up and down stopping at every floor). Average total time in seconds, idle parking off:

| Rule | Example building | Two identical elevators | One fast, one slow |
|---|---|---|---|
| **Lowest added time (ours)** | **71.9** | **70.1** | **65.6** |
| Nearest elevator (baseline) | 101.6 | 82.8 | 97.1 |
| Least loaded | 80.2 | 85.6 | 93.3 |
| Round robin | 123.1 | 88.0 | 103.1 |
| Random | 125.4 | 92.1 | 107.8 |
| Shabbat elevator | 490.5 | 520.7 | 463.6 |

Ours is the fastest in all three buildings: 10%, 15% and 30% faster than the best of the other rules. The gap is largest with one fast and one slow elevator, because our method knows each elevator's speed (it estimates the time with that elevator's own motion), while the simple rules treat them as equal. The Shabbat elevator is 5 to 8 times slower, because a passenger waits for the elevator to come around, and it fills up on the way (many repeated calls).

### 8. Can we make our method faster by tuning its cost?
Our cost is the new passenger's time plus the delay to the others. We tried giving the delay more weight (alpha) and a penalty for every new stop (beta, in seconds), to account for passengers who have not called yet (`python simulator/tune_cost.py`; 3 seeds, example building, idle parking off):

| alpha | beta | Avg total time |
|---|---|---|
| 1.0 | 0 (our method now) | 71.9 |
| 1.5 | 0 | 72.5 |
| 2.0 | 0 | 72.7 |
| 1.0 | 5 | 71.2 |
| 1.0 | 10 | 71.4 |
| 1.5 | 5 | 71.8 |
| 2.0 | 10 | 71.7 |

**Result: it did not help.** Every version is within 1% of the others, which is within the noise between seeds. We kept the simple formula. Bigger gains would need a different kind of idea, not a different weight.

### 9. Does it matter how many elevators there are?
We ran four of the rules with 2, 3 and 4 identical elevators (`python simulator/more_elevators.py`; 2 seeds, idle parking off). Average total time in seconds:

| Elevators | Nearest | Least loaded | Round robin | **Ours** | Ours against the best other |
|---|---|---|---|---|---|
| 2 | 84.1 | 84.4 | 88.2 | **70.1** | 17% faster |
| 3 | 67.4 | 62.4 | 62.7 | **47.7** | 24% faster |
| 4 | 68.1 | 49.8 | 51.5 | **40.3** | 19% faster |

**Result:** more elevators make everyone faster, but our method stays the best, by a similar margin (17% to 24%). So the number of elevators in the example (2) is not critical for the conclusion.

### 10. Does the ESP32 give the same answers as the PC?
We ran the whole simulation twice, once with the algorithm on the PC and once asking a pretend ESP32 over a real network connection (the same server code the board runs). The output rows are **identical**: 232 requests answered, same result. This is also a test (`test_esp.py`).

### Problems that testing found
- **A passenger disappeared from the algorithm's memory.** While a passenger walks into the elevator they are on neither the waiting list nor the inside list, so the elevator reported an empty queue for a moment, and the algorithm forgot them. We found it because the ESP32 run (which skips repeated reports) disagreed with the PC run, and the ESP32 was the one that was right. **Fix:** the report now includes the person walking in, and the person count too.
- **The direction depended on history.** The same report (floor 7, queue [7, 13]) gave a different direction depending on earlier reports. **Fix:** the direction is decided from the current report only, so a lost report or a restarted board gives the same answer.
- **Endless repeated calls:** a refused passenger called again at once, to the same full elevator with its doors still open, and was refused again and again. **Fix:** the new call is sent only after the doors close.
- **Cropped GUI panel:** the left panel was measured before the right one was added. **Fix:** measure after the page is built and when the window changes size.
- **Boarding time:** the contract example (5.10 and 22.22) only matches when the boarding time has no randomness, so that test uses `std = 0`.

## Not tested yet, and known limits
- **Physical ESP32:** the algorithm ran on MicroPython v1.21.0 in the Wokwi online simulator, and gave the same three decisions as on the PC. But the WiFi server (`main.py`, `server.py`) was tested only against a pretend board on the PC, and nothing has run on a physical board.
- **The GUI** is checked by looking at screenshots, not by automatic tests.
- **One traffic pattern,** and one building height. We tried 2, 3 and 4 elevators, and a fast and a slow one, but not other building sizes.
- **The algorithm's estimate** treats a moving elevator as if it started from rest at its last reported floor, and uses the mean boarding time. It is an estimate, so the choice is not always the best one.
- **Ideas we did not test:** holding the doors at the lobby to fill the elevator; predicting the next requests from the time of day; parking E2 as well; a smarter parking floor; elevators that serve only some floors (we decided all elevators serve all floors, and let the algorithm decide).

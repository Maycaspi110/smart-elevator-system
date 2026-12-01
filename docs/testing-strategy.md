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

Run all tests: `python -m unittest discover tests` (currently 76, all passing).

## Test inventory

| File | Tests | What it covers |
|---|---|---|
| `test_motion.py` | 4 | No movement, a long trip (reaches max speed), a short trip (never reaches it), down equals up |
| `test_route_planner.py` | 7 | LOOK order: by floor and not by button order, pickup on the way, other direction on the way back, turning at the last request, farthest caller first, a caller behind, no requests |
| `test_elevator.py` | 12 | The contract's example (pickup 5.10, dropoff 22.22), door dwell time, a call on the way, a call in the other direction, "too late to brake", too many persons, overweight passenger, idle parking (drive with closed doors, a call on the way, a call behind it, fractional position) |
| `test_allocation.py` | 25 | Both algorithms: contract format of the response, only elevators that stop at both floors, no suitable elevator, `src == dst`, equal cost picks the smallest id, unknown elevator. Baseline: nearest, skips an elevator expected to be full. Ours: the example from `allocation-method.md`, no delay when nobody is affected, an elevator moving away, a full elevator, all full, short hop vs. grouping. Model: waiting to inside, dropoff, refused passenger, direction from the queue, older reports ignored |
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
| Nearest | off | 64.0 | 105.5 |
| Nearest | on | 63.5 | 104.6 |
| Ours | off | 42.1 | 73.2 |
| Ours | on | 42.4 | 73.9 |

**Result: it did not help** (under one second either way, and slightly worse for our method). Probably because during the peaks the elevators are almost never idle. We kept it as a realistic behavior, switchable in `settings.py`, and report that it made no difference.

### 5. Is our method better on more than one run?
Total time, 4 different seeds:

| Seed | 1 | 2 | 3 | 4 | Average |
|---|---|---|---|---|---|
| Nearest | 106.1 | 106.5 | 108.6 | 101.0 | 105.5 |
| Ours | 72.7 | 75.5 | 76.2 | 68.2 | 73.2 |

Better on every seed, by about 30%.

### 6. Does it avoid delaying passengers for a short hop?
E1 is at floor 3 going up with two passengers to floor 20. E2 is idle at floor 10. A new passenger wants 5 to 6.

| Method | Chooses | Why |
|---|---|---|
| Nearest | E1 | It is closer |
| Ours | E2 | Cost E1 = 64 s (two passengers delayed by the stops), cost E2 = 23 s |

If E2 is far away (floor 55), a passenger going 5 to 20 is given to E1, because it shares E1's last stop and adds only one stop. Both cases are tests in `test_allocation.py`.

### Problems that testing found
- **Endless repeated calls:** a refused passenger called again at once, to the same full elevator with its doors still open, and was refused again and again. **Fix:** the new call is sent only after the doors close.
- **Cropped GUI panel:** the left panel was measured before the right one was added. **Fix:** measure after the page is built and when the window changes size.
- **Boarding time:** the contract example (5.10 and 22.22) only matches when the boarding time has no randomness, so that test uses `std = 0`.

## Not tested yet, and known limits
- **MicroPython / ESP32:** the algorithm is written to run there (no dependency on the simulator), but we have not run it on MicroPython yet.
- **The GUI** is checked by looking at screenshots, not by automatic tests.
- **One building** (the example config, two elevators) and **one traffic pattern.** We have not tried three or more elevators, or other building sizes.
- **The algorithm's estimate** treats a moving elevator as if it started from rest at its last reported floor, and uses the mean boarding time. It is an estimate, so the choice is not always the best one.
- **Ideas we did not test:** parking E2 as well; a smarter parking floor; elevators that serve only some floors (we decided all elevators serve all floors, and let the algorithm decide).

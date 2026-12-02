# Allocation Method

## Goal
Minimize the average time from the call to the elevator until arrival at the destination.

## The baseline method for comparison: the nearest elevator
Among the elevators that stop at both floors and are not expected to be full, pick the one closest to the source floor.
"Not full" means: the number of assigned passengers is lower than the number of places, and the weight (from the sensor, or an estimate) allows one more passenger.
If all are expected to be full, consider all of them.
The method is simple, but the nearest elevator is not always the fastest. It is used for comparison.

## Our method: lowest added time
For each new request:
1. Keep the elevators that stop at both `src` and `dst` and are expected to have room. (Room is estimated by the number of passengers and by weight. The algorithm does not know before boarding how much a passenger weighs, so it assumes about 75 kg. The real limit is weight: the elevator weighs, and if it is exceeded, the last one to enter gets out and calls again.)
2. For each of them, add the request to the stops and order them by LOOK.
3. Compute the cost:

   **cost = the new passenger's time + the delay added to the other passengers**

4. Choose the elevator with the lowest cost.
5. Update the algorithm's internal model for this elevator, and return an answer.

"Other passengers" includes those already in the elevator and those assigned to it who are still waiting.

An elevator that is currently moving in the opposite direction from the passenger can also be chosen: it can serve them on its way back, if its cost is the lowest.

## How time is estimated
The estimate includes:
- Travel time, with acceleration, maximum speed and deceleration
- Time to open and close doors
- Time for passengers to enter and exit, using the average value

## Example
| Elevator | New passenger | Delay to others | Cost |
|---|---|---|---|
| E1 | 20 s | 3 passengers x 10 s = 30 s | 50 s |
| E2 | 35 s | 0 s | 35 s |

E2 is chosen, even though E1 serves the new passenger faster.

An example we tested in practice (a test in `tests/test_allocation.py`): two elevators that stop at all floors, E1 at floor 3 on its way to floor 20 with two passengers, and E2 idle at floor 10. A new passenger requests from floor 5 to floor 6. E1's cost is about 64 seconds (because the two passengers inside are delayed), and E2's cost is about 23 seconds, so E2 is chosen. The baseline would have sent to E1 because it is closer.

## Special cases
- **Equal cost:** choose the elevator with the smallest id, so that the same situation always gives the same decision.
- **All suitable elevators are expected to be full:** consider all of them, and include in the cost the wait until room frees up.

## What kind of algorithm this is
This is a computational algorithm: it simulates the route of each elevator and computes how long each passenger will wait. It is not machine learning, and we do not predict future requests (the algorithm receives no information about them). Traffic by time of day (morning and evening peaks) is used only by the generator and for parking idle elevators, not by the decision itself. Traffic prediction is a direction for the future (see `testing-strategy.md`, "Ideas we did not test").

## Limitations
- Every decision uses only what is known now. Later requests can make it a worse choice, so the method does not guarantee the best result in general.
- We compare it in the simulator against other methods, on exactly the same requests (see `results.md` and `experiments.md`).

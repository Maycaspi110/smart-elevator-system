# Allocation Method

## Goal
Minimize the average time from calling an elevator to arriving at the destination.

## Baseline: Nearest Elevator
Among the elevators that stop at both floors and are not expected to be full (fewer assigned passengers than seats), choose the one closest to the source floor.
If all of them are expected to be full, consider all of them.
It is simple, but the closest elevator is not always the fastest. We use it for comparison.

## Our Method: Lowest Added Time
For each new request:
1. Keep the elevators that stop at both src and dst and are expected to have room. (Room is estimated from the number of persons, because the algorithm does not know the weight of a passenger before they board. The real limit is the weight: the elevator measures it, and if it is exceeded the last person to enter leaves and calls again.)
2. For each one, add the request to its stops and order them by LOOK.
3. Calculate its cost:

   cost = time of the new passenger + delay added to the other passengers

4. Choose the elevator with the lowest cost.
5. Update the algorithm's model of that elevator and return the response.

"Other passengers" includes those inside the elevator and those assigned to it who are still waiting.

An elevator moving away from the passenger is not ruled out. It can serve the request on its way back if its cost is the lowest.

## Estimating Time
The estimate includes:
- Travel time, with acceleration, maximum speed and deceleration
- Door opening and closing time
- Boarding and leaving time, using the mean value

## Example
| Elevator | New passenger | Delay to others | Cost |
|---|---|---|---|
| E1 | 20 s | 3 passengers x 10 s = 30 s | 50 s |
| E2 | 35 s | 0 s | 35 s |

E2 is chosen, although E1 serves the new passenger sooner.

## Special Cases
- Equal cost: choose the elevator with the smallest id, so the same state gives the same decision.
- All suitable elevators are expected to be full: consider all of them, and include the wait until there is room.

## Limitations
- Each decision uses only what is known now. Later requests can make it a worse choice, so the method does not guarantee the best overall result.
- We compare it with the baseline in the simulator, using the same requests.
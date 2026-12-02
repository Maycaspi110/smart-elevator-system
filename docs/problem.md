# Definition of the Optimization Problem

## Fixed data
The building's floors, the elevators in it, and the maximum load of each elevator (maximum weight and maximum number of passengers).

## Real-time input
- **Request:** the call time, the source floor and the destination floor.
- **State of each elevator:** the floor, the queue of planned stops, and, if there are sensors, also the number of passengers and the current load in kg.

## The decision
Which elevator serves each request, and how to add the new stops to its route.

## The goal
Minimize the average time from the call to the elevator until arrival at the destination.

## Constraints
- The load in an elevator does not exceed the maximum (both in weight and in number of passengers).
- An elevator moves only when its door is closed.
- The door closes after X seconds with no one passing through, and does not close as long as a person is detected in the doorway.
- Every passenger reaches their destination, and no request is left unanswered.

## Online mode
Every decision is made only from what is known at that moment. There is no information about future requests.

## Assumptions
- **The system chooses the elevator, not the passenger.**
- **The allocation is final.** An elevator that arrives full is an exception, and the passenger is reassigned (see below).
- **If an elevator is expected to be full,** the system assigns a different elevator in advance.
- **An elevator with no requests** stays where it is, unless "parking" was defined for it in `settings.py`.
  - Parking: an elevator whose doors have been closed for 5 seconds with no passengers goes to a waiting floor that depends on the time of day (for example the lobby in the morning, and the middle of the upper half in the evening).
  - As soon as a request is assigned to it, it goes to the request.
  - The algorithm does not control this, because the contract has no message that moves an elevator without a request. It is behavior of the elevator itself, the same for every allocation algorithm.

## Measurement and load
- **Per the shared contract,** a repeated call gets a new `request_id`.
- **The simulator internally keeps the link** to the original call, and measures the time from the first call until arrival at the destination. The algorithm itself does not know it is the same person, and sees each call as a separate request.
- **The real limit is weight.** The elevator weighs those who enter. If they exceed the maximum weight, the last one to enter gets out and sends a new request.
- **The number of passengers is also limited** (`max_persons`), because even when the weight has not been exceeded, the elevator can be crowded. The elevator counts as full when either of the two conditions holds.
- **Before boarding,** the algorithm does not know how much each passenger weighs. It estimates the free room by the number of passengers, and if the elevator reports its weight (`load_kg`), also by weight, assuming a passenger weighs about 75 kg.

## Points to clarify in class
- How the simulator determines passenger weight. (In our case: random values in `settings.py`.)
- How to measure the time of a repeated request when comparing results between teams.

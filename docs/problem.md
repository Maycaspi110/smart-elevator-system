Optimization Problem Definition
Static Data

The building's floors, its elevators, and the maximum load of each elevator.

Real-Time Input
Request: call time, source floor and destination floor.
State of each elevator: position, direction, planned stops and current load.
Decision

Which elevator serves each request, and how to add the new stops to its route.

Objective

Minimize the average time from calling an elevator to arriving at the destination.

Constraints
An elevator's load must not exceed its maximum load.
An elevator moves only when its door is closed.
The door closes after X seconds with no one passing through, and does not close while a person is detected in the doorway.
Every passenger reaches their destination, and no request is left unserved.
Online Setting

Each decision is based only on what is known at that moment, with no information about future requests.

Assumptions
The system chooses the elevator, not the passenger.
An assignment is final. An elevator that arrives full is an exception, and the passenger is then assigned again.
If an elevator is expected to be full, the system assigns a different elevator in advance.
An elevator with no requests stays where it is, unless idle parking is defined for it in settings.py.
With idle parking, an elevator whose doors have been closed for 5 seconds with no passengers drives to a waiting floor that depends on the time of day (for example the lobby in the morning, and the middle of the upper half in the evening). As soon as a request is assigned to it, it goes to the request instead. The algorithm does not control this, because the contract has no message that moves an elevator without a request. It is a behavior of the elevator, the same for every allocation algorithm.
Measurement and Load
We follow the shared class contract: a repeated request gets a new request_id.
The simulator internally keeps the link to the original request, and measures the time from that first call until arrival at the destination.
The elevator measures the total load as passengers enter. If the limit is exceeded, the last passenger to enter leaves and sends a new request.
Before boarding, available space can be estimated from the number of passengers (max_persons).
To Clarify with the Class
How the simulator determines passenger weights.
How to measure the time of a repeated request when comparing results between teams.
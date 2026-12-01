# Our additions to the class contract (example values, not agreed upon by the class)

DURATION_S = 3600      # new requests are created during this time (seconds)
DOOR_DWELL_S = 3.0     # door closes after this many seconds with no one passing

# An idle elevator (doors closed, nothing to do) waits this long, then drives to its waiting floor.
# A new request makes it go to the request instead.
PARK_AFTER_IDLE_S = 5

# Where an idle elevator waits, per elevator id and traffic period name:
#   "lobby" - the lobby floor
#   "upper" - the middle of the upper half of the floors the elevator serves
#   None    - stays where it is (also for elevators that are not listed)
# The algorithm cannot move an elevator (the contract has no such message), so this is
# a behavior of the elevator itself, the same for every allocation algorithm.
IDLE_PARKING = {
    "E1": {"morning_peak": "lobby", "regular": None, "evening_peak": "upper"},
}

# Used to simulate the load sensor
PASSENGER_WEIGHT_KG = {"mean": 70, "std": 15, "min": 20}

# Some arrivals are groups with the same source and destination
GROUP_ARRIVALS = {"probability": 0.15, "min_size": 2, "max_size": 4}

# arrivals_per_min: average arrivals per minute (a group counts as one)
# from_lobby + to_lobby + between_floors = 1
TRAFFIC_PERIODS = [
    {"name": "morning_peak", "start_s": 0, "end_s": 1200, "arrivals_per_min": 4,
     "from_lobby": 0.80, "to_lobby": 0.05, "between_floors": 0.15},
    {"name": "regular", "start_s": 1200, "end_s": 2400, "arrivals_per_min": 2,
     "from_lobby": 0.30, "to_lobby": 0.30, "between_floors": 0.40},
    {"name": "evening_peak", "start_s": 2400, "end_s": 3600, "arrivals_per_min": 4,
     "from_lobby": 0.05, "to_lobby": 0.80, "between_floors": 0.15},
]
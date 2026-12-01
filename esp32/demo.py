"""Offline demo: the allocation algorithm running on the ESP32, with no network.

Good for the free online simulator (wokwi.com, an ESP32 with MicroPython): upload this file as
main.py, together with allocation.py, motion.py, route_planner.py and node.py. It prints the
decision for a few requests. The numbers are small examples.
"""
from node import Node


def elevator(id, initial_floor):
    return {"id": id, "floors": {"min": -2, "max": 20}, "initial_floor": initial_floor,
            "max_weight_kg": 1000, "max_persons": 13, "door_open_s": 2.0, "door_close_s": 2.5,
            "max_speed_floors_per_s": 0.8, "acceleration_floors_per_s2": 0.3,
            "boarding_time_s": {"mean": 1.2, "std": 0.3, "min": 0.3}}


config = {"seed": 1, "building": {"name": "Demo", "floors": {"min": -2, "max": 20},
                                  "elevators": [elevator("E1", 0), elevator("E2", 10)]}}

node = Node()
print(node.handle({"type": "config", "algorithm": "lowest", "config": config}))

# E1 is at floor 3, going up with 2 passengers to floor 20. E2 is idle at floor 10.
node.algorithm.models["E1"].onboard = [("X1", 20), ("X2", 20)]
states = [{"elevator_id": "E1", "time_s": 1.0, "floor": 3, "queue": [20], "persons": 2},
          {"elevator_id": "E2", "time_s": 1.0, "floor": 10, "queue": []}]

for request_id, src, dst in (("R1", 5, 6), ("R2", 0, 12), ("R3", 12, 0)):
    request = {"request_id": request_id, "time_s": 2.0, "src": src, "dst": dst}
    print(request, "->", node.handle({"type": "request", "states": states, "request": request}))
    states = []

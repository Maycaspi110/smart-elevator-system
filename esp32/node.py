"""The brain that runs on the ESP32 (and, for tests, on the PC).

It receives messages from the simulator as dicts (JSON) and answers with dicts.
Written for MicroPython: no dataclasses, typing or file access.

Messages (our own addition; the contract does not define messages between the
simulator and a device):
    {"type": "config", "algorithm": "lowest" or "nearest", "door_dwell_s": 3.0, "config": <SimulationConfig>}
        -> {"type": "ok"}
    {"type": "request", "states": [<ElevatorState>, ...], "request": <Request>}
        -> {"type": "response", "request_id": "R1", "elevator_id": "E1"}      (a contract Response)
    anything wrong -> {"type": "error", "message": "..."}
"""
from allocation import LowestAddedTime, NearestElevator

ALGORITHMS = {"lowest": LowestAddedTime, "nearest": NearestElevator}


class Node:
    def __init__(self):
        self.algorithm = None

    def handle(self, message):
        try:
            kind = message.get("type")
            if kind == "config":
                cls = ALGORITHMS[message.get("algorithm", "lowest")]
                self.algorithm = cls(message["config"], message.get("door_dwell_s", 3.0))
                return {"type": "ok"}
            if self.algorithm is None:
                return {"type": "error", "message": "send the config first"}
            if kind == "request":
                # The states are what happened since the last request
                for state in message.get("states", []):
                    self.algorithm.update_state(state)
                response = self.algorithm.allocate(message["request"])
                return {"type": "response", "request_id": response["request_id"],
                        "elevator_id": response["elevator_id"]}
            return {"type": "error", "message": "unknown message type " + str(kind)}
        except Exception as error:     # a bad message must not stop the board
            return {"type": "error", "message": str(error)}

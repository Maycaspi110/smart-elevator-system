"""The PC side of the ESP32 link: an allocator that asks the ESP32 over WiFi (TCP).

It has the same two operations as the local algorithms (update_state, allocate), so the
simulation uses it in exactly the same way:

    algorithm = RemoteAllocator(config, "192.168.1.50", 8266)
    Simulation(config, requests, algorithm)

To save traffic, state reports are collected and sent together with the next request, and a
report that did not change is not sent at all.
"""
import json
import socket

import settings


class RemoteAllocator:
    def __init__(self, config, host, port=8266, algorithm="lowest",
                 door_dwell_s=settings.DOOR_DWELL_S, timeout_s=10):
        self._socket = socket.create_connection((host, port), timeout=timeout_s)
        self._reader = self._socket.makefile("r", encoding="utf-8", newline="\n")
        self._last_seen = {}       # elevator_id -> (floor, queue, persons, load_kg)
        self._pending = {}         # elevator_id -> the latest changed state
        self.requests_sent = 0
        reply = self._ask({"type": "config", "algorithm": algorithm,
                           "door_dwell_s": door_dwell_s, "config": config})
        if reply.get("type") != "ok":
            raise RuntimeError("the ESP32 refused the config: " + str(reply))

    def update_state(self, state):
        key = (state["floor"], tuple(state["queue"]), state.get("persons"), state.get("load_kg"))
        if self._last_seen.get(state["elevator_id"]) != key:
            self._last_seen[state["elevator_id"]] = key
            self._pending[state["elevator_id"]] = state

    def allocate(self, request):
        reply = self._ask({"type": "request", "states": list(self._pending.values()),
                           "request": request})
        self._pending = {}
        self.requests_sent += 1
        if reply.get("type") == "error":
            raise ValueError(reply.get("message"))     # same kind of error as the local algorithms
        return {"request_id": reply["request_id"], "elevator_id": reply["elevator_id"]}

    def close(self):
        self._reader.close()
        self._socket.close()

    def _ask(self, message):
        self._socket.sendall((json.dumps(message) + "\n").encode("utf-8"))
        line = self._reader.readline()
        if not line:
            raise ConnectionError("the ESP32 closed the connection")
        return json.loads(line)

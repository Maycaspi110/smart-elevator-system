import json
import socket
import sys
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "simulator"))
sys.path.insert(0, str(ROOT / "esp32"))

from allocation import LowestAddedTime
from esp_link import RemoteAllocator
from node import Node
from server import serve
from simulation import Simulation

E = {"floors": {"min": 0, "max": 20}, "max_weight_kg": 1000, "max_persons": 3,
     "door_open_s": 2.0, "door_close_s": 2.0, "max_speed_floors_per_s": 1.0,
     "acceleration_floors_per_s2": 1.0, "boarding_time_s": {"mean": 1.0, "std": 0.3, "min": 0.3}}
CONFIG = {"seed": 5, "building": {"name": "T", "floors": {"min": 0, "max": 20},
                                  "elevators": [dict(E, id="E1", initial_floor=0),
                                                dict(E, id="E2", initial_floor=10)]}}


def request(request_id, src, dst, time_s=0.0):
    return {"request_id": request_id, "time_s": time_s, "src": src, "dst": dst}


class TestNode(unittest.TestCase):
    def test_config_then_request(self):
        node = Node()
        self.assertEqual(node.handle({"type": "config", "config": CONFIG}), {"type": "ok"})
        reply = node.handle({"type": "request", "states": [], "request": request("R1", 2, 8)})
        self.assertEqual(reply, {"type": "response", "request_id": "R1", "elevator_id": "E1"})

    def test_the_reply_is_a_contract_response(self):
        node = Node()
        node.handle({"type": "config", "config": CONFIG})
        reply = node.handle({"type": "request", "states": [], "request": request("R1", 2, 8)})
        self.assertEqual(set(reply) - {"type"}, {"request_id", "elevator_id"})

    def test_states_are_applied_before_the_request(self):
        node = Node()
        node.handle({"type": "config", "algorithm": "nearest", "config": CONFIG})
        states = [{"elevator_id": "E2", "time_s": 1.0, "floor": 5, "queue": []}]
        reply = node.handle({"type": "request", "states": states, "request": request("R1", 5, 9)})
        self.assertEqual(reply["elevator_id"], "E2")     # E2 moved next to floor 5

    def test_errors_are_returned_not_raised(self):
        node = Node()
        self.assertEqual(node.handle({"type": "request", "request": {}})["type"], "error")   # no config yet
        node.handle({"type": "config", "config": CONFIG})
        self.assertEqual(node.handle({"type": "request", "states": [],
                                      "request": request("R1", 3, 3)})["type"], "error")
        self.assertEqual(node.handle({"type": "nonsense"})["type"], "error")
        self.assertEqual(node.handle({})["type"], "error")
        self.assertEqual(node.handle({"type": "config", "algorithm": "magic",
                                      "config": CONFIG})["type"], "error")


class FakeEsp:
    """The same server code the ESP32 runs, on the PC, on a free port."""

    def __enter__(self):
        ready = threading.Event()
        self.port = None

        def on_ready(port):
            self.port = port
            ready.set()

        self.thread = threading.Thread(
            target=serve, args=(Node().handle, "127.0.0.1", 0, on_ready, 1), daemon=True)
        self.thread.start()
        ready.wait(5)
        return self

    def __exit__(self, *exc):
        self.thread.join(5)


class TestOverTheNetwork(unittest.TestCase):
    def test_request_and_response(self):
        with FakeEsp() as esp:
            remote = RemoteAllocator(CONFIG, "127.0.0.1", esp.port)
            self.assertEqual(remote.allocate(request("R1", 2, 8)),
                             {"request_id": "R1", "elevator_id": "E1"})
            remote.close()

    def test_an_error_on_the_esp_becomes_a_value_error(self):
        with FakeEsp() as esp:
            remote = RemoteAllocator(CONFIG, "127.0.0.1", esp.port)
            with self.assertRaises(ValueError):
                remote.allocate(request("R1", 3, 3))
            remote.close()

    def test_unchanged_states_are_not_sent_again(self):
        with FakeEsp() as esp:
            remote = RemoteAllocator(CONFIG, "127.0.0.1", esp.port)
            state = {"elevator_id": "E1", "time_s": 1.0, "floor": 0, "queue": []}
            remote.update_state(state)
            remote.update_state(dict(state, time_s=1.1))      # the same, only later
            self.assertEqual(len(remote._pending), 1)
            remote.allocate(request("R1", 2, 8))
            remote.update_state(dict(state, time_s=1.2))
            self.assertEqual(remote._pending, {})
            remote.close()

    def test_the_server_answers_garbage_with_an_error(self):
        with FakeEsp() as esp:
            conn = socket.create_connection(("127.0.0.1", esp.port))
            conn.sendall(b"this is not json\n")
            reply = json.loads(conn.makefile("r").readline())
            self.assertEqual(reply["type"], "error")
            conn.close()

    def test_a_full_simulation_gives_the_same_result_as_on_the_pc(self):
        """The ESP32 must make exactly the same decisions as the algorithm on the PC."""
        requests = []
        for i in range(1, 26):
            src = (i * 7) % 18
            dst = (src + 5 + src % 6) % 20
            if dst == src:
                dst += 1
            requests.append(request("R%02d" % i, src, dst, 3.0 + i * 4.5))
        local = Simulation(CONFIG, requests, LowestAddedTime(CONFIG))
        local.run()
        self.assertGreater(local.summary()["repeated_calls"], 0)    # capacity 3: refusals happen too

        with FakeEsp() as esp:
            remote = RemoteAllocator(CONFIG, "127.0.0.1", esp.port)
            via_esp = Simulation(CONFIG, requests, remote)
            via_esp.run()
            remote.close()
        self.assertEqual(via_esp.rows, local.rows)
        self.assertGreaterEqual(remote.requests_sent, len(requests))


if __name__ == "__main__":
    unittest.main()

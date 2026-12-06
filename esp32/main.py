"""Runs on the real ESP32: connects to WiFi and answers the simulator on the PC.

Needs wifi_config.py (copy wifi_config.example.py and fill in your WiFi), and these files
on the board: main.py, wifi_config.py, node.py, server.py, allocation.py, motion.py, route_planner.py
"""
import network
import time

import wifi_config
from node import Node
from server import serve


def connect_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(False)          # some boards (ESP32-C6) only work after the radio is reset
    time.sleep(1)
    wlan.active(True)
    time.sleep(1)
    for attempt in range(3):
        try:
            wlan.connect(wifi_config.SSID, wifi_config.PASSWORD)
        except OSError:
            wlan.active(False)
            time.sleep(1)
            wlan.active(True)
            time.sleep(1)
            continue
        for _ in range(30):
            if wlan.isconnected():
                return wlan.ifconfig()[0]
            time.sleep(0.5)
    raise RuntimeError("could not connect to WiFi " + wifi_config.SSID)


ip = connect_wifi()
print("ESP32 ready. Tell the simulator: --esp %s:8266" % ip)
node = Node()


def handler(message):
    reply = node.handle(message)
    if reply.get("type") == "response":    # visible on the USB console (Thonny)
        req = message["request"]
        print("request", req["request_id"], "floor", req["src"], "->", req["dst"],
              "= elevator", reply["elevator_id"])
    return reply


serve(handler, port=8266)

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
    wlan.active(True)
    if not wlan.isconnected():
        wlan.connect(wifi_config.SSID, wifi_config.PASSWORD)
        for _ in range(40):
            if wlan.isconnected():
                break
            time.sleep(0.5)
    if not wlan.isconnected():
        raise RuntimeError("could not connect to WiFi " + wifi_config.SSID)
    return wlan.ifconfig()[0]


ip = connect_wifi()
print("ESP32 ready. Tell the simulator: --esp %s:8266" % ip)
serve(Node().handle, port=8266)

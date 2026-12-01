# The ESP32 part

The allocation algorithm runs on an ESP32 (a small board with WiFi, programmed in MicroPython). The simulator on the PC sends it each request (from floor, to floor, plus what the elevators are doing), and the board answers with the elevator to use.

```
PC: simulation.py  --WiFi, one JSON line per message-->  ESP32: server.py -> node.py -> allocation.py
                   <---------- the chosen elevator -----
```

## The files

| File | Where it runs | What it does |
|---|---|---|
| `node.py` | board and PC | Receives a message (dict), runs the algorithm, returns a dict. No network inside, so it is easy to test |
| `server.py` | board and PC | A small TCP server: one JSON message per line in, one line out |
| `main.py` | board | Connects to your WiFi and starts the server |
| `wifi_config.example.py` | board | Copy to `wifi_config.py` and fill in your WiFi name and password. Never commit it |
| `wokwi_main.py` | online simulator | Everything in one file, made by `make_wokwi_file.py`. Paste it as `main.py` in Wokwi |
| `demo.py` | board or online simulator | A demo with no network: prints the decisions for a few requests |
| `../simulator/esp_link.py` | PC | `RemoteAllocator`: the simulation uses it instead of the local algorithm |

The board also needs three files from `simulator/`: `allocation.py`, `motion.py`, `route_planner.py`. They are the same files the PC uses, so the board makes the same decisions.

## Messages (our own addition; the contract has no message format for a device)
```
PC -> board  {"type": "config", "algorithm": "lowest", "door_dwell_s": 3.0, "config": <SimulationConfig>}
board -> PC  {"type": "ok"}
PC -> board  {"type": "request", "states": [<ElevatorState>, ...], "request": <Request>}
board -> PC  {"type": "response", "request_id": "R1", "elevator_id": "E1"}
board -> PC  {"type": "error", "message": "..."}
```
The `states` are only the reports that changed since the last request, so a request costs one round trip. The reply is a contract `Response` (plus `type`).

## 1. Try it right now, with no board (a pretend ESP32 on the PC)
Terminal 1:
```
python esp32/server.py
```
Terminal 2:
```
python simulator/simulation.py --esp 127.0.0.1:8266
```
At the end it prints `Same result as on the PC: True`.

## 2. The free online simulator (no board needed)
Wokwi (https://wokwi.com) simulates an ESP32 in the browser. It runs in the cloud, so your PC cannot connect to it, but it is good for showing the algorithm running on an ESP32 with MicroPython. (The steps are from memory and the site may look a little different.)
1. Go to https://wokwi.com, choose a new ESP32 project with MicroPython.
2. Open `esp32/wokwi_main.py` from this repo (it is the whole algorithm and the demo in one file), copy all of it, and paste it into the `main.py` tab in Wokwi, replacing what is there.
3. Press the green play button. The console under the code prints the decision for each request.
(If you change the algorithm, run `python esp32/make_wokwi_file.py` to rebuild that file.)

This is how it looked when we ran it. The black window at the bottom right is the board's console: MicroPython v1.21.0 on an ESP32, and the decision for each of the three requests (R1 to E2, R2 to E1, R3 to E2), the same as on the PC.

![The algorithm running on an ESP32 with MicroPython in the Wokwi simulator](../docs/images/wokwi-esp32-run.png)

## 3. A real ESP32 (when you have one)
1. Install MicroPython on the board (https://micropython.org/download/ESP32_GENERIC/), and a tool to copy files, for example Thonny or `mpremote`.
2. Copy `wifi_config.example.py` to `wifi_config.py` and fill in your WiFi.
3. Copy to the board: `main.py`, `wifi_config.py`, `node.py`, `server.py`, and from `simulator/`: `allocation.py`, `motion.py`, `route_planner.py`.
4. Reset the board. It prints its address, for example `192.168.1.50`.
5. On the PC (on the same WiFi): `python simulator/simulation.py --esp 192.168.1.50:8266`

## What was tested, and what was not
- **Tested:** the messages, the server and the client over a real network connection to a pretend board, and that a whole simulation gives exactly the same rows as running the algorithm on the PC (`tests/test_esp.py`).
- **Run on MicroPython:** the demo (`wokwi_main.py`) ran on MicroPython v1.21.0 in the Wokwi simulator and gave the same decisions as the PC (R1 to E2, R2 to E1, R3 to E2).
- **Not tested:** a physical board, and the WiFi server (`main.py`, `server.py`) on MicroPython. If something fails there, the first suspects are a missing file, WiFi settings, or memory.

# Results

A short summary of the assignment (section 12).

## What we built
- A request generator, a simulator (elevators with motion, doors, passengers boarding and exiting, and weight), and two allocation methods with the same interface.
- **The baseline method for comparison:** the nearest elevator that is not expected to be full.
- **Our method:** the elevator with the lowest cost, where cost = the new passenger's time + the delay that the new stops cause to passengers already assigned to that elevator.
- A 3D GUI that shows any two rules side by side on the same passengers, a script that computes the metrics from `output.csv` alone, and the ESP32 part: a small server that runs our method and answers the simulator over WiFi.

## The setup
- **The example building:** floors -2 to 20, two elevators. E1 stops at all floors. E2 is faster and skips floors 1 to 9 and the basement. We also tested 3 and 4 elevators: additional elevators speed up all the rules, but our method remains the fastest, with a similar gap. So two are enough for the example.
- **One simulated hour:** a morning peak (mostly going up from the lobby), a regular period, and an evening peak (mostly going down to the lobby). About 240 to 300 requests per run, some of them groups of 2 to 4 people.
- **Parking:** an idle E1 waits in the lobby in the morning and in the upper half in the evening. Details: `simulator/settings.py`.

## The main result
Average over 4 seeds (each seed gives different requests and passengers). Times in seconds, from the first call until arrival at the destination.

| Method | Average wait | Average total time | Repeated calls (per run) |
|---|---|---|---|
| Nearest elevator (comparison baseline) | 60.3 | 100.4 | 2.2 |
| **Lowest added time (ours)** | **41.0** | **71.7** | **0** |

Our method is about **29%** faster in total time and about 32% faster in waiting, and it was better in every seed (total time 69 to 75 seconds versus 97 to 103 seconds). To reproduce: `python simulator/compare_seeds.py`.

## What we learned
1. **Choosing by distance is not enough.** The nearest elevator may be on its way to a high floor with passengers, and stopping for a short hop delays everyone. Our cost includes that delay, so a short hop goes to an idle elevator, and a passenger traveling in the same direction as a busy elevator is assigned to it.
2. **Capacity matters.** Without a check for elevators expected to be full, many passengers were rejected and had to call again. Even the baseline method needed this check to be reasonable.
3. **The building has to match the load.** With the original example load (10 arrivals per minute at peaks) two elevators could not cope, and all the methods were very slow. We lowered the load in `settings.py`. Under a heavier load (7 per minute) our method stayed stable (4 repeated calls versus 314 for the baseline, before its fix).
4. **Parking did not help.** We tried the lobby in the morning and the upper half in the evening. The difference was under a second, probably because the elevators are almost never idle at peak hours. We kept it as realistic behavior.
5. **Testing the ESP32 part exposed two real bugs** in how the algorithm tracks the elevators (see the end of the experiments section in [testing-strategy.md](testing-strategy.md)). Both were fixed, and the numbers here were measured after the fixes.
6. **Weight and passenger count:** the real limit is weight, and the algorithm uses it (if the elevator reports it), in addition to the passenger count. In our data the passenger count reaches the limit first (13 passengers of about 70 kg is about 910 kg, below 1000), so weight almost never decides.

## Our method versus other rules
We also compared against "round robin", "least loaded" and "random", in three setups (3 seeds). Average total time in seconds:

| Rule | Example building | Two identical elevators | Fast and slow elevator |
|---|---|---|---|
| **Lowest added time (ours)** | **73.3** | **70.8** | **65.6** |
| Nearest elevator (baseline) | 101.1 | 83.4 | 95.5 |
| Least loaded | 80.2 | 85.6 | 93.3 |
| Round robin | 123.1 | 88.0 | 103.1 |
| Random | 125.4 | 92.1 | 107.8 |

Our method is the fastest in all three. The largest gap (30%) is when one elevator is fast and the other slow, because our method uses each elevator's speed in its estimate. More detail: [experiments.md](experiments.md).

(The GUI table covers a single hour only, and there "least loaded" is almost equal to our method: 77.7 versus 78.8 seconds. The averages over several seeds and setups above are the fair comparison.)

All the experiments, with numbers, are in [testing-strategy.md](testing-strategy.md).

## Comparison with a published paper
We rebuilt the setup of Crites & Barto (1998): 10 floors, 4 cars, a one-hour down-peak with their arrival rates, 30 seeds. In system time (wait plus ride) our method is 41 to 44 s, against 47 to 59 s for the classical controllers in the paper and 42 to 45 s for their best learned controller, so it is competitive with them. In average wait their learned controller is 3 to 5 s better than ours. Caveats: their controllers do not know the destination and ours does, and the paper does not say whether the arrival rates are per floor or for the whole building (we ran both). Details: [benchmark-crites-barto.md](benchmark-crites-barto.md).

## The assignment's papers
We read two of the five papers listed in the assignment in full (papers 3 and 4; the publishers blocked our tools, so a team member opened the others in a browser). For paper 2 we have the abstract and Figure 9, and for papers 1 and 5 only the conclusion. Only paper 4 gives numbers we could relate to ours. What we could and could not verify is in [related-work.md](related-work.md). The closest paper is the deep reinforcement learning controller (paper 4), which beats Nearest, Round Robin and Idle-Wait; it lowers the average wait by 41% and 12% against them, and ours lowers it by 15% to 46%, in a different setting, so we do not claim to beat the learned controller ([comparison-with-paper-4.md](comparison-with-paper-4.md)). We also compared with paper 2 (Tsai et al. 2025, standby positioning of idle elevators) in [comparison-with-paper-2.md](comparison-with-paper-2.md): against a closest-car dispatcher with the same parking, our dispatch reduces the total time by 25%, 14% and 10% at normal, light and very light load. This is not a reproduction of the paper, since we could not read its setup.

## Limitations
- One building, one traffic pattern, and a small number of seeds. About 29% is a good indication, not a promise for other buildings.
- The algorithm decides once per request and does not change its mind. A later request can make an earlier decision less good.
- The estimate treats a moving elevator as if it started from rest at the last reported floor, and uses the average boarding time.
- Passenger weights are random values we made up (`settings.py`), not measurements.
- The algorithm ran on MicroPython version 1.21.0 in the Wokwi ESP32 simulator and made the same three decisions as on the PC. The network part was tested against a simulated board on the PC and then on a physical ESP32-C6-Zero (MicroPython v1.29.0) over WiFi: all 232 requests of the hour were answered by the board with output identical to the PC run, in 70 ms on average per decision.

## What else could be done
- Try other boards, other networks and BLE (only WiFi was tested on the physical board).
- Try other buildings and other traffic patterns.

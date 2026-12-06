# Comparison with the closest paper: a deep reinforcement learning controller (paper 4)

**Paper:** Kumar Piyush Raj and Arun Pandian J., "A Smart Elevator Scheduling System Using Quantile Regression Deep Q-Network for Energy Optimization and Waiting Time Reduction", 2026 2nd International Conference on Advances in Intelligent Computing and Applications (AICAPS), IEEE, DOI 10.1109/AICAPS68631.2026.11452978 (Vellore Institute of Technology). This is paper 4 in the assignment's list. We read the full text.

## Why we chose this paper
Of the five papers in the assignment it is the one closest to our work:
- It compares a method with **Nearest and Round Robin**, the same families of rules we compare with, and measures the **average waiting time**, our main metric.
- It reports full tables with numbers and several seeds, so we can see how its gains look next to ours.
- The others are further away: paper 1 is a simulator with no dispatching results, paper 2 is about where idle elevators wait, paper 3 is a single elevator whose learning did not improve, and paper 5 needs cameras and learning.

## What the paper does
- **Method:** a Quantile Regression Deep Q-Network (QR-DQN, with a dueling network and prioritized experience replay) learns a policy by trial and error. Training takes 1000 episodes per seed (50,000 steps).
- **Setting:** a simulated building of 5 to 10 floors, a capacity limit, Poisson arrivals on every floor with a rate that depends on the floor, and energy constants for moving and for stopping. The paper does not give the number of elevators, speeds or door times.
- **What the agent decides:** its state is where the elevator is and how many passengers wait at each floor, and its **actions are Idle, Up, Down and Serve** (open doors). This is hall-call control: the destination of a passenger is not part of the state.
- **Reward:** served passengers minus 0.5 times waiting passengers minus 0.2 times energy.
- **Baselines (their definitions):** Nearest = go to the closest floor with waiting passengers. Round Robin = move around the floors regardless of demand. Idle-Wait = wait until there are passengers.
- **Metrics:** average waiting time (s), energy (kJ), passengers served per episode (also service efficiency and cumulative reward).

## Their results (their Tables I and II)
| Method | Average wait (s) | Energy (kJ) | Served |
|---|---|---|---|
| Nearest | 23.527 | 192.30 | 346 |
| Round Robin | 15.793 | 207.30 | 346 |
| Idle-Wait | 23.527 | 190.30 | 346 |
| QR-DQN | 13.840 | 181.25 | 345 |

From these numbers, QR-DQN lowers the average wait by **41% against Nearest and Idle-Wait and by 12% against Round Robin**, and the energy by 5% to 13%. Over three seeds (42, 123, 999) its wait is 13.4 to 14.1 s. A stress test with arrival rates from 0.7 to 2.0 and up to 200 passengers on a floor was also run. We noticed two small inconsistencies: the text says "20 to 30% less" waiting time than Nearest and Idle-Wait while the table gives 41%, and Nearest and Idle-Wait have exactly the same wait and served numbers.

## Our results against the same families of rules
Our rules assign each **request** to an **elevator** (destination dispatch), while their rules move one elevator, so the definitions differ and the absolute numbers cannot be compared (their wait is about 14 to 24 s in their setting, ours is 38 to 60 s in an office building of 23 floors under heavy traffic). What can be compared is how much each method gains over the same kinds of rules. Our average wait, 3 seeds, parking off (`docs/experiments.md`):

| Building | Ours | Nearest | Round robin | Wait lower than Nearest | Wait lower than Round robin |
|---|---|---|---|---|---|
| Example building | 41.8 s | 60.4 s | 77.9 s | 31% | 46% |
| Two identical elevators | 38.1 s | 44.6 s | 50.3 s | 15% | 24% |

Their learned controller gains 41% and 12% over the same families, and ours gains 15% to 46%. So the two are in the same range, but it is not a like-for-like comparison, and we cannot say which one is better.

## Where our approach differs, and why
| | Paper 4 | Our project |
|---|---|---|
| Decision | Move one elevator: Idle, Up, Down, Serve | Which elevator gets each request, with the destination known |
| Method | A neural network that **learns** by trial and error | A **cost formula**: the new passenger's time plus the delay to passengers already assigned |
| Training | 1000 episodes per seed | None. It decides from the current state |
| Energy | Part of the goal and the metric | Not in the goal. We have not measured it |
| Runs on a small board | Hardware is out of scope in the paper | Runs on an ESP32 with MicroPython (`esp32/`) |
| Explainable | A learned policy | Every choice has numbers we can print and test |
| Seeds | 3 | 3 to 4 in most experiments, up to 30 in the benchmark with Crites & Barto |

We chose a cost formula because the assignment asks for real-time allocation that can also run on an ESP32, with the destination given in advance. A cost estimate needs no training, little memory and gives checkable decisions. A learned controller could still improve with training on our building.

## What the paper has that we did not do
These come from the paper's evaluation and are the gaps we found:
1. **Energy.** They measure energy. We never did. We could count distance travelled and number of stops as a simple proxy.
2. **Tail waiting time.** Their introduction lists the 95th percentile of the wait. We report the average and the maximum only.
3. **Heavier loads.** They stress-tested arrival rates up to 2.0 times. We tested lighter loads and one heavier run, not a systematic sweep.
4. **Service efficiency.** Served divided by arrivals. In our runs everyone arrives, so it is 100%, but we do not report it.

## Limits
- We compare how much each method gains over the same families of rules, not the absolute times, because the settings differ.
- We did not implement a learning controller, so we cannot claim that ours beats it.

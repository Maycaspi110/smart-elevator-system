# Comparison with the closest paper: a deep reinforcement learning controller (paper 4)

Paper 4 in the assignment's list (IEEE Xplore document 11452978) is the one closest to our work, so we compare with it. We could read only its conclusion section (pasted from the page), not the full text, so the title, authors and tables are not in this file and we do not quote any numbers from the paper.

## What the paper does (from its conclusion only)
- A smart elevator control system based on a **Quantile Regression Deep Q-Network (QR-DQN)**: the elevator scheduling is written as a reinforcement learning problem, and an agent learns in a simulated building with random passenger arrivals.
- The goal is to reduce passenger waiting time and energy use, and to serve more passengers per cycle.
- It was compared with **classical rule-based policies: Nearest, Round Robin and Idle-Wait**, and the authors report that it did better, with tests over random seeds and traffic conditions.
- They mention training techniques (a dueling network, prioritized experience replay).
- Future work: coordinating **more than two elevators**, which suggests they used two, like our example.

## What is similar, and what is different
| | Paper 4 | Our project |
|---|---|---|
| Compared against | Nearest, Round Robin, Idle-Wait | Nearest (baseline), Round Robin, Least loaded, Random |
| Number of elevators | Two (from the future-work sentence) | Two in the main example, and 3 and 4 tested |
| Method | A neural network that **learns** a policy by trial and error | A **cost formula**: for every elevator, estimate the new passenger's time plus the delay to the passengers already assigned, and pick the smallest |
| Training | Needs many simulated runs before it works | None. It decides from the current state |
| Energy | Part of the goal | Not modeled |
| Runs on a small board | A neural network is heavy for an ESP32 | The algorithm runs on an ESP32 with MicroPython (`esp32/`) |
| Explainable | Hard to say why a choice was made | Every choice has numbers we can print and check |

## Our results against the same rules
We cannot compare with the numbers of the paper, since we did not see them. What we can show is how our method does against the same kind of rules the paper used (`python simulator/experiments.py`, average total time in seconds from the first call to arrival, 3 seeds, idle parking off, so idle elevators wait where they stopped):

| Rule | Example building | Two identical elevators |
|---|---|---|
| **Lowest added time (ours)** | **73.3** | **70.8** |
| Nearest elevator | 101.1 | 83.4 |
| Round robin | 123.1 | 88.0 |

Ours is faster than Nearest by 27% and 15%, and faster than Round Robin by 40% and 20%. The paper's controller also beats these rules, so against rules of this kind both approaches do better. The paper does not tell us (in the part we read) by how much, so we cannot say which of the two is better.

## Why we chose this method
- The assignment asks for a method that runs in real time and also on an ESP32. A cost estimate needs no training and little memory, and the same code runs on the PC and on the board.
- We know the destination before boarding (destination dispatch), so the cost can say how much a new passenger delays the others. This is what lets a short hop go to a free elevator.
- It is easy to test and to explain: each decision has a cost that can be checked in a unit test.
- It does not depend on the traffic it was trained on. A learned policy may work worse on a building or traffic it did not see.

## Limits
- We read only the paper's conclusion, so this is a comparison of approaches and of the rule families, not of numbers.
- We did not implement a learning controller. We cannot claim that ours beats it.
- A learned controller could improve with training on our building, and could also use energy in its goal. Ours does not model energy.

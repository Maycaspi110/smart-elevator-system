# Comparison with a published paper: Tsai et al. (2025)

**Paper:** I-Ning Tsai, You-Xuan Wu, Yueh-Hsuan Huang, Yu-Chen Chen, Jian-Jiun Ding, "Optimization of Elevator Standby Scheduling Strategy in Smart Buildings", *Applied System Innovation* 8(5), article 132, 2025 (National Taiwan University, CC BY 4.0). DOI 10.3390/asi8050132. This is paper 2 in the assignment's list.

## What we know about the paper, and what we do not
The publisher's site blocked us (HTTP 403), so we did **not** read the full text. Everything below comes from the abstract and the bibliographic record, and from one search-result snippet, which we mark.

- **The problem:** where an elevator should wait when it is idle ("standby scheduling"), in a smart building.
- **The method (abstract):** a combined score of expected waiting time and energy use chooses the standby floors, with tunable parameters. It sits on top of an ordinary closest-car dispatcher.
- **The result (abstract):** more than 24% less average waiting time. In their Figure 9 (seen in a screenshot), increasing the weight of the waiting-time term from 0.2 to 0.8 lowers the average waiting time by 8.6% up to 22.9% compared with no standby strategy, while energy rises by 1.2% up to 26.5%. So their gain in waiting time costs energy.
- **The setup (from a search snippet, not verified):** a custom Python simulator, with mid-rise and high-rise office buildings.
- **Not known to us:** the floors, number of elevators, speeds, door times, arrival rates, run length, the exact baseline, and the tables.

## How our approach differs, and why
| | Tsai et al. | Our project |
|---|---|---|
| What is optimized | Where idle elevators wait | Which elevator takes each new request (destination dispatch) |
| Dispatching | A closest-car rule | **Lowest added time:** the new passenger's time plus the delay to passengers already assigned |
| Objective | Waiting time and energy | Time from the call until arrival at the destination (the assignment's objective). We do not model energy |
| Idle elevators | Chosen by their score | A simple rule: lobby in the morning peak, upstairs in the evening peak (`settings.py`) |

We went a different way because the assignment asks us to design the **allocation** of an elevator to a call, with the destination known in advance, and to minimize the time until arrival at the destination. Standby positioning is a different decision, made when there are no calls. We still used the paper as a reference: it shows that parking matters, and it uses a closest-car dispatcher, which is what our baseline is.

## The comparison we ran
We cannot reproduce their setup, so we compared the two kinds of system **in our own simulator** (`python simulator/light_load_parking.py`, 10 seeds, the example building, times in seconds):

- **A system of the paper's kind (only roughly):** the closest-car dispatcher, with both elevators parked by time of day when idle.
- **Our system:** lowest-added-time dispatch, with the same parking.

| Load (arrivals per minute in the three periods) | Closest car + parking | Ours + parking | Ours is faster by |
|---|---|---|---|
| normal (4 / 2 / 4) | 91.4 | 68.2 | **25%** |
| light (1 / 0.5 / 1) | 40.7 | 35.1 | **14%** |
| very light (0.4 / 0.2 / 0.4) | 35.8 | 32.1 | **10%** |

These are average total times (wait plus ride). Our method is faster at every load, and the gap is largest when the building is busy, probably because that is when the choice of elevator matters more than where idle elevators wait.

**Does parking help here, as the paper reports?** Yes, mostly when the building is quiet. Average wait with both elevators parked compared with no parking:

| Load | Closest car | Ours |
|---|---|---|
| normal | 12% less | 5% less |
| light | 24% less | 21% less |
| very light | 29% less | 24% less |

So a gain of about 24%, of the same order as the one in the abstract appears in our simulator too, in a quiet building, but with a different baseline, traffic and policy, so it is not a replication. Our method gains somewhat less from parking because it already takes the position of every elevator into account when it chooses.

## Limits of this comparison
- It is **not** a reproduction of the paper. We do not know their baseline, their traffic or their numbers. We only ask the same question in our simulator.
- Our parking is a simple time-of-day rule, not their score. We did not model energy. A better standby policy (such as theirs) could improve both systems, ours as well.
- One building and one traffic pattern, 10 seeds.
- A statement that our method is "more efficient than the paper" would not be correct: the paper optimizes something else. What we can say is that, on a system of the paper's kind (closest-car dispatch plus standby positioning), our dispatching reduces the total time by 10% to 25% in our simulator.

Full tables, with the average wait as well: [light-load-parking.md](light-load-parking.md).

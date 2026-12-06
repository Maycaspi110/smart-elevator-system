# Related work: the papers listed in the assignment

The assignment lists five academic papers. We compare our method with **paper 4**, the closest one (details and numbers in [comparison-with-paper-4.md](comparison-with-paper-4.md)). The others are listed here, with the reason we did not compare with them.

| # | Paper | What it does | Why not compared |
|---|---|---|---|
| 1 | E. O. Tartan, "ESRA 2.0: Elevator Simulator for Metaheuristic Optimization Algorithms", CIIS 2025 | A MATLAB simulator for comparing metaheuristics (GA, PSO, DE) for elevator dispatching, with recording and playback of traffic | A simulation platform, with no dispatching results to compare. It uses the same idea as ours of running every algorithm on identical recorded traffic |
| 2 | I-N. Tsai et al., "Optimization of Elevator Standby Scheduling Strategy in Smart Buildings", Applied System Innovation 8(5), 132, 2025 | Where idle elevators wait (parking), on top of a closest-car dispatcher | A different decision (parking, not allocation) |
| 3 | Z. Cao et al., "Application of Deep Q Learning with Simulation Results for Elevator Optimization", arXiv 2210.00065 (2022) | One elevator with up/down hall calls, deep Q-learning against a simple controller | One elevator, no destination dispatch, and the learned controller did not improve |
| 4 | K. P. Raj and A. Pandian J., "A Smart Elevator Scheduling System Using Quantile Regression Deep Q-Network for Energy Optimization and Waiting Time Reduction", AICAPS 2026 | Deep reinforcement learning (QR-DQN) against Nearest, Round Robin and Idle-Wait | **Compared**: [comparison-with-paper-4.md](comparison-with-paper-4.md) |
| 5 | S. Wang et al., "Smart dispatching and optimal elevator group control through real-time occupancy-aware deep learning of usage patterns", Advanced Engineering Informatics 48 (2021) | Dispatching with cab occupancy estimated by cameras and learned usage patterns | Needs cameras and learning, which we do not use |

**What we read.** The publishers' sites blocked our tools, so a team member opened the papers in a browser. We read papers 3 and 4 in full, and only parts of the others (paper 2: abstract and one figure; papers 1 and 5: the conclusion). So the table above describes them only as far as we read.

**One more numeric comparison.** Besides paper 4, we compared our method with the published results of Crites & Barto (1998), which is not in the assignment's list but gives tables we could rebuild: [benchmark-crites-barto.md](benchmark-crites-barto.md).

**The "AI and traffic algorithms" feature of the assignment.** Our allocation does not learn from history. The time of day is used only for parking an idle elevator (lobby in the morning, upstairs in the evening).

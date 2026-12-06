# Related work: the papers listed in the assignment

The assignment lists five academic papers. This page says, for each one, what we could verify and how it relates to our algorithm. Blog posts and videos in the same list are general background and are not compared.

**What we read.** The publisher sites blocked our tools (HTTP 403), so the text of papers 1, 2, 4 and 5 was opened in a browser by a team member. Paper 4 and paper 3 were read in full. For papers 1 and 5 we only have the conclusion section, and for paper 2 the abstract and Figure 9. Only paper 4 has results in a form we can relate to ours. The other numeric comparison is with Crites & Barto (1998), in [benchmark-crites-barto.md](benchmark-crites-barto.md).

| # | Paper | Problem | What we could verify | Comparison with ours |
|---|---|---|---|---|
| 1 | E. O. Tartan, "ESRA 2.0: Elevator Simulator for Metaheuristic Optimization Algorithms", CIIS 2025, doi 10.1145/3787256.3787267 | A MATLAB simulator for comparing metaheuristics (GA, PSO, DE) for elevator dispatching, with recording and playback of traffic | Conclusion section only | A simulation platform, not a dispatching result, so there are no results to compare. It does use the same idea as ours of running every algorithm on identical recorded traffic |
| 2 | I-N. Tsai et al., "Optimization of Elevator Standby Scheduling Strategy in Smart Buildings", Applied System Innovation 8(5), 132, 2025 | **Where idle elevators wait** (parking), on top of a closest-car dispatcher | Abstract only: more than 24% less average waiting time | Different problem, but related to our parking. See the experiment below |
| 3 | Z. Cao et al., "Application of Deep Q Learning with Simulation Results for Elevator Optimization", arXiv 2210.00065 (2022) | One elevator, up/down hall calls, deep Q-learning against a simple controller | Read in full. The learned controller did not improve, and the results are screenshots of logs without usable numbers | Not comparable: one elevator, no destination dispatch, no numbers to match |
| 4 | K. P. Raj and A. Pandian J., "A Smart Elevator Scheduling System Using Quantile Regression Deep Q-Network for Energy Optimization and Waiting Time Reduction", AICAPS 2026, doi 10.1109/AICAPS68631.2026.11452978 | Deep reinforcement learning (QR-DQN) that moves one elevator (Idle, Up, Down, Serve), compared with Nearest, Round Robin and Idle-Wait | Read in full: wait 13.8 s against 23.5 s (Nearest, Idle-Wait) and 15.8 s (Round Robin); energy 5% to 13% lower | **The closest paper. Compared in [comparison-with-paper-4.md](comparison-with-paper-4.md)** |
| 5 | S. Wang et al., "Smart dispatching and optimal elevator group control through real-time occupancy-aware deep learning of usage patterns", Advanced Engineering Informatics 48 (2021), doi 10.1016/j.aei.2021.101286 | Dispatching that uses cab occupancy estimated with cameras and learned usage patterns | Conclusion section: it improves the quantity and quality of service "in most cases" (discrete event simulation). Its stated limits: camera placement errors, and a fixed occupancy factor | Needs cameras and learning, which we do not use. No numbers read, so no comparison |

## What this means for our algorithm
- **Destination dispatch with a cost model.** Our method needs no learning: it estimates, for every elevator, the time of the new passenger plus the delay it adds to the passengers already assigned. Paper 5 (from its abstract) and paper 3 use learning or occupancy sensing instead. We did not compare against them, because we could not read their setups or results.
- **"AI and traffic algorithms" in the assignment** asks for software that uses passenger patterns and rush hours. Ours uses the time of day only for parking an idle elevator (lobby in the morning, upstairs in the evening). The allocation itself does not learn from history.
- **The only numeric comparison we could make** is with Crites & Barto (1998): our method has the lowest total time (system time) in all their three tables and about the same as their best learned controller, but a longer average wait than that controller. See [benchmark-crites-barto.md](benchmark-crites-barto.md).

## Paper 4: the closest paper
A deep reinforcement learning controller, compared by its authors with Nearest, Round Robin and Idle-Wait: it lowers the average wait by 41% and 12% against them. Our method lowers the average wait by 15% to 46% against Nearest and Round robin in our simulator. The settings differ, so we do not claim that ours beats the learned controller. See [comparison-with-paper-4.md](comparison-with-paper-4.md).

## Paper 2 in detail
Paper 4 is the closest to our method, and paper 2 is the closest to our parking. The summary, how our approach differs, and the comparison are in [comparison-with-paper-2.md](comparison-with-paper-2.md). In brief: with a closest-car dispatcher plus parking (a system of the paper's kind) against our dispatch with the same parking, ours reduces the total time by 25%, 14% and 10% at normal, light and very light load. Parking itself cuts the average wait by about 24% in a quiet building, like the gain in the paper's abstract. This is not a reproduction of the paper, and we could not read its setup.

## Ideas to improve (not done)
- Parking for both elevators, and a smarter choice of the waiting floor from the time of day.
- Giving the new passenger's own wait more weight in the cost, to lower the average wait. A similar change to the cost formula did not help before (see experiment 8 in [testing-strategy.md](testing-strategy.md)).

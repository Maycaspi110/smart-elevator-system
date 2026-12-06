# Related work: the papers listed in the assignment

The assignment lists five academic papers. This page says, for each one, what we could verify and how it relates to our algorithm. Blog posts and videos in the same list are general background and are not compared.

**Honest limits.** The publisher sites of papers 1, 2, 4 and 5 returned an access error (HTTP 403) when we tried to read them, so for those we only know the bibliographic data and, for some, the abstract. Only paper 3 was read in full. No paper gave numbers we could reproduce and check, except through the separate comparison with Crites & Barto (1998) in [benchmark-crites-barto.md](benchmark-crites-barto.md).

| # | Paper | Problem | What we could verify | Comparison with ours |
|---|---|---|---|---|
| 1 | E. O. Tartan, "ESRA 2.0: Elevator Simulator for Metaheuristic Optimization Algorithms", CIIS 2025, doi 10.1145/3787256.3787267 | A simulator for optimizing elevator control with metaheuristics (from the title) | Citation only | Not read, no comparison |
| 2 | I-N. Tsai et al., "Optimization of Elevator Standby Scheduling Strategy in Smart Buildings", Applied System Innovation 8(5), 132, 2025 | **Where idle elevators wait** (parking), on top of a closest-car dispatcher | Abstract only: more than 24% less average waiting time | Different problem, but related to our parking. See the experiment below |
| 3 | Z. Cao et al., "Application of Deep Q Learning with Simulation Results for Elevator Optimization", arXiv 2210.00065 (2022) | One elevator, up/down hall calls, deep Q-learning against a simple controller | Read in full. The learned controller did not improve, and the results are screenshots of logs without usable numbers | Not comparable: one elevator, no destination dispatch, no numbers to match |
| 4 | IEEE Xplore document 11452978 | Unknown (the page returned nothing) | Nothing | Not read, no comparison |
| 5 | S. Wang et al., "Smart dispatching and optimal elevator group control through real-time occupancy-aware deep learning of usage patterns", Advanced Engineering Informatics 48 (2021), doi 10.1016/j.aei.2021.101286 | Group control that uses occupancy estimated by computer vision and learned traffic patterns | Abstract summary only | Not read, no comparison. Our algorithm does not learn patterns or use cameras |

## What this means for our algorithm
- **Destination dispatch with a cost model.** Our method needs no learning: it estimates, for every elevator, the time of the new passenger plus the delay it adds to the passengers already assigned. Paper 5 (from its abstract) and paper 3 use learning or occupancy sensing instead. We did not compare against them, because we could not read their setups or results.
- **"AI and traffic algorithms" in the assignment** asks for software that uses passenger patterns and rush hours. Ours uses the time of day only for parking an idle elevator (lobby in the morning, upstairs in the evening). The allocation itself does not learn from history.
- **The only numeric comparison we could make** is with Crites & Barto (1998): our method has the lowest total time (system time) in all their three tables and about the same as their best learned controller, but a longer average wait than that controller. See [benchmark-crites-barto.md](benchmark-crites-barto.md).

## Experiment related to paper 2: does parking help?
Paper 2's abstract reports more than 24% less average waiting time from choosing where idle elevators wait. In our normal one-hour run parking changed the result by less than a second, because the elevators are almost never idle. We therefore lowered the arrival rate and repeated the comparison (10 seeds, example building, parking from `settings.py`). The table and the setup are in [light-load-parking.md](light-load-parking.md). In brief:

- In the busy run parking changes almost nothing (0.1% for the nearest-elevator rule, 1.1% for ours).
- At a very light load parking cuts the average wait of the **nearest-elevator** baseline by about 27% (16.0 s to 11.6 s) and of **our method** by about 17% (13.3 s to 11.1 s). So a gain of the size reported in paper 2 appears in our simulator too, but only when the building is quiet.
- Our method gains less from parking because it already accounts for where each elevator is when it chooses.
- This is not a reproduction of paper 2: we could not read its setup, and our parking policy is simple (only elevator E1 parks).
- With parking on, our method is still faster than the baseline at every load.

## Ideas to improve (not done)
- Parking for both elevators, and a smarter choice of the waiting floor from the time of day.
- Giving the new passenger's own wait more weight in the cost, to lower the average wait. A similar change to the cost formula did not help before (see experiment 8 in [testing-strategy.md](testing-strategy.md)).

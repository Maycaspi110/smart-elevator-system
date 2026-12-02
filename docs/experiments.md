# Experiments: our method against other rules

Generated automatically by `python simulator/experiments.py`. Times are in seconds, measured from the first call until arrival, averaged over the passengers and over seeds [1, 2, 3]. Idle parking is off.

## Example building (E1 stops at every floor, E2 is faster but skips floors)

| Rule | Average wait | Average total time | Repeated calls | Total time per seed |
|---|---|---|---|---|
| **Lowest added time (our method)** | **41.8** | **73.3** | 0.0 | [68.1, 75.4, 76.5] |
| Least loaded | 47.2 | 80.2 | 0.0 | [77.4, 83.2, 80.1] |
| Nearest elevator (baseline) | 60.4 | 101.1 | 1.7 | [100.2, 106.0, 97.2] |
| Round robin | 77.9 | 123.1 | 13.0 | [111.5, 118.7, 138.9] |
| Random | 80.0 | 125.4 | 11.7 | [138.4, 132.6, 105.3] |

Our method is the fastest: 9% faster than the best of the others.

## Two identical elevators

| Rule | Average wait | Average total time | Repeated calls | Total time per seed |
|---|---|---|---|---|
| **Lowest added time (our method)** | **38.1** | **70.8** | 0.0 | [67.5, 74.8, 70.1] |
| Nearest elevator (baseline) | 44.6 | 83.4 | 0.0 | [83.6, 85.0, 81.5] |
| Least loaded | 49.0 | 85.6 | 0.0 | [87.1, 81.7, 88.2] |
| Round robin | 50.3 | 88.0 | 0.0 | [88.9, 87.5, 87.6] |
| Random | 53.1 | 92.1 | 0.0 | [90.6, 91.4, 94.1] |

Our method is the fastest: 15% faster than the best of the others.

## One fast and one slow elevator (same floors)

| Rule | Average wait | Average total time | Repeated calls | Total time per seed |
|---|---|---|---|---|
| **Lowest added time (our method)** | **35.2** | **65.6** | 0.0 | [67.6, 67.3, 62.1] |
| Least loaded | 55.5 | 93.3 | 0.0 | [92.2, 94.2, 93.7] |
| Nearest elevator (baseline) | 53.0 | 95.5 | 0.7 | [99.1, 92.4, 94.9] |
| Round robin | 60.6 | 103.1 | 0.0 | [106.2, 101.4, 101.8] |
| Random | 64.6 | 107.8 | 0.0 | [107.4, 107.1, 109.0] |

Our method is the fastest: 30% faster than the best of the others.


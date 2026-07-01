# Robustness Slice Report

| family | slice | n | n_alarm | n_safe | alarm_recall | safe_false_alarm_rate | balanced_accuracy | precision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ATL CNN1D | short_<=100 | 4 | 1 | 3 | 1.0 | 0.0 | 1.0 | 1.0 |
| ATL CNN1D | mid_101_300 | 6 | 5 | 1 | 1.0 | 0.0 | 1.0 | 1.0 |
| ATL CNN1D | long_301_800 | 2 | 2 | 0 | 1.0 | 0.0 | 0.5 | 1.0 |
| ATL CNN1D | very_long_>800 | 7 | 7 | 0 | 0.5714285714285714 | 0.0 | 0.2857142857142857 | 1.0 |
| ATL TCN | short_<=100 | 4 | 1 | 3 | 1.0 | 0.0 | 1.0 | 1.0 |
| ATL TCN | mid_101_300 | 6 | 5 | 1 | 1.0 | 0.0 | 1.0 | 1.0 |
| ATL TCN | long_301_800 | 2 | 2 | 0 | 1.0 | 0.0 | 0.5 | 1.0 |
| ATL TCN | very_long_>800 | 7 | 7 | 0 | 0.42857142857142855 | 0.0 | 0.21428571428571427 | 1.0 |
| ATL Transformer | short_<=100 | 4 | 1 | 3 | 1.0 | 0.0 | 1.0 | 1.0 |
| ATL Transformer | mid_101_300 | 6 | 5 | 1 | 1.0 | 0.0 | 1.0 | 1.0 |
| ATL Transformer | long_301_800 | 2 | 2 | 0 | 0.5 | 0.0 | 0.25 | 1.0 |
| ATL Transformer | very_long_>800 | 7 | 7 | 0 | 0.42857142857142855 | 0.0 | 0.21428571428571427 | 1.0 |
| Classical RF | short_<=100 | 4 | 1 | 3 | 0.0 | 0.0 | 0.5 | 0.0 |
| Classical RF | mid_101_300 | 6 | 5 | 1 | 0.8 | 0.0 | 0.9 | 1.0 |
| Classical RF | long_301_800 | 2 | 2 | 0 | 0.5 | 0.0 | 0.25 | 1.0 |
| Classical RF | very_long_>800 | 7 | 7 | 0 | 0.42857142857142855 | 0.0 | 0.21428571428571427 | 1.0 |
| FROG SSL CNN1D | short_<=100 | 4 | 1 | 3 | 1.0 | 0.0 | 1.0 | 1.0 |
| FROG SSL CNN1D | mid_101_300 | 6 | 5 | 1 | 0.8 | 0.0 | 0.9 | 1.0 |
| FROG SSL CNN1D | long_301_800 | 2 | 2 | 0 | 1.0 | 0.0 | 0.5 | 1.0 |
| FROG SSL CNN1D | very_long_>800 | 7 | 7 | 0 | 0.42857142857142855 | 0.0 | 0.21428571428571427 | 1.0 |
| FROG SSL TCN | short_<=100 | 4 | 1 | 3 | 1.0 | 0.0 | 1.0 | 1.0 |
| FROG SSL TCN | mid_101_300 | 6 | 5 | 1 | 0.8 | 0.0 | 0.9 | 1.0 |
| FROG SSL TCN | long_301_800 | 2 | 2 | 0 | 1.0 | 0.0 | 0.5 | 1.0 |
| FROG SSL TCN | very_long_>800 | 7 | 7 | 0 | 0.42857142857142855 | 0.0 | 0.21428571428571427 | 1.0 |
| FROG SSL Transformer | short_<=100 | 4 | 1 | 3 | 1.0 | 0.0 | 1.0 | 1.0 |
| FROG SSL Transformer | mid_101_300 | 6 | 5 | 1 | 0.6 | 0.0 | 0.8 | 1.0 |
| FROG SSL Transformer | long_301_800 | 2 | 2 | 0 | 1.0 | 0.0 | 0.5 | 1.0 |
| FROG SSL Transformer | very_long_>800 | 7 | 7 | 0 | 0.5714285714285714 | 0.0 | 0.2857142857142857 | 1.0 |
| Ours semantic-motion | short_<=100 | 4 | 1 | 3 | 1.0 | 0.0 | 1.0 | 1.0 |
| Ours semantic-motion | mid_101_300 | 6 | 5 | 1 | 1.0 | 0.0 | 1.0 | 1.0 |
| Ours semantic-motion | long_301_800 | 2 | 2 | 0 | 1.0 | 0.0 | 0.5 | 1.0 |
| Ours semantic-motion | very_long_>800 | 7 | 7 | 0 | 0.5714285714285714 | 0.0 | 0.2857142857142857 | 1.0 |
| Rule baseline | short_<=100 | 4 | 1 | 3 | 0.0 | 0.0 | 0.5 | 0.0 |
| Rule baseline | mid_101_300 | 6 | 5 | 1 | 0.0 | 0.0 | 0.5 | 0.0 |
| Rule baseline | long_301_800 | 2 | 2 | 0 | 0.0 | 0.0 | 0.0 | 0.0 |
| Rule baseline | very_long_>800 | 7 | 7 | 0 | 0.0 | 0.0 | 0.0 | 0.0 |

## Boundary

- Slices use existing full-run predictions only.
- Event length leakage remains a known confound and should be reported next to these robustness slices.

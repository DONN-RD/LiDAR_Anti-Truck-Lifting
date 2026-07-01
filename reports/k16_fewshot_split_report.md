# K16 Few-Shot Split Report

- Keyframe index: `processed\ablation_indices\atl_keyframe_index_saliency_k8.csv`
- Seeds: [0, 1, 2]
- Alarm shots: [5, 7, 10, 12]

| seed | shots | train alarm | val alarm | test alarm | train safe | val safe | test safe |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 5 | 5 | 1 | 7 | 120 | 40 | 40 |
| 0 | 7 | 7 | 1 | 5 | 120 | 40 | 40 |
| 0 | 10 | 10 | 1 | 2 | 120 | 40 | 40 |
| 0 | 12 | 12 | 0 | 1 | 120 | 40 | 40 |
| 1 | 5 | 5 | 1 | 7 | 120 | 40 | 40 |
| 1 | 7 | 7 | 1 | 5 | 120 | 40 | 40 |
| 1 | 10 | 10 | 1 | 2 | 120 | 40 | 40 |
| 1 | 12 | 12 | 0 | 1 | 120 | 40 | 40 |
| 2 | 5 | 5 | 1 | 7 | 120 | 40 | 40 |
| 2 | 7 | 7 | 1 | 5 | 120 | 40 | 40 |
| 2 | 10 | 10 | 1 | 2 | 120 | 40 | 40 |
| 2 | 12 | 12 | 0 | 1 | 120 | 40 | 40 |

## Boundary

- K16 is supplementary few-shot evidence.
- Test alarms are held out from the few-shot alarm training subset.
- These splits do not alter raw data.

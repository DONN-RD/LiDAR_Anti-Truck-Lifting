# K12 Keyframe Representation Ablation

## Summary

| variant | k | model | seed | folds | alarm detected | false alarms | BA | P0 detected |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fixed_k5 | 5 | tcn | 0 | 13 | 10/13 | 25/520 | 0.860577 | no |
| saliency_k5 | 5 | tcn | 0 | 13 | 10/13 | 16/520 | 0.869231 | no |
| saliency_k8 | 8 | tcn | 0 | 13 | 13/13 | 18/520 | 0.982692 | yes |
| saliency_window_k12 | 12 | tcn | 0 | 13 | 10/13 | 12/520 | 0.873077 | yes |
| uniform_k5 | 5 | tcn | 0 | 13 | 11/13 | 17/520 | 0.906731 | no |

## K11 Reference

| model | seed | alarm detected | false alarms | P0 detected | missed alarms |
| --- | --- | --- | --- | --- | --- |
| cnn | 0 | 12/13 | 28/520 | yes | alarm:portatl_alarm_0002 |
| tcn | 0 | 12/13 | 15/520 | no | alarm:portatl_alarm_0001 |
| tcn | 1 | 11/13 | 19/520 | no | alarm:portatl_alarm_0001;alarm:portatl_alarm_0005 |
| tcn | 2 | 10/13 | 16/520 | no | alarm:portatl_alarm_0001;alarm:portatl_alarm_0002;alarm:portatl_alarm_0008 |

## Current Decision

- Best current K12 candidate is saliency_k8 tcn seed 0: 13/13 alarms and P0 detected, false alarms 18/520 with elevated false alarms requiring K14 policy control.
- Treat rows with fewer than 13 LOAO folds as smoke evidence only.

## Boundary

- K12 isolates keyframe representation while keeping labels and LOAO splits fixed.
- Extra k8/k12 frames have event supervision; beam semantic labels remain the human-confirmed subset.
- A K12 improvement is not a field-safety claim unless later K14/K15/K17 checks close policy, robustness, and replay/live gaps.

## Outputs

- `reports/tables/table_k12_keyframe_ablation_summary.csv`
- `reports/tables/table_k12_p0_scores.csv`
- `reports/tables/table_k12_threshold_curve.csv`

# Safety Fusion Calibration

- Generated at: 2026-06-26T15:22:24
- Fusion run: `safety_fusion_smoke`
- Existing run prefix: `acml_full_20260626_102640`
- Seeds: `0`
- Output dir: `<REPO_ROOT>\runs\safety_fusion_smoke`

## Validation Metrics

| Seed | Policy | Notification recall | False notification rate | False stop rate | Unknown rate | Alarm-stop precision |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | cnn1d_only | 1.000 | 0.000 | 0.000 | 0.000 | 1.000 |
| 0 | semantic_motion_only | 1.000 | 0.000 | 0.000 | 0.000 | 1.000 |
| 0 | rule_only | 1.000 | 0.575 | 0.000 | 0.000 | 0.000 |
| 0 | cnn1d_or_rule | 1.000 | 0.575 | 0.000 | 0.000 | 1.000 |
| 0 | cnn1d_or_semantic_motion | 1.000 | 0.000 | 0.000 | 0.000 | 1.000 |
| 0 | cnn1d_or_semantic_motion_or_rule | 1.000 | 0.575 | 0.000 | 0.000 | 1.000 |
| 0 | low_cnn1d_semantic_motion_confirmation | 1.000 | 0.000 | 0.000 | 0.000 | 1.000 |
| 0 | low_cnn1d_rule_confirmation | 1.000 | 0.000 | 0.000 | 0.000 | 0.000 |

## Notes

- Thresholds are calibrated from validation rows in existing predictions.csv files.
- Evaluation must be done on held-out test rows using scripts/70_eval_fusion_safety_decision.py.
- Height quality is currently unresolved and is recorded as an input flag, but it is not used as a hard unknown gate in this smoke policy because all current events would otherwise become unknown.
- Detection height latency remains unavailable until replay height is calibrated.

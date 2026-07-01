# Safety Fusion Test Evaluation

- Generated at: 2026-06-26T15:22:34
- Fusion run: `runs\safety_fusion_smoke`
- Best safety-priority policy: `cnn1d_only`

## Policy Summary

| Policy | Runs | Notification recall | False notification rate | False stop rate | Unknown rate | Alarm-stop precision |
| --- | --- | --- | --- | --- | --- | --- |
| cnn1d_only | 1 | 1.000 | 0.000 | 0.000 | 0.000 | 1.000 |
| cnn1d_or_rule | 1 | 1.000 | 0.600 | 0.000 | 0.000 | 1.000 |
| cnn1d_or_semantic_motion | 1 | 1.000 | 0.000 | 0.000 | 0.000 | 1.000 |
| cnn1d_or_semantic_motion_or_rule | 1 | 1.000 | 0.600 | 0.000 | 0.000 | 1.000 |
| low_cnn1d_rule_confirmation | 1 | 1.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| low_cnn1d_semantic_motion_confirmation | 1 | 1.000 | 0.000 | 0.000 | 0.000 | 1.000 |
| rule_only | 1 | 1.000 | 0.600 | 0.000 | 0.000 | 0.000 |
| semantic_motion_only | 1 | 0.667 | 0.000 | 0.000 | 0.000 | 1.000 |

## Notes

- Metrics are computed on held-out test rows only.
- `unknown` is available as a decision state, but global height failure is not hard-gated in this smoke run.
- Detection height latency remains empty because height_source is unresolved.

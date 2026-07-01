# Semantic Multi-task LOAO Summary

## Summary

| policy | alarm detected | false alarms | recall | FAR | BA | miss upper95 | FAR upper95 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| event_only_default05 | 11/13 | 9/520 | 0.846154 | 0.017308 | 0.914423 | 0.410099 | 0.030008 |
| semantic_aux_default05 | 9/13 | 6/520 | 0.692308 | 0.011538 | 0.840385 | 0.572619 | 0.022646 |
| semantic_confirm_event05_aux_margin | 7/13 | 3/520 | 0.538462 | 0.005769 | 0.766346 | 0.712951 | 0.014843 |

## Boundary

- Zero-failure samples required for risk target 0.001 at 0.95 confidence: 2995.
- LOAO is a stronger alarm coverage protocol than random seed splits, but it is still development evidence.
- Semantic confirmation should not be used as the only notification gate unless it detects every held-out alarm.

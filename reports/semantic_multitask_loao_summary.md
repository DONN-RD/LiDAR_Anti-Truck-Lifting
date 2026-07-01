# Semantic Multi-task LOAO Summary

## Summary

| policy | alarm detected | false alarms | recall | FAR | BA | miss upper95 | FAR upper95 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| event_only_default05 | 11/13 | 9/520 | 0.846154 | 0.017308 | 0.914423 | 0.410099 | 0.030008 |
| semantic_aux_default05 | 12/13 | 9/520 | 0.923077 | 0.017308 | 0.952885 | 0.316340 | 0.030008 |
| semantic_confirm_event05_aux_margin | 10/13 | 4/520 | 0.769231 | 0.007692 | 0.880769 | 0.494650 | 0.017516 |

## Boundary

- Zero-failure samples required for risk target 0.001 at 0.95 confidence: 2995.
- LOAO is a stronger alarm coverage protocol than random seed splits, but it is still development evidence.
- Semantic confirmation should not be used as the only notification gate unless it detects every held-out alarm.

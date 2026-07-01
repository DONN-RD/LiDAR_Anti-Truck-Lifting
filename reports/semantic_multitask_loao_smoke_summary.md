# Semantic Multi-task LOAO Summary

## Summary

| policy | alarm detected | false alarms | recall | FAR | BA | miss upper95 | FAR upper95 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| event_only_default05 | 1/1 | 40/40 | 1.000000 | 1.000000 | 0.500000 | 0.950000 | 1.000000 |
| semantic_aux_default05 | 1/1 | 40/40 | 1.000000 | 1.000000 | 0.500000 | 0.950000 | 1.000000 |
| semantic_confirm_event05_aux_margin | 0/1 | 5/40 | 0.000000 | 0.125000 | 0.437500 | 1.000000 | 0.245031 |

## Boundary

- Zero-failure samples required for risk target 0.001 at 0.95 confidence: 2995.
- LOAO is a stronger alarm coverage protocol than random seed splits, but it is still development evidence.
- Semantic confirmation should not be used as the only notification gate unless it detects every held-out alarm.

# K4 Semantic Multi-seed Stability Audit

## Pooled Development Risk Bounds

| policy | misses/alarm rows | false alarms/safe rows | miss upper95 | FAR upper95 | unique alarm events | unique safe events |
| --- | --- | --- | --- | --- | --- | --- |
| event_only_default05 | 0/15 | 4/200 | 0.181036 | 0.045180 | 9 | 134 |
| semantic_aux_default05 | 0/15 | 3/200 | 0.181036 | 0.038310 | 9 | 134 |
| semantic_confirm_event05_aux_margin | 2/15 | 2/200 | 0.363442 | 0.031143 | 9 | 134 |

## Main Findings

- Event-only and semantic-aux default thresholds both preserve 100% pooled alarm recall over seed0-seed4 test rows.
- Semantic-aux default threshold slightly lowers pooled false alarms compared with event-only.
- Semantic confirmation with a validation margin is too strict for the notification layer because it misses alarm rows.
- Treat semantic confirmation as a candidate stop/confirmation layer, not as the only notification gate.
- A 0.001 risk target at 95% confidence would require about 2995 independent zero-failure samples.

## Failure Cases

| seed | policy | failure | event | event score | semantic score | threshold |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | event_only_default05 | false_alarm | safe:portatl_safe_0038 | 0.517404 | 0.059463 | 0.956002 |
| 1 | semantic_confirm_event05_aux_margin | miss | alarm:portatl_alarm_0001 | 0.886153 | 0.915115 | 0.956002 |
| 2 | event_only_default05 | false_alarm | safe:portatl_safe_0197 | 0.999565 | 0.999553 | 0.520168 |
| 2 | event_only_default05 | false_alarm | safe:portatl_safe_0199 | 0.991681 | 0.998493 | 0.520168 |
| 2 | semantic_aux_default05 | false_alarm | safe:portatl_safe_0197 | 0.999565 | 0.999553 | 0.520168 |
| 2 | semantic_aux_default05 | false_alarm | safe:portatl_safe_0199 | 0.991681 | 0.998493 | 0.520168 |
| 2 | semantic_confirm_event05_aux_margin | false_alarm | safe:portatl_safe_0197 | 0.999565 | 0.999553 | 0.520168 |
| 2 | semantic_confirm_event05_aux_margin | false_alarm | safe:portatl_safe_0199 | 0.991681 | 0.998493 | 0.520168 |
| 3 | event_only_default05 | false_alarm | safe:portatl_safe_0200 | 0.915559 | 0.819777 | 0.946866 |
| 3 | semantic_aux_default05 | false_alarm | safe:portatl_safe_0200 | 0.915559 | 0.819777 | 0.946866 |
| 4 | semantic_confirm_event05_aux_margin | miss | alarm:portatl_alarm_0012 | 0.997728 | 0.845827 | 0.971400 |

## Interpretation

The K4 result supports semantic-auxiliary training as a stable event-level candidate, but it does not support a hard semantic-confirmation notification gate. The next appropriate experiment is leave-one-alarm-out validation and hard-negative review, with semantic confirmation used as a secondary evidence layer.

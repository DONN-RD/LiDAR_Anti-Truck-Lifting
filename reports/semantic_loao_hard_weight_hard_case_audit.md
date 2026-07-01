# Semantic LOAO Hard-case Audit

## Missed Alarm Events

| event | event failures | semantic failures | event min | semantic min | source frames |
| --- | --- | --- | --- | --- | --- |
| alarm:portatl_alarm_0001 | 1 | 1 | 0.140258 | 0.078349 | 1238 |
| alarm:portatl_alarm_0002 | 0 | 1 | 0.801706 | 0.358164 | 1404 |
| alarm:portatl_alarm_0004 | 0 | 1 | 0.966970 | 0.235100 | 117 |
| alarm:portatl_alarm_0012 | 1 | 0 | 0.467144 | 0.898692 | 1847 |
| alarm:portatl_alarm_0013 | 0 | 1 | 0.767291 | 0.155912 | 1152 |

## False-alarm Safe Events

| event | event failures | semantic failures | event max | semantic max | source frames |
| --- | --- | --- | --- | --- | --- |
| safe:portatl_safe_0198 | 4 | 1 | 0.966026 | 0.720730 | 277 |
| safe:portatl_safe_0199 | 2 | 2 | 0.977400 | 0.990628 | 849 |
| safe:portatl_safe_0197 | 1 | 2 | 0.887729 | 0.999738 | 114 |
| safe:portatl_safe_0200 | 2 | 0 | 0.852462 | 0.440915 | 1028 |
| safe:portatl_safe_0038 | 0 | 1 | 0.082113 | 0.719671 | 29 |

## Semantic-aux Threshold Check

| threshold | alarm detected | false alarms | alarm recall | safe FAR |
| --- | --- | --- | --- | --- |
| 0.500000 | 9/13 | 6/520 | 0.692308 | 0.011538 |
| 0.400000 | 9/13 | 12/520 | 0.692308 | 0.023077 |
| 0.300000 | 10/13 | 15/520 | 0.769231 | 0.028846 |
| 0.200000 | 11/13 | 19/520 | 0.846154 | 0.036538 |
| 0.100000 | 12/13 | 32/520 | 0.923077 | 0.061538 |
| 0.078349 | 13/13 | 34/520 | 1.000000 | 0.065385 |

## Interpretation

- The hardest alarm is any alarm missed by both event-only and semantic-aux under LOAO.
- Lowering the semantic-aux threshold alone only recovers all alarms at a substantially higher false-alarm count.
- Repeated false alarms should be reviewed as hard negatives before any deployment-style claim.
- Semantic ratios are exported separately to help determine whether errors come from profile semantics or event dynamics.

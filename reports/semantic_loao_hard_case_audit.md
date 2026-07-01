# Semantic LOAO Hard-case Audit

## Missed Alarm Events

| event | event failures | semantic failures | event min | semantic min | source frames |
| --- | --- | --- | --- | --- | --- |
| alarm:portatl_alarm_0001 | 1 | 1 | 0.140258 | 0.080591 | 1238 |
| alarm:portatl_alarm_0012 | 1 | 0 | 0.467144 | 0.845169 | 1847 |

## False-alarm Safe Events

| event | event failures | semantic failures | event max | semantic max | source frames |
| --- | --- | --- | --- | --- | --- |
| safe:portatl_safe_0198 | 4 | 2 | 0.966026 | 0.955154 | 277 |
| safe:portatl_safe_0199 | 2 | 2 | 0.977400 | 0.955218 | 849 |
| safe:portatl_safe_0197 | 1 | 2 | 0.887729 | 0.901130 | 114 |
| safe:portatl_safe_0200 | 2 | 1 | 0.852462 | 0.582312 | 1028 |
| safe:portatl_safe_0046 | 0 | 1 | 0.043990 | 0.659251 | 30 |
| safe:portatl_safe_0196 | 0 | 1 | 0.031256 | 0.911308 | 2167 |

## Semantic-aux Threshold Check

| threshold | alarm detected | false alarms | alarm recall | safe FAR |
| --- | --- | --- | --- | --- |
| 0.500000 | 12/13 | 9/520 | 0.923077 | 0.017308 |
| 0.400000 | 12/13 | 11/520 | 0.923077 | 0.021154 |
| 0.300000 | 12/13 | 11/520 | 0.923077 | 0.021154 |
| 0.200000 | 12/13 | 13/520 | 0.923077 | 0.025000 |
| 0.100000 | 12/13 | 20/520 | 0.923077 | 0.038462 |
| 0.080591 | 13/13 | 25/520 | 1.000000 | 0.048077 |

## Interpretation

- The hardest alarm is any alarm missed by both event-only and semantic-aux under LOAO.
- Lowering the semantic-aux threshold alone only recovers all alarms at a substantially higher false-alarm count.
- Repeated false alarms should be reviewed as hard negatives before any deployment-style claim.
- Semantic ratios are exported separately to help determine whether errors come from profile semantics or event dynamics.

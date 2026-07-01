# K6 Hard-case Control Comparison

## Purpose

This analysis compares LOAO hard cases against normal correctly handled control events.
It is a diagnostic step before any hard-case-aware retraining.

## Hard-case Summary

| priority | event | reason | control pool | nearest distance | profile mean z | temporal delta z | beam grad z | semantic score max |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P0 | alarm:portatl_alarm_0001 | missed_by_semantic_aux | 11 | 0.7657 | -0.858 | 0.386 | -1.418 | 0.080591 |
| P1 | alarm:portatl_alarm_0012 | missed_by_event_only_rescued_by_semantic_aux | 11 | 1.1070 | 1.064 | -0.450 | 0.575 | 0.845169 |
| P1 | safe:portatl_safe_0197 | repeated_semantic_aux_false_alarm | 194 | 0.5744 | -0.004 | -1.135 | 0.651 | 0.901130 |
| P1 | safe:portatl_safe_0198 | repeated_semantic_aux_false_alarm | 194 | 0.4342 | 0.033 | 0.883 | 0.389 | 0.955154 |
| P1 | safe:portatl_safe_0199 | repeated_semantic_aux_false_alarm | 194 | 0.4045 | 0.120 | -0.634 | -0.098 | 0.955218 |
| P2 | safe:portatl_safe_0200 | repeated_event_only_false_alarm | 194 | 0.8249 | 1.255 | -0.863 | 2.357 | 0.582312 |
| P3 | safe:portatl_safe_0046 | single_false_alarm_or_context | 194 | 0.3109 | -0.074 | -0.661 | -0.971 | 0.659251 |
| P3 | safe:portatl_safe_0196 | single_false_alarm_or_context | 194 | 0.2795 | 0.390 | 0.893 | -0.302 | 0.911308 |

## Nearest Normal Controls

| hard event | rank | control event | distance | control semantic max |
| --- | --- | --- | --- | --- |
| alarm:portatl_alarm_0001 | 1 | alarm:portatl_alarm_0002 | 0.7657 | 0.873288 |
| alarm:portatl_alarm_0001 | 2 | alarm:portatl_alarm_0003 | 0.8261 | 0.993403 |
| alarm:portatl_alarm_0001 | 3 | alarm:portatl_alarm_0009 | 1.1390 | 0.854585 |
| alarm:portatl_alarm_0012 | 1 | alarm:portatl_alarm_0011 | 1.1070 | 0.999227 |
| alarm:portatl_alarm_0012 | 2 | alarm:portatl_alarm_0007 | 1.1275 | 0.997365 |
| alarm:portatl_alarm_0012 | 3 | alarm:portatl_alarm_0006 | 1.2671 | 0.941650 |
| safe:portatl_safe_0197 | 1 | safe:portatl_safe_0051 | 0.5744 | 0.020479 |
| safe:portatl_safe_0197 | 2 | safe:portatl_safe_0042 | 0.5754 | 0.059487 |
| safe:portatl_safe_0197 | 3 | safe:portatl_safe_0140 | 0.5848 | 0.017604 |
| safe:portatl_safe_0198 | 1 | safe:portatl_safe_0036 | 0.4342 | 0.006258 |
| safe:portatl_safe_0198 | 2 | safe:portatl_safe_0099 | 0.4450 | 0.014670 |
| safe:portatl_safe_0198 | 3 | safe:portatl_safe_0100 | 0.4745 | 0.014791 |
| safe:portatl_safe_0199 | 1 | safe:portatl_safe_0075 | 0.4045 | 0.017240 |
| safe:portatl_safe_0199 | 2 | safe:portatl_safe_0137 | 0.4750 | 0.013520 |
| safe:portatl_safe_0199 | 3 | safe:portatl_safe_0084 | 0.4913 | 0.009440 |
| safe:portatl_safe_0200 | 1 | safe:portatl_safe_0094 | 0.8249 | 0.015339 |
| safe:portatl_safe_0200 | 2 | safe:portatl_safe_0066 | 0.8400 | 0.010967 |
| safe:portatl_safe_0200 | 3 | safe:portatl_safe_0044 | 0.9122 | 0.019067 |
| safe:portatl_safe_0046 | 1 | safe:portatl_safe_0026 | 0.3109 | 0.042829 |
| safe:portatl_safe_0046 | 2 | safe:portatl_safe_0065 | 0.3404 | 0.026357 |
| safe:portatl_safe_0046 | 3 | safe:portatl_safe_0051 | 0.4136 | 0.020479 |
| safe:portatl_safe_0196 | 1 | safe:portatl_safe_0174 | 0.2795 | 0.005380 |
| safe:portatl_safe_0196 | 2 | safe:portatl_safe_0095 | 0.4696 | 0.007264 |
| safe:portatl_safe_0196 | 3 | safe:portatl_safe_0100 | 0.4726 | 0.014791 |

## Interpretation

- P0 rows are the highest-priority alarm misses that remain unresolved by semantic-aux.
- A small nearest-control distance means the aggregate fixed-keyframe profile resembles normally handled events, so the error may depend on subtler dynamics or training scarcity.
- A large or outlying class z-score means the event sits at the edge of the current representation and should motivate targeted robustness rather than threshold-only tuning.
- Hard safe events with close normal-safe controls should be reviewed before changing labels; they may require hard-negative training or a secondary review state rather than a stricter notification gate.

## K6 Decision

- P0 count: 1.
- P1 count: 4.
- This step does not make a new performance claim; it selects the mechanism for the next robustness experiment.

## Outputs

- `reports/tables/table_semantic_k6_all_event_profile_loao.csv`
- `reports/tables/table_semantic_k6_hard_case_nearest_controls.csv`
- `reports/tables/table_semantic_k6_hard_case_control_summary.csv`

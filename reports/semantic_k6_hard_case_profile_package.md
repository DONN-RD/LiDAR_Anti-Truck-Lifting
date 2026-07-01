# K6 Semantic LOAO Hard-case Profile Package

## Purpose

This package starts K6 by profiling the LOAO hard alarms and hard negatives before any new training run.
It uses fixed keyframe tensors and semantic ratios only; raw data are not modified.

## Candidate Profile Summary

| priority | event | reason | profile mean z | temporal delta z | beam grad z | gap ratio | unknown+noise ratio |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P0 | alarm:portatl_alarm_0001 | missed_by_semantic_aux | -0.858 | 0.386 | -1.418 | 0.0067 | 0.1306 |
| P1 | alarm:portatl_alarm_0012 | missed_by_event_only_rescued_by_semantic_aux | 1.064 | -0.450 | 0.575 | 0.0133 | 0.2544 |
| P1 | safe:portatl_safe_0197 | repeated_semantic_aux_false_alarm | -0.004 | -1.135 | 0.651 | 0.0083 | 0.1800 |
| P1 | safe:portatl_safe_0198 | repeated_semantic_aux_false_alarm | 0.033 | 0.883 | 0.389 | 0.0100 | 0.2231 |
| P1 | safe:portatl_safe_0199 | repeated_semantic_aux_false_alarm | 0.120 | -0.634 | -0.098 | 0.0092 | 0.2483 |
| P2 | safe:portatl_safe_0200 | repeated_event_only_false_alarm | 1.255 | -0.863 | 2.357 | 0.0128 | 0.2308 |
| P3 | safe:portatl_safe_0046 | single_false_alarm_or_context | -0.074 | -0.661 | -0.971 | 0.0089 | 0.1408 |
| P3 | safe:portatl_safe_0196 | single_false_alarm_or_context | 0.390 | 0.893 | -0.302 | 0.0111 | 0.1850 |

## Reference Groups

| class | n | mean profile_mean | mean temporal_delta | mean beam_grad |
| --- | --- | --- | --- | --- |
| alarm | 13 | 0.028186 | 0.002768 | 0.001011 |
| safe | 200 | 0.026463 | 0.003707 | 0.000771 |

## Interpretation

- `alarm:portatl_alarm_0001` remains the P0 case because both event-only and semantic-aux miss it under LOAO.
- The threshold curve shows that catching the P0 alarm by score threshold alone raises false alarms from 9/520 to 25/520.
- P1 hard negatives should be reviewed before hard-negative training, because they may represent alarm-like safe dynamics, semantic ambiguity, or residual label/context issues.
- K6 should next compare these cases qualitatively against normal detected alarms and normal rejected safe events, then test targeted training changes.

## Outputs

- `reports/tables/table_semantic_k6_hard_case_profiles.csv`
- `reports/tables/table_semantic_k6_reference_profiles.csv`
- `reports/figures/semantic_k6_hard_cases`

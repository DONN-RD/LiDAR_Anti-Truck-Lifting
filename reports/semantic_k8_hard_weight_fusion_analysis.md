# K8 Hard-weight Fusion Analysis

## Purpose

K7 hard-weight semantic-aux failed as a standalone notification model. This analysis tests whether it can still serve as a low-threshold secondary veto for the K5 semantic-aux model.

## Summary

| policy | alarm detected | false alarms | recall | FAR | BA | missed alarms |
| --- | --- | --- | --- | --- | --- | --- |
| event_only_default05 | 11/13 | 9/520 | 0.846154 | 0.017308 | 0.914423 | alarm:portatl_alarm_0001;alarm:portatl_alarm_0012 |
| base_semantic_default05 | 12/13 | 9/520 | 0.923077 | 0.017308 | 0.952885 | alarm:portatl_alarm_0001 |
| hard_weight_semantic_default05 | 9/13 | 6/520 | 0.692308 | 0.011538 | 0.840385 | alarm:portatl_alarm_0001;alarm:portatl_alarm_0002;alarm:portatl_alarm_0004;alarm:portatl_alarm_0013 |
| event_or_base_semantic05 | 12/13 | 12/520 | 0.923077 | 0.023077 | 0.950000 | alarm:portatl_alarm_0001 |
| event_or_hard_weight_semantic05 | 12/13 | 11/520 | 0.923077 | 0.021154 | 0.950962 | alarm:portatl_alarm_0001 |
| base_semantic05_and_hard_gate_0 | 12/13 | 9/520 | 0.923077 | 0.017308 | 0.952885 | alarm:portatl_alarm_0001 |
| base_semantic05_and_hard_gate_0p05 | 12/13 | 8/520 | 0.923077 | 0.015385 | 0.953846 | alarm:portatl_alarm_0001 |
| base_semantic05_and_hard_gate_0p078349 | 12/13 | 7/520 | 0.923077 | 0.013462 | 0.954808 | alarm:portatl_alarm_0001 |
| base_semantic05_and_hard_gate_0p1 | 12/13 | 7/520 | 0.923077 | 0.013462 | 0.954808 | alarm:portatl_alarm_0001 |
| base_semantic05_and_hard_gate_0p12 | 12/13 | 7/520 | 0.923077 | 0.013462 | 0.954808 | alarm:portatl_alarm_0001 |
| base_semantic05_and_hard_gate_0p15 | 12/13 | 7/520 | 0.923077 | 0.013462 | 0.954808 | alarm:portatl_alarm_0001 |
| base_semantic05_and_hard_gate_0p1559 | 12/13 | 7/520 | 0.923077 | 0.013462 | 0.954808 | alarm:portatl_alarm_0001 |
| base_semantic05_and_hard_gate_0p2 | 11/13 | 5/520 | 0.846154 | 0.009615 | 0.918269 | alarm:portatl_alarm_0001;alarm:portatl_alarm_0013 |
| base_semantic05_and_hard_gate_0p3 | 10/13 | 5/520 | 0.769231 | 0.009615 | 0.879808 | alarm:portatl_alarm_0001;alarm:portatl_alarm_0004;alarm:portatl_alarm_0013 |
| base_semantic05_and_hard_gate_0p4 | 9/13 | 4/520 | 0.692308 | 0.007692 | 0.842308 | alarm:portatl_alarm_0001;alarm:portatl_alarm_0002;alarm:portatl_alarm_0004;alarm:portatl_alarm_0013 |
| base_semantic05_and_hard_gate_0p5 | 9/13 | 4/520 | 0.692308 | 0.007692 | 0.842308 | alarm:portatl_alarm_0001;alarm:portatl_alarm_0002;alarm:portatl_alarm_0004;alarm:portatl_alarm_0013 |

## Candidate Interpretation

- `base_semantic05_and_hard_gate_0p1` preserves the K5 semantic-aux alarm coverage (12/13) and changes false alarms to 7/520.
- This is an exploratory two-model fusion result. It still does not recover P0.
- Because the gate was selected after inspecting development LOAO outputs, it should be treated as a candidate for a future pre-registered validation, not as deployment evidence.

## Boundary

- Zero-failure samples required for risk target 0.001 at 0.95 confidence: 2995.
- No policy here certifies field-level 0.001 risk.
- Any notification policy must preserve high alarm recall; stricter semantic confirmation remains a secondary review signal.

## Outputs

- `reports/tables/table_semantic_k8_hard_weight_fusion_detail.csv`
- `reports/tables/table_semantic_k8_hard_weight_fusion_summary.csv`

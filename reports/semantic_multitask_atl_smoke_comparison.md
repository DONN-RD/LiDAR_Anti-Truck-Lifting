# Semantic Multi-task ATL Comparison

## Event Classification

| run_name | mode | model | scope | events | alarm_recall | safe_false_alarm_rate | balanced_accuracy | f1 | auroc | auprc | tp | fp | tn | fn |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| semantic_multitask_atl_event_only_smoke | event_only | cnn | all_events | 43 | 0.666667 | 0.450000 | 0.608333 | 0.173913 | 0.650000 | 0.135684 | 2 | 18 | 22 | 1 |
| semantic_multitask_atl_event_only_smoke | event_only | cnn | semantic_gold_events | 11 | 0.666667 | 0.625000 | 0.520833 | 0.400000 | 0.458333 | 0.317460 | 2 | 5 | 3 | 1 |
| semantic_multitask_atl_aux_smoke | semantic_aux | cnn | all_events | 43 | 1.000000 | 0.900000 | 0.550000 | 0.142857 | 0.966667 | 0.809524 | 3 | 36 | 4 | 0 |
| semantic_multitask_atl_aux_smoke | semantic_aux | cnn | semantic_gold_events | 11 | 1.000000 | 1.000000 | 0.500000 | 0.428571 | 1.000000 | 1.000000 | 3 | 8 | 0 | 0 |

## Beam Semantic Auxiliary Head

| run_name | mode | model | semantic_keyframes | semantic_accuracy | semantic_macro_f1 | semantic_mean_iou |
| --- | --- | --- | --- | --- | --- | --- |
| semantic_multitask_atl_event_only_smoke | event_only | cnn | 0 |  |  |  |
| semantic_multitask_atl_aux_smoke | semantic_aux | cnn | 55 | 0.637879 | 0.293862 | 0.225723 |

## Interpretation Boundary

- This comparison uses fixed keyframe tensors and event-level splits.
- It tests whether semantic supervision helps the ATL classifier or interpretability route.
- It does not replace the full 5-seed ACML event-level matrix.
- Transformer is not assumed to be superior; it remains an optional later comparison.

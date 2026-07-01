# Semantic Multi-task ATL Comparison

## Event Classification

| run_name | mode | model | scope | events | alarm_recall | safe_false_alarm_rate | balanced_accuracy | f1 | auroc | auprc | tp | fp | tn | fn |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| semantic_multitask_atl_event_only_full | event_only | cnn | all_events | 43 | 1.000000 | 0.025000 | 0.987500 | 0.857143 | 1.000000 | 1.000000 | 3 | 1 | 39 | 0 |
| semantic_multitask_atl_event_only_full | event_only | cnn | semantic_gold_events | 11 | 1.000000 | 0.125000 | 0.937500 | 0.857143 | 1.000000 | 1.000000 | 3 | 1 | 7 | 0 |
| semantic_multitask_atl_aux_full | semantic_aux | cnn | all_events | 43 | 1.000000 | 0.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 3 | 0 | 40 | 0 |
| semantic_multitask_atl_aux_full | semantic_aux | cnn | semantic_gold_events | 11 | 1.000000 | 0.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 3 | 0 | 8 | 0 |

## Beam Semantic Auxiliary Head

| run_name | mode | model | semantic_keyframes | semantic_accuracy | semantic_macro_f1 | semantic_mean_iou |
| --- | --- | --- | --- | --- | --- | --- |
| semantic_multitask_atl_event_only_full | event_only | cnn | 0 |  |  |  |
| semantic_multitask_atl_aux_full | semantic_aux | cnn | 55 | 0.906111 | 0.597129 | 0.533132 |

## Interpretation Boundary

- This comparison uses fixed keyframe tensors and event-level splits.
- It tests whether semantic supervision helps the ATL classifier or interpretability route.
- It does not replace the full 5-seed ACML event-level matrix.
- Transformer is not assumed to be superior; it remains an optional later comparison.

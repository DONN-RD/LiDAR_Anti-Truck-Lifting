# Semantic Gold Deep Audit

- Gold input: `labels\gold_label_tasks_human_confirmed.jsonl`
- Pseudo input: `labels\pseudo_labels.jsonl`
- Gold tasks: 315
- Events covered: 63
- Class task counts: {'alarm': 65, 'safe': 250}
- Matched beams: 226800
- Overall accuracy: 0.9859
- Macro F1: 0.9854
- Mean IoU: 0.9715
- Mean nearest boundary error: 0.002 beams

## Per-class Metrics

| label | support | precision | recall | f1 | iou |
| --- | --- | --- | --- | --- | --- |
| container | 83546 | 0.9824 | 0.9999 | 0.9910 | 0.9823 |
| chassis | 50728 | 0.9814 | 1.0000 | 0.9906 | 0.9814 |
| wheel | 259 | 0.9557 | 1.0000 | 0.9774 | 0.9557 |
| ground | 40232 | 0.9839 | 1.0000 | 0.9919 | 0.9839 |
| gap | 2745 | 0.9772 | 1.0000 | 0.9885 | 0.9772 |
| noise | 9244 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| unknown | 40046 | 0.9997 | 0.9202 | 0.9583 | 0.9199 |

## Mismatch Examples

| event_id | keyframe_idx | beam_idx | gold | pseudo |
| --- | --- | --- | --- | --- |
| alarm:portatl_alarm_0001 | 3 | 418 | unknown | chassis |
| alarm:portatl_alarm_0001 | 3 | 419 | unknown | chassis |
| alarm:portatl_alarm_0001 | 3 | 636 | unknown | gap |
| alarm:portatl_alarm_0001 | 3 | 637 | unknown | gap |
| alarm:portatl_alarm_0004 | 4 | 306 | unknown | gap |
| alarm:portatl_alarm_0005 | 2 | 307 | unknown | gap |
| alarm:portatl_alarm_0006 | 2 | 62 | unknown | ground |
| alarm:portatl_alarm_0006 | 2 | 63 | unknown | ground |
| alarm:portatl_alarm_0006 | 2 | 64 | unknown | ground |
| alarm:portatl_alarm_0006 | 2 | 65 | unknown | ground |
| alarm:portatl_alarm_0006 | 2 | 66 | unknown | ground |
| alarm:portatl_alarm_0006 | 2 | 67 | unknown | ground |
| alarm:portatl_alarm_0006 | 2 | 68 | unknown | ground |
| alarm:portatl_alarm_0006 | 2 | 69 | unknown | ground |
| alarm:portatl_alarm_0006 | 2 | 70 | unknown | ground |
| alarm:portatl_alarm_0006 | 2 | 71 | unknown | ground |
| alarm:portatl_alarm_0006 | 3 | 639 | unknown | gap |
| alarm:portatl_alarm_0006 | 3 | 640 | unknown | gap |
| alarm:portatl_alarm_0007 | 3 | 638 | unknown | gap |
| alarm:portatl_alarm_0007 | 3 | 639 | unknown | gap |

## Boundary

- This audit compares heuristic pseudo labels against the human-confirmed semantic gold subset.
- Metrics are beam-level single-line LiDAR profile semantics, not 3D point-cloud instance segmentation.
- Event-level split constraints must still be used for any training experiment.

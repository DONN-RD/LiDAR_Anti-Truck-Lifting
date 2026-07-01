# K7 Hard-case Event Weight Plan

## Purpose

This table defines a controlled event-weighting test for semantic-aux ATL training.
Weights are applied only to train rows in each split, so held-out LOAO test events are not leaked into training.

## Weighted Events

| event | class | sample weight | reasons |
| --- | --- | --- | --- |
| alarm:portatl_alarm_0002 | alarm | 3.0 | p0_nearest_detected_alarm_control |
| alarm:portatl_alarm_0003 | alarm | 3.0 | p0_nearest_detected_alarm_control |
| alarm:portatl_alarm_0005 | alarm | 3.0 | p0_nearest_detected_alarm_control |
| alarm:portatl_alarm_0009 | alarm | 3.0 | p0_nearest_detected_alarm_control |
| alarm:portatl_alarm_0010 | alarm | 3.0 | p0_nearest_detected_alarm_control |
| alarm:portatl_alarm_0012 | alarm | 2.0 | semantic_aux_rescued_alarm |
| safe:portatl_safe_0197 | safe | 3.0 | repeated_semantic_aux_hard_negative |
| safe:portatl_safe_0198 | safe | 3.0 | repeated_semantic_aux_hard_negative |
| safe:portatl_safe_0199 | safe | 3.0 | repeated_semantic_aux_hard_negative |
| safe:portatl_safe_0200 | safe | 2.0 | repeated_event_only_hard_negative |

## Boundary

- This is a robustness experiment, not a new claim.
- P0 itself is not directly added to its held-out training fold.
- Full evidence requires a complete LOAO run and comparison with the previous K5 LOAO baseline.

## Next Commands

```cmd
cmd /c scripts\run_semantic_multitask_atl_loao_hard_weight_smoke.cmd
cmd /c scripts\run_semantic_multitask_atl_loao_hard_weight_full.cmd
```

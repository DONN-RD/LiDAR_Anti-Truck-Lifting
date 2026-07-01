# ATL Saliency Keyframe Resampling

- Events: 213
- Output index: `processed/atl_keyframe_index_saliency.csv`
- Output dir: `processed/atl_keyframe_tensors_saliency`

## Method

- Each event is split into five normalized-progress bins.
- The selected frame in each bin maximizes a label-free saliency score from frame-to-frame change and beam gradient.
- Raw data are not modified; tensors are written under processed outputs.

## P0 Selection

| event | frames | selected indices | selected score mean | score max |
| --- | --- | --- | --- | --- |
| alarm:portatl_alarm_0001 | 1238 | 56;223;726;1069;1105 | 0.870608 | 1.446207 |

## Boundary

- This is a keyframe representation experiment, not a field-safety claim.
- Height remains unresolved, so these are not height-latency keyframes.
- Selection is label-free and may be evaluated under the same event-level splits.

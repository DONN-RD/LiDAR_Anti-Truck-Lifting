# K9/K10 P0 Representation Analysis

Generated: 2026-06-29

## 1. Purpose

K9 tested whether the P0 miss can be solved by changing the temporal encoder while keeping the original normalized-progress keyframes.

K10 starts the next branch: changing the keyframe representation itself, while keeping the event labels, splits, and model interface unchanged.

## 2. K9 Full Result

User completed:

```cmd
cmd /c scripts\run_semantic_p0_arch_diagnostic_full.cmd
```

Full P0 fold00 artifacts were found:

- `runs\semantic_multitask_atl_aux_p0_diag_cnn`
- `runs\semantic_multitask_atl_aux_p0_diag_tcn`
- `runs\semantic_multitask_atl_aux_p0_diag_transformer`
- `reports\semantic_k9_p0_arch_diagnostic.md`
- `reports\tables\table_semantic_k9_p0_arch_diagnostic.csv`

K9 P0 result:

| run | model | P0 score | P0 detected | false alarms |
| --- | --- | ---: | --- | ---: |
| K5 semantic-aux baseline | cnn | 0.080591 | no | 1/40 |
| K7 hard-weight semantic-aux | cnn | 0.078349 | no | 1/40 |
| K9 CNN | cnn | 0.225960 | no | 1/40 |
| K9 TCN | tcn | 0.014260 | no | 1/40 |
| K9 Transformer | transformer | 0.144163 | no | 1/40 |

Conclusion:

```text
Changing the temporal encoder alone does not recover P0.
```

TCN and Transformer do not justify a full LOAO architecture expansion at this stage. This is not evidence that Transformer is bad generally; it only shows that P0 fold00 is not fixed by the current Transformer setup.

## 3. K10 Saliency-keyframe Representation

Because K9 failed, the next branch is keyframe representation.

Implemented:

- `scripts\114_make_saliency_keyframes.py`
- `scripts\run_semantic_p0_saliency_keyframe_smoke.cmd`
- `scripts\run_semantic_p0_saliency_keyframe_full.cmd`

The saliency method keeps the input shape at `5 x 720`, but replaces fixed normalized-progress frames with label-free saliency-bin frames.

Method:

```text
Split each event into five normalized-progress bins.
Inside each bin, select the frame with maximum saliency.
Saliency = frame-to-frame change + beam-gradient strength.
```

P0 frame selection changed from:

```text
0;309;618;928;1237
```

to:

```text
56;223;726;1069;1105
```

This supports the hypothesis that fixed progress keyframes may miss transient high-information frames in P0.

## 4. K10 Smoke

Command run:

```cmd
cmd /c scripts\run_semantic_p0_saliency_keyframe_smoke.cmd
```

Smoke outputs:

- `processed\atl_keyframe_index_saliency.csv`
- `processed\atl_keyframe_tensors_saliency\*.npz`
- `reports\keyframe_saliency_resampling_report.md`
- `reports\semantic_k10_p0_saliency_keyframe_smoke.md`
- `reports\tables\table_semantic_k10_p0_saliency_keyframe_smoke.csv`

Smoke confirms:

- saliency keyframe index generation works for all 213 events;
- CNN/TCN/Transformer training and evaluation can read the saliency index;
- summary generation works.

Smoke metrics are not performance evidence because the smoke uses 2 epochs and 30 max steps.

## 5. Next Manual Command

Run the K10 full P0 saliency-keyframe diagnostic:

```cmd
cmd /c scripts\run_semantic_p0_saliency_keyframe_full.cmd
```

Decision rule:

1. If saliency keyframes recover P0 without a large fold00 false-alarm increase, expand to full LOAO saliency-keyframe evaluation.
2. If saliency keyframes still miss P0, move to richer event-level features or more than 5 keyframes.
3. Do not claim all-alarm solution from P0-only evidence.

## 6. Claim Boundary

Still unsupported:

```text
field-level 0.001 certification
all held-out alarms solved
full all-frame semantic segmentation
Transformer-best claim
```

Current main result remains K5 semantic-aux:

```text
12/13 held-out alarms, 9/520 false alarms
```

Current exploratory fusion candidate remains K8:

```text
12/13 held-out alarms, 7/520 false alarms
```

# K7/K8/K9 Post Hard-weight Analysis

Generated: 2026-06-29

## 1. K7 Full Artifact Check

User completed:

```cmd
cmd /c scripts\run_semantic_multitask_atl_loao_hard_weight_full.cmd
```

Expected run directories were found:

```text
runs\semantic_multitask_atl_aux_loao_hard_weight_00
...
runs\semantic_multitask_atl_aux_loao_hard_weight_12
```

Expected outputs were found:

- `reports\semantic_multitask_loao_hard_weight_summary.md`
- `reports\tables\table_semantic_multitask_loao_hard_weight.csv`
- `reports\tables\table_semantic_multitask_loao_hard_weight_summary.csv`
- `reports\semantic_loao_hard_weight_hard_case_audit.md`
- `labels\semantic_loao_hard_weight_review_candidates.csv`
- `reports\tables\table_semantic_loao_hard_weight_aux_threshold_curve.csv`

## 2. K7 Full Result

| policy | alarm detected | false alarms | recall | FAR | BA |
| --- | ---: | ---: | ---: | ---: | ---: |
| K5 event_only_default05 | 11/13 | 9/520 | 0.846154 | 0.017308 | 0.914423 |
| K5 semantic_aux_default05 | 12/13 | 9/520 | 0.923077 | 0.017308 | 0.952885 |
| K7 hard_weight semantic_aux_default05 | 9/13 | 6/520 | 0.692308 | 0.011538 | 0.840385 |
| K7 hard_weight semantic_confirm_event05_aux_margin | 7/13 | 3/520 | 0.538462 | 0.005769 | 0.766346 |

K7 hard weighting fails the planned acceptance criterion.

It reduces false alarms, but it loses held-out alarm recall. This is not acceptable for the notification layer.

## 3. K7 Failure Diagnosis

K7 hard-weight semantic-aux misses four alarms:

| event | K7 semantic score | K7 status |
| --- | ---: | --- |
| `alarm:portatl_alarm_0001` | 0.078349 | missed |
| `alarm:portatl_alarm_0002` | 0.358164 | newly missed |
| `alarm:portatl_alarm_0004` | 0.235100 | newly missed |
| `alarm:portatl_alarm_0013` | 0.155912 | newly missed |

The original P0 alarm is not recovered. Hard weighting also creates three additional alarm misses. Therefore K7 hard-weighted semantic-aux must not replace the K5 semantic-aux model.

Threshold lowering is also not clean:

| K7 threshold | alarm detected | false alarms |
| ---: | ---: | ---: |
| 0.500000 | 9/13 | 6/520 |
| 0.100000 | 12/13 | 32/520 |
| 0.078349 | 13/13 | 34/520 |

## 4. K8 Fusion Result

Because K7 is too conservative as a standalone model, K8 tested it as a low-threshold veto on top of K5 semantic-aux.

Command:

```cmd
cmd /c scripts\run_semantic_k8_hard_weight_fusion_analysis.cmd
```

Outputs:

- `reports\semantic_k8_hard_weight_fusion_analysis.md`
- `reports\tables\table_semantic_k8_hard_weight_fusion_detail.csv`
- `reports\tables\table_semantic_k8_hard_weight_fusion_summary.csv`

Best exploratory candidate:

```text
K5 semantic_aux_score >= 0.5
AND
K7 hard_weight_semantic_score >= 0.1
```

Result:

```text
alarm detected = 12/13
false alarms = 7/520
recall = 0.923077
FAR = 0.013462
BA = 0.954808
```

This preserves K5 semantic-aux alarm coverage and reduces false alarms from 9/520 to 7/520.

However, it still misses P0 `alarm:portatl_alarm_0001`. It is an exploratory candidate fusion rule, not deployment evidence.

## 5. K9 P0 Architecture Diagnostic Setup

Since K7 did not solve P0 and K8 still misses P0, the next experiment should test whether P0 is architecture/representation sensitive.

Implemented:

- `scripts\113_compare_semantic_p0_arch_diagnostic.py`
- `scripts\run_semantic_p0_arch_diagnostic_smoke.cmd`
- `scripts\run_semantic_p0_arch_diagnostic_full.cmd`

Smoke command run:

```cmd
cmd /c scripts\run_semantic_p0_arch_diagnostic_smoke.cmd
```

Smoke outputs:

- `reports\semantic_k9_p0_arch_diagnostic_smoke.md`
- `reports\tables\table_semantic_k9_p0_arch_diagnostic_smoke.csv`
- `runs\semantic_multitask_atl_aux_p0_diag_smoke_cnn`
- `runs\semantic_multitask_atl_aux_p0_diag_smoke_tcn`
- `runs\semantic_multitask_atl_aux_p0_diag_smoke_transformer`

Smoke confirms that CNN/TCN/Transformer training, evaluation, and summary generation work for P0 fold00.

Smoke metrics are not performance evidence because they use only 2 epochs and 30 max steps.

## 6. Next Manual Command

Run the full P0 architecture diagnostic:

```cmd
cmd /c scripts\run_semantic_p0_arch_diagnostic_full.cmd
```

Decision rule:

1. If TCN or Transformer raises P0 above 0.5 without a large fold00 false-alarm increase, expand to full LOAO architecture comparison.
2. If all architectures still miss P0, the next step should move to feature/keyframe representation changes rather than stronger weighting.
3. Do not claim Transformer is best from P0-only evidence.

## 7. Claim Boundary

Still unsupported:

```text
field-level 0.001 certification
all held-out alarms solved
full all-frame semantic segmentation
Transformer-best claim
```

Current best main event-level result remains K5 semantic-aux default05:

```text
12/13 held-out alarms, 9/520 false alarms
```

K8 fusion is a candidate secondary rule:

```text
12/13 held-out alarms, 7/520 false alarms
```

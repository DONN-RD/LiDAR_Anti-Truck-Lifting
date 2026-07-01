# K13 Full Review and K15 Plan

## K13 Full Artifact Check

User completed:

```cmd
cmd /c scripts\run_k13_semantic_aux_ablation_full.cmd
```

Verified outputs:

- `reports/tables/table_k13_semantic_aux_ablation_summary.csv`
- `reports/tables/table_k13_semantic_aux_alarm_by_alarm.csv`
- `reports/tables/table_k13_semantic_aux_negative_control.csv`
- `reports/tables/table_k13_semantic_aux_threshold_curve.csv`
- `reports/k13_semantic_aux_ablation_report.md`
- `logs/k13_00_py_compile.log` through `logs/k13_04_summary_full.log`

## K13 Full Result

| semantic variant | alarm detected | false alarms | P0 detected | interpretation |
| --- | --- | --- | --- | --- |
| event_only | 13/13 | 31/520 | yes | representation alone recovers P0, but false alarms are high |
| human_semantic_aux | 11/13 | 18/520 | no | lowers false alarms but loses P0 and another alarm |
| shuffled_semantic_aux | 12/13 | 20/520 | no | negative control is not worse than human semantics |

Negative-control deltas:

| comparison | delta recall | delta FAR | delta BA | P0 |
| --- | --- | --- | --- | --- |
| human_semantic_aux minus event_only | -0.153846 | -0.025000 | -0.064423 | human misses P0, event_only detects P0 |
| human_semantic_aux minus shuffled_semantic_aux | -0.076923 | -0.003847 | -0.036539 | both miss P0 |

Threshold analysis:

| semantic variant | recall=1 threshold | alarm detected | false alarms |
| --- | --- | --- | --- |
| event_only | 0.698504 | 13/13 | 20/520 |
| human_semantic_aux | 0.020233 | 13/13 | 121/520 |
| shuffled_semantic_aux | 0.066258 | 13/13 | 58/520 |

## K13 Interpretation

K13 does not support a causal claim that the current beam-level semantic auxiliary labels drive the saliency_k8 improvement.

Main reasons:

- Existing human-confirmed semantic labels are normalized-progress 5-frame labels, while saliency_k8 uses 8 saliency-selected frames.
- Alignment audit: only `19/315` semantic-gold rows exactly match saliency_k8 source frames, and only `29/315` are within one frame.
- `event_only` recovers all alarms and P0, while `human_semantic_aux` misses P0.
- `shuffled_semantic_aux` is not clearly worse than human semantics.

Therefore the defensible K12-K14 claim is:

> Saliency-guided keyframe representation, especially k=8 coverage, recovers the hard alarm under LOAO. The current semantic auxiliary labels are useful for interpretability/audit but are not causal evidence for the saliency_k8 gain because they are not aligned to the saliency-selected frames.

## K15 Implementation

Implemented true tensor perturbation re-inference for the K14 primary candidate:

- `scripts/122_k15_robustness_hard_negative.py`
- `scripts/run_k15_robustness_hard_negative_smoke.cmd`
- `scripts/run_k15_robustness_hard_negative_full.cmd`

Unlike the proxy robustness sketch in the guide, this script loads saved LOAO checkpoints and re-runs inference after perturbing input tensors.

Perturbations:

- range noise std
- beam dropout
- frame dropout

Hard-negative outputs:

- top safe events by model score
- P0 nearest safe neighbors in saliency_k8 keyframe space
- before/after K14 threshold flags

## K15 Smoke

Smoke command completed:

```cmd
cmd /c scripts\run_k15_robustness_hard_negative_smoke.cmd
```

Smoke outputs:

- `reports/tables/table_k15_robustness_smoke.csv`
- `reports/tables/table_k15_hard_negative_top_safe_smoke.csv`
- `reports/tables/table_k15_p0_nearest_neighbors_smoke.csv`
- `reports/k15_robustness_hard_negative_report_smoke.md`
- `paper/figures/fig_k15_robustness_curve_smoke.png`
- `paper/figures/fig_k15_hard_negative_examples_smoke.png`

Smoke hard-negative signal:

- `safe:portatl_safe_0197` is the top safe hard negative in fold00, with score `0.988746`, exceeding recall1 and K5 false-stop thresholds.
- The same event is also a close P0 neighbor in keyframe space, supporting focused manual review/audit.

Smoke robustness signal:

- One-fold smoke is not performance evidence.
- It does show the re-inference path is sensitive to beam/frame perturbations, so the full 13-fold K15 run is needed before robustness claims.

## Next Manual Full Step

Run:

```cmd
cmd /c scripts\run_k15_robustness_hard_negative_full.cmd
```

Expected outputs:

- `reports/tables/table_k15_robustness.csv`
- `reports/tables/table_k15_hard_negative_top_safe.csv`
- `reports/tables/table_k15_p0_nearest_neighbors.csv`
- `reports/k15_robustness_hard_negative_report.md`
- `paper/figures/fig_k15_robustness_curve.png`
- `paper/figures/fig_k15_hard_negative_examples.png`

Decision rules after K15 full:

- If P0 detection collapses under small perturbations, report saliency_k8 as fragile and move to robustness-oriented representation/pooling before K17/K18.
- If recall remains high but false notifications surge, keep K14 layered policy as development triage only.
- If hard negatives concentrate in a small set of safe events, prepare a manual review package before paper claims.

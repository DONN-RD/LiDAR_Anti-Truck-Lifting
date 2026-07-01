# K14 Full Review and K13 Plan

## K14 Full Artifact Check

User completed:

```cmd
cmd /c scripts\run_k14_risk_control_full.cmd
```

Verified outputs:

- `reports/tables/table_k14_operating_curve.csv`
- `reports/tables/table_k14_recall1_thresholds.csv`
- `reports/tables/table_k14_layered_policy.csv`
- `reports/k14_risk_control_report.md`
- `paper/figures/fig_k14_recall_far_curve.png`
- `paper/figures/fig_k14_policy_tradeoff.png`

## K14 Full Result

Recall-1 operating points:

| variant | threshold | alarm detected | false alarms |
| --- | --- | --- | --- |
| fixed_k5 | 0.034051213 | 13/13 | 92/520 |
| uniform_k5 | 0.030429628 | 13/13 | 130/520 |
| saliency_k5 | 0.218856648 | 13/13 | 24/520 |
| saliency_k8 | 0.911110818 | 13/13 | 13/520 |
| saliency_window_k12 | 0.008694468 | 13/13 | 272/520 |

K14 confirms that `saliency_k8` is the best K12/K14 operating candidate:

- It is the only variant with full alarm recall and a moderately low false-notification count.
- It reduces default-threshold false alarms from `18/520` to `13/520` at recall 13/13.
- The K5 semantic-aux false-alarm reference remains `9/520`, so `saliency_k8` is close but not equal to the old low-FAR level.

Layered `saliency_k8` policy:

| policy | notify threshold | stop threshold | notify recall | false notify | stop recall | false stop | unknown alarms | unknown safes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| single_default05 | 0.500000000 | 0.500000000 | 13/13 | 18/520 | 13/13 | 18/520 | 0 | 0 |
| single_recall1 | 0.911110818 | 0.911110818 | 13/13 | 13/520 | 13/13 | 13/520 | 0 | 0 |
| single_k5_false_stop | 0.971397400 | 0.971397400 | 11/13 | 9/520 | 11/13 | 9/520 | 0 | 0 |
| layered_recall1_notify_k5_stop | 0.911110818 | 0.971397400 | 13/13 | 13/520 | 11/13 | 9/520 | 2 | 4 |

Interpretation:

- K14 supports a development-stage layered policy: notification can preserve 13/13 recall while stop decisions can be constrained near the K5 false-alarm count.
- This is not field certification. The 95% upper bounds remain far above a 0.001 safety-risk claim, and replay/live domain-gap warnings still apply.

## K13 Rationale

K13 is now necessary because the current saliency-keyframe result uses semantic auxiliary training machinery, but the available semantic labels are not aligned to the saliency-selected frames.

Alignment audit for `saliency_k8`:

| rows | rows with gold | exact matches | within 1 frame | exact rate | within1 rate | median abs delta | max abs delta |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1704 | 315 | 19 | 29 | 0.060317 | 0.092063 | 10 | 1037 |

The existing human-confirmed semantic labels were generated for normalized-progress keyframes. Therefore:

- K13 should not be used to claim object-level semantic causality for `saliency_k8` unless aligned saliency-frame semantics are later labeled.
- K13 should test whether the `saliency_k8` full-LOAO result remains strong without semantic auxiliary loss.
- If `event_only` matches or exceeds `human_semantic_aux`, the main contribution should be framed as keyframe representation/pooling rather than semantic auxiliary learning.
- If shuffled semantics match human semantics, the current semantic auxiliary signal is not causally interpretable for saliency_k8.

## K13 Smoke

Implemented:

- `scripts/119_make_k13_semantic_ablation_assets.py`
- `scripts/120_run_k13_semantic_aux_ablation.py`
- `scripts/121_eval_k13_semantic_aux_ablation.py`
- `scripts/run_k13_semantic_aux_ablation_smoke.cmd`
- `scripts/run_k13_semantic_aux_ablation_full.cmd`
- `configs/k13_smoke.yaml`
- `configs/k13_full.yaml`

Smoke command completed:

```cmd
cmd /c scripts\run_k13_semantic_aux_ablation_smoke.cmd
```

Smoke outputs:

- `labels/k13_gold_label_tasks_shuffled_event_seed0.jsonl`
- `reports/k13_semantic_alignment_audit.md`
- `reports/k13_semantic_aux_ablation_report_smoke.md`
- `reports/tables/table_k13_semantic_alignment.csv`
- `reports/tables/table_k13_semantic_aux_ablation_summary_smoke.csv`
- `reports/tables/table_k13_semantic_aux_negative_control_smoke.csv`

Smoke result is pipeline evidence only. It uses one LOAO fold and `max_steps=20`.

## Next Manual Full Step

Run:

```cmd
cmd /c scripts\run_k13_semantic_aux_ablation_full.cmd
```

This runs full 13-fold seed0 LOAO for `saliency_k8`:

- `event_only`
- `human_semantic_aux`
- `shuffled_semantic_aux`

Expected outputs:

- `reports/tables/table_k13_semantic_aux_ablation_summary.csv`
- `reports/tables/table_k13_semantic_aux_alarm_by_alarm.csv`
- `reports/tables/table_k13_semantic_aux_negative_control.csv`
- `reports/tables/table_k13_semantic_aux_threshold_curve.csv`
- `reports/k13_semantic_aux_ablation_report.md`

Decision rules after K13 full:

- If `event_only` is close to or better than `human_semantic_aux`, frame the K12/K14 gain as saliency keyframe representation, not semantic auxiliary causality.
- If `human_semantic_aux` clearly beats both `event_only` and `shuffled_semantic_aux`, semantic auxiliary may still help, but the alignment audit must be disclosed as a limitation.
- If `shuffled_semantic_aux` matches human semantics, do not claim semantic labels are the causal factor.

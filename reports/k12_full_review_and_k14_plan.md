# K12 Full Review and K14 Plan

## K12 Full Artifact Check

User completed:

```cmd
cmd /c scripts\run_k12_keyframe_ablation_full.cmd
```

Verified full outputs:

- `reports/tables/table_k12_keyframe_ablation_summary.csv`
- `reports/tables/table_k12_p0_scores.csv`
- `reports/tables/table_k12_threshold_curve.csv`
- `reports/k12_keyframe_ablation_report.md`
- 65 K12 run directories: 5 variants x 13 LOAO folds.

## K12 Result

| variant | keyframes | alarm detected | false alarms | P0 detected | interpretation |
| --- | --- | --- | --- | --- | --- |
| fixed_k5 | 5 | 10/13 | 25/520 | no | weaker than baseline |
| uniform_k5 | 5 | 11/13 | 17/520 | no | P0 still missed |
| saliency_k5 | 5 | 10/13 | 16/520 | no | P0 still missed |
| saliency_k8 | 8 | 13/13 | 18/520 | yes | best representation candidate, but elevated false alarms |
| saliency_window_k12 | 12 | 10/13 | 12/520 | yes | lower false alarms but misses three alarms |

K12 answers the representation question:

- Five keyframes are not sufficient for the hard case.
- `saliency_k8` is the first full-LOAO TCN setting that detects all 13 alarms and recovers P0.
- The gain is not just "saliency instead of fixed"; the number and coverage of keyframes matter.
- `saliency_window_k12` captures P0 but over-focuses on local peaks and loses other alarms.

K12 does not close the safety-policy question:

- `saliency_k8` false alarms are `18/520`, which is higher than the K5 semantic-aux reference `9/520`.
- Therefore the result is a representation success / policy semi-success, not a final field-safety claim.

## Threshold Analysis

From `reports/tables/table_k12_threshold_curve.csv`:

| variant | best recall=1 threshold | alarm detected | false alarms |
| --- | --- | --- | --- |
| saliency_k8 | 0.911110818 | 13/13 | 13/520 |
| saliency_k5 | 0.218857 | 13/13 | 24/520 |
| fixed_k5 | 0.034051 | 13/13 | 92/520 |
| uniform_k5 | 0.030430 | 13/13 | 130/520 |
| saliency_window_k12 | 0.008694 | 13/13 | 272/520 |

The operating curve strongly favors `saliency_k8`. It can keep recall at 13/13 while reducing false alarms from `18/520` at threshold 0.5 to `13/520` near threshold 0.911.

## K14 Smoke

Implemented K14 risk-control policy script:

- `scripts/118_k14_risk_control_policy.py`
- `scripts/run_k14_risk_control_smoke.cmd`
- `scripts/run_k14_risk_control_full.cmd`

Smoke command completed:

```cmd
cmd /c scripts\run_k14_risk_control_smoke.cmd
```

K14 smoke outputs:

- `reports/tables/table_k14_operating_curve_smoke.csv`
- `reports/tables/table_k14_recall1_thresholds_smoke.csv`
- `reports/tables/table_k14_layered_policy_smoke.csv`
- `reports/k14_risk_control_report_smoke.md`
- `paper/figures/fig_k14_recall_far_curve_smoke.png`
- `paper/figures/fig_k14_policy_tradeoff_smoke.png`

K14 smoke on `saliency_k8`:

| policy | notify threshold | stop threshold | notify recall | false notify | stop recall | false stop | unknown alarms | unknown safes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| single_default05 | 0.500000000 | 0.500000000 | 13/13 | 18/520 | 13/13 | 18/520 | 0 | 0 |
| single_recall1 | 0.911110818 | 0.911110818 | 13/13 | 13/520 | 13/13 | 13/520 | 0 | 0 |
| single_k5_false_stop | 0.971397400 | 0.971397400 | 11/13 | 9/520 | 11/13 | 9/520 | 0 | 0 |
| layered_recall1_notify_k5_stop | 0.911110818 | 0.971397400 | 13/13 | 13/520 | 11/13 | 9/520 | 2 | 4 |

Interpretation:

- A single threshold can recover all alarms with `13/520` false notifications.
- Matching the K5 false-alarm count of `9/520` lowers stop recall to `11/13`.
- The layered policy preserves 13/13 notification recall while limiting stop-level false alarms to 9/520, at the cost of an unknown/review band containing 2 alarms and 4 safe events.

## Next Manual Step

Run K14 full across all K12 variants:

```cmd
cmd /c scripts\run_k14_risk_control_full.cmd
```

Expected full outputs:

- `reports/tables/table_k14_operating_curve.csv`
- `reports/tables/table_k14_recall1_thresholds.csv`
- `reports/tables/table_k14_layered_policy.csv`
- `reports/k14_risk_control_report.md`
- `paper/figures/fig_k14_recall_far_curve.png`
- `paper/figures/fig_k14_policy_tradeoff.png`

After K14 full:

- If `saliency_k8` remains the best recall/FAR tradeoff, proceed to K13 semantic auxiliary negative controls on `saliency_k8`.
- If another variant gives comparable recall with lower false notification/stop rate, use that variant for K13.
- Do not claim field certification; K14 is an operating-policy and development-risk analysis.

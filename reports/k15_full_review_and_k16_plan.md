# K15 Full Review and K16 Plan

## K15 Full Artifact Check

User completed:

```cmd
cmd /c scripts\run_k15_robustness_hard_negative_full.cmd
```

Verified outputs:

- `reports/tables/table_k15_robustness.csv`
- `reports/tables/table_k15_hard_negative_top_safe.csv`
- `reports/tables/table_k15_p0_nearest_neighbors.csv`
- `reports/k15_robustness_hard_negative_report.md`
- `paper/figures/fig_k15_robustness_curve.png`
- `paper/figures/fig_k15_hard_negative_examples.png`

## K14-on-K13 Closure

Because K13 found that `event_only` can recover all alarms but with more false alarms, a K14-style risk analysis was also run for the K13 variants.

Outputs:

- `reports/tables/table_k14_operating_curve_k13.csv`
- `reports/tables/table_k14_recall1_thresholds_k13.csv`
- `reports/tables/table_k14_layered_policy_k13.csv`
- `reports/k14_risk_control_k13_semantic_report.md`

K13 recall-1 operating points:

| variant | threshold | alarm detected | false alarms |
| --- | --- | --- | --- |
| event_only | 0.698504329 | 13/13 | 20/520 |
| human_semantic_aux | 0.020232670 | 13/13 | 121/520 |
| shuffled_semantic_aux | 0.066258222 | 13/13 | 58/520 |

Interpretation:

- `event_only` confirms the representation claim but has worse false-notification control than K12/K14 `saliency_k8 semantic_aux`.
- Current human semantic auxiliary labels are not a reliable causal explanation for P0 recovery.
- K14-on-K13 strengthens the conclusion that the core improvement is saliency_k8 representation, while operating policy remains a separate risk-control layer.

## K15 Robustness Result

Baseline re-inference for K12/K14 `saliency_k8`:

| policy | threshold | recall mean | FAR mean | P0 detected |
| --- | --- | --- | --- | --- |
| default05 | 0.500000000 | 1.000000000 | 0.034615385 | 3/3 |
| recall1 | 0.911110818 | 1.000000000 | 0.025000000 | 3/3 |
| best_ba | 0.885042788 | 1.000000000 | 0.025000000 | 3/3 |
| k5_false_stop | 0.971397400 | 0.769230769 | 0.017307692 | 0/3 |

Perturbation findings:

- Frame dropout is damaging to alarm recall: with `frame_dropout_rate=0.20`, recall1 policy drops to about `0.410256` mean recall and P0 is detected in only `1/3` trials.
- Beam dropout causes severe false-notification inflation: even `beam_dropout_rate=0.05` with no range noise yields recall1 FAR around `0.314103`.
- Small range noise causes false-notification inflation: `range_noise_std=0.01` with no dropout yields recall1 FAR around `0.701923`, despite P0 remaining detected.
- These perturbations are offline stress tests, not calibrated sensor physics; they show fragility modes rather than live-field failure rates.

## Hard-Negative Findings

Top safe hard negatives at baseline:

| event | max score | recall1 false notify | k5 false stop |
| --- | --- | --- | --- |
| safe:portatl_safe_0197 | 0.999233127 | yes | yes |
| safe:portatl_safe_0199 | 0.998104215 | yes | yes |
| safe:portatl_safe_0200 | 0.997521222 | yes | yes |
| safe:portatl_safe_0198 | 0.994979084 | yes | yes |
| safe:portatl_safe_0149 | 0.982935309 | yes | yes |

`safe:portatl_safe_0197` is also close to P0 in saliency_k8 keyframe space, so it should be treated as a priority hard-negative review sample.

## Claim Status After K15

Supported:

- Saliency-guided k=8 keyframe representation recovers the previously missed P0 under full LOAO.
- K14 operating curves can reduce false notifications from default threshold while preserving all-alarm notification recall.
- Current semantic auxiliary labels are not causal evidence for the saliency_k8 gain.

Not supported:

- No field-certified 0.001 risk claim.
- No online replay/live equivalence claim.
- No claim that the model is robust to sensor perturbations.
- No claim that current beam-level semantic supervision causes the P0 recovery.

## Next Phase: K16

K16 should be treated as supplementary few-shot evidence, not as the main claim.

Recommended K16 setup:

- Primary representation: `saliency_k8`
- Primary model: TCN
- Primary mode: `event_only`
- Shots: `5,7,10,12`
- Seeds: `0,1,2`
- Purpose: determine whether the saliency_k8 representation remains useful when only a small number of alarm events are available for training.

Next manual full command will be generated after K16 smoke validation.

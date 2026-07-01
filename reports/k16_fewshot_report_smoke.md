# K16 Few-Shot Supplementary Report

- Run prefix: `k16_fewshot`
- Keyframe variant: `saliency_k8`
- Model: `tcn`
- Event threshold: 0.500000
- Runs aggregated: 1

## Reference

- K14 saliency_k8 recall1 reference: 13/13 alarms, 13/520 false notifications at threshold 0.911110818.
- K13 event_only reference: 13/13 alarms, 31/520 false alarms at threshold 0.5.

## Few-Shot Summary

| shots | seeds | alarm detected | false alarms | recall mean | FAR mean | BA mean | P0 test |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 5 | 1 | 7/7 | 20/20 | 1.000000 | 1.000000 | 0.500000 | 1/1 |

## Outputs

- Summary: `reports/tables/table_k16_fewshot_summary_smoke.csv`
- By seed: `reports/tables/table_k16_fewshot_by_seed_smoke.csv`
- Alarm detail: `reports/tables/table_k16_fewshot_alarm_by_alarm_smoke.csv`
- Threshold curve: `reports/tables/table_k16_fewshot_threshold_curve_smoke.csv`
- Figure: `<REPO_ROOT>\paper\figures\fig_k16_fewshot_recall_smoke.png`

## Interpretation Boundary

- K16 is supplementary scarce-alarm-label evidence, not a replacement for the full LOAO K12/K14 result.
- P0 comparability depends on whether P0 is in each few-shot test split; the by-seed table records p0_split.
- This does not resolve the K15 perturbation robustness risk and does not certify field false-alarm probability.
- Current semantic labels remain interpretability/audit evidence, not causal evidence for saliency_k8 unless aligned-frame controls improve.

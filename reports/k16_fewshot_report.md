# K16 Few-Shot Supplementary Report

- Run prefix: `k16_fewshot`
- Keyframe variant: `saliency_k8`
- Model: `tcn`
- Event threshold: 0.500000
- Runs aggregated: 12

## Reference

- K14 saliency_k8 recall1 reference: 13/13 alarms, 13/520 false notifications at threshold 0.911110818.
- K13 event_only reference: 13/13 alarms, 31/520 false alarms at threshold 0.5.

## Few-Shot Summary

| shots | seeds | alarm detected | false alarms | recall mean | FAR mean | BA mean | P0 test |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 5 | 3 | 14/21 | 3/120 | 0.666667 | 0.025000 | 0.820833 | 2/3 |
| 7 | 3 | 9/15 | 1/120 | 0.600000 | 0.008333 | 0.795833 | 0/1 |
| 10 | 3 | 4/6 | 2/120 | 0.666667 | 0.016667 | 0.825000 | 0/0 |
| 12 | 3 | 2/3 | 2/120 | 0.666667 | 0.016667 | 0.825000 | 0/0 |

## Outputs

- Summary: `reports/tables/table_k16_fewshot_summary.csv`
- By seed: `reports/tables/table_k16_fewshot_by_seed.csv`
- Alarm detail: `reports/tables/table_k16_fewshot_alarm_by_alarm.csv`
- Threshold curve: `reports/tables/table_k16_fewshot_threshold_curve.csv`
- Recall-1 operating points: `reports/tables/table_k16_fewshot_recall1_operating_points.csv`
- Figure: `<REPO_ROOT>\paper\figures\fig_k16_fewshot_recall.png`

## Interpretation Boundary

- K16 is supplementary scarce-alarm-label evidence, not a replacement for the full LOAO K12/K14 result.
- P0 comparability depends on whether P0 is in each few-shot test split; the by-seed table records p0_split.
- This does not resolve the K15 perturbation robustness risk and does not certify field false-alarm probability.
- Current semantic labels remain interpretability/audit evidence, not causal evidence for saliency_k8 unless aligned-frame controls improve.

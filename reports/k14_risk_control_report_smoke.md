# K14 Risk-Controlled Operating Report

## Recall-1 Thresholds

| variant | threshold | alarm detected | false alarms | FAR |
| --- | --- | --- | --- | --- |
| saliency_k8 | 0.911110818 | 13/13 | 13/520 | 0.025000000 |

## Layered Policy Focus

| variant | policy | notify thr | stop thr | notify recall | false notify | stop recall | false stop | unknown alarms | unknown safes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| saliency_k8 | single_default05 | 0.500000000 | 0.500000000 | 13/13 | 18/520 | 13/13 | 18/520 | 0 | 0 |
| saliency_k8 | single_recall1 | 0.911110818 | 0.911110818 | 13/13 | 13/520 | 13/13 | 13/520 | 0 | 0 |
| saliency_k8 | single_k5_false_stop | 0.971397400 | 0.971397400 | 11/13 | 9/520 | 11/13 | 9/520 | 0 | 0 |
| saliency_k8 | layered_recall1_notify_k5_stop | 0.911110818 | 0.971397400 | 13/13 | 13/520 | 11/13 | 9/520 | 2 | 4 |
| saliency_k8 | single_best_ba | 0.885042788 | 0.885042788 | 13/13 | 13/520 | 13/13 | 13/520 | 0 | 0 |

## Interpretation

- K14 separates notification from confirmed stop decisions; it does not certify field risk.
- The false-stop target row uses the K5 semantic-aux reference false alarms (9/520) as a development comparator.
- Rows with high notification recall and lower stop false alarms should be treated as triage policies requiring operator/secondary confirmation.
- Replay/live domain-gap evidence still prevents online equivalence claims.

## Outputs

- `reports/tables/table_k14_operating_curve_smoke.csv`
- `reports/tables/table_k14_recall1_thresholds_smoke.csv`
- `reports/tables/table_k14_layered_policy_smoke.csv`
- `paper\figures\fig_k14_recall_far_curve_smoke.png`
- `paper\figures\fig_k14_policy_tradeoff_smoke.png`

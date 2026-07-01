# K14 Risk-Controlled Operating Report

## Recall-1 Thresholds

| variant | threshold | alarm detected | false alarms | FAR |
| --- | --- | --- | --- | --- |
| event_only | 0.698504329 | 13/13 | 20/520 | 0.038461538 |
| human_semantic_aux | 0.020232670 | 13/13 | 121/520 | 0.232692308 |
| shuffled_semantic_aux | 0.066258222 | 13/13 | 58/520 | 0.111538462 |

## Layered Policy Focus

| variant | policy | notify thr | stop thr | notify recall | false notify | stop recall | false stop | unknown alarms | unknown safes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| event_only | single_default05 | 0.500000000 | 0.500000000 | 13/13 | 31/520 | 13/13 | 31/520 | 0 | 0 |
| event_only | single_recall1 | 0.698504329 | 0.698504329 | 13/13 | 20/520 | 13/13 | 20/520 | 0 | 0 |
| event_only | single_k5_false_stop | 0.970354378 | 0.970354378 | 11/13 | 8/520 | 11/13 | 8/520 | 0 | 0 |
| event_only | layered_recall1_notify_k5_stop | 0.698504329 | 0.970354378 | 13/13 | 20/520 | 11/13 | 8/520 | 2 | 12 |
| event_only | single_best_ba | 0.685093463 | 0.685093463 | 13/13 | 20/520 | 13/13 | 20/520 | 0 | 0 |
| human_semantic_aux | single_default05 | 0.500000000 | 0.500000000 | 11/13 | 18/520 | 11/13 | 18/520 | 0 | 0 |
| human_semantic_aux | single_recall1 | 0.020232670 | 0.020232670 | 13/13 | 121/520 | 13/13 | 121/520 | 0 | 0 |
| human_semantic_aux | single_k5_false_stop | 0.990495682 | 0.990495682 | 9/13 | 7/520 | 9/13 | 7/520 | 0 | 0 |
| human_semantic_aux | layered_recall1_notify_k5_stop | 0.020232670 | 0.990495682 | 13/13 | 121/520 | 9/13 | 7/520 | 4 | 114 |
| human_semantic_aux | single_best_ba | 0.904030860 | 0.904030860 | 11/13 | 11/520 | 11/13 | 11/520 | 0 | 0 |

## Interpretation

- K14 separates notification from confirmed stop decisions; it does not certify field risk.
- The false-stop target row uses the K5 semantic-aux reference false alarms (9/520) as a development comparator.
- Rows with high notification recall and lower stop false alarms should be treated as triage policies requiring operator/secondary confirmation.
- Replay/live domain-gap evidence still prevents online equivalence claims.

## Outputs

- `reports/tables/table_k14_operating_curve_k13.csv`
- `reports/tables/table_k14_recall1_thresholds_k13.csv`
- `reports/tables/table_k14_layered_policy_k13.csv`
- `paper\figures\fig_k14_recall_far_curve_k13.png`
- `paper\figures\fig_k14_policy_tradeoff_k13.png`

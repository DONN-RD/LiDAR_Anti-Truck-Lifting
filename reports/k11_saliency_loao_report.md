# K11 Saliency-Keyframe LOAO Report

## K11 Summary

| model | seed | folds | alarm detected | false alarms | recall | FAR | BA | P0 detected |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| cnn | 0 | 13 | 12/13 | 28/520 | 0.923077 | 0.053846 | 0.934615 | yes |
| tcn | 0 | 13 | 12/13 | 15/520 | 0.923077 | 0.028846 | 0.947115 | no |
| tcn | 1 | 13 | 11/13 | 19/520 | 0.846154 | 0.036538 | 0.904808 | no |
| tcn | 2 | 13 | 10/13 | 16/520 | 0.769231 | 0.030769 | 0.869231 | no |

## K5 Fixed-Keyframe Baseline

| policy | alarm detected | false alarms | recall | FAR | BA |
| --- | --- | --- | --- | --- | --- |
| event_only_default05 | 11/13 | 9/520 | 0.846154 | 0.017308 | 0.914423 |
| semantic_aux_default05 | 12/13 | 9/520 | 0.923077 | 0.017308 | 0.952885 |
| semantic_confirm_event05_aux_margin | 10/13 | 4/520 | 0.769231 | 0.007692 | 0.880769 |

## Boundary

- K11 evaluates offline processed saliency-keyframe tensors and real held-out event splits.
- Replay/live domain-gap evidence from the companion ATL project means offline replay results must not be presented as online field-log equivalence.
- Zero-failure samples required for risk target 0.001 at 0.95 confidence: 2995.
- Current K11 outputs remain development evidence unless validated against matched online point-cloud/log pairs.

## Outputs

- `reports/tables/table_k11_saliency_loao_summary.csv`
- `reports/tables/table_k11_alarm_by_alarm.csv`
- `reports/tables/table_k11_threshold_curve.csv`

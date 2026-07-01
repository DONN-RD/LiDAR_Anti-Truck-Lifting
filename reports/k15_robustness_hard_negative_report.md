# K15 Robustness and Hard-Negative Report

## Baseline Re-inference

| policy | threshold | recall mean | FAR mean | P0 detected trials |
| --- | --- | --- | --- | --- |
| best_ba | 0.885042788 | 1.000000000 | 0.025000000 | 3/3 |
| default05 | 0.500000000 | 1.000000000 | 0.034615385 | 3/3 |
| k5_false_stop | 0.971397400 | 0.769230769 | 0.017307692 | 0/3 |
| recall1 | 0.911110818 | 1.000000000 | 0.025000000 | 3/3 |

## Top Hard-Negative Safe Events

| event | max score | recall1 false notify | k5 false stop |
| --- | --- | --- | --- |
| safe:portatl_safe_0197 | 0.999233127 | yes | yes |
| safe:portatl_safe_0199 | 0.998104215 | yes | yes |
| safe:portatl_safe_0200 | 0.997521222 | yes | yes |
| safe:portatl_safe_0198 | 0.994979084 | yes | yes |
| safe:portatl_safe_0149 | 0.982935309 | yes | yes |
| safe:portatl_safe_0160 | 0.966825783 | yes | no |
| safe:portatl_safe_0001 | 0.939364135 | yes | no |
| safe:portatl_safe_0017 | 0.938546956 | yes | no |
| safe:portatl_safe_0151 | 0.821540594 | no | no |
| safe:portatl_safe_0038 | 0.525888860 | no | no |
| safe:portatl_safe_0152 | 0.487150222 | no | no |
| safe:portatl_safe_0145 | 0.396417260 | no | no |

## P0 Nearest Safe Neighbors

| event | cosine | l2 | max score |
| --- | --- | --- | --- |
| safe:portatl_safe_0085 | 0.949658990 | 0.317304373 |  |
| safe:portatl_safe_0057 | 0.939651728 | 0.347413987 |  |
| safe:portatl_safe_0091 | 0.938925505 | 0.349498063 | 0.049048141 |
| safe:portatl_safe_0072 | 0.933066845 | 0.365877420 | 0.082201660 |
| safe:portatl_safe_0086 | 0.931689739 | 0.369622082 |  |
| safe:portatl_safe_0197 | 0.926564693 | 0.383237213 | 0.999233127 |
| safe:portatl_safe_0096 | 0.923304737 | 0.391651213 | 0.056330934 |
| safe:portatl_safe_0152 | 0.922391534 | 0.393975735 | 0.487150222 |
| safe:portatl_safe_0127 | 0.922191083 | 0.394484520 |  |
| safe:portatl_safe_0015 | 0.921850085 | 0.395347565 | 0.052908171 |
| safe:portatl_safe_0046 | 0.920004904 | 0.399987489 | 0.142252430 |
| safe:portatl_safe_0090 | 0.919861555 | 0.400345892 |  |

## Boundary

- K15 uses true tensor perturbation and re-inference through saved LOAO checkpoints.
- The perturbations are offline stress tests, not calibrated sensor physics or live-field validation.
- Hard-negative tables rank safe events by model score and P0 keyframe similarity for review; they are not relabeling operations.

## Outputs

- `reports/tables/table_k15_robustness.csv`
- `reports/tables/table_k15_hard_negative_top_safe.csv`
- `reports/tables/table_k15_p0_nearest_neighbors.csv`
- `paper\figures\fig_k15_robustness_curve.png`
- `paper\figures\fig_k15_hard_negative_examples.png`

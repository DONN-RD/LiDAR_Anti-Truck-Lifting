# K15 Robustness and Hard-Negative Report

## Baseline Re-inference

| policy | threshold | recall mean | FAR mean | P0 detected trials |
| --- | --- | --- | --- | --- |

## Top Hard-Negative Safe Events

| event | max score | recall1 false notify | k5 false stop |
| --- | --- | --- | --- |
| safe:portatl_safe_0197 | 0.988746226 | yes | yes |
| safe:portatl_safe_0160 | 0.867476225 | no | no |
| safe:portatl_safe_0038 | 0.525888860 | no | no |
| safe:portatl_safe_0002 | 0.291360468 | no | no |
| safe:portatl_safe_0130 | 0.152590156 | no | no |
| safe:portatl_safe_0102 | 0.077649206 | no | no |
| safe:portatl_safe_0135 | 0.074914537 | no | no |
| safe:portatl_safe_0082 | 0.071121469 | no | no |
| safe:portatl_safe_0106 | 0.048213068 | no | no |
| safe:portatl_safe_0037 | 0.031521909 | no | no |
| safe:portatl_safe_0170 | 0.027766291 | no | no |
| safe:portatl_safe_0173 | 0.027265277 | no | no |

## P0 Nearest Safe Neighbors

| event | cosine | l2 | max score |
| --- | --- | --- | --- |
| safe:portatl_safe_0085 | 0.949658990 | 0.317304373 |  |
| safe:portatl_safe_0057 | 0.939651728 | 0.347413987 | 0.010526106 |
| safe:portatl_safe_0091 | 0.938925505 | 0.349498063 |  |
| safe:portatl_safe_0072 | 0.933066845 | 0.365877420 |  |
| safe:portatl_safe_0086 | 0.931689739 | 0.369622082 |  |
| safe:portatl_safe_0197 | 0.926564693 | 0.383237213 | 0.988746226 |
| safe:portatl_safe_0096 | 0.923304737 | 0.391651213 |  |
| safe:portatl_safe_0152 | 0.922391534 | 0.393975735 |  |
| safe:portatl_safe_0127 | 0.922191083 | 0.394484520 |  |
| safe:portatl_safe_0015 | 0.921850085 | 0.395347565 | 0.008073114 |
| safe:portatl_safe_0046 | 0.920004904 | 0.399987489 |  |
| safe:portatl_safe_0090 | 0.919861555 | 0.400345892 |  |

## Boundary

- K15 uses true tensor perturbation and re-inference through saved LOAO checkpoints.
- The perturbations are offline stress tests, not calibrated sensor physics or live-field validation.
- Hard-negative tables rank safe events by model score and P0 keyframe similarity for review; they are not relabeling operations.

## Outputs

- `reports/tables/table_k15_robustness_smoke.csv`
- `reports/tables/table_k15_hard_negative_top_safe_smoke.csv`
- `reports/tables/table_k15_p0_nearest_neighbors_smoke.csv`
- `paper\figures\fig_k15_robustness_curve_smoke.png`
- `paper\figures\fig_k15_hard_negative_examples_smoke.png`

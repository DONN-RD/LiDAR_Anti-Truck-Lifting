# K10 P0 Saliency-Keyframe Diagnostic Full

## Purpose

K7 hard weighting failed as a standalone model, and K8 fusion still misses P0. This diagnostic checks whether changing the temporal representation can improve the P0 held-out score.

## P0 Diagnostic Summary

| run | model | heldout score | detected | false alarms | semantic macro F1 |
| --- | --- | --- | --- | --- | --- |
| semantic_multitask_atl_aux_loao_00 | cnn | 0.080591 | no | 1/40 | 0.390269 |
| semantic_multitask_atl_aux_p0_diag_cnn | cnn | 0.225960 | no | 1/40 | 0.413105 |
| semantic_multitask_atl_aux_p0_saliency_cnn | cnn | 0.219193 | no | 0/40 | 0.390189 |
| semantic_multitask_atl_aux_p0_diag_tcn | tcn | 0.014260 | no | 1/40 | 0.452000 |
| semantic_multitask_atl_aux_p0_saliency_tcn | tcn | 0.970039 | yes | 1/40 | 0.526433 |
| semantic_multitask_atl_aux_p0_diag_transformer | transformer | 0.144163 | no | 1/40 | 0.375996 |
| semantic_multitask_atl_aux_p0_saliency_transformer | transformer | 0.110231 | no | 2/40 | 0.438477 |

## Interpretation Guide

- If TCN or Transformer raises P0 above 0.5 without a large false-alarm increase, expand to full LOAO architecture comparison.
- If all architectures miss P0, the problem is likely data/representation rather than a simple temporal encoder choice.
- This diagnostic is not a Transformer-best claim.

## Outputs

- `reports\tables\table_semantic_k10_p0_saliency_keyframe_full.csv`

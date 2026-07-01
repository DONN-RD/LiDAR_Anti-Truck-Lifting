# K9 P0 Architecture Diagnostic

## Purpose

K7 hard weighting failed as a standalone model, and K8 fusion still misses P0. This diagnostic checks whether changing the temporal representation can improve the P0 held-out score.

## P0 Diagnostic Summary

| run | model | heldout score | detected | false alarms | semantic macro F1 |
| --- | --- | --- | --- | --- | --- |
| semantic_multitask_atl_aux_p0_diag_smoke_cnn | cnn | 0.818571 | yes | 40/40 | 0.167025 |
| semantic_multitask_atl_aux_p0_diag_smoke_tcn | tcn | 0.394188 | no | 2/40 | 0.290307 |
| semantic_multitask_atl_aux_p0_diag_smoke_transformer | transformer | 0.959162 | yes | 40/40 | 0.187199 |

## Interpretation Guide

- If TCN or Transformer raises P0 above 0.5 without a large false-alarm increase, expand to full LOAO architecture comparison.
- If all architectures miss P0, the problem is likely data/representation rather than a simple temporal encoder choice.
- This diagnostic is not a Transformer-best claim.

## Outputs

- `reports\tables\table_semantic_k9_p0_arch_diagnostic_smoke.csv`

# Semantic Multi-task Safety Calibration Report

## Inputs

- Event-only run: `runs\semantic_multitask_atl_event_only_full`
- Semantic-aux run: `runs\semantic_multitask_atl_aux_full`
- Validation events: 43
- Test events: 43
- Confidence: 0.950
- Risk target: 0.001

## Validation Score Separation

| model | min val alarm | max val safe | separable | recall1 threshold | margin threshold |
| --- | --- | --- | --- | --- | --- |
| event_only | 0.897598 | 0.989184 | no | 0.897598 | 0.897598 |
| semantic_aux | 0.970370 | 0.505643 | yes | 0.970370 | 0.738006 |

## Test Policies With Zero Observed Misses and False Alarms

| policy | event threshold | semantic threshold | miss upper95 | FAR upper95 |
| --- | --- | --- | --- | --- |
| semantic_aux_default05 | 0.500000 | 0.500000 | 0.631597 | 0.072158 |
| event_only_val_recall1 | 0.897598 | 0.500000 | 0.631597 | 0.072158 |
| semantic_aux_val_margin | 0.500000 | 0.738006 | 0.631597 | 0.072158 |
| fusion_and_default05 | 0.500000 | 0.500000 | 0.631597 | 0.072158 |
| semantic_confirm_event05_aux_margin | 0.500000 | 0.738006 | 0.631597 | 0.072158 |
| fusion_or_val_margin | 0.897598 | 0.738006 | 0.631597 | 0.072158 |

## Risk Boundary

- Test alarm events: 3
- Test safe events: 40
- Zero-failure samples required for risk target at this confidence: 2995
- A zero-failure result on this development split is useful evidence, but it is not field-level certification.

## Interpretation

- Semantic-aux validation scores are separated from safe scores by a large margin in this split.
- Event-only scores retain one high-scoring safe event in validation, so semantic confirmation is useful.
- The calibrated semantic confirmation policy is a reasonable next candidate for safety fusion.
- The result should be repeated across seeds or leave-one-alarm-out protocols before becoming a main claim.

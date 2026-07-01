# Semantic Beam Head Evaluation

- Run directory: `runs\semantic_beam_head_full`
- Checkpoint: `runs\semantic_beam_head_full\best.pt`
- Split: `test`
- Model: `cnn`
- Position channel: True
- Events: 12
- Tasks: 60
- Accuracy: 0.9353
- Macro F1: 0.6742
- Mean IoU: 0.6137

## Per-class Metrics

| label | support | precision | recall | f1 | iou |
| --- | --- | --- | --- | --- | --- |
| container | 15897 | 0.9630 | 0.9833 | 0.9730 | 0.9475 |
| chassis | 9875 | 0.9273 | 0.9879 | 0.9567 | 0.9169 |
| wheel | 54 | 0.0408 | 0.0370 | 0.0388 | 0.0198 |
| ground | 7670 | 0.9254 | 0.9819 | 0.9528 | 0.9099 |
| gap | 417 | 0.3667 | 0.0791 | 0.1302 | 0.0696 |
| noise | 1599 | 0.8738 | 0.7448 | 0.8042 | 0.6725 |
| unknown | 7688 | 0.9195 | 0.8140 | 0.8635 | 0.7598 |

## Boundary

- Evaluation uses event-level held-out split from the training run.
- Metrics are beam-level semantics for single-line LiDAR profiles.
- This is not an ATL alarm/safe event-classification result.

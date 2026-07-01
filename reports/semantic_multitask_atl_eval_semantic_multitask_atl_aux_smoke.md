# Semantic Multi-task ATL Evaluation

- Run directory: `runs\semantic_multitask_atl_aux_smoke`
- Checkpoint: `runs\semantic_multitask_atl_aux_smoke\best.pt`
- Split: `test`
- Mode: `semantic_aux`
- Event model: `cnn`
- Test events: 43
- Test semantic-gold events: 11

## Event Metrics: All Test Events

- Threshold: 0.500
- Alarm recall: 1.0000
- Safe false alarm rate: 0.9000
- Balanced accuracy: 0.5500
- F1: 0.1429
- AUROC: 0.9667
- AUPRC: 0.8095
- Confusion TP/FP/TN/FN: 3/36/4/0

## Event Metrics: Semantic-Gold Test Subset

- Threshold: 0.500
- Alarm recall: 1.0000
- Safe false alarm rate: 1.0000
- Balanced accuracy: 0.5000
- F1: 0.4286
- AUROC: 1.0000
- AUPRC: 1.0000
- Confusion TP/FP/TN/FN: 3/8/0/0

## Beam-Level Semantic Auxiliary Head

- Semantic gold keyframes evaluated: 55
- Accuracy: 0.6379
- Macro F1: 0.2939
- Mean IoU: 0.2257

## Boundary

- This is event-level ATL classification with optional beam-level auxiliary supervision.
- Beam semantic metrics are single-line LiDAR profile labels, not 3D instance segmentation.
- The semantic-gold subset covers only confirmed keyframes, so all-event and semantic-subset metrics are reported separately.

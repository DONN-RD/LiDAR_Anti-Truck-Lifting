# Semantic Multi-task ATL Evaluation

- Run directory: `runs\semantic_multitask_atl_aux_loao_10`
- Checkpoint: `runs\semantic_multitask_atl_aux_loao_10\best.pt`
- Split: `test`
- Mode: `semantic_aux`
- Event model: `cnn`
- Test events: 41
- Test semantic-gold events: 12

## Event Metrics: All Test Events

- Threshold: 0.500
- Alarm recall: 1.0000
- Safe false alarm rate: 0.0500
- Balanced accuracy: 0.9750
- F1: 0.5000
- AUROC: 1.0000
- AUPRC: 1.0000
- Confusion TP/FP/TN/FN: 1/2/38/0

## Event Metrics: Semantic-Gold Test Subset

- Threshold: 0.500
- Alarm recall: 1.0000
- Safe false alarm rate: 0.1818
- Balanced accuracy: 0.9091
- F1: 0.5000
- AUROC: 1.0000
- AUPRC: 1.0000
- Confusion TP/FP/TN/FN: 1/2/9/0

## Beam-Level Semantic Auxiliary Head

- Semantic gold keyframes evaluated: 60
- Accuracy: 0.8473
- Macro F1: 0.5126
- Mean IoU: 0.4432

## Boundary

- This is event-level ATL classification with optional beam-level auxiliary supervision.
- Beam semantic metrics are single-line LiDAR profile labels, not 3D instance segmentation.
- The semantic-gold subset covers only confirmed keyframes, so all-event and semantic-subset metrics are reported separately.

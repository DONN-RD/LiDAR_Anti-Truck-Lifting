# Semantic Multi-task ATL Evaluation

- Run directory: `runs\semantic_multitask_atl_aux_loao_hard_weight_smoke_00`
- Checkpoint: `runs\semantic_multitask_atl_aux_loao_hard_weight_smoke_00\best.pt`
- Split: `test`
- Mode: `semantic_aux`
- Event model: `cnn`
- Test events: 41
- Test semantic-gold events: 11

## Event Metrics: All Test Events

- Threshold: 0.500
- Alarm recall: 1.0000
- Safe false alarm rate: 1.0000
- Balanced accuracy: 0.5000
- F1: 0.0476
- AUROC: 0.6500
- AUPRC: 0.0667
- Confusion TP/FP/TN/FN: 1/40/0/0

## Event Metrics: Semantic-Gold Test Subset

- Threshold: 0.500
- Alarm recall: 1.0000
- Safe false alarm rate: 1.0000
- Balanced accuracy: 0.5000
- F1: 0.1667
- AUROC: 0.5000
- AUPRC: 0.1667
- Confusion TP/FP/TN/FN: 1/10/0/0

## Beam-Level Semantic Auxiliary Head

- Semantic gold keyframes evaluated: 55
- Accuracy: 0.4551
- Macro F1: 0.1671
- Mean IoU: 0.1181

## Boundary

- This is event-level ATL classification with optional beam-level auxiliary supervision.
- Beam semantic metrics are single-line LiDAR profile labels, not 3D instance segmentation.
- The semantic-gold subset covers only confirmed keyframes, so all-event and semantic-subset metrics are reported separately.

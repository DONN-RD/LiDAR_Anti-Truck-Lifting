# Semantic Multi-task ATL Evaluation

- Run directory: `runs\semantic_multitask_atl_aux_p0_diag_smoke_tcn`
- Checkpoint: `runs\semantic_multitask_atl_aux_p0_diag_smoke_tcn\best.pt`
- Split: `test`
- Mode: `semantic_aux`
- Event model: `tcn`
- Test events: 41
- Test semantic-gold events: 11

## Event Metrics: All Test Events

- Threshold: 0.500
- Alarm recall: 0.0000
- Safe false alarm rate: 0.0500
- Balanced accuracy: 0.4750
- F1: 0.0000
- AUROC: 0.6000
- AUPRC: 0.0588
- Confusion TP/FP/TN/FN: 0/2/38/1

## Event Metrics: Semantic-Gold Test Subset

- Threshold: 0.500
- Alarm recall: 0.0000
- Safe false alarm rate: 0.1000
- Balanced accuracy: 0.4500
- F1: 0.0000
- AUROC: 0.5000
- AUPRC: 0.1667
- Confusion TP/FP/TN/FN: 0/1/9/1

## Beam-Level Semantic Auxiliary Head

- Semantic gold keyframes evaluated: 55
- Accuracy: 0.6104
- Macro F1: 0.2903
- Mean IoU: 0.2233

## Boundary

- This is event-level ATL classification with optional beam-level auxiliary supervision.
- Beam semantic metrics are single-line LiDAR profile labels, not 3D instance segmentation.
- The semantic-gold subset covers only confirmed keyframes, so all-event and semantic-subset metrics are reported separately.

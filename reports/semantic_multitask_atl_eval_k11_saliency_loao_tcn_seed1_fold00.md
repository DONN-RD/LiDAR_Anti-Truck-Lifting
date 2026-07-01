# Semantic Multi-task ATL Evaluation

- Run directory: `runs\k11_saliency_loao_tcn_seed1_fold00`
- Checkpoint: `runs\k11_saliency_loao_tcn_seed1_fold00\best.pt`
- Split: `test`
- Mode: `semantic_aux`
- Event model: `tcn`
- Test events: 41
- Test semantic-gold events: 10

## Event Metrics: All Test Events

- Threshold: 0.500
- Alarm recall: 0.0000
- Safe false alarm rate: 0.0000
- Balanced accuracy: 0.5000
- F1: 0.0000
- AUROC: 0.9750
- AUPRC: 0.5000
- Confusion TP/FP/TN/FN: 0/0/40/1

## Event Metrics: Semantic-Gold Test Subset

- Threshold: 0.500
- Alarm recall: 0.0000
- Safe false alarm rate: 0.0000
- Balanced accuracy: 0.5000
- F1: 0.0000
- AUROC: 1.0000
- AUPRC: 1.0000
- Confusion TP/FP/TN/FN: 0/0/9/1

## Beam-Level Semantic Auxiliary Head

- Semantic gold keyframes evaluated: 50
- Accuracy: 0.8262
- Macro F1: 0.5357
- Mean IoU: 0.4503

## Boundary

- This is event-level ATL classification with optional beam-level auxiliary supervision.
- Beam semantic metrics are single-line LiDAR profile labels, not 3D instance segmentation.
- The semantic-gold subset covers only confirmed keyframes, so all-event and semantic-subset metrics are reported separately.

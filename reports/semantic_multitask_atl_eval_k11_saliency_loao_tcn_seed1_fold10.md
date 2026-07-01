# Semantic Multi-task ATL Evaluation

- Run directory: `runs\k11_saliency_loao_tcn_seed1_fold10`
- Checkpoint: `runs\k11_saliency_loao_tcn_seed1_fold10\best.pt`
- Split: `test`
- Mode: `semantic_aux`
- Event model: `tcn`
- Test events: 41
- Test semantic-gold events: 14

## Event Metrics: All Test Events

- Threshold: 0.500
- Alarm recall: 1.0000
- Safe false alarm rate: 0.1000
- Balanced accuracy: 0.9500
- F1: 0.3333
- AUROC: 0.9750
- AUPRC: 0.5000
- Confusion TP/FP/TN/FN: 1/4/36/0

## Event Metrics: Semantic-Gold Test Subset

- Threshold: 0.500
- Alarm recall: 1.0000
- Safe false alarm rate: 0.2308
- Balanced accuracy: 0.8846
- F1: 0.4000
- AUROC: 0.9231
- AUPRC: 0.5000
- Confusion TP/FP/TN/FN: 1/3/10/0

## Beam-Level Semantic Auxiliary Head

- Semantic gold keyframes evaluated: 70
- Accuracy: 0.9063
- Macro F1: 0.6083
- Mean IoU: 0.5423

## Boundary

- This is event-level ATL classification with optional beam-level auxiliary supervision.
- Beam semantic metrics are single-line LiDAR profile labels, not 3D instance segmentation.
- The semantic-gold subset covers only confirmed keyframes, so all-event and semantic-subset metrics are reported separately.

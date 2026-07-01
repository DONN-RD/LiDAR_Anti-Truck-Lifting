# Semantic Multi-task ATL Evaluation

- Run directory: `runs\k11_saliency_loao_tcn_seed2_fold01`
- Checkpoint: `runs\k11_saliency_loao_tcn_seed2_fold01\best.pt`
- Split: `test`
- Mode: `semantic_aux`
- Event model: `tcn`
- Test events: 41
- Test semantic-gold events: 7

## Event Metrics: All Test Events

- Threshold: 0.500
- Alarm recall: 0.0000
- Safe false alarm rate: 0.0750
- Balanced accuracy: 0.4625
- F1: 0.0000
- AUROC: 0.9250
- AUPRC: 0.2500
- Confusion TP/FP/TN/FN: 0/3/37/1

## Event Metrics: Semantic-Gold Test Subset

- Threshold: 0.500
- Alarm recall: 0.0000
- Safe false alarm rate: 0.0000
- Balanced accuracy: 0.5000
- F1: 0.0000
- AUROC: 1.0000
- AUPRC: 1.0000
- Confusion TP/FP/TN/FN: 0/0/6/1

## Beam-Level Semantic Auxiliary Head

- Semantic gold keyframes evaluated: 35
- Accuracy: 0.8893
- Macro F1: 0.6166
- Mean IoU: 0.5458

## Boundary

- This is event-level ATL classification with optional beam-level auxiliary supervision.
- Beam semantic metrics are single-line LiDAR profile labels, not 3D instance segmentation.
- The semantic-gold subset covers only confirmed keyframes, so all-event and semantic-subset metrics are reported separately.

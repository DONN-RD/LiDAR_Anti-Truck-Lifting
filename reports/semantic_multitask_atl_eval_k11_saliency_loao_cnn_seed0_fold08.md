# Semantic Multi-task ATL Evaluation

- Run directory: `runs\k11_saliency_loao_cnn_seed0_fold08`
- Checkpoint: `runs\k11_saliency_loao_cnn_seed0_fold08\best.pt`
- Split: `test`
- Mode: `semantic_aux`
- Event model: `cnn`
- Test events: 41
- Test semantic-gold events: 10

## Event Metrics: All Test Events

- Threshold: 0.500
- Alarm recall: 1.0000
- Safe false alarm rate: 0.1000
- Balanced accuracy: 0.9500
- F1: 0.3333
- AUROC: 1.0000
- AUPRC: 1.0000
- Confusion TP/FP/TN/FN: 1/4/36/0

## Event Metrics: Semantic-Gold Test Subset

- Threshold: 0.500
- Alarm recall: 1.0000
- Safe false alarm rate: 0.2222
- Balanced accuracy: 0.8889
- F1: 0.5000
- AUROC: 1.0000
- AUPRC: 1.0000
- Confusion TP/FP/TN/FN: 1/2/7/0

## Beam-Level Semantic Auxiliary Head

- Semantic gold keyframes evaluated: 50
- Accuracy: 0.8719
- Macro F1: 0.5889
- Mean IoU: 0.5137

## Boundary

- This is event-level ATL classification with optional beam-level auxiliary supervision.
- Beam semantic metrics are single-line LiDAR profile labels, not 3D instance segmentation.
- The semantic-gold subset covers only confirmed keyframes, so all-event and semantic-subset metrics are reported separately.

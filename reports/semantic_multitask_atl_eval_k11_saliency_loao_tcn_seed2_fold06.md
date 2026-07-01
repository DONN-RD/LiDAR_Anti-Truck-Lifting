# Semantic Multi-task ATL Evaluation

- Run directory: `runs\k11_saliency_loao_tcn_seed2_fold06`
- Checkpoint: `runs\k11_saliency_loao_tcn_seed2_fold06\best.pt`
- Split: `test`
- Mode: `semantic_aux`
- Event model: `tcn`
- Test events: 41
- Test semantic-gold events: 12

## Event Metrics: All Test Events

- Threshold: 0.500
- Alarm recall: 1.0000
- Safe false alarm rate: 0.0500
- Balanced accuracy: 0.9750
- F1: 0.5000
- AUROC: 0.9500
- AUPRC: 0.3333
- Confusion TP/FP/TN/FN: 1/2/38/0

## Event Metrics: Semantic-Gold Test Subset

- Threshold: 0.500
- Alarm recall: 1.0000
- Safe false alarm rate: 0.1818
- Balanced accuracy: 0.9091
- F1: 0.5000
- AUROC: 0.8182
- AUPRC: 0.3333
- Confusion TP/FP/TN/FN: 1/2/9/0

## Beam-Level Semantic Auxiliary Head

- Semantic gold keyframes evaluated: 60
- Accuracy: 0.9012
- Macro F1: 0.6043
- Mean IoU: 0.5427

## Boundary

- This is event-level ATL classification with optional beam-level auxiliary supervision.
- Beam semantic metrics are single-line LiDAR profile labels, not 3D instance segmentation.
- The semantic-gold subset covers only confirmed keyframes, so all-event and semantic-subset metrics are reported separately.

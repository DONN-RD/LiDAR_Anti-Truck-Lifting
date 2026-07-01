# Semantic Multi-task ATL Evaluation

- Run directory: `runs\k11_saliency_loao_tcn_seed2_fold04`
- Checkpoint: `runs\k11_saliency_loao_tcn_seed2_fold04\best.pt`
- Split: `test`
- Mode: `semantic_aux`
- Event model: `tcn`
- Test events: 41
- Test semantic-gold events: 14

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
- Safe false alarm rate: 0.0769
- Balanced accuracy: 0.9615
- F1: 0.6667
- AUROC: 1.0000
- AUPRC: 1.0000
- Confusion TP/FP/TN/FN: 1/1/12/0

## Beam-Level Semantic Auxiliary Head

- Semantic gold keyframes evaluated: 70
- Accuracy: 0.9188
- Macro F1: 0.6343
- Mean IoU: 0.5718

## Boundary

- This is event-level ATL classification with optional beam-level auxiliary supervision.
- Beam semantic metrics are single-line LiDAR profile labels, not 3D instance segmentation.
- The semantic-gold subset covers only confirmed keyframes, so all-event and semantic-subset metrics are reported separately.

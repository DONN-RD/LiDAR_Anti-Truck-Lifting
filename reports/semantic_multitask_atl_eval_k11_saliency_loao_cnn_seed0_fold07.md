# Semantic Multi-task ATL Evaluation

- Run directory: `runs\k11_saliency_loao_cnn_seed0_fold07`
- Checkpoint: `runs\k11_saliency_loao_cnn_seed0_fold07\best.pt`
- Split: `test`
- Mode: `semantic_aux`
- Event model: `cnn`
- Test events: 41
- Test semantic-gold events: 10

## Event Metrics: All Test Events

- Threshold: 0.500
- Alarm recall: 1.0000
- Safe false alarm rate: 0.0250
- Balanced accuracy: 0.9875
- F1: 0.6667
- AUROC: 1.0000
- AUPRC: 1.0000
- Confusion TP/FP/TN/FN: 1/1/39/0

## Event Metrics: Semantic-Gold Test Subset

- Threshold: 0.500
- Alarm recall: 1.0000
- Safe false alarm rate: 0.1111
- Balanced accuracy: 0.9444
- F1: 0.6667
- AUROC: 1.0000
- AUPRC: 1.0000
- Confusion TP/FP/TN/FN: 1/1/8/0

## Beam-Level Semantic Auxiliary Head

- Semantic gold keyframes evaluated: 50
- Accuracy: 0.8841
- Macro F1: 0.5844
- Mean IoU: 0.5157

## Boundary

- This is event-level ATL classification with optional beam-level auxiliary supervision.
- Beam semantic metrics are single-line LiDAR profile labels, not 3D instance segmentation.
- The semantic-gold subset covers only confirmed keyframes, so all-event and semantic-subset metrics are reported separately.

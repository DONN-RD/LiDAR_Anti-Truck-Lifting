# Semantic Multi-task ATL Evaluation

- Run directory: `runs\k12_keyframe_ablation_uniform_k5_tcn_seed0_fold00`
- Checkpoint: `runs\k12_keyframe_ablation_uniform_k5_tcn_seed0_fold00\best.pt`
- Split: `test`
- Mode: `semantic_aux`
- Event model: `tcn`
- Expected keyframes: 5
- Test events: 41
- Test semantic-gold events: 11

## Event Metrics: All Test Events

- Threshold: 0.500
- Alarm recall: 0.0000
- Safe false alarm rate: 0.0500
- Balanced accuracy: 0.4750
- F1: 0.0000
- AUROC: 0.9250
- AUPRC: 0.2500
- Confusion TP/FP/TN/FN: 0/2/38/1

## Event Metrics: Semantic-Gold Test Subset

- Threshold: 0.500
- Alarm recall: 0.0000
- Safe false alarm rate: 0.1000
- Balanced accuracy: 0.4500
- F1: 0.0000
- AUROC: 0.9000
- AUPRC: 0.5000
- Confusion TP/FP/TN/FN: 0/1/9/1

## Beam-Level Semantic Auxiliary Head

- Semantic gold keyframes evaluated: 55
- Accuracy: 0.8430
- Macro F1: 0.5935
- Mean IoU: 0.5053

## Boundary

- This is event-level ATL classification with optional beam-level auxiliary supervision.
- Beam semantic metrics are single-line LiDAR profile labels, not 3D instance segmentation.
- The semantic-gold subset covers only confirmed keyframes, so all-event and semantic-subset metrics are reported separately.

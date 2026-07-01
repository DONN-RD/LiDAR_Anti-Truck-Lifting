# Semantic Multi-task ATL Evaluation

- Run directory: `runs\k12_keyframe_ablation_fixed_k5_tcn_seed0_fold01`
- Checkpoint: `runs\k12_keyframe_ablation_fixed_k5_tcn_seed0_fold01\best.pt`
- Split: `test`
- Mode: `semantic_aux`
- Event model: `tcn`
- Expected keyframes: 5
- Test events: 41
- Test semantic-gold events: 11

## Event Metrics: All Test Events

- Threshold: 0.500
- Alarm recall: 1.0000
- Safe false alarm rate: 0.1500
- Balanced accuracy: 0.9250
- F1: 0.2500
- AUROC: 0.8750
- AUPRC: 0.1667
- Confusion TP/FP/TN/FN: 1/6/34/0

## Event Metrics: Semantic-Gold Test Subset

- Threshold: 0.500
- Alarm recall: 1.0000
- Safe false alarm rate: 0.1000
- Balanced accuracy: 0.9500
- F1: 0.6667
- AUROC: 0.9000
- AUPRC: 0.5000
- Confusion TP/FP/TN/FN: 1/1/9/0

## Beam-Level Semantic Auxiliary Head

- Semantic gold keyframes evaluated: 55
- Accuracy: 0.9404
- Macro F1: 0.6985
- Mean IoU: 0.6381

## Boundary

- This is event-level ATL classification with optional beam-level auxiliary supervision.
- Beam semantic metrics are single-line LiDAR profile labels, not 3D instance segmentation.
- The semantic-gold subset covers only confirmed keyframes, so all-event and semantic-subset metrics are reported separately.

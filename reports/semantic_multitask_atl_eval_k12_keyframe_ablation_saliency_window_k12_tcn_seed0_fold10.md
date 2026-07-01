# Semantic Multi-task ATL Evaluation

- Run directory: `runs\k12_keyframe_ablation_saliency_window_k12_tcn_seed0_fold10`
- Checkpoint: `runs\k12_keyframe_ablation_saliency_window_k12_tcn_seed0_fold10\best.pt`
- Split: `test`
- Mode: `semantic_aux`
- Event model: `tcn`
- Expected keyframes: 12
- Test events: 41
- Test semantic-gold events: 12

## Event Metrics: All Test Events

- Threshold: 0.500
- Alarm recall: 1.0000
- Safe false alarm rate: 0.0750
- Balanced accuracy: 0.9625
- F1: 0.4000
- AUROC: 0.9500
- AUPRC: 0.3333
- Confusion TP/FP/TN/FN: 1/3/37/0

## Event Metrics: Semantic-Gold Test Subset

- Threshold: 0.500
- Alarm recall: 1.0000
- Safe false alarm rate: 0.1818
- Balanced accuracy: 0.9091
- F1: 0.5000
- AUROC: 0.9091
- AUPRC: 0.5000
- Confusion TP/FP/TN/FN: 1/2/9/0

## Beam-Level Semantic Auxiliary Head

- Semantic gold keyframes evaluated: 60
- Accuracy: 0.9002
- Macro F1: 0.5920
- Mean IoU: 0.5290

## Boundary

- This is event-level ATL classification with optional beam-level auxiliary supervision.
- Beam semantic metrics are single-line LiDAR profile labels, not 3D instance segmentation.
- The semantic-gold subset covers only confirmed keyframes, so all-event and semantic-subset metrics are reported separately.

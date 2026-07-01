# Semantic Multi-task ATL Evaluation

- Run directory: `runs\k12_keyframe_ablation_saliency_window_k12_tcn_seed0_fold05`
- Checkpoint: `runs\k12_keyframe_ablation_saliency_window_k12_tcn_seed0_fold05\best.pt`
- Split: `test`
- Mode: `semantic_aux`
- Event model: `tcn`
- Expected keyframes: 12
- Test events: 41
- Test semantic-gold events: 12

## Event Metrics: All Test Events

- Threshold: 0.500
- Alarm recall: 0.0000
- Safe false alarm rate: 0.0000
- Balanced accuracy: 0.5000
- F1: 0.0000
- AUROC: 1.0000
- AUPRC: 1.0000
- Confusion TP/FP/TN/FN: 0/0/40/1

## Event Metrics: Semantic-Gold Test Subset

- Threshold: 0.500
- Alarm recall: 0.0000
- Safe false alarm rate: 0.0000
- Balanced accuracy: 0.5000
- F1: 0.0000
- AUROC: 1.0000
- AUPRC: 1.0000
- Confusion TP/FP/TN/FN: 0/0/11/1

## Beam-Level Semantic Auxiliary Head

- Semantic gold keyframes evaluated: 60
- Accuracy: 0.9037
- Macro F1: 0.5803
- Mean IoU: 0.5187

## Boundary

- This is event-level ATL classification with optional beam-level auxiliary supervision.
- Beam semantic metrics are single-line LiDAR profile labels, not 3D instance segmentation.
- The semantic-gold subset covers only confirmed keyframes, so all-event and semantic-subset metrics are reported separately.

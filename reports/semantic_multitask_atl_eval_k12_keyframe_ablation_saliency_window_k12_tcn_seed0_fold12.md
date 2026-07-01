# Semantic Multi-task ATL Evaluation

- Run directory: `runs\k12_keyframe_ablation_saliency_window_k12_tcn_seed0_fold12`
- Checkpoint: `runs\k12_keyframe_ablation_saliency_window_k12_tcn_seed0_fold12\best.pt`
- Split: `test`
- Mode: `semantic_aux`
- Event model: `tcn`
- Expected keyframes: 12
- Test events: 41
- Test semantic-gold events: 10

## Event Metrics: All Test Events

- Threshold: 0.500
- Alarm recall: 1.0000
- Safe false alarm rate: 0.0000
- Balanced accuracy: 1.0000
- F1: 1.0000
- AUROC: 1.0000
- AUPRC: 1.0000
- Confusion TP/FP/TN/FN: 1/0/40/0

## Event Metrics: Semantic-Gold Test Subset

- Threshold: 0.500
- Alarm recall: 1.0000
- Safe false alarm rate: 0.0000
- Balanced accuracy: 1.0000
- F1: 1.0000
- AUROC: 1.0000
- AUPRC: 1.0000
- Confusion TP/FP/TN/FN: 1/0/9/0

## Beam-Level Semantic Auxiliary Head

- Semantic gold keyframes evaluated: 50
- Accuracy: 0.8098
- Macro F1: 0.5310
- Mean IoU: 0.4461

## Boundary

- This is event-level ATL classification with optional beam-level auxiliary supervision.
- Beam semantic metrics are single-line LiDAR profile labels, not 3D instance segmentation.
- The semantic-gold subset covers only confirmed keyframes, so all-event and semantic-subset metrics are reported separately.

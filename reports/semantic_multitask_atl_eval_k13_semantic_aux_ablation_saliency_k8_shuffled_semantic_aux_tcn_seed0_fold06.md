# Semantic Multi-task ATL Evaluation

- Run directory: `runs\k13_semantic_aux_ablation_saliency_k8_shuffled_semantic_aux_tcn_seed0_fold06`
- Checkpoint: `runs\k13_semantic_aux_ablation_saliency_k8_shuffled_semantic_aux_tcn_seed0_fold06\best.pt`
- Split: `test`
- Mode: `semantic_aux`
- Event model: `tcn`
- Expected keyframes: 8
- Test events: 41
- Test semantic-gold events: 17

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
- Safe false alarm rate: 0.0000
- Balanced accuracy: 1.0000
- F1: 1.0000
- AUROC: 1.0000
- AUPRC: 1.0000
- Confusion TP/FP/TN/FN: 1/0/16/0

## Beam-Level Semantic Auxiliary Head

- Semantic gold keyframes evaluated: 85
- Accuracy: 0.8680
- Macro F1: 0.5546
- Mean IoU: 0.4862

## Boundary

- This is event-level ATL classification with optional beam-level auxiliary supervision.
- Beam semantic metrics are single-line LiDAR profile labels, not 3D instance segmentation.
- The semantic-gold subset covers only confirmed keyframes, so all-event and semantic-subset metrics are reported separately.

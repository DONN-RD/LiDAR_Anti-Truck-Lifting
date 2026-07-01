# Semantic Multi-task ATL Evaluation

- Run directory: `runs\k13_semantic_aux_ablation_saliency_k8_human_semantic_aux_tcn_seed0_fold09`
- Checkpoint: `runs\k13_semantic_aux_ablation_saliency_k8_human_semantic_aux_tcn_seed0_fold09\best.pt`
- Split: `test`
- Mode: `semantic_aux`
- Event model: `tcn`
- Expected keyframes: 8
- Test events: 41
- Test semantic-gold events: 16

## Event Metrics: All Test Events

- Threshold: 0.500
- Alarm recall: 1.0000
- Safe false alarm rate: 0.0750
- Balanced accuracy: 0.9625
- F1: 0.4000
- AUROC: 0.9250
- AUPRC: 0.2500
- Confusion TP/FP/TN/FN: 1/3/37/0

## Event Metrics: Semantic-Gold Test Subset

- Threshold: 0.500
- Alarm recall: 1.0000
- Safe false alarm rate: 0.1333
- Balanced accuracy: 0.9333
- F1: 0.5000
- AUROC: 0.8667
- AUPRC: 0.3333
- Confusion TP/FP/TN/FN: 1/2/13/0

## Beam-Level Semantic Auxiliary Head

- Semantic gold keyframes evaluated: 80
- Accuracy: 0.8576
- Macro F1: 0.5848
- Mean IoU: 0.5011

## Boundary

- This is event-level ATL classification with optional beam-level auxiliary supervision.
- Beam semantic metrics are single-line LiDAR profile labels, not 3D instance segmentation.
- The semantic-gold subset covers only confirmed keyframes, so all-event and semantic-subset metrics are reported separately.

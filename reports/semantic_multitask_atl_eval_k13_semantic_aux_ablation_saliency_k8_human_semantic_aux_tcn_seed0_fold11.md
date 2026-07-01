# Semantic Multi-task ATL Evaluation

- Run directory: `runs\k13_semantic_aux_ablation_saliency_k8_human_semantic_aux_tcn_seed0_fold11`
- Checkpoint: `runs\k13_semantic_aux_ablation_saliency_k8_human_semantic_aux_tcn_seed0_fold11\best.pt`
- Split: `test`
- Mode: `semantic_aux`
- Event model: `tcn`
- Expected keyframes: 8
- Test events: 41
- Test semantic-gold events: 8

## Event Metrics: All Test Events

- Threshold: 0.500
- Alarm recall: 0.0000
- Safe false alarm rate: 0.0000
- Balanced accuracy: 0.5000
- F1: 0.0000
- AUROC: 0.9500
- AUPRC: 0.3333
- Confusion TP/FP/TN/FN: 0/0/40/1

## Event Metrics: Semantic-Gold Test Subset

- Threshold: 0.500
- Alarm recall: 0.0000
- Safe false alarm rate: 0.0000
- Balanced accuracy: 0.5000
- F1: 0.0000
- AUROC: 1.0000
- AUPRC: 1.0000
- Confusion TP/FP/TN/FN: 0/0/7/1

## Beam-Level Semantic Auxiliary Head

- Semantic gold keyframes evaluated: 40
- Accuracy: 0.8370
- Macro F1: 0.5703
- Mean IoU: 0.4876

## Boundary

- This is event-level ATL classification with optional beam-level auxiliary supervision.
- Beam semantic metrics are single-line LiDAR profile labels, not 3D instance segmentation.
- The semantic-gold subset covers only confirmed keyframes, so all-event and semantic-subset metrics are reported separately.

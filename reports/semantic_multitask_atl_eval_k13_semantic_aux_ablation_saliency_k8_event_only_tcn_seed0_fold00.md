# Semantic Multi-task ATL Evaluation

- Run directory: `runs\k13_semantic_aux_ablation_saliency_k8_event_only_tcn_seed0_fold00`
- Checkpoint: `runs\k13_semantic_aux_ablation_saliency_k8_event_only_tcn_seed0_fold00\best.pt`
- Split: `test`
- Mode: `event_only`
- Event model: `tcn`
- Expected keyframes: 8
- Test events: 41
- Test semantic-gold events: 11

## Event Metrics: All Test Events

- Threshold: 0.500
- Alarm recall: 1.0000
- Safe false alarm rate: 0.1750
- Balanced accuracy: 0.9125
- F1: 0.2222
- AUROC: 0.9250
- AUPRC: 0.2500
- Confusion TP/FP/TN/FN: 1/7/33/0

## Event Metrics: Semantic-Gold Test Subset

- Threshold: 0.500
- Alarm recall: 1.0000
- Safe false alarm rate: 0.4000
- Balanced accuracy: 0.8000
- F1: 0.3333
- AUROC: 0.8000
- AUPRC: 0.3333
- Confusion TP/FP/TN/FN: 1/4/6/0

## Beam-Level Semantic Auxiliary Head

- Semantic gold keyframes evaluated: 0
- Accuracy: 
- Macro F1: 
- Mean IoU: 

## Boundary

- This is event-level ATL classification with optional beam-level auxiliary supervision.
- Beam semantic metrics are single-line LiDAR profile labels, not 3D instance segmentation.
- The semantic-gold subset covers only confirmed keyframes, so all-event and semantic-subset metrics are reported separately.

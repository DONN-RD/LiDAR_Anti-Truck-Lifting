# Semantic Multi-task ATL Evaluation

- Run directory: `runs\semantic_multitask_atl_event_only_smoke`
- Checkpoint: `runs\semantic_multitask_atl_event_only_smoke\best.pt`
- Split: `test`
- Mode: `event_only`
- Event model: `cnn`
- Test events: 43
- Test semantic-gold events: 11

## Event Metrics: All Test Events

- Threshold: 0.500
- Alarm recall: 0.6667
- Safe false alarm rate: 0.4500
- Balanced accuracy: 0.6083
- F1: 0.1739
- AUROC: 0.6500
- AUPRC: 0.1357
- Confusion TP/FP/TN/FN: 2/18/22/1

## Event Metrics: Semantic-Gold Test Subset

- Threshold: 0.500
- Alarm recall: 0.6667
- Safe false alarm rate: 0.6250
- Balanced accuracy: 0.5208
- F1: 0.4000
- AUROC: 0.4583
- AUPRC: 0.3175
- Confusion TP/FP/TN/FN: 2/5/3/1

## Beam-Level Semantic Auxiliary Head

- Semantic gold keyframes evaluated: 0
- Accuracy: 
- Macro F1: 
- Mean IoU: 

## Boundary

- This is event-level ATL classification with optional beam-level auxiliary supervision.
- Beam semantic metrics are single-line LiDAR profile labels, not 3D instance segmentation.
- The semantic-gold subset covers only confirmed keyframes, so all-event and semantic-subset metrics are reported separately.

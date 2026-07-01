# Semantic Multi-task ATL Evaluation

- Run directory: `runs\semantic_multitask_atl_event_only_seed2`
- Checkpoint: `runs\semantic_multitask_atl_event_only_seed2\best.pt`
- Split: `test`
- Mode: `event_only`
- Event model: `cnn`
- Test events: 43
- Test semantic-gold events: 16

## Event Metrics: All Test Events

- Threshold: 0.500
- Alarm recall: 1.0000
- Safe false alarm rate: 0.0500
- Balanced accuracy: 0.9750
- F1: 0.7500
- AUROC: 0.9917
- AUPRC: 0.9167
- Confusion TP/FP/TN/FN: 3/2/38/0

## Event Metrics: Semantic-Gold Test Subset

- Threshold: 0.500
- Alarm recall: 1.0000
- Safe false alarm rate: 0.1538
- Balanced accuracy: 0.9231
- F1: 0.7500
- AUROC: 0.9744
- AUPRC: 0.9167
- Confusion TP/FP/TN/FN: 3/2/11/0

## Beam-Level Semantic Auxiliary Head

- Semantic gold keyframes evaluated: 0
- Accuracy: 
- Macro F1: 
- Mean IoU: 

## Boundary

- This is event-level ATL classification with optional beam-level auxiliary supervision.
- Beam semantic metrics are single-line LiDAR profile labels, not 3D instance segmentation.
- The semantic-gold subset covers only confirmed keyframes, so all-event and semantic-subset metrics are reported separately.

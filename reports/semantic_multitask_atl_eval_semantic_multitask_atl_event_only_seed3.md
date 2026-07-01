# Semantic Multi-task ATL Evaluation

- Run directory: `runs\semantic_multitask_atl_event_only_seed3`
- Checkpoint: `runs\semantic_multitask_atl_event_only_seed3\best.pt`
- Split: `test`
- Mode: `event_only`
- Event model: `cnn`
- Test events: 43
- Test semantic-gold events: 16

## Event Metrics: All Test Events

- Threshold: 0.500
- Alarm recall: 1.0000
- Safe false alarm rate: 0.0250
- Balanced accuracy: 0.9875
- F1: 0.8571
- AUROC: 1.0000
- AUPRC: 1.0000
- Confusion TP/FP/TN/FN: 3/1/39/0

## Event Metrics: Semantic-Gold Test Subset

- Threshold: 0.500
- Alarm recall: 1.0000
- Safe false alarm rate: 0.0769
- Balanced accuracy: 0.9615
- F1: 0.8571
- AUROC: 1.0000
- AUPRC: 1.0000
- Confusion TP/FP/TN/FN: 3/1/12/0

## Beam-Level Semantic Auxiliary Head

- Semantic gold keyframes evaluated: 0
- Accuracy: 
- Macro F1: 
- Mean IoU: 

## Boundary

- This is event-level ATL classification with optional beam-level auxiliary supervision.
- Beam semantic metrics are single-line LiDAR profile labels, not 3D instance segmentation.
- The semantic-gold subset covers only confirmed keyframes, so all-event and semantic-subset metrics are reported separately.

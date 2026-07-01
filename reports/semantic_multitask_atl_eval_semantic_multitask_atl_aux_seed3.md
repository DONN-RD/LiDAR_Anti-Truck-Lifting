# Semantic Multi-task ATL Evaluation

- Run directory: `runs\semantic_multitask_atl_aux_seed3`
- Checkpoint: `runs\semantic_multitask_atl_aux_seed3\best.pt`
- Split: `test`
- Mode: `semantic_aux`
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

- Semantic gold keyframes evaluated: 80
- Accuracy: 0.7778
- Macro F1: 0.4705
- Mean IoU: 0.3877

## Boundary

- This is event-level ATL classification with optional beam-level auxiliary supervision.
- Beam semantic metrics are single-line LiDAR profile labels, not 3D instance segmentation.
- The semantic-gold subset covers only confirmed keyframes, so all-event and semantic-subset metrics are reported separately.

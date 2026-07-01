# Semantic Multi-task ATL Evaluation

- Run directory: `runs\semantic_multitask_atl_aux_p0_diag_transformer`
- Checkpoint: `runs\semantic_multitask_atl_aux_p0_diag_transformer\best.pt`
- Split: `test`
- Mode: `semantic_aux`
- Event model: `transformer`
- Test events: 41
- Test semantic-gold events: 11

## Event Metrics: All Test Events

- Threshold: 0.500
- Alarm recall: 0.0000
- Safe false alarm rate: 0.0250
- Balanced accuracy: 0.4875
- F1: 0.0000
- AUROC: 0.9750
- AUPRC: 0.5000
- Confusion TP/FP/TN/FN: 0/1/39/1

## Event Metrics: Semantic-Gold Test Subset

- Threshold: 0.500
- Alarm recall: 0.0000
- Safe false alarm rate: 0.0000
- Balanced accuracy: 0.5000
- F1: 0.0000
- AUROC: 1.0000
- AUPRC: 1.0000
- Confusion TP/FP/TN/FN: 0/0/10/1

## Beam-Level Semantic Auxiliary Head

- Semantic gold keyframes evaluated: 55
- Accuracy: 0.6794
- Macro F1: 0.3760
- Mean IoU: 0.2866

## Boundary

- This is event-level ATL classification with optional beam-level auxiliary supervision.
- Beam semantic metrics are single-line LiDAR profile labels, not 3D instance segmentation.
- The semantic-gold subset covers only confirmed keyframes, so all-event and semantic-subset metrics are reported separately.

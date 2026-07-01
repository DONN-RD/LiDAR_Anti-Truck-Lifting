# Semantic Multi-task ATL Evaluation

- Run directory: `runs\semantic_multitask_atl_aux_p0_saliency_transformer`
- Checkpoint: `runs\semantic_multitask_atl_aux_p0_saliency_transformer\best.pt`
- Split: `test`
- Mode: `semantic_aux`
- Event model: `transformer`
- Test events: 41
- Test semantic-gold events: 11

## Event Metrics: All Test Events

- Threshold: 0.500
- Alarm recall: 0.0000
- Safe false alarm rate: 0.0500
- Balanced accuracy: 0.4750
- F1: 0.0000
- AUROC: 0.8500
- AUPRC: 0.1429
- Confusion TP/FP/TN/FN: 0/2/38/1

## Event Metrics: Semantic-Gold Test Subset

- Threshold: 0.500
- Alarm recall: 0.0000
- Safe false alarm rate: 0.1000
- Balanced accuracy: 0.4500
- F1: 0.0000
- AUROC: 0.8000
- AUPRC: 0.3333
- Confusion TP/FP/TN/FN: 0/1/9/1

## Beam-Level Semantic Auxiliary Head

- Semantic gold keyframes evaluated: 55
- Accuracy: 0.7612
- Macro F1: 0.4385
- Mean IoU: 0.3652

## Boundary

- This is event-level ATL classification with optional beam-level auxiliary supervision.
- Beam semantic metrics are single-line LiDAR profile labels, not 3D instance segmentation.
- The semantic-gold subset covers only confirmed keyframes, so all-event and semantic-subset metrics are reported separately.

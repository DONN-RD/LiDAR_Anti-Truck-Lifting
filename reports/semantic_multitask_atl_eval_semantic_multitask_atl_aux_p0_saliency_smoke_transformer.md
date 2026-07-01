# Semantic Multi-task ATL Evaluation

- Run directory: `runs\semantic_multitask_atl_aux_p0_saliency_smoke_transformer`
- Checkpoint: `runs\semantic_multitask_atl_aux_p0_saliency_smoke_transformer\best.pt`
- Split: `test`
- Mode: `semantic_aux`
- Event model: `transformer`
- Test events: 41
- Test semantic-gold events: 11

## Event Metrics: All Test Events

- Threshold: 0.500
- Alarm recall: 1.0000
- Safe false alarm rate: 1.0000
- Balanced accuracy: 0.5000
- F1: 0.0476
- AUROC: 0.7500
- AUPRC: 0.0909
- Confusion TP/FP/TN/FN: 1/40/0/0

## Event Metrics: Semantic-Gold Test Subset

- Threshold: 0.500
- Alarm recall: 1.0000
- Safe false alarm rate: 1.0000
- Balanced accuracy: 0.5000
- F1: 0.1667
- AUROC: 0.6000
- AUPRC: 0.2000
- Confusion TP/FP/TN/FN: 1/10/0/0

## Beam-Level Semantic Auxiliary Head

- Semantic gold keyframes evaluated: 55
- Accuracy: 0.5092
- Macro F1: 0.1868
- Mean IoU: 0.1387

## Boundary

- This is event-level ATL classification with optional beam-level auxiliary supervision.
- Beam semantic metrics are single-line LiDAR profile labels, not 3D instance segmentation.
- The semantic-gold subset covers only confirmed keyframes, so all-event and semantic-subset metrics are reported separately.

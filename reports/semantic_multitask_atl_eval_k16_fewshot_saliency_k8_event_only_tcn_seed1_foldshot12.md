# Semantic Multi-task ATL Evaluation

- Run directory: `runs\k16_fewshot_saliency_k8_event_only_tcn_seed1_foldshot12`
- Checkpoint: `runs\k16_fewshot_saliency_k8_event_only_tcn_seed1_foldshot12\best.pt`
- Split: `test`
- Mode: `event_only`
- Event model: `tcn`
- Expected keyframes: 8
- Test events: 41
- Test semantic-gold events: 10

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
- Confusion TP/FP/TN/FN: 0/0/9/1

## Beam-Level Semantic Auxiliary Head

- Semantic gold keyframes evaluated: 0
- Accuracy: 
- Macro F1: 
- Mean IoU: 

## Boundary

- This is event-level ATL classification with optional beam-level auxiliary supervision.
- Beam semantic metrics are single-line LiDAR profile labels, not 3D instance segmentation.
- The semantic-gold subset covers only confirmed keyframes, so all-event and semantic-subset metrics are reported separately.

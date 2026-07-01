# Semantic Multi-task ATL Evaluation

- Run directory: `runs\k16_fewshot_saliency_k8_event_only_tcn_seed2_foldshot07`
- Checkpoint: `runs\k16_fewshot_saliency_k8_event_only_tcn_seed2_foldshot07\best.pt`
- Split: `test`
- Mode: `event_only`
- Event model: `tcn`
- Expected keyframes: 8
- Test events: 45
- Test semantic-gold events: 11

## Event Metrics: All Test Events

- Threshold: 0.500
- Alarm recall: 0.8000
- Safe false alarm rate: 0.0000
- Balanced accuracy: 0.9000
- F1: 0.8889
- AUROC: 0.9950
- AUPRC: 0.9667
- Confusion TP/FP/TN/FN: 4/0/40/1

## Event Metrics: Semantic-Gold Test Subset

- Threshold: 0.500
- Alarm recall: 0.8000
- Safe false alarm rate: 0.0000
- Balanced accuracy: 0.9000
- F1: 0.8889
- AUROC: 1.0000
- AUPRC: 1.0000
- Confusion TP/FP/TN/FN: 4/0/6/1

## Beam-Level Semantic Auxiliary Head

- Semantic gold keyframes evaluated: 0
- Accuracy: 
- Macro F1: 
- Mean IoU: 

## Boundary

- This is event-level ATL classification with optional beam-level auxiliary supervision.
- Beam semantic metrics are single-line LiDAR profile labels, not 3D instance segmentation.
- The semantic-gold subset covers only confirmed keyframes, so all-event and semantic-subset metrics are reported separately.

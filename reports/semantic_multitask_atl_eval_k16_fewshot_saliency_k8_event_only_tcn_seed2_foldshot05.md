# Semantic Multi-task ATL Evaluation

- Run directory: `runs\k16_fewshot_saliency_k8_event_only_tcn_seed2_foldshot05`
- Checkpoint: `runs\k16_fewshot_saliency_k8_event_only_tcn_seed2_foldshot05\best.pt`
- Split: `test`
- Mode: `event_only`
- Event model: `tcn`
- Expected keyframes: 8
- Test events: 47
- Test semantic-gold events: 16

## Event Metrics: All Test Events

- Threshold: 0.500
- Alarm recall: 0.8571
- Safe false alarm rate: 0.0500
- Balanced accuracy: 0.9036
- F1: 0.8000
- AUROC: 0.9750
- AUPRC: 0.8632
- Confusion TP/FP/TN/FN: 6/2/38/1

## Event Metrics: Semantic-Gold Test Subset

- Threshold: 0.500
- Alarm recall: 0.8571
- Safe false alarm rate: 0.1111
- Balanced accuracy: 0.8730
- F1: 0.8571
- AUROC: 0.9365
- AUPRC: 0.9094
- Confusion TP/FP/TN/FN: 6/1/8/1

## Beam-Level Semantic Auxiliary Head

- Semantic gold keyframes evaluated: 0
- Accuracy: 
- Macro F1: 
- Mean IoU: 

## Boundary

- This is event-level ATL classification with optional beam-level auxiliary supervision.
- Beam semantic metrics are single-line LiDAR profile labels, not 3D instance segmentation.
- The semantic-gold subset covers only confirmed keyframes, so all-event and semantic-subset metrics are reported separately.

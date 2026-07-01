# Semantic Multi-task ATL Evaluation

- Run directory: `runs\k16_fewshot_saliency_k8_event_only_tcn_seed0_foldshot10`
- Checkpoint: `runs\k16_fewshot_saliency_k8_event_only_tcn_seed0_foldshot10\best.pt`
- Split: `test`
- Mode: `event_only`
- Event model: `tcn`
- Expected keyframes: 8
- Test events: 42
- Test semantic-gold events: 12

## Event Metrics: All Test Events

- Threshold: 0.500
- Alarm recall: 0.5000
- Safe false alarm rate: 0.0250
- Balanced accuracy: 0.7375
- F1: 0.5000
- AUROC: 0.9875
- AUPRC: 0.8333
- Confusion TP/FP/TN/FN: 1/1/39/1

## Event Metrics: Semantic-Gold Test Subset

- Threshold: 0.500
- Alarm recall: 0.5000
- Safe false alarm rate: 0.1000
- Balanced accuracy: 0.7000
- F1: 0.5000
- AUROC: 0.9500
- AUPRC: 0.8333
- Confusion TP/FP/TN/FN: 1/1/9/1

## Beam-Level Semantic Auxiliary Head

- Semantic gold keyframes evaluated: 0
- Accuracy: 
- Macro F1: 
- Mean IoU: 

## Boundary

- This is event-level ATL classification with optional beam-level auxiliary supervision.
- Beam semantic metrics are single-line LiDAR profile labels, not 3D instance segmentation.
- The semantic-gold subset covers only confirmed keyframes, so all-event and semantic-subset metrics are reported separately.

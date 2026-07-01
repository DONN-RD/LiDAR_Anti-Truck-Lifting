# Semantic Multi-task ATL Evaluation

- Run directory: `runs\k16_fewshot_saliency_k8_event_only_tcn_seed0_foldshot05`
- Checkpoint: `runs\k16_fewshot_saliency_k8_event_only_tcn_seed0_foldshot05\best.pt`
- Split: `test`
- Mode: `event_only`
- Event model: `tcn`
- Expected keyframes: 8
- Test events: 47
- Test semantic-gold events: 13

## Event Metrics: All Test Events

- Threshold: 0.500
- Alarm recall: 0.2857
- Safe false alarm rate: 0.0000
- Balanced accuracy: 0.6429
- F1: 0.4444
- AUROC: 0.9893
- AUPRC: 0.9379
- Confusion TP/FP/TN/FN: 2/0/40/5

## Event Metrics: Semantic-Gold Test Subset

- Threshold: 0.500
- Alarm recall: 0.2857
- Safe false alarm rate: 0.0000
- Balanced accuracy: 0.6429
- F1: 0.4444
- AUROC: 0.9286
- AUPRC: 0.9379
- Confusion TP/FP/TN/FN: 2/0/6/5

## Beam-Level Semantic Auxiliary Head

- Semantic gold keyframes evaluated: 0
- Accuracy: 
- Macro F1: 
- Mean IoU: 

## Boundary

- This is event-level ATL classification with optional beam-level auxiliary supervision.
- Beam semantic metrics are single-line LiDAR profile labels, not 3D instance segmentation.
- The semantic-gold subset covers only confirmed keyframes, so all-event and semantic-subset metrics are reported separately.

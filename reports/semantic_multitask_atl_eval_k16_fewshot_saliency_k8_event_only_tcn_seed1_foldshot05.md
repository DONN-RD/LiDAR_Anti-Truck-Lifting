# Semantic Multi-task ATL Evaluation

- Run directory: `runs\k16_fewshot_saliency_k8_event_only_tcn_seed1_foldshot05`
- Checkpoint: `runs\k16_fewshot_saliency_k8_event_only_tcn_seed1_foldshot05\best.pt`
- Split: `test`
- Mode: `event_only`
- Event model: `tcn`
- Expected keyframes: 8
- Test events: 47
- Test semantic-gold events: 19

## Event Metrics: All Test Events

- Threshold: 0.500
- Alarm recall: 0.8571
- Safe false alarm rate: 0.0250
- Balanced accuracy: 0.9161
- F1: 0.8571
- AUROC: 0.9714
- AUPRC: 0.9238
- Confusion TP/FP/TN/FN: 6/1/39/1

## Event Metrics: Semantic-Gold Test Subset

- Threshold: 0.500
- Alarm recall: 0.8571
- Safe false alarm rate: 0.0000
- Balanced accuracy: 0.9286
- F1: 0.9231
- AUROC: 0.9881
- AUPRC: 0.9821
- Confusion TP/FP/TN/FN: 6/0/12/1

## Beam-Level Semantic Auxiliary Head

- Semantic gold keyframes evaluated: 0
- Accuracy: 
- Macro F1: 
- Mean IoU: 

## Boundary

- This is event-level ATL classification with optional beam-level auxiliary supervision.
- Beam semantic metrics are single-line LiDAR profile labels, not 3D instance segmentation.
- The semantic-gold subset covers only confirmed keyframes, so all-event and semantic-subset metrics are reported separately.

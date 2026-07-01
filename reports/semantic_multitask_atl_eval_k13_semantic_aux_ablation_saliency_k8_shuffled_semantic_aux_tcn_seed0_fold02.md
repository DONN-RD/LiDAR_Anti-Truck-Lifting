# Semantic Multi-task ATL Evaluation

- Run directory: `runs\k13_semantic_aux_ablation_saliency_k8_shuffled_semantic_aux_tcn_seed0_fold02`
- Checkpoint: `runs\k13_semantic_aux_ablation_saliency_k8_shuffled_semantic_aux_tcn_seed0_fold02\best.pt`
- Split: `test`
- Mode: `semantic_aux`
- Event model: `tcn`
- Expected keyframes: 8
- Test events: 41
- Test semantic-gold events: 12

## Event Metrics: All Test Events

- Threshold: 0.500
- Alarm recall: 1.0000
- Safe false alarm rate: 0.0250
- Balanced accuracy: 0.9875
- F1: 0.6667
- AUROC: 0.9750
- AUPRC: 0.5000
- Confusion TP/FP/TN/FN: 1/1/39/0

## Event Metrics: Semantic-Gold Test Subset

- Threshold: 0.500
- Alarm recall: 1.0000
- Safe false alarm rate: 0.0000
- Balanced accuracy: 1.0000
- F1: 1.0000
- AUROC: 1.0000
- AUPRC: 1.0000
- Confusion TP/FP/TN/FN: 1/0/11/0

## Beam-Level Semantic Auxiliary Head

- Semantic gold keyframes evaluated: 60
- Accuracy: 0.8120
- Macro F1: 0.4842
- Mean IoU: 0.4128

## Boundary

- This is event-level ATL classification with optional beam-level auxiliary supervision.
- Beam semantic metrics are single-line LiDAR profile labels, not 3D instance segmentation.
- The semantic-gold subset covers only confirmed keyframes, so all-event and semantic-subset metrics are reported separately.

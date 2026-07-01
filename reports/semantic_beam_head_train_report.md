# Semantic Beam Head Training

- Run directory: `runs\semantic_beam_head_full`
- Model: `cnn`
- Device: `cuda`
- Position channel: True
- Train/val/test events: 38/13/12
- Train/val tasks: 190/65
- Best val macro F1: 0.6383

## Boundary

- Split is event-level, so keyframes from the same event do not cross train/val/test.
- This is beam-level single-line LiDAR semantic labeling, not 3D instance segmentation.
- This script trains only the semantic head, not ATL alarm/safe multi-task classification.

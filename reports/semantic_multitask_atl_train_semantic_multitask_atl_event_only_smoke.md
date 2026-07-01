# Semantic Multi-task ATL Training

- Run directory: `runs\semantic_multitask_atl_event_only_smoke`
- Mode: `event_only`
- Event model: `cnn`
- Device: `cuda`
- Train/val events: 19/43
- Train/val semantic-gold events: 10/11
- Best val loss: 0.526202

## Boundary

- Inputs are fixed keyframe tensors with shape 5 x 720.
- Event supervision uses alarm/safe labels from the event split.
- Semantic auxiliary loss is applied only where human-confirmed beam labels exist.
- This is a smoke protocol unless run with the full wrapper.

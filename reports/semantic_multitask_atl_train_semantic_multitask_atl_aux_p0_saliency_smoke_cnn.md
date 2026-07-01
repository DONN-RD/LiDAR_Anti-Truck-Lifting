# Semantic Multi-task ATL Training

- Run directory: `runs\semantic_multitask_atl_aux_p0_saliency_smoke_cnn`
- Mode: `semantic_aux`
- Event model: `cnn`
- Device: `cuda`
- Train/val events: 131/41
- Train/val semantic-gold events: 44/8
- Best val loss: 2.125154
- Event weight table: ``
- Weighted train events: 0

## Boundary

- Inputs are fixed keyframe tensors with shape 5 x 720.
- Event supervision uses alarm/safe labels from the event split.
- Semantic auxiliary loss is applied only where human-confirmed beam labels exist.
- This is a smoke protocol unless run with the full wrapper.

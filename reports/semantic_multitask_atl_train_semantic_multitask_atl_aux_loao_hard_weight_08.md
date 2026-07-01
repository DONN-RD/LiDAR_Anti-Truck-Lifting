# Semantic Multi-task ATL Training

- Run directory: `runs\semantic_multitask_atl_aux_loao_hard_weight_08`
- Mode: `semantic_aux`
- Event model: `cnn`
- Device: `cuda`
- Train/val events: 131/41
- Train/val semantic-gold events: 41/12
- Best val loss: 0.257913
- Event weight table: `processed\splits\semantic_hard_case_event_weights.csv`
- Weighted train events: 7

## Boundary

- Inputs are fixed keyframe tensors with shape 5 x 720.
- Event supervision uses alarm/safe labels from the event split.
- Semantic auxiliary loss is applied only where human-confirmed beam labels exist.
- This is a smoke protocol unless run with the full wrapper.

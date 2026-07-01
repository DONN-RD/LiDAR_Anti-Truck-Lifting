# Semantic Multi-task ATL Training

- Run directory: `runs\k12_keyframe_ablation_uniform_k5_tcn_seed0_fold01`
- Mode: `semantic_aux`
- Event model: `tcn`
- Device: `cuda`
- Train/val events: 130/42
- Train/val semantic-gold events: 42/10
- Best val loss: 0.690092
- Event weight table: ``
- Weighted train events: 0

## Boundary

- Inputs are fixed keyframe tensors with shape 5 x 720.
- Event supervision uses alarm/safe labels from the event split.
- Semantic auxiliary loss is applied only where human-confirmed beam labels exist.
- This is a smoke protocol unless run with the full wrapper.

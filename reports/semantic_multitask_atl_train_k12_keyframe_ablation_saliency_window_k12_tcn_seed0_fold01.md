# Semantic Multi-task ATL Training

- Run directory: `runs\k12_keyframe_ablation_saliency_window_k12_tcn_seed0_fold01`
- Mode: `semantic_aux`
- Event model: `tcn`
- Device: `cuda`
- Train/val events: 130/42
- Train/val semantic-gold events: 42/10
- Best val loss: 0.495439
- Event weight table: ``
- Weighted train events: 0

## Boundary

- Inputs are fixed keyframe tensors with shape 12 x 720.
- Event supervision uses alarm/safe labels from the event split.
- Semantic auxiliary loss is applied only where human-confirmed beam labels exist.
- This is a smoke protocol unless run with the full wrapper.

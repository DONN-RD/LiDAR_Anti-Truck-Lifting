# Semantic Multi-task ATL Training

- Run directory: `runs\k16_fewshot_saliency_k8_event_only_tcn_seed2_foldshot12`
- Mode: `event_only`
- Event model: `tcn`
- Device: `cuda`
- Train/val events: 132/40
- Train/val semantic-gold events: 41/10
- Best val loss: 0.004396
- Event weight table: ``
- Weighted train events: 0

## Boundary

- Inputs are fixed keyframe tensors with shape 8 x 720.
- Event supervision uses alarm/safe labels from the event split.
- Semantic auxiliary loss is applied only where human-confirmed beam labels exist.
- This is a smoke protocol unless run with the full wrapper.

# Semantic Multi-task ATL Training

- Run directory: `runs\k16_fewshot_saliency_k8_event_only_tcn_seed0_foldshot07`
- Mode: `event_only`
- Event model: `tcn`
- Device: `cuda`
- Train/val events: 127/41
- Train/val semantic-gold events: 32/14
- Best val loss: 0.003510
- Event weight table: ``
- Weighted train events: 0

## Boundary

- Inputs are fixed keyframe tensors with shape 8 x 720.
- Event supervision uses alarm/safe labels from the event split.
- Semantic auxiliary loss is applied only where human-confirmed beam labels exist.
- This is a smoke protocol unless run with the full wrapper.

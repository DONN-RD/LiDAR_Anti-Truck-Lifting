# Semantic Gold and Beam Head Phase Summary

Date: 2026-06-29

## Scope

This phase follows the human-confirmed semantic research route. It does not
change raw data and does not claim that Transformer is the main winner.

## K1: Semantic Gold Deep Audit

Command:

```cmd
conda run -n atl_lidar --no-capture-output python -u scripts\97_audit_semantic_gold_quality.py --gold labels\gold_label_tasks_human_confirmed.jsonl --pseudo labels\pseudo_labels.jsonl
```

Outputs:

- `reports\semantic_gold_quality_deep_audit.md`
- `reports\tables\table_semantic_gold_confusion.csv`
- `reports\tables\table_semantic_gold_metrics.csv`
- `reports\tables\table_semantic_gold_boundary.csv`

Key result:

- Matched beams: 226800
- Overall accuracy: 0.9859
- Macro F1: 0.9854
- Mean IoU: 0.9715
- Mean nearest boundary error: 0.002 beams

Interpretation:

- The heuristic pseudo labels are highly consistent with the human-confirmed semantic gold subset.
- Main residual errors are mostly `unknown` beams assigned to neighboring semantic classes.
- Metrics are beam-level single-line LiDAR profile semantics, not 3D point-cloud instance segmentation.

## K2: Semantic Beam Head Smoke

Command:

```cmd
cmd /c scripts\run_semantic_beam_head_smoke.cmd
```

Outputs:

- `runs\semantic_beam_head_smoke\best.pt`
- `runs\semantic_beam_head_smoke\metrics.csv`
- `runs\semantic_beam_head_smoke\test_task_metrics.csv`
- `reports\semantic_beam_head_train_report.md`
- `reports\semantic_beam_head_eval_report.md`
- `reports\tables\table_semantic_beam_head_metrics.csv`
- `reports\tables\table_semantic_beam_head_confusion.csv`

Smoke result:

- Model: CNN beam head with LiDAR value + normalized beam position channels
- Train/val/test events: 12/4/4
- Train/val/test split is event-level
- Best validation macro F1: 0.2130
- Test accuracy: 0.4635
- Test macro F1: 0.1796
- Test mean IoU: 0.1310

Interpretation:

- The training/evaluation path is now working.
- The position channel is necessary; without it, the CNN collapsed to predicting the dominant semantic region.
- The smoke run is deliberately small and under-trained, so it should not be used as final semantic-head performance.
- Full semantic-head training is needed before making claims about learned beam-level segmentation quality.

## Manual Full Command

```cmd
cmd /c scripts\run_semantic_beam_head_full.cmd
```

Optional Transformer smoke, for architecture comparison only:

```cmd
cmd /c scripts\run_semantic_beam_head_transformer_smoke.cmd
```

## Next Research Step

Proceed to K3 only after reviewing the full semantic-head result:

```text
semantic-aware ATL multi-task learning
event alarm/safe classification + beam-level semantic supervision
```

Keep the paper claim bounded:

- CNN1D remains the strongest current event-level baseline.
- Semantic labels now provide human-confirmed interpretability and supervised semantic evidence.
- Transformer is a candidate architecture, not the presumed best model.

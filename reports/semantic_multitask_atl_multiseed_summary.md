# Semantic Multi-task ATL Multi-seed Summary

## Aggregated Policies

| policy | runs | recall mean | FAR mean | BA mean | AUPRC mean | semantic macro F1 mean |
| --- | --- | --- | --- | --- | --- | --- |
| event_only_default05 | 5 | 1.000000 | 0.020000 | 0.990000 | 0.983333 |  |
| semantic_aux_default05 | 5 | 1.000000 | 0.015000 | 0.992500 | 0.983333 | 0.507386 |
| semantic_confirm_event05_aux_margin | 5 | 0.866667 | 0.010000 | 0.928333 |  |  |

## Boundary

- This aggregation is only valid after all listed seed runs have completed.
- The semantic confirmation policy uses validation semantic-margin thresholds per seed.
- Treat missing rows as incomplete work, not negative model evidence.

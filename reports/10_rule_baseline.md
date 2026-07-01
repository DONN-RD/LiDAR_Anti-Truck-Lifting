# Rule Baseline

- Split: `<REPO_ROOT>\processed\splits\seed4_split.csv`
- Predictions: `<REPO_ROOT>\runs\baseline_rule\predictions.csv`
- Table: `<REPO_ROOT>\reports\tables\table_rule_baseline.csv`
- Threshold: `0.805538`

## Rule Signals

- start/detection state: event score is max frame rule score after thresholding.
- hoist height window: frames with decoded height 0..3000 mm receive full rule weight.
- gap c: max adjacent scan range discontinuity.
- side distance: left/right side range imbalance.
- side slope: central scan local slope.
- tank-container fallback: high discontinuity and side evidence contribute through the same score.

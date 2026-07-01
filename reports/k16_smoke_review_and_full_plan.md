# K16 Smoke Review and Full Plan

## Context

K15 full robustness and hard-negative stress testing is complete. It supports a cautious conclusion:

- `saliency_k8` remains the primary representation because K12/K14 recovered P0 with full LOAO.
- K15 exposes perturbation fragility and hard-negative safe cases; it does not support a robustness or field-certification claim.
- K13/K14-on-K13 indicate the current semantic auxiliary labels are useful for audit/interpretability, but not causal evidence for the saliency_k8 gain.

## K16 Implementation

Implemented K16 few-shot supplementary pipeline:

- `configs/k16_smoke.yaml`
- `configs/k16_full.yaml`
- `scripts/123_make_k16_fewshot_splits.py`
- `scripts/124_run_k16_fewshot.py`
- `scripts/125_eval_k16_fewshot.py`
- `scripts/run_k16_fewshot_smoke.cmd`
- `scripts/run_k16_fewshot_full.cmd`

K16 uses:

- keyframe index: `processed/ablation_indices/atl_keyframe_index_saliency_k8.csv`
- model: `tcn`
- mode: `event_only`
- full shots: `5,7,10,12`
- full seeds: `0,1,2`

## Smoke Result

Smoke command completed:

```cmd
cmd /c scripts\run_k16_fewshot_smoke.cmd
```

Smoke outputs:

- `reports/k16_fewshot_split_report.md`
- `reports/k16_fewshot_report_smoke.md`
- `reports/tables/table_k16_fewshot_summary_smoke.csv`
- `reports/tables/table_k16_fewshot_by_seed_smoke.csv`
- `reports/tables/table_k16_fewshot_alarm_by_alarm_smoke.csv`
- `reports/tables/table_k16_fewshot_threshold_curve_smoke.csv`
- `paper/figures/fig_k16_fewshot_recall_smoke.png`

Smoke is pipeline evidence only. With `epochs=1` and `max_steps=20`, the model detected all 7 test alarms but also flagged all 20 smoke test safe events, so the smoke metric is not a scientific result.

## Full Expected Outputs

After full execution, expected outputs are:

- `reports/k16_fewshot_report.md`
- `reports/tables/table_k16_fewshot_summary.csv`
- `reports/tables/table_k16_fewshot_by_seed.csv`
- `reports/tables/table_k16_fewshot_alarm_by_alarm.csv`
- `reports/tables/table_k16_fewshot_threshold_curve.csv`
- `paper/figures/fig_k16_fewshot_recall.png`

## Decision Use

K16 should answer whether saliency_k8 still gives useful event-level learning when alarm labels are scarce.

Interpretation rules:

- If recall rises with shots while false alarms fall, K16 can be used as supplementary scarce-label evidence.
- If recall is unstable or false alarms remain high, report K16 as a limitation/negative result.
- P0 evidence must be read from the by-seed table because P0 may be in train, val, or test depending on the few-shot split.
- K16 does not weaken the K15 caution: perturbation robustness remains unresolved.

## Next Manual Command

```cmd
cmd /c scripts\run_k16_fewshot_full.cmd
```

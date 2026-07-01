# K16 Full Review and K17 Smoke Plan

## K16 Full Artifact Check

User completed:

```cmd
cmd /c scripts\run_k16_fewshot_full.cmd
```

Verified K16 full outputs:

- `reports/k16_fewshot_report.md`
- `reports/tables/table_k16_fewshot_summary.csv`
- `reports/tables/table_k16_fewshot_by_seed.csv`
- `reports/tables/table_k16_fewshot_alarm_by_alarm.csv`
- `reports/tables/table_k16_fewshot_threshold_curve.csv`
- `reports/tables/table_k16_fewshot_recall1_operating_points.csv`
- `paper/figures/fig_k16_fewshot_recall.png`

## K16 Full Result

At threshold `0.5`, saliency_k8 + TCN + event_only few-shot results were:

| alarm shots | seeds | alarm detected | false alarms | recall mean | FAR mean | P0 test |
| --- | --- | --- | --- | --- | --- | --- |
| 5 | 3 | 14/21 | 3/120 | 0.666667 | 0.025000 | 2/3 |
| 7 | 3 | 9/15 | 1/120 | 0.600000 | 0.008333 | 0/1 |
| 10 | 3 | 4/6 | 2/120 | 0.666667 | 0.016667 | 0/0 |
| 12 | 3 | 2/3 | 2/120 | 0.666667 | 0.016667 | 0/0 |

Recall-1 operating points exist for every seed/shot split, but the required thresholds are unstable. For example:

- seed0/shot5 needs threshold `0.004727` for 7/7 alarms and 1/40 false alarms.
- seed1/shot5 needs threshold `0.004536` for 7/7 alarms and 8/40 false alarms.
- seed2/shot5 can use threshold `0.417981` for 7/7 alarms and 2/40 false alarms.

## Interpretation

K16 is useful as supplementary scarce-label evidence, but not as a replacement for K12/K14 full LOAO:

- It shows the saliency_k8 representation can still learn some alarm signal with only 5-12 alarm labels.
- Default-threshold recall is unstable and does not improve monotonically with more shots.
- P0 comparability is limited because P0 moves between train/val/test across few-shot splits.
- Threshold tuning can recover recall, but the thresholds are unstable enough that this should be reported cautiously.

Main claim remains:

- saliency-guided k=8 keyframe representation + K14 operating policy is the primary evidence.
- K16 is a supplementary scarce-label/limitation analysis.

## K17 Smoke Implementation

Implemented K17 deployment reporting update:

- `scripts/126_k17_deployment_report.py`
- `scripts/run_k17_deployment_smoke.cmd`
- `scripts/run_k17_deployment_full.cmd`

Representative deployment source run:

- `runs/k12_keyframe_ablation_saliency_k8_tcn_seed0_fold00`

Deployment artifact directory:

- `runs/k11_best`

K17 smoke command completed:

```cmd
cmd /c scripts\run_k17_deployment_smoke.cmd
```

Smoke outputs:

- `reports/k17_deployment_report_smoke.md`
- `reports/tables/table_k17_deployment_saliency_tcn_smoke.csv`
- `reports/k17_deployment_benchmark_raw_smoke.json`
- `paper/figures/fig_k17_latency_boxplot_smoke.png`
- `runs/k11_best/model.onnx`
- `runs/k11_best/model_int8_qlinear.onnx`

Smoke result:

- PyTorch FP32 measured.
- ONNX FP32 measured and latency/size are reportable after full benchmark.
- FP16 is unsupported because `onnxconverter_common` is not installed; no FP16 speed claim.
- ONNX INT8 QLinear was generated and benchmarked in smoke, unlike the earlier ConvInteger PTQ failure. Full benchmark is still required before reporting final INT8 speed.

## Boundary

- K17 is deployment-artifact benchmarking, not online replay/live equivalence evidence.
- INT8 speed should be claimed only if the full K17 QLinear benchmark row remains `measured`.
- If INT8 full benchmark fails, only artifact size and error should be reported.

## Next Manual Command

```cmd
cmd /c scripts\run_k17_deployment_full.cmd
```

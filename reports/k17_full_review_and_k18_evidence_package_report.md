# K17 Full Review and K18 Evidence Package Report

## K17 Full Verification

User completed:

```cmd
cmd /c scripts\run_k17_deployment_full.cmd
```

Verified outputs:

- `reports/k17_deployment_report.md`
- `reports/tables/table_k17_deployment_saliency_tcn.csv`
- `reports/k17_deployment_benchmark_raw.json`
- `paper/figures/fig_k17_latency_boxplot.png`
- `runs/k11_best/model.onnx`
- `runs/k11_best/model_int8_qlinear.onnx`

K17 full deployment table:

| artifact | status | size MB | p50 ms | p95 ms | speedup vs torch | claim |
| --- | --- | --- | --- | --- | --- | --- |
| PyTorch FP32 | measured | 1.172323 | 6.278750 | 6.875795 |  | baseline runtime only |
| ONNX FP32 | measured | 1.156022 | 1.685750 | 4.425370 | 3.724603 | latency and size reportable |
| ONNX FP16 | unsupported |  |  |  |  | no speed claim |
| ONNX INT8 QLinear | measured | 0.325122 | 1.470550 | 2.131970 | 4.269661 | latency and size reportable for this run |

Interpretation:

- ONNX FP32 deployment speed and size can be reported for the selected saliency_k8 TCN source run.
- ONNX INT8 QLinear can be reported as measured for this run because the QLinear benchmark succeeded.
- This does not revive the older ConvInteger PTQ path; that earlier unsupported path remains unsupported.
- FP16 cannot be claimed in this environment because `onnxconverter_common` is absent.
- K17 is CPU artifact benchmarking, not replay/live equivalence or field deployment validation.

## K18 Evidence Package

Implemented and ran:

```cmd
cmd /c scripts\run_k18_acml_package_smoke.cmd
cmd /c scripts\run_k18_acml_package_full.cmd
```

K18 scripts:

- `scripts/88_make_k11_k18_acml_package.py`
- `scripts/run_k18_acml_package_smoke.cmd`
- `scripts/run_k18_acml_package_full.cmd`

Main K18 outputs:

- `reports/k11_k18_acml_evidence_package.md`
- `reports/tables/table_k18_evidence_manifest.csv`
- `reports/tables/table_k18_claim_checklist.csv`
- `reports/tables/table_k18_figure_manifest.csv`
- `paper/tables/table1_dataset_updated.tex` through `paper/tables/table10_claim_checklist.tex`
- `paper/figures/fig1_system_overview.pdf` through `paper/figures/fig9_k17_deployment_latency.pdf`

Canonical tables generated:

| table | rows | status |
| --- | --- | --- |
| table1_dataset_updated.csv | 3 | ok |
| table2_original_full_run_context.csv | 9 | ok |
| table3_k11_saliency_loao_main.csv | 4 | ok |
| table4_k12_keyframe_ablation.csv | 5 | ok |
| table5_k13_semantic_aux_ablation.csv | 3 | ok |
| table6_k14_risk_operating_policy.csv | 5 | ok |
| table7_k15_robustness.csv | 192 | ok |
| table8_k16_fewshot.csv | 4 | ok |
| table9_k17_deployment.csv | 4 | ok |

## Final Claim Boundary

Supported:

- saliency_k8 recovers P0 under K12 full LOAO.
- K14 layered operating policy gives a development-stage notification/stop tradeoff.
- ONNX FP32 CPU latency and model size are reportable.
- ONNX INT8 QLinear CPU latency and model size are reportable for the selected source run because full benchmark status is measured.

Supported only as secondary/supplementary:

- K16 few-shot results show scarce-label behavior but are not stable enough to replace full LOAO.
- Semantic labels remain audit/interpretability evidence.

Not supported:

- current semantic auxiliary labels as the causal reason for saliency_k8 improvement.
- perturbation robustness.
- field-certified 0.001 false-alarm risk.
- replay/live equivalence.
- FP16 speedup in the current environment.

## Next Research/Writing Step

The experimental K11-K18 pipeline is now closed as an evidence package. The next productive step is manuscript assembly:

- build the Methods and Experimental Protocol from `table1`, `table2`, K11/K12 split descriptions, and the claim checklist.
- build Results around K12/K14 as the main finding, with K13/K15/K16 as controls and limitations.
- keep K17 deployment as an engineering artifact result, not an online deployment claim.

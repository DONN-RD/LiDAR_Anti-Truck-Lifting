# ACML Full Run Result Analysis

Generated: 2026-06-26 13:48:10
Run prefix: `acml_full_20260626_102640`
Workspace: `<REPO_ROOT>`

## Executive Conclusion

The per-seed baseline aggregation and event-level bootstrap CI step is complete. Table 2 now uses a consistent seed-level basis for rule, classical, and deep models: 45 rows total, with 5 rows for each of the 9 method families. The 95CI column is filled using stratified event bootstrap over test predictions.

The proposed semantic-motion framework is competitive but cannot be claimed as strictly superior to all existing methods in the current results. It ties ATL CNN1D on mean alarm recall (0.800) and has lower recall variance, but ATL CNN1D has slightly higher mean balanced accuracy (0.895 vs 0.892), lower false alarm rate (0.010 vs 0.015), and higher AUPRC (0.947 vs 0.918). Ours does outperform ATL TCN, ATL Transformer, all FROG SSL variants, rule baseline, and Classical RF by mean balanced accuracy.

## Completion Against Guide

| Requirement | Status | Evidence |
| --- | --- | --- |
| Full ATL preprocessing | pass | 213/213 events processed (100.0%). |
| Event-level seeds 0-4 | pass | All seed split files exist; each has 3 alarm and 40 safe test events. |
| Per-seed rule baseline | pass | Versioned rule baseline seed0-4 rows are in Table 2. |
| Per-seed classical baseline | pass | Versioned Classical RF seed0-4 rows are in Table 2. |
| Bootstrap confidence intervals | pass | table2_bootstrap_ci.csv has 45 rows; Table 2 95CI column is filled. |
| ATL-only deep models | pass | CNN1D, TCN, Transformer have 5 seed rows. |
| FROG-pretrained transfer | pass-with-caveat | Rows exist, but aggregate improvement is not observed. |
| Proposed semantic-motion framework | partial | Competitive, but not better than strongest ATL CNN1D by mean balanced accuracy. |
| Few-shot transfer | partial | Only alarm5 split files exist; training/table still placeholder. |
| Ablation study | fail | Table 4 placeholder. |
| Detection height latency | fail | Decoded hoist height is constant at 2600 mm. |
| Deployment | partial | ONNX FP32 valid; INT8 latency unsupported; FP16 not evaluated. |
| Robustness/failure cases | fail | Table 6 and fig7 missing. |
| Gold semantic labels | fail | 0/1065 label tasks completed. |

## Data And Split Audit

| Item | Value |
| --- | --- |
| ATL manifest events | 213 |
| ATL processed events | 213 |
| ATL coverage | 100.0% |
| ATL class counts | alarm=13, safe=200 |
| ATL frame counts | alarm=7579, safe=12836 |
| ATL parse errors | 0 |
| Decoded height rows | 20415 |
| Decoded height range | 2600 to 2600 mm; unique=1 |
| FROG indexed scans | 170484 |
| Label tasks / completed | 1065 / 0 |

| Seed | Events | Train alarm/safe | Val alarm/safe | Test alarm/safe | Duplicate event ids |
| --- | --- | --- | --- | --- | --- |
| 0 | 213 | 7/120 | 3/40 | 3/40 | 0 |
| 1 | 213 | 7/120 | 3/40 | 3/40 | 0 |
| 2 | 213 | 7/120 | 3/40 | 3/40 | 0 |
| 3 | 213 | 7/120 | 3/40 | 3/40 | 0 |
| 4 | 213 | 7/120 | 3/40 | 3/40 | 0 |

## Run Artifact Audit

| Artifact | Value |
| --- | --- |
| RUN_STATUS | complete |
| Stages completed | 12 |
| Matrix records | 80 |
| Seed run directories | 45 |
| metrics.json files | 45 |
| predictions.csv files | 45 |
| confusion_matrix.csv files | 45 |
| best.pt files | 35 |
| model.onnx files | 35 |
| model.int8.onnx files | 35 |
| Bootstrap CI rows | 45 |

## Tables And Figures

| Table | Status | Rows | Interpretation |
| --- | --- | --- | --- |
| table1_dataset.csv | present | 3 | full dataset statistics |
| table2_main_results.csv | present | 45 | full main metrics with per-seed baselines and bootstrap CIs |
| table2_bootstrap_ci.csv | present | 45 | event-level stratified bootstrap CIs |
| table3_fewshot.csv | present | 6 | placeholder; few-shot training not run |
| table4_ablation.csv | present | 9 | placeholder; ablation not run |
| table5_deployment.csv | present | 105 | real local CPU benchmark; INT8 unsupported |
| table6_robustness.csv | present | 1 | placeholder; robustness not run |

| Figure | PNG | PDF |
| --- | --- | --- |
| fig1_system_overview | no | no |
| fig2_data_pipeline | no | no |
| fig3_fewshot_curve | yes | yes |
| fig4_alarm_recall_vs_false_alarm | yes | yes |
| fig5_detection_height_latency | yes | yes |
| fig6_semantic_motion_evidence | no | no |
| fig7_failure_cases | no | no |
| fig8_deployment_latency | yes | yes |

## Main Result Analysis

| Method family | Rows | Alarm recall mean +/- std | False alarm mean +/- std | Balanced accuracy mean +/- std | F1 mean | AUROC mean | AUPRC mean |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Rule baseline | 5 | 0.000 +/- 0.000 | 0.000 +/- 0.000 | 0.500 +/- 0.000 | 0.000 | 0.917 | 0.495 |
| Classical RF | 5 | 0.533 +/- 0.298 | 0.005 +/- 0.011 | 0.764 +/- 0.148 | 0.613 | 0.980 | 0.812 |
| ATL CNN1D | 5 | 0.800 +/- 0.298 | 0.010 +/- 0.022 | 0.895 +/- 0.145 | 0.810 | 0.993 | 0.947 |
| ATL TCN | 5 | 0.733 +/- 0.279 | 0.020 +/- 0.027 | 0.857 +/- 0.128 | 0.720 | 0.992 | 0.918 |
| ATL Transformer | 5 | 0.667 +/- 0.333 | 0.015 +/- 0.022 | 0.826 +/- 0.164 | 0.690 | 0.985 | 0.869 |
| FROG SSL + CNN1D | 5 | 0.667 +/- 0.333 | 0.010 +/- 0.022 | 0.828 +/- 0.161 | 0.710 | 0.995 | 0.944 |
| FROG SSL + TCN | 5 | 0.667 +/- 0.408 | 0.025 +/- 0.025 | 0.821 +/- 0.197 | 0.596 | 0.988 | 0.919 |
| FROG SSL + Transformer | 5 | 0.667 +/- 0.408 | 0.020 +/- 0.027 | 0.823 +/- 0.199 | 0.624 | 0.973 | 0.773 |
| Ours semantic-motion | 5 | 0.800 +/- 0.183 | 0.015 +/- 0.022 | 0.892 +/- 0.081 | 0.801 | 0.992 | 0.918 |

### Ranking By Balanced Accuracy

| Method family | Rows | Alarm recall | False alarm rate | Balanced accuracy | AUPRC |
| --- | --- | --- | --- | --- | --- |
| ATL CNN1D | 5 | 0.800 | 0.010 | 0.895 | 0.947 |
| Ours semantic-motion | 5 | 0.800 | 0.015 | 0.892 | 0.918 |
| ATL TCN | 5 | 0.733 | 0.020 | 0.857 | 0.918 |
| FROG SSL + CNN1D | 5 | 0.667 | 0.010 | 0.828 | 0.944 |
| ATL Transformer | 5 | 0.667 | 0.015 | 0.826 | 0.869 |
| FROG SSL + Transformer | 5 | 0.667 | 0.020 | 0.823 | 0.773 |
| FROG SSL + TCN | 5 | 0.667 | 0.025 | 0.821 | 0.919 |
| Classical RF | 5 | 0.533 | 0.005 | 0.764 | 0.812 |
| Rule baseline | 5 | 0.000 | 0.000 | 0.500 | 0.495 |

### Paired Seed Deltas: Ours Minus Comparator

| Comparator | Matched seeds | Delta recall | Delta false alarm | Delta balanced accuracy | Delta AUPRC | Ours better BA |
| --- | --- | --- | --- | --- | --- | --- |
| Rule baseline | 5 | 0.800 | 0.015 | 0.392 | 0.423 | 5/5 |
| Classical RF | 5 | 0.267 | 0.010 | 0.128 | 0.106 | 2/5 |
| FROG SSL + TCN | 5 | 0.133 | -0.010 | 0.072 | -0.001 | 2/5 |
| FROG SSL + Transformer | 5 | 0.133 | -0.005 | 0.069 | 0.144 | 2/5 |
| ATL Transformer | 5 | 0.133 | 0.000 | 0.067 | 0.049 | 2/5 |
| FROG SSL + CNN1D | 5 | 0.133 | 0.005 | 0.064 | -0.027 | 2/5 |
| ATL TCN | 5 | 0.067 | -0.005 | 0.036 | 0.000 | 1/5 |
| ATL CNN1D | 5 | 0.000 | 0.005 | -0.003 | -0.029 | 1/5 |

Interpretation: Ours is better than rule, classical, ATL TCN/Transformer, and FROG-transfer families by mean balanced accuracy, but it is not better than ATL CNN1D. Against ATL CNN1D, Ours has delta recall 0.000, delta false alarm +0.005, delta balanced accuracy -0.003, delta AUPRC -0.029, and is better in only 1/5 paired seeds. This should be described as competitive semantic-motion evidence, not as a definitive improvement over the strongest ATL-only model.

## Bootstrap CI Notes

The bootstrap CIs are stratified by class within each seed test split. Because each test split has only 3 alarm events, recall CIs are often wide; this should be stated clearly in the paper. The CI mainly prevents overclaiming from single-seed or tiny-positive-count results.

## Deployment Analysis

| Precision | Rows | Unsupported rows | Median size MB | Median p50 ms | Median p95 ms | Median FPS |
| --- | --- | --- | --- | --- | --- | --- |
| ONNX FP32 | 35 | 0 | 0.8399 | 26.156 | 37.544 | 38.2 |
| ONNX INT8 PTQ | 35 | 35 | 0.2658 |  |  |  |
| PyTorch FP32 | 35 | 0 | 2.4609 | 71.882 | 86.980 | 13.9 |

| Comparison | Matched models | Median p50 speedup | Min speedup | Max speedup | Median size ratio |
| --- | --- | --- | --- | --- | --- |
| ONNX FP32 vs PyTorch FP32 | 35 | 2.748 | 2.331 | 3.090 | 3.036 |

ONNX FP32 remains valid and faster than PyTorch FP32 by median latency. INT8 artifacts are generated and smaller, but all INT8 latency rows are unsupported on the current CPUExecutionProvider. FP16 remains pending.

## Remaining Risks

| Priority | Risk | Next action |
| --- | --- | --- |
| High | Few-shot table placeholder | Run at least alarm5 few-shot training or remove few-shot claims. |
| High | Ablation table placeholder | Run ablation variants or remove ablation claims. |
| High | Ours not strongest overall | Frame proposed method as competitive/interpretability-focused unless later ablations/few-shot show a clear advantage. |
| High | Gold semantic labels missing | Complete a small gold subset or keep semantic branch weak/qualitative. |
| Medium | Detection height latency empty | Audit height decoding / hoist_counter conversion. |
| Medium | Missing figures | Create fig1, fig2, fig6, fig7. |
| Medium | INT8 latency unsupported | Try static QDQ or alternate runtime/provider, or report INT8 size only. |


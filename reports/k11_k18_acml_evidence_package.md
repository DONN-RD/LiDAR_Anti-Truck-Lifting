# K11-K18 ACML Evidence Package

## Executive Summary

- Primary supported result: saliency-guided k=8 keyframes with TCN recover the hard P0 alarm in K12 full LOAO and support a K14 risk-controlled operating policy.
- Semantic auxiliary labels remain audit/interpretability evidence; current controls do not support a causal semantic-supervision claim.
- K15 exposes perturbation fragility, so robustness and field-certification claims are not supported.
- K16 few-shot results are supplementary and unstable at the default threshold.
- K17 supports measured ONNX FP32 and ONNX INT8 QLinear CPU artifact latency for the selected saliency_k8 TCN source run; FP16 remains unsupported in this environment.

## Canonical Tables

| artifact | rows | status | caption |
| --- | --- | --- | --- |
| table1_dataset_updated.csv | 3 | ok | Dataset and keyframe protocol |
| table2_original_full_run_context.csv | 9 | ok | Original full-run context |
| table3_k11_saliency_loao_main.csv | 4 | ok | K11 saliency LOAO main |
| table4_k12_keyframe_ablation.csv | 5 | ok | K12 keyframe ablation |
| table5_k13_semantic_aux_ablation.csv | 3 | ok | K13 semantic auxiliary ablation |
| table6_k14_risk_operating_policy.csv | 5 | ok | K14 risk-controlled operating policy |
| table7_k15_robustness.csv | 192 | ok | K15 robustness stress |
| table8_k16_fewshot.csv | 4 | ok | K16 few-shot supplementary validation |
| table9_k17_deployment.csv | 4 | ok | K17 deployment artifacts |

## Canonical Figures

| figure | exists |
| --- | --- |
| fig1_system_overview.pdf | yes |
| fig2_data_protocol.pdf | yes |
| fig3_k11_alarm_score_heatmap.pdf | yes |
| fig4_k11_recall_far_curve.pdf | yes |
| fig5_k12_keyframe_ablation.pdf | yes |
| fig6_k13_semantic_aux_ablation.pdf | yes |
| fig7_k14_layered_policy.pdf | yes |
| fig8_k15_robustness.pdf | yes |
| fig9_k17_deployment_latency.pdf | yes |

## Claim Boundary Checklist

| claim | status | evidence |
| --- | --- | --- |
| saliency_k8 recovers P0 under full LOAO K12 | supported | table4_k12_keyframe_ablation.csv |
| K14 layered policy preserves notification recall with lower false-stop operating point | supported_development | table6_k14_risk_operating_policy.csv |
| current semantic auxiliary labels cause saliency_k8 gain | not_supported | table5_k13_semantic_aux_ablation.csv |
| model is robust to perturbations | not_supported | table7_k15_robustness.csv |
| few-shot training is stable enough to replace full LOAO evidence | not_supported | table8_k16_fewshot.csv |
| ONNX FP32 CPU latency and size are reportable | supported | table9_k17_deployment.csv |
| ONNX INT8 QLinear CPU latency is reportable for this run | supported | table9_k17_deployment.csv |
| FP16 speedup is reportable | not_supported | table9_k17_deployment.csv |
| field-certified 0.001 false-alarm risk | not_supported | no field trial; exact risk bounds only |
| replay/live equivalence | not_supported | domain-gap protocol only |

## Next Writing Use

- Use `reports/tables/table3_k11_saliency_loao_main.csv` through `table9_k17_deployment.csv` as the main result tables.
- Use `paper/tables/*.tex` for manuscript table drafts.
- Use `paper/figures/fig1_system_overview.pdf` through `fig9_k17_deployment_latency.pdf` as draft figure placeholders/source figures.
- Keep the unsupported claims out of the abstract and conclusion.

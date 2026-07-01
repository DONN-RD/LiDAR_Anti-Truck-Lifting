# ATL ACML Research Full Archive

Generated: 2026-06-30  
Workspace: `<REPO_ROOT>`

This document consolidates the ATL LiDAR ACML research route, experimental results, interpretation boundaries, and file index up to the completed K11-K18 evidence package. It is intended as a future analysis entry point; original stage reports and raw tables remain the auditable source of record.

---

## 1. Executive Conclusion

The current strongest supported result is:

> Saliency-guided 8-keyframe representation (`saliency_k8`) with TCN recovers the previously missed hard alarm P0 under full leave-one-alarm-out evaluation, and K14 provides a development-stage risk-controlled notification/stop operating policy.

The current evidence does **not** support:

- field-certified `0.001` false-alarm risk;
- replay/live equivalence;
- perturbation robustness;
- semantic auxiliary labels as the causal reason for `saliency_k8` improvement;
- FP16 deployment speedup in the current environment.

K17 supports CPU artifact benchmarking claims for the selected saliency_k8 TCN source run:

- ONNX FP32 measured: p50 `1.685750 ms`, p95 `4.425370 ms`, speedup vs PyTorch FP32 `3.724603`.
- ONNX INT8 QLinear measured: p50 `1.470550 ms`, p95 `2.131970 ms`, speedup vs PyTorch FP32 `4.269661`.
- FP16 unsupported because `onnxconverter_common` is unavailable.

---

## 2. Data and Label Protocol

### 2.1 Event Data

Canonical data summary is stored in:

- `reports/tables/table1_dataset_updated.csv`
- `paper/tables/table1_dataset_updated.tex`

| dataset | class | events | total frames | mean frames | keyframes | bins |
| --- | --- | --- | --- | --- | --- | --- |
| ATL saliency_k8 event index | alarm | 13 | 7579 | 583.000 | 8 | 720 |
| ATL saliency_k8 event index | safe | 200 | 12836 | 64.180 | 8 | 720 |
| FROG full | unlabeled |  | 170484 |  |  |  |

Important boundary:

- The true event-level labels are `alarm` and `safe`.
- Do not rename `Classification`.
- Do not modify raw `data_2`.
- Synthetic data and FROG-style auxiliary data are not field certification evidence.

### 2.2 Semantic Labels

Semantic labels were generated/confirmed through the earlier LLM-assisted workflow and then treated as human-confirmed for downstream audit:

- `labels/gold_label_tasks_human_confirmed.jsonl`
- `labels/pseudo_labels.jsonl`
- `labels/semantic_silver_auto_labels.jsonl`
- `reports/tables/table_semantic_silver_label_audit.csv`

However, semantic labels are aligned to normalized-progress keyframes, not saliency-selected keyframes. The K13 alignment audit found:

| rows | rows with gold | exact matches | within 1 frame | exact rate | within1 rate | median abs delta | max abs delta |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1704 | 315 | 19 | 29 | 0.060317 | 0.092063 | 10 | 1037 |

Source:

- `reports/k13_semantic_alignment_audit.md`
- `reports/tables/table_k13_semantic_alignment.csv`

Interpretation:

- Event-level alarm/safe labels remain valid.
- Beam-level semantic labels are useful for audit and interpretation.
- They should not be claimed as the causal mechanism behind `saliency_k8` P0 recovery.

---

## 3. Pre-K11 Context

Earlier full-run results and bootstrap context are archived in:

- `reports/tables/table2_main_results.csv`
- `reports/tables/table2_bootstrap_ci.csv`
- `reports/tables/table2_original_full_run_context.csv`

Aggregated original context:

| method family | rows | mean recall | mean FAR | mean BA | mean F1 | mean AUPRC |
| --- | --- | --- | --- | --- | --- | --- |
| Classical RF | 5 | 0.533334 | 0.005000 | 0.764166 | 0.613333 | 0.812222 |
| Rule baseline | 5 | 0.000000 | 0.000000 | 0.500000 | 0.000000 | 0.495222 |
| cnn1d | 5 | 0.800000 | 0.010000 | 0.895000 | 0.810000 | 0.946667 |
| cnn_tcn | 5 | 0.733333 | 0.020000 | 0.856667 | 0.720000 | 0.917778 |
| cnn_transformer | 5 | 0.666667 | 0.015000 | 0.825833 | 0.690000 | 0.868571 |
| frog_ssl_cnn1d | 5 | 0.666667 | 0.010000 | 0.828333 | 0.710000 | 0.944445 |
| frog_ssl_cnn_tcn | 5 | 0.666667 | 0.025000 | 0.820833 | 0.595714 | 0.918572 |
| frog_ssl_cnn_transformer | 5 | 0.666667 | 0.020000 | 0.823333 | 0.624286 | 0.773333 |
| ours_sem_motion | 5 | 0.800000 | 0.015000 | 0.892500 | 0.801429 | 0.917778 |

Interpretation:

- Earlier models showed useful signal but were not enough to settle the hard P0 miss and full LOAO reliability problem.
- This motivated the later K11-K18 route focused on saliency keyframe representation, policy control, robustness audit, and deployment reporting.

---

## 4. K11-K18 Research Route

### K11: Saliency LOAO Main

Primary files:

- `reports/k11_saliency_loao_report.md`
- `reports/tables/table3_k11_saliency_loao_main.csv`
- `reports/tables/table_k11_saliency_loao_summary.csv`
- `reports/tables/table_k11_alarm_by_alarm.csv`
- `reports/tables/table_k11_threshold_curve.csv`

K11 result:

| model | seed | folds | alarm detected | false alarms | recall | FAR | P0 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| cnn | 0 | 13 | 12/13 | 28/520 | 0.923077 | 0.053846 | yes |
| tcn | 0 | 13 | 12/13 | 15/520 | 0.923077 | 0.028846 | no |
| tcn | 1 | 13 | 11/13 | 19/520 | 0.846154 | 0.036538 | no |
| tcn | 2 | 13 | 10/13 | 16/520 | 0.769231 | 0.030769 | no |

Interpretation:

- K11 alone did not solve P0 for TCN.
- K11 showed that saliency routing was promising but required a keyframe ablation.

### K12: Keyframe Ablation

Primary files:

- `reports/k12_keyframe_ablation_report.md`
- `reports/tables/table4_k12_keyframe_ablation.csv`
- `reports/tables/table_k12_keyframe_ablation_summary.csv`
- `reports/tables/table_k12_p0_scores.csv`
- `reports/tables/table_k12_threshold_curve.csv`
- `paper/tables/table4_k12_keyframe_ablation.tex`
- `paper/figures/fig5_k12_keyframe_ablation.pdf`

K12 key result:

| variant | keyframes | alarm detected | false alarms | recall | FAR | P0 |
| --- | --- | --- | --- | --- | --- | --- |
| fixed_k5 | 5 | 10/13 | 25/520 | 0.769231 | 0.048077 | no |
| saliency_k5 | 5 | 10/13 | 16/520 | 0.769231 | 0.030769 | no |
| saliency_k8 | 8 | 13/13 | 18/520 | 1.000000 | 0.034615 | yes |
| saliency_window_k12 | 12 | 10/13 | 12/520 | 0.769231 | 0.023077 | yes |
| uniform_k5 | 5 | 11/13 | 17/520 | 0.846154 | 0.032692 | no |

Interpretation:

- `saliency_k8` is the main representation success.
- It is the only K12 TCN variant that reaches `13/13` alarms and recovers P0 at default threshold.
- `saliency_window_k12` recovers P0 but misses three alarms, so it is not the primary model.

### K13: Semantic Auxiliary Negative Control

Primary files:

- `reports/k13_semantic_aux_ablation_report.md`
- `reports/k13_semantic_alignment_audit.md`
- `reports/tables/table5_k13_semantic_aux_ablation.csv`
- `reports/tables/table_k13_semantic_aux_ablation_summary.csv`
- `reports/tables/table_k13_semantic_aux_negative_control.csv`
- `reports/tables/table_k13_semantic_alignment.csv`
- `paper/tables/table5_k13_semantic_aux_ablation.tex`
- `paper/figures/fig6_k13_semantic_aux_ablation.pdf`

K13 result:

| variant | alarm detected | false alarms | recall | FAR | P0 |
| --- | --- | --- | --- | --- | --- |
| event_only | 13/13 | 31/520 | 1.000000 | 0.059615 | yes |
| human_semantic_aux | 11/13 | 18/520 | 0.846154 | 0.034615 | no |
| shuffled_semantic_aux | 12/13 | 20/520 | 0.923077 | 0.038462 | no |

Interpretation:

- `event_only` confirms that representation itself can carry the signal.
- Current semantic auxiliary labels do not explain P0 recovery.
- Human semantic auxiliary labels under current alignment miss P0.
- Semantic labels should be framed as audit/interpretability evidence, not causal proof.

### K14: Risk-Controlled Operating Policy

Primary files:

- `reports/k14_risk_control_report.md`
- `reports/k14_risk_control_k13_semantic_report.md`
- `reports/tables/table6_k14_risk_operating_policy.csv`
- `reports/tables/table_k14_layered_policy.csv`
- `reports/tables/table_k14_recall1_thresholds.csv`
- `paper/tables/table6_k14_risk_operating_policy.tex`
- `paper/figures/fig7_k14_layered_policy.pdf`

K14 saliency_k8 policy result:

| policy | notify threshold | stop threshold | notification alarms | false notifications | stop alarms | false stops | unknown alarms | unknown safes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| single_default05 | 0.500000000 | 0.500000000 | 13/13 | 18/520 | 13/13 | 18/520 | 0 | 0 |
| single_recall1 | 0.911110818 | 0.911110818 | 13/13 | 13/520 | 13/13 | 13/520 | 0 | 0 |
| single_k5_false_stop | 0.971397400 | 0.971397400 | 11/13 | 9/520 | 11/13 | 9/520 | 0 | 0 |
| layered_recall1_notify_k5_stop | 0.911110818 | 0.971397400 | 13/13 | 13/520 | 11/13 | 9/520 | 2 | 4 |
| single_best_ba | 0.885042788 | 0.885042788 | 13/13 | 13/520 | 13/13 | 13/520 | 0 | 0 |

Interpretation:

- K14 separates notification from confirmed stop.
- The layered policy preserves notification recall while reducing confirmed-stop false positives.
- This is a development policy analysis, not a certified safety policy.

### K15: Robustness and Hard-Negative Stress

Primary files:

- `reports/k15_robustness_hard_negative_report.md`
- `reports/tables/table7_k15_robustness.csv`
- `reports/tables/table_k15_robustness.csv`
- `reports/tables/table_k15_hard_negative_top_safe.csv`
- `reports/tables/table_k15_p0_nearest_neighbors.csv`
- `paper/tables/table7_k15_robustness.tex`
- `paper/figures/fig8_k15_robustness.pdf`

Baseline K15 policy result:

| policy | threshold | recall mean | FAR mean | P0 trials |
| --- | --- | --- | --- | --- |
| default05 | 0.500000000 | 1.000000000 | 0.034615385 | 3/3 |
| recall1 | 0.911110818 | 1.000000000 | 0.025000000 | 3/3 |
| best_ba | 0.885042788 | 1.000000000 | 0.025000000 | 3/3 |
| k5_false_stop | 0.971397400 | 0.769230769 | 0.017307692 | 0/3 |

Stress findings:

- `frame_dropout_rate=0.20` under recall1 drops mean alarm recall to about `0.410256` and P0 to `1/3`.
- `beam_dropout_rate=0.05` can inflate recall1 FAR to about `0.314103`.
- `range_noise_std=0.01` can inflate recall1 FAR to about `0.701923`.

Top hard negatives:

| safe event | max score | recall1 false notify | k5 false stop |
| --- | --- | --- | --- |
| safe:portatl_safe_0197 | 0.999233127 | yes | yes |
| safe:portatl_safe_0199 | 0.998104215 | yes | yes |
| safe:portatl_safe_0200 | 0.997521222 | yes | yes |
| safe:portatl_safe_0198 | 0.994979084 | yes | yes |
| safe:portatl_safe_0149 | 0.982935309 | yes | yes |

Interpretation:

- K15 is a negative-control/limitation stage.
- It blocks any robustness claim.
- `safe:portatl_safe_0197` is the priority hard-negative review sample and is also close to P0 in saliency_k8 keyframe space.

### K16: Few-Shot Supplementary Validation

Primary files:

- `reports/k16_fewshot_report.md`
- `reports/tables/table8_k16_fewshot.csv`
- `reports/tables/table_k16_fewshot_summary.csv`
- `reports/tables/table_k16_fewshot_by_seed.csv`
- `reports/tables/table_k16_fewshot_recall1_operating_points.csv`
- `paper/tables/table8_k16_fewshot.tex`
- `paper/figures/fig_k16_fewshot_recall.png`

K16 result at threshold `0.5`:

| shots | seeds | alarm detected | false alarms | recall mean | FAR mean | P0 test |
| --- | --- | --- | --- | --- | --- | --- |
| 5 | 3 | 14/21 | 3/120 | 0.666667 | 0.025000 | 2/3 |
| 7 | 3 | 9/15 | 1/120 | 0.600000 | 0.008333 | 0/1 |
| 10 | 3 | 4/6 | 2/120 | 0.666667 | 0.016667 | 0/0 |
| 12 | 3 | 2/3 | 2/120 | 0.666667 | 0.016667 | 0/0 |

Interpretation:

- K16 is supplementary scarce-label evidence.
- Default-threshold recall is unstable and not monotonic with shot count.
- Recall-1 can be achieved by threshold tuning, but thresholds vary strongly across seeds/shots.
- K16 should not replace K12/K14 as the main evidence.

### K17: Deployment Reporting

Primary files:

- `reports/k17_deployment_report.md`
- `reports/tables/table9_k17_deployment.csv`
- `reports/tables/table_k17_deployment_saliency_tcn.csv`
- `reports/k17_deployment_benchmark_raw.json`
- `paper/tables/table9_k17_deployment.tex`
- `paper/figures/fig9_k17_deployment_latency.pdf`
- `runs/k11_best/model.onnx`
- `runs/k11_best/model_int8_qlinear.onnx`

K17 full result:

| artifact | status | size MB | p50 ms | p95 ms | speedup vs torch | claim |
| --- | --- | --- | --- | --- | --- | --- |
| PyTorch FP32 | measured | 1.172323 | 6.278750 | 6.875795 |  | baseline runtime only |
| ONNX FP32 | measured | 1.156022 | 1.685750 | 4.425370 | 3.724603 | latency and size reportable |
| ONNX FP16 | unsupported |  |  |  |  | no speed claim |
| ONNX INT8 QLinear | measured | 0.325122 | 1.470550 | 2.131970 | 4.269661 | latency and size reportable for this run |

Interpretation:

- ONNX FP32 and INT8 QLinear CPU artifact latency are reportable for this selected source run.
- FP16 cannot be claimed.
- This is not online deployment validation.
- The earlier unsupported ConvInteger INT8 PTQ path remains unsupported; the successful row is a QLinear path.

### K18: Evidence Package

Primary files:

- `reports/k11_k18_acml_evidence_package.md`
- `reports/k17_full_review_and_k18_evidence_package_report.md`
- `reports/tables/table_k18_evidence_manifest.csv`
- `reports/tables/table_k18_claim_checklist.csv`
- `reports/tables/table_k18_figure_manifest.csv`
- `paper/tables/table1_dataset_updated.tex` through `paper/tables/table10_claim_checklist.tex`
- `paper/figures/fig1_system_overview.pdf` through `paper/figures/fig9_k17_deployment_latency.pdf`

Canonical tables:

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

Canonical figures:

| figure | status |
| --- | --- |
| fig1_system_overview.pdf | exists |
| fig2_data_protocol.pdf | exists |
| fig3_k11_alarm_score_heatmap.pdf | exists |
| fig4_k11_recall_far_curve.pdf | exists |
| fig5_k12_keyframe_ablation.pdf | exists |
| fig6_k13_semantic_aux_ablation.pdf | exists |
| fig7_k14_layered_policy.pdf | exists |
| fig8_k15_robustness.pdf | exists |
| fig9_k17_deployment_latency.pdf | exists |

---

## 5. File and Script Index

### 5.1 Main Guidance and Memory Files

| file | role |
| --- | --- |
| `ATL_ACML_agent_guide.md` | original experiment guide |
| `ATL_ACML_agent_next_phase_safety_study_guide.md` | safety/semantic next-phase guide |
| `ATL_ACML_K11_K18_experiment_agent_guide.md` | K11-K18 guide |
| `PROJECT_MEMORY_20260629.md` | external replay/live domain-gap memory |
| `.agent/AGENT_MEMORY.md` | current condensed research memory |
| `.agent/AGENT_MEMORY_NEXT.md` | next-phase memory |
| `docs/RUNBOOK.md` | operational runbook |

### 5.2 Main Phase Reports

| report | role |
| --- | --- |
| `reports/k11_to_k12_phase_transition_report.md` | K11 to K12 transition analysis |
| `reports/k12_full_review_and_k14_plan.md` | K12 review and K14 plan |
| `reports/k14_full_review_and_k13_plan.md` | K14 review and K13 plan |
| `reports/k13_full_review_and_k15_plan.md` | K13 review and K15 plan |
| `reports/k15_full_review_and_k16_plan.md` | K15 review and K16 plan |
| `reports/k16_full_review_and_k17_smoke_plan.md` | K16 review and K17 smoke plan |
| `reports/k17_full_review_and_k18_evidence_package_report.md` | K17 full review and K18 package |
| `reports/k11_k18_acml_evidence_package.md` | K18 final evidence package |
| `reports/ATL_ACML_research_full_archive_20260630.md` | this full archive |

### 5.3 Main Execution Scripts

| script | role |
| --- | --- |
| `scripts/run_k11_full.cmd` | K11 full |
| `scripts/run_k12_keyframe_ablation_full.cmd` | K12 full |
| `scripts/run_k13_semantic_aux_ablation_full.cmd` | K13 full |
| `scripts/run_k14_risk_control_full.cmd` | K14 full |
| `scripts/run_k15_robustness_hard_negative_full.cmd` | K15 full |
| `scripts/run_k16_fewshot_full.cmd` | K16 full |
| `scripts/run_k17_deployment_full.cmd` | K17 full |
| `scripts/run_k18_acml_package_full.cmd` | K18 evidence package |

### 5.4 Newly Added K16-K18 Scripts

| script | role |
| --- | --- |
| `scripts/123_make_k16_fewshot_splits.py` | K16 few-shot split generator |
| `scripts/124_run_k16_fewshot.py` | K16 train/eval runner |
| `scripts/125_eval_k16_fewshot.py` | K16 aggregation, including recall-1 operating points |
| `scripts/126_k17_deployment_report.py` | K17 ONNX export/benchmark report |
| `scripts/88_make_k11_k18_acml_package.py` | K18 canonical evidence package generator |

---

## 6. Claim Boundary for Manuscript or Follow-Up Analysis

### Supported

- `saliency_k8` recovers P0 under full LOAO K12.
- K14 layered policy is a valid development-stage notify/stop tradeoff.
- ONNX FP32 CPU artifact latency and size are reportable.
- ONNX INT8 QLinear CPU artifact latency and size are reportable for the selected saliency_k8 TCN source run.

### Supported only as supplementary

- K16 few-shot experiments show scarce-label behavior but are unstable at default threshold.
- Semantic labels support audit and interpretability, not causal proof.
- Hard-negative review identifies high-priority safe events for future manual inspection.

### Not supported

- Current semantic auxiliary labels cause `saliency_k8` improvement.
- Model is robust to perturbations.
- Field-certified `0.001` false-alarm risk.
- Replay/live equivalence.
- FP16 speedup.
- INT8 ConvInteger PTQ speedup.

---

## 7. Recommended Next Analysis

### 7.1 Manuscript Assembly

Use this structure:

1. Dataset and task: `table1_dataset_updated.csv`.
2. Original baseline context: `table2_original_full_run_context.csv`.
3. Main representation result: K12 `saliency_k8`.
4. Policy layer: K14 layered notification/stop result.
5. Negative controls and limitations: K13, K15, K16.
6. Deployment artifact result: K17.
7. Claim boundary: `table_k18_claim_checklist.csv`.

### 7.2 Optional Future Experiments

If more experiments are desired, the most useful next work is not another generic training sweep. Prioritize:

- replay/live domain-gap quantification;
- manual review of `safe:portatl_safe_0197` and other top hard negatives;
- perturbation-aware or hard-negative-aware training;
- saliency-frame-aligned semantic relabeling if semantic causality remains a research goal;
- independent validation on newly collected ATL alarm/safe events.

### 7.3 Suggested Abstract-Level Claim

Safe claim:

> In rare ATL LiDAR alarm detection, saliency-guided 8-keyframe event representation recovers a previously missed hard alarm under full leave-one-alarm-out evaluation. A layered operating policy reduces false-stop exposure while preserving notification recall in offline evaluation. Deployment artifacts show measured CPU latency improvements for ONNX FP32 and INT8 QLinear, while perturbation stress and replay/live validation remain open limitations.

Unsafe claims to avoid:

- "field-certified false alarm risk";
- "robust to sensor noise";
- "semantic labels explain the improvement";
- "online replay/live equivalent";
- "FP16/ConvInteger INT8 speedup".

---

## 8. Reproducibility Pointers

Manual full commands already completed:

```cmd
cmd /c scripts\run_k11_full.cmd
cmd /c scripts\run_k12_keyframe_ablation_full.cmd
cmd /c scripts\run_k14_risk_control_full.cmd
cmd /c scripts\run_k13_semantic_aux_ablation_full.cmd
cmd /c scripts\run_k15_robustness_hard_negative_full.cmd
cmd /c scripts\run_k16_fewshot_full.cmd
cmd /c scripts\run_k17_deployment_full.cmd
cmd /c scripts\run_k18_acml_package_full.cmd
```

Conda environment:

- `atl_lidar`

Important deployment artifacts:

- `runs/k11_best/model.onnx`
- `runs/k11_best/model_int8_qlinear.onnx`
- `runs/k11_best/source_run.json`

Important source run:

- `runs/k12_keyframe_ablation_saliency_k8_tcn_seed0_fold00`

---

## 9. Final Status

The K11-K18 experimental route is complete as an evidence package. The project is ready for manuscript/report assembly or a new validation phase focused on domain gap and hard-negative robustness.

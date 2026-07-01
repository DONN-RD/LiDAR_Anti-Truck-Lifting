# ATL ACML Next-Phase Progress and Gap Summary

Date: 2026-06-29

Scope: review current artifacts against `ATL_ACML_agent_next_phase_safety_study_guide.md`, summarize the available evidence, identify deviations, and define the next research step. This report uses existing local outputs only and does not modify raw data.

## 1. Executive Summary

The project has moved from the original broad ACML matrix into a more defensible rare-event safety evidence chain. The current strongest event-level evidence is the human-confirmed semantic multi-task route:

- The original full ACML comparison does not support the claim that the proposed semantic-motion framework uniformly beats ATL CNN1D. ATL CNN1D remains the strongest mean BA/AUPRC baseline in the original full run.
- Human-confirmed beam-level semantic labels now exist for 63 events, 315 keyframes, and 226800 beams. This corrects the earlier "semantic gold unavailable" limitation, but the labels cover selected keyframes rather than all frames.
- The K5 LOAO semantic-aux model improves held-out alarm coverage from 11/13 to 12/13 versus the event-only model at the same 9/520 false alarms.
- The remaining P0 hard alarm is `alarm:portatl_alarm_0001`. It is missed by fixed-keyframe event-only, fixed-keyframe semantic-aux, hard-weight training, and fixed-keyframe CNN/TCN/Transformer diagnostics.
- The latest K10 saliency-keyframe diagnostic is promising: saliency-keyframe TCN recovers P0 with score 0.970039 and 1/40 false alarms in fold00. CNN and Transformer saliency variants still miss P0. This is a focused P0 diagnostic, not yet a full LOAO result.

Main conclusion: the guide's main safety-learning direction is still valid, but the research should now pivot from hard weighting toward saliency/keyframe representation validation under full LOAO. The next publishable question is whether saliency-keyframe TCN keeps P0 recovery across the complete leave-one-alarm-out protocol without materially increasing false alarms.

## 2. Data and Artifact Snapshot

| Item | Current status |
| --- | --- |
| ATL events | 213 total: 13 alarm, 200 safe |
| Event labels | Manual folder-level alarm/safe labels |
| Original full run | `acml_full_20260626_102640` |
| Semantic gold subset | Human-confirmed semantic labels for 63 events, 315 keyframes |
| Semantic gold beams | 226800 beams |
| Full pseudo semantic rows | 766800 rows over all 213 events and 1041 keyframes |
| Fixed keyframes | `processed/atl_keyframe_index.csv`, normalized-progress fallback |
| Saliency keyframes | `processed/atl_keyframe_index_saliency.csv`, label-free bin saliency |
| Physical height | Unresolved; `csharp_container_height_mm` is constant 2600 |
| Raw data mutation | None in the current phase |

## 3. Guide Alignment and Deviations

| Guide phase | Current status | Deviation or remaining gap |
| --- | --- | --- |
| J0 freeze existing run | Completed. Existing full run was indexed and audited. | No major gap. |
| J1 height decoder audit | Completed audit and validation. Height remains unresolved. | Major gap: no validated physical height or detection-height latency. All keyframe work uses fallback progress or saliency. |
| J2 event-length leakage and keyframe fallback | Completed. Leakage is strong; fixed keyframes were generated. | Fixed keyframes reduce one leakage path, but saliency keyframes still require full LOAO validation to ensure no new bias. |
| J3 weak semantics and gold subset | Completed, with corrected label status. | Guide originally treated semantic gold as missing; user confirmed labels, so current work uses LLM-assisted, human-confirmed semantic gold. Scope remains 315 keyframes, not all frames. |
| J4 operating curve and exact risk | Completed. Exact risk boundaries available. | No model reaches certification-level 0.001 risk bounds with current sample size. |
| J5 layered safety fusion | Smoke and calibration evidence exist. | Still not a final deployment-ready layered safety system. Full fusion policy should be rerun after saliency LOAO if saliency is accepted. |
| J6 counterfactual augmentation | Smoke/training-only artifacts exist. | Not yet a main result. Synthetic data has not produced a validated real-test improvement. |
| J7 few-shot, ablation, LOAO | Semantic K4/K5/K9/K10 evidence is substantial. | Few-shot remains less mature. LOAO exists for fixed-keyframe semantic-aux, but not yet for saliency-keyframe TCN. |
| J8 hard negatives and robustness | K6 hard-case audit, K7 hard-weight, and K8 fusion exist. | Hard weighting was rejected. K8 fusion is post-hoc exploratory and still misses P0. |
| J9 deployment | ONNX FP32 latency measured; INT8 unsupported. | Do not claim INT8 speedup because ConvInteger PTQ benchmark is unsupported. |
| J10 final tables/data card/claims | Data card and claim checklist exist. | They should be updated after K10/K11 because the semantic route has advanced beyond the earlier next-phase status table. |

## 4. Current Evidence by Research Question

### 4.1 Does the new framework beat the original baselines?

Not as a broad claim.

From `reports/framework_comparison_acml_full_20260626_102640.md`:

| Family | Mean recall | Mean FAR | Mean BA | Mean AUPRC |
| --- | ---: | ---: | ---: | ---: |
| ATL CNN1D | 0.800 | 0.010 | 0.895 | 0.947 |
| Ours semantic-motion | 0.800 | 0.015 | 0.892 | 0.918 |

Interpretation: the original proposed semantic-motion model is competitive and interpretable, but it does not uniformly outperform ATL CNN1D. The paper claim must remain bounded.

### 4.2 Are semantic labels reliable enough to support supervised semantic evidence?

Yes, within the confirmed subset.

From `reports/pseudo_label_quality.md` and the K1 deep audit:

| Metric | Value |
| --- | ---: |
| Matched semantic beams | 226800 |
| Pseudo vs human-confirmed accuracy | 0.9859 |
| Macro F1 | 0.9854 |
| Mean IoU | 0.9715 |

Boundary: these are beam-level single-line profile semantics. They are not 3D instance labels and do not cover every frame from all events.

### 4.3 Can a learned semantic beam head reproduce the semantic structure?

Partially.

From `reports/tables/table_semantic_beam_head_metrics.csv`:

| Class | F1 | IoU | Interpretation |
| --- | ---: | ---: | --- |
| container | 0.9730 | 0.9475 | strong |
| chassis | 0.9567 | 0.9169 | strong |
| ground | 0.9528 | 0.9099 | strong |
| noise | 0.8042 | 0.6725 | usable |
| unknown | 0.8635 | 0.7598 | usable |
| wheel | 0.0388 | 0.0198 | weak rare class |
| gap | 0.1302 | 0.0696 | weak rare class |

Interpretation: the beam head supports semantic supervision for dominant profile regions, but wheel/gap are not solved. Avoid all-class segmentation claims.

### 4.4 Does semantic auxiliary learning improve event detection?

Yes in the fixed-keyframe LOAO protocol, but not enough for an all-alarm solution.

From `reports/tables/table_semantic_multitask_loao_summary.csv`:

| Policy | Alarm detected | False alarms | Recall | FAR | BA |
| --- | --- | --- | ---: | ---: | ---: |
| event_only_default05 | 11/13 | 9/520 | 0.846154 | 0.017308 | 0.914423 |
| semantic_aux_default05 | 12/13 | 9/520 | 0.923077 | 0.017308 | 0.952885 |
| semantic_confirm_event05_aux_margin | 10/13 | 4/520 | 0.769231 | 0.007692 | 0.880769 |

Interpretation: semantic auxiliary supervision rescues one held-out alarm relative to event-only at the same false-alarm count. The stricter semantic-confirm margin reduces false alarms but is too strict as the primary notification gate.

### 4.5 What is the remaining hard case?

The dominant hard case is:

```text
alarm:portatl_alarm_0001
```

Fixed-keyframe K5 semantic-aux score: 0.080591.

Threshold lowering alone is not clean: lowering the semantic-aux threshold to catch this event changes the K5 result from 12/13 alarms and 9/520 false alarms to 13/13 alarms and 25/520 false alarms.

K6 profile/control analysis suggests P0 is not isolated in aggregate profile or semantic-ratio space. The likely problem is subtler temporal/keyframe representation, not a simple label error or a simple threshold problem.

### 4.6 Did hard-case weighting solve P0?

No. K7 should remain rejected as a main notification model.

From `reports/tables/table_semantic_multitask_loao_hard_weight_summary.csv`:

| Policy | Alarm detected | False alarms | Recall | FAR | BA |
| --- | --- | --- | ---: | ---: | ---: |
| hard_weight semantic_aux_default05 | 9/13 | 6/520 | 0.692308 | 0.011538 | 0.840385 |
| hard_weight semantic_confirm_event05_aux_margin | 7/13 | 3/520 | 0.538462 | 0.005769 | 0.766346 |

K7 still misses P0 and newly misses additional alarms. It reduces false alarms by becoming too conservative.

### 4.7 Did two-model fusion solve P0?

No. K8 improves false alarms at the same alarm coverage but remains post-hoc and still misses P0.

From `reports/tables/table_semantic_k8_hard_weight_fusion_summary.csv`:

| Policy | Alarm detected | False alarms | Recall | FAR | BA |
| --- | --- | --- | ---: | ---: | ---: |
| base_semantic_default05 | 12/13 | 9/520 | 0.923077 | 0.017308 | 0.952885 |
| base_semantic05_and_hard_gate_0p1 | 12/13 | 7/520 | 0.923077 | 0.013462 | 0.954808 |

Boundary: this is exploratory development evidence. It is not deployment evidence and not an all-alarm solution.

### 4.8 Did architecture alone solve P0?

No for fixed keyframes.

From K9 fixed-keyframe P0 diagnostics:

| Run | P0 score | Detected | False alarms |
| --- | ---: | --- | --- |
| K5 CNN baseline | 0.080591 | no | 1/40 |
| K9 CNN | 0.225960 | no | 1/40 |
| K9 TCN | 0.014260 | no | 1/40 |
| K9 Transformer | 0.144163 | no | 1/40 |

Interpretation: changing temporal encoder without changing representation does not recover P0.

### 4.9 Did saliency keyframes help P0?

Yes, for the P0 fold00 diagnostic with TCN.

From `reports/tables/table_semantic_k10_p0_saliency_keyframe_full.csv`:

| Run | Model | P0 score | Detected | False alarms | Semantic macro F1 |
| --- | --- | ---: | --- | ---: | ---: |
| fixed K5 baseline | cnn | 0.080591 | no | 1/40 | 0.390269 |
| saliency CNN | cnn | 0.219193 | no | 0/40 | 0.390189 |
| saliency TCN | tcn | 0.970039 | yes | 1/40 | 0.526433 |
| saliency Transformer | transformer | 0.110231 | no | 2/40 | 0.438477 |

Interpretation: this is the first evidence that P0 can be recovered without simply lowering thresholds. The recovery depends on both saliency keyframes and TCN in the current fold00 diagnostic. It should trigger full LOAO saliency-keyframe validation, not a general claim that TCN or saliency is best.

## 5. Safety and Statistical Boundaries

The field-level target remains unsupported by current sample size.

From `reports/exact_risk_report.md`:

| Target | Zero-failure samples required at 95 percent confidence | Current per-seed test samples |
| --- | ---: | ---: |
| miss <= 0.001 | 2995 | 3 alarm events per seed |
| false alarm <= 0.001 | 2995 | 40 safe events per seed |

From K5 LOAO:

| Policy | Miss upper95 | FAR upper95 |
| --- | ---: | ---: |
| event_only_default05 | 0.410099 | 0.030008 |
| semantic_aux_default05 | 0.316340 | 0.030008 |
| semantic_confirm_event05_aux_margin | 0.494650 | 0.017516 |

Interpretation: observed LOAO performance is useful for model development and failure analysis, but current data cannot certify field miss or false-alarm probability below 0.001.

## 6. Main Deviations From the Guide

1. Height remains unresolved. The guide expected replay-derived hoist height to support key-height sampling and detection-height latency. Current evidence only supports normalized-progress or saliency fallback keyframes.

2. Semantic label status changed. The guide originally treated semantic gold as absent or incomplete. The user later confirmed the semantic labels, so the current correct status is human-confirmed semantic gold with LLM-assisted prelabel provenance.

3. The research route expanded into K-phase hard-case diagnostics. This is a justified extension of J7/J8 because K5 exposed a single dominant hard alarm, but it is beyond the original linear guide sequence.

4. Hard weighting was tested and rejected. It should not remain part of the main method except as negative evidence.

5. K8 fusion is post-hoc. It may inform future safety fusion, but it is not a pre-registered or deployment-ready policy.

6. K10 saliency evidence is P0 fold00 only. It is promising but not yet a full LOAO result.

7. Deployment evidence remains FP32-only. INT8 PTQ is unsupported in the current ONNX Runtime path due ConvInteger implementation limits.

8. Few-shot and counterfactual augmentation are still weaker than the semantic LOAO evidence. They should not be emphasized until real held-out gains are demonstrated.

## 7. Current Defensible Claims

The following claims are currently defensible:

- The dataset has 213 ATL events with 13 manually labeled alarm events and 200 safe events.
- The original full-run semantic-motion framework is competitive but does not uniformly outperform ATL CNN1D.
- Human-confirmed beam-level semantic labels are available for 63 events and 315 keyframes.
- Beam-level semantic structure is learnable for dominant classes, while wheel and gap remain weak.
- Fixed-keyframe semantic auxiliary learning improves LOAO held-out alarm coverage from 11/13 to 12/13 without increasing false alarms versus event-only.
- P0 remains the key unresolved fixed-keyframe failure.
- Hard-case weighting is not an acceptable main model.
- Saliency-keyframe TCN can recover P0 in a focused fold00 diagnostic.
- Current sample size cannot certify 0.001 field risk.

The following claims remain unsupported:

- Current data certifies field miss or false-alarm probability below 0.001.
- Transformer is the best model.
- Semantic-motion uniformly outperforms ATL CNN1D.
- Hard weighting improves robustness.
- INT8 deployment is faster.
- Full all-frame semantic segmentation is solved.
- K10 saliency-keyframe TCN is the final best model before full LOAO validation.

## 8. Recommended Next Step

The next phase should be K11 full saliency-keyframe LOAO validation.

Minimum design:

1. Use `processed/atl_keyframe_index_saliency.csv`.
2. Run leave-one-alarm-out over all 13 alarm folds.
3. Train at least semantic-aux TCN, because only saliency TCN recovered P0 in K10.
4. Include saliency CNN as a control if runtime permits.
5. Compare directly against K5 fixed-keyframe semantic-aux and K8 post-hoc fusion.
6. Keep test sets real only; do not add synthetic data to validation or test.
7. Report alarm detected, false alarms, threshold curve, exact bounds, and hard-case list.

Acceptance criteria:

- Primary useful outcome: P0 is recovered in full LOAO without false alarms materially exceeding the K5 semantic-aux baseline of 9/520.
- Strong outcome: 13/13 alarms with false alarms near or below 9/520.
- If P0 is recovered only with a large false-alarm increase, report it as representation evidence but not a deployment policy.
- If saliency TCN fails full LOAO despite fold00 recovery, move to richer event-level temporal features or more than 5 keyframes.

Recommended claim after K11, if successful:

```text
Saliency-guided keyframe selection improves recovery of the previously missed hard alarm under LOAO while preserving a low false-alarm operating region.
```

Avoid:

```text
Saliency TCN solves ATL detection.
TCN is the best architecture.
The system is field-certified.
```

## 9. Files Used for This Review

- `ATL_ACML_agent_next_phase_safety_study_guide.md`
- `.agent/AGENT_MEMORY.md`
- `.agent/AGENT_MEMORY_NEXT.md`
- `docs/RUNBOOK.md`
- `reports/framework_comparison_acml_full_20260626_102640.md`
- `reports/pseudo_label_quality.md`
- `reports/exact_risk_report.md`
- `reports/event_length_leakage_audit.md`
- `reports/height_decoder_validation.md`
- `reports/tables/table_semantic_beam_head_metrics.csv`
- `reports/tables/table_semantic_multitask_atl_multiseed_summary.csv`
- `reports/tables/table_semantic_multitask_k4_risk_bounds.csv`
- `reports/tables/table_semantic_multitask_loao_summary.csv`
- `reports/tables/table_semantic_multitask_loao_hard_weight_summary.csv`
- `reports/tables/table_semantic_k8_hard_weight_fusion_summary.csv`
- `reports/tables/table_semantic_k10_p0_saliency_keyframe_full.csv`


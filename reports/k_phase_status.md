K11 saliency LOAO splits generated from <REPO_ROOT>\processed\atl_keyframe_index_saliency.csv: 2 folds
K11 saliency LOAO training completed: model=tcn, seed=0, folds=2
K11 saliency LOAO summary generated from 2 run dirs
K11 saliency LOAO splits generated from <REPO_ROOT>\processed\atl_keyframe_index_saliency.csv: 39 folds
K11 saliency LOAO training completed: model=tcn, seed=0, folds=13
K11 saliency LOAO training completed: model=tcn, seed=1, folds=13
K11 saliency LOAO training completed: model=tcn, seed=2, folds=13
K11 saliency LOAO training completed: model=cnn, seed=0, folds=13
K11 saliency LOAO summary generated from 52 run dirs
K12 keyframe ablation indices generated: fixed_k5,saliency_k5,saliency_k8,saliency_window_k12
K11 saliency LOAO splits generated from <REPO_ROOT>\processed\atl_keyframe_index_saliency.csv: 2 folds
K11 saliency LOAO training completed: model=tcn, seed=0, folds=1
K11 saliency LOAO training completed: model=tcn, seed=0, folds=1
K11 saliency LOAO training completed: model=tcn, seed=0, folds=1
K11 saliency LOAO training completed: model=tcn, seed=0, folds=1
K12 keyframe ablation training completed: model=tcn, variants=fixed_k5,saliency_k5,saliency_k8,saliency_window_k12, split=processed\splits\k11_saliency_loao_seed0.json
K12 keyframe ablation summary generated from 4 run dirs
K12 phase transition report finalized: reports\k11_to_k12_phase_transition_report.md; runbook and memory updated.
K11 full reviewed: TCN seeds 0/1/2 all miss P0; CNN seed0 detects P0 but false alarms are 28/520. K11 does not meet guide success criteria.
K12 smoke completed: cmd /c scripts\run_k12_keyframe_ablation_smoke.cmd passed; smoke is pipeline evidence only because all variants false-alarm 10/10 safe samples.
K12 next manual full command: cmd /c scripts\run_k12_keyframe_ablation_full.cmd
K12 keyframe ablation summary generated from 4 run dirs
K12 current pointer: smoke passed, no performance decision yet; user should run cmd /c scripts\run_k12_keyframe_ablation_full.cmd next.
K12 full reviewed: saliency_k8 is primary candidate with 13/13 alarms, 18/520 false alarms, P0 recovered; K12 is representation success but policy semi-success.
K14 smoke completed: saliency_k8 recall1 threshold 0.911110818 gives 13/13 and 13/520; layered notify=0.911110818 stop=0.971397400 gives notify 13/13 with 13/520 and stop 11/13 with 9/520.
K14 next manual full command: cmd /c scripts\run_k14_risk_control_full.cmd
K12 keyframe ablation indices generated: fixed_k5,uniform_k5,saliency_k5,saliency_k8,saliency_window_k12
K11 saliency LOAO splits generated from <REPO_ROOT>\processed\atl_keyframe_index_saliency.csv: 39 folds
LOAO training completed: prefix=k12_keyframe_ablation_fixed_k5, model=tcn, seed=0, folds=13
LOAO training completed: prefix=k12_keyframe_ablation_uniform_k5, model=tcn, seed=0, folds=13
LOAO training completed: prefix=k12_keyframe_ablation_saliency_k5, model=tcn, seed=0, folds=13
LOAO training completed: prefix=k12_keyframe_ablation_saliency_k8, model=tcn, seed=0, folds=13
LOAO training completed: prefix=k12_keyframe_ablation_saliency_window_k12, model=tcn, seed=0, folds=13
K12 keyframe ablation training completed: model=tcn, variants=fixed_k5,uniform_k5,saliency_k5,saliency_k8,saliency_window_k12, split=processed\splits\k11_saliency_loao_seed0.json
K12 keyframe ablation summary generated from 65 run dirs
K12 keyframe ablation summary generated from 65 run dirs
K14 risk operating report generated: reports\k14_risk_control_report_smoke.md
K14 risk operating report generated: reports\k14_risk_control_report_smoke.md
K14 risk operating report generated: reports\k14_risk_control_report_smoke.md
K12/K14 current pointer: K12 full makes saliency_k8 the main candidate; K14 smoke passed; next manual command is cmd /c scripts\run_k14_risk_control_full.cmd
K14 full reviewed: saliency_k8 recall1 threshold 0.911110818 gives 13/13 and 13/520; layered notify/stop policy gives notify 13/13 with 13/520 and stop 11/13 with 9/520.
K13 smoke completed: semantic alignment audit shows saliency_k8 has only 19/315 exact gold-frame matches and 29/315 within-one-frame matches; K13 must test event_only/human/shuffled before semantic-causality claims.
K13 next manual full command: cmd /c scripts\run_k13_semantic_aux_ablation_full.cmd
K14 risk operating report generated: reports\k14_risk_control_report.md
K13 semantic assets generated for saliency_k8: shuffled=labels\k13_gold_label_tasks_shuffled_event_seed0.jsonl
K11 saliency LOAO splits generated from <REPO_ROOT>\processed\atl_keyframe_index_saliency.csv: 2 folds
LOAO training completed: prefix=k13_semantic_aux_ablation_saliency_k8_event_only, model=tcn, seed=0, folds=1
LOAO training completed: prefix=k13_semantic_aux_ablation_saliency_k8_human_semantic_aux, model=tcn, seed=0, folds=1
LOAO training completed: prefix=k13_semantic_aux_ablation_saliency_k8_shuffled_semantic_aux, model=tcn, seed=0, folds=1
K13 semantic auxiliary ablation training completed: keyframe=saliency_k8, model=tcn, seed=0, variants=event_only,human_semantic_aux,shuffled_semantic_aux
K13 semantic auxiliary ablation summary generated from 3 run dirs
K13 semantic auxiliary ablation summary generated from 3 run dirs
Current pointer: K14 full reviewed; K13 smoke passed; next manual command is cmd /c scripts\run_k13_semantic_aux_ablation_full.cmd
K13 full reviewed: event_only saliency_k8 gives 13/13 and P0 yes but 31/520 false alarms; human semantic aux gives 11/13 and misses P0; shuffled gives 12/13 and misses P0. Claim should be keyframe representation, not current semantic causal benefit.
K15 smoke completed: true tensor perturbation re-inference path works; top fold00 hard negative is safe:portatl_safe_0197 with score 0.988746 and close P0-neighbor status.
K15 next manual full command: cmd /c scripts\run_k15_robustness_hard_negative_full.cmd
K13 semantic assets generated for saliency_k8: shuffled=labels\k13_gold_label_tasks_shuffled_event_seed0.jsonl
K11 saliency LOAO splits generated from <REPO_ROOT>\processed\atl_keyframe_index_saliency.csv: 39 folds
LOAO training completed: prefix=k13_semantic_aux_ablation_saliency_k8_event_only, model=tcn, seed=0, folds=13
LOAO training completed: prefix=k13_semantic_aux_ablation_saliency_k8_human_semantic_aux, model=tcn, seed=0, folds=13
LOAO training completed: prefix=k13_semantic_aux_ablation_saliency_k8_shuffled_semantic_aux, model=tcn, seed=0, folds=13
K13 semantic auxiliary ablation training completed: keyframe=saliency_k8, model=tcn, seed=0, variants=event_only,human_semantic_aux,shuffled_semantic_aux
K13 semantic auxiliary ablation summary generated from 39 run dirs
K15 robustness and hard-negative report generated: reports\k15_robustness_hard_negative_report_smoke.md
K15 robustness and hard-negative report generated: reports\k15_robustness_hard_negative_report_smoke.md
Current pointer: K13 full supports saliency_k8 representation claim, not semantic-causality claim; K15 smoke passed; next manual command is cmd /c scripts\run_k15_robustness_hard_negative_full.cmd
K15 robustness and hard-negative report generated: reports\k15_robustness_hard_negative_report.md
K14 risk operating report generated: reports\k14_risk_control_k13_semantic_report.md
K16 few-shot splits generated: 1 split files
LOAO training completed: prefix=k16_fewshot_saliency_k8_event_only, model=tcn, seed=0, folds=1
K16 few-shot training completed: split_json=processed\splits\k16_fewshot_saliency_k8_seed0.json, modes=event_only, models=tcn
K16 few-shot report generated: runs=1, tag=_smoke
K15 full reviewed: saliency_k8 remains primary but K15 exposes perturbation fragility; hard-negative priority is safe:portatl_safe_0197.
K16 smoke completed and documented: reports\k16_smoke_review_and_full_plan.md. Next manual command: cmd /c scripts\run_k16_fewshot_full.cmd
K16 full reviewed: default-threshold few-shot recall is unstable; use K16 only as supplementary scarce-label evidence.
K17 smoke completed: ONNX FP32 measured, FP16 unsupported without onnxconverter_common, INT8 QLinear measured in smoke; next manual command is cmd /c scripts\run_k17_deployment_full.cmd
K16 few-shot splits generated: 12 split files
LOAO training completed: prefix=k16_fewshot_saliency_k8_event_only, model=tcn, seed=0, folds=4
K16 few-shot training completed: split_json=processed\splits\k16_fewshot_saliency_k8_seed0.json, modes=event_only, models=tcn
LOAO training completed: prefix=k16_fewshot_saliency_k8_event_only, model=tcn, seed=1, folds=4
K16 few-shot training completed: split_json=processed\splits\k16_fewshot_saliency_k8_seed1.json, modes=event_only, models=tcn
LOAO training completed: prefix=k16_fewshot_saliency_k8_event_only, model=tcn, seed=2, folds=4
K16 few-shot training completed: split_json=processed\splits\k16_fewshot_saliency_k8_seed2.json, modes=event_only, models=tcn
K16 few-shot report generated: runs=12, tag=full
K16 few-shot splits generated: 12 split files
LOAO training completed: prefix=k16_fewshot_saliency_k8_event_only, model=tcn, seed=0, folds=4
K16 few-shot training completed: split_json=processed\splits\k16_fewshot_saliency_k8_seed0.json, modes=event_only, models=tcn
LOAO training completed: prefix=k16_fewshot_saliency_k8_event_only, model=tcn, seed=1, folds=4
K16 few-shot training completed: split_json=processed\splits\k16_fewshot_saliency_k8_seed1.json, modes=event_only, models=tcn
LOAO training completed: prefix=k16_fewshot_saliency_k8_event_only, model=tcn, seed=2, folds=4
K16 few-shot training completed: split_json=processed\splits\k16_fewshot_saliency_k8_seed2.json, modes=event_only, models=tcn
K16 few-shot report generated: runs=12, tag=full
K17 deployment report generated: reports\k17_deployment_report_smoke.md, rows=4
K16 few-shot report generated: runs=12, tag=full
K17 full reviewed: ONNX FP32 measured p50=1.685750 ms, INT8 QLinear measured p50=1.470550 ms, FP16 unsupported; artifact benchmark only.
K18 ACML evidence package generated: reports\k11_k18_acml_evidence_package.md and reports\k17_full_review_and_k18_evidence_package_report.md
K17 deployment report generated: reports\k17_deployment_report.md, rows=4
K18 ACML evidence package generated: <REPO_ROOT>\reports\k11_k18_acml_evidence_package.md
Full research archive generated: reports\ATL_ACML_research_full_archive_20260630.md
K18 ACML evidence package generated: <REPO_ROOT>\reports\k11_k18_acml_evidence_package.md
K18 ACML evidence package generated: <REPO_ROOT>\reports\k11_k18_acml_evidence_package.md

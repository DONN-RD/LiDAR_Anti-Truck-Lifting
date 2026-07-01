# RUNBOOK

This file records commands that must work.

Environment check:
conda run -n atl_lidar --no-capture-output python -u scripts\00_env_check.py --config configs\paths.yaml

Phase A report:
reports\00_env_check.md

Phase B smoke manifest:
conda run -n atl_lidar --no-capture-output python -u scripts\01_make_manifest.py --config configs\paths.yaml --limit-files 200

Phase B report:
reports\01_data_audit.md

Phase C replay probe:
conda run -n atl_lidar --no-capture-output python -u scripts\02_probe_replay.py --config configs\paths.yaml

Phase C smoke height decode:
conda run -n atl_lidar --no-capture-output python -u scripts\03_decode_heights.py --config configs\paths.yaml --manifest processed\atl_manifest.csv --limit-events 5

Phase C reports:
reports\02_replay_probe.md
reports\03_decode_heights.md

Phase D ATL preprocess smoke:
conda run -n atl_lidar --no-capture-output python -u scripts\04_preprocess_atl.py --config configs\paths.yaml --limit-events 8

Phase D FROG preprocess smoke:
conda run -n atl_lidar --no-capture-output python -u scripts\05_preprocess_frog.py --config configs\paths.yaml --limit-scans 2048

Phase D split smoke:
conda run -n atl_lidar --no-capture-output python -u scripts\06_make_splits.py --config configs\paths.yaml --seed-list 0

Phase D label task smoke:
conda run -n atl_lidar --no-capture-output python -u scripts\07_export_label_tasks.py --config configs\paths.yaml --limit-events 20 --key-heights-mm 0 300 500 650 800

Phase D reports:
reports\04_preprocess_atl.md
reports\05_preprocess_frog.md
reports\06_splits.md
reports\07_label_tasks.md

Phase E rule baseline smoke:
conda run -n atl_lidar --no-capture-output python -u scripts\10_eval_rule_baseline.py --config configs\paths.yaml --split processed\splits\seed0_smoke.json

Phase E classical baseline smoke:
conda run -n atl_lidar --no-capture-output python -u scripts\11_train_classical_baseline.py --config configs\paths.yaml --split processed\splits\seed0_smoke.json

Phase E reports:
reports\10_rule_baseline.md
reports\11_classical_baseline.md
reports\tables\table_rule_baseline.csv
reports\tables\table_classical_baseline.csv

Phase F FROG SSL smoke:
conda run -n atl_lidar --no-capture-output python -u scripts\20_pretrain_frog_ssl.py --config configs\paths.yaml --seed 0 --limit-scans 2048 --epochs 1 --max-steps 20 --batch-size 8 --run-name frog_ssl_smoke

Phase F outputs:
runs\frog_ssl_smoke\best.pt
runs\frog_ssl_smoke\last.pt
runs\frog_ssl_smoke\metrics.csv

Phase G ATL train smoke:
conda run -n atl_lidar --no-capture-output python -u scripts\30_train_atl.py --config configs\paths.yaml --model cnn_tcn --seed 0 --epochs 1 --max-steps 20 --batch-size 8 --limit-events-per-class 4 --run-name atl_cnn_tcn_smoke

Phase G ATL eval smoke:
conda run -n atl_lidar --no-capture-output python -u scripts\31_eval_atl.py --config configs\paths.yaml --run-dir runs\atl_cnn_tcn_smoke

Phase G outputs:
runs\atl_cnn_tcn_smoke\best.pt
runs\atl_cnn_tcn_smoke\metrics.json
runs\atl_cnn_tcn_smoke\predictions.csv
runs\atl_cnn_tcn_smoke\confusion_matrix.csv

Phase H ACML matrix smoke:
conda run -n atl_lidar --no-capture-output python -u scripts\40_run_acml_matrix.py --paths configs\paths.yaml --config configs\acml_smoke.yaml --run-name acml_smoke

Phase H ACML tables:
conda run -n atl_lidar --no-capture-output python -u scripts\41_make_acml_tables.py --paths configs\paths.yaml --run-root runs --out reports\tables

Phase H ACML figures:
conda run -n atl_lidar --no-capture-output python -u scripts\42_make_acml_figures.py --paths configs\paths.yaml --run-root runs --out paper\figures

Phase H outputs:
runs\acml_smoke_matrix.json
reports\acml_summary.md
reports\tables\table1_dataset.csv
reports\tables\table2_main_results.csv
reports\tables\table3_fewshot.csv
reports\tables\table4_ablation.csv
reports\tables\table5_deployment.csv
reports\tables\table6_robustness.csv
paper\figures\fig3_fewshot_curve.png
paper\figures\fig4_alarm_recall_vs_false_alarm.png
paper\figures\fig5_detection_height_latency.png
paper\figures\fig8_deployment_latency.png

Phase I ONNX export smoke:
conda run -n atl_lidar --no-capture-output python -u scripts\50_export_onnx.py --config configs\paths.yaml --run-dir runs\atl_cnn_tcn_smoke --out runs\atl_cnn_tcn_smoke\model.onnx

Phase I INT8 quantization smoke:
conda run -n atl_lidar --no-capture-output python -u scripts\51_quantize_onnx.py --config configs\paths.yaml --onnx runs\atl_cnn_tcn_smoke\model.onnx --method int8_ptq

Phase I edge benchmark smoke:
conda run -n atl_lidar --no-capture-output python -u scripts\52_benchmark_edge.py --config configs\paths.yaml --onnx runs\atl_cnn_tcn_smoke\model.onnx --repeats 50 --batch-size 1

Phase I outputs:
runs\atl_cnn_tcn_smoke\model.onnx
runs\atl_cnn_tcn_smoke\model.int8.onnx
runs\atl_cnn_tcn_smoke\latency_report.json
reports\50_onnx_export.json
reports\51_quantize_onnx.json
reports\52_benchmark_edge.json
reports\tables\table5_deployment.csv
paper\tables\table5_deployment.tex

Smoke run:
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\run_acml_smoke.ps1

Full run:
cmd /c scripts\run_acml_full.cmd

Full preprocessing only:
cmd /c scripts\run_acml_full_preprocess.cmd

PowerShell wrapper for full run:
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\run_acml_full.ps1

Resume latest completed matrix from export:
cmd /c scripts\run_acml_full_resume.cmd

Resume latest completed matrix from final benchmark and report generation:
cmd /c scripts\run_acml_full_resume.cmd --start-at benchmark

Full run notes:
- scripts\run_acml_full.cmd is the preferred user-facing full execution script.
- A fresh scripts\run_acml_full.cmd run now starts at full manifest, height decode, ATL/FROG preprocessing, 5-seed split generation, and label-task export before training.
- scripts\run_acml_full_preprocess.cmd runs only full preprocessing and split generation, without starting training.
- scripts\run_acml_full.ps1 is now only a thin wrapper around scripts\run_acml_full.cmd.
- scripts\run_acml_full_resume.cmd resumes from the newest runs\*_matrix.json and starts at export by default.
- All full/resume commands enter the conda env once, then use scripts\run_acml_full_runner.py and sys.executable for later stages.
- The runner prints timestamped START/DONE progress for each stage.
- It streams command output to the console and writes logs under logs\ at the same time.
- Fresh full executions use a timestamped run name like acml_full_YYYYMMDD_HHMMSS.
- Fresh full executions write logs under a timestamped directory like logs\full_YYYYMMDD_HHMMSS.
- Future full-run procedures should be provided as complete scripts for manual execution by the user; prefer ASCII .cmd plus Python runner when conda is involved.

Latest verified resume target:
- acml_full_20260626_084455 completed matrix, export, quantize, benchmark repeats=1000, tables, and figures.
- Important caveat: acml_full_20260626_084455 was generated while processed\atl_index.csv still had only 8 smoke events and only seed0_split.csv existed. Treat it as a full-pipeline rehearsal, not final ACML evidence.
- Correct next manual sequence:
cmd /c scripts\run_acml_full_preprocess.cmd
cmd /c scripts\run_acml_full.cmd

Latest verified full target:
- acml_full_20260626_102640 completed manifest, decode, preprocess_atl, preprocess_frog, splits, label_tasks, matrix, export, quantize, benchmark, tables, and figures.
- logs\full_20260626_102640\RUN_STATUS.json status: complete.
- processed\atl_index.csv has 213 ATL events and processed\splits\seed0_split.csv through seed4_split.csv exist.
- reports\tables\table2_main_results.csv has 45 rows after per-seed baseline aggregation and reports\tables\table5_deployment.csv has 105 rows.
- reports\result_analysis_acml_full_20260626_102640.md is the current audit and result analysis report.
- reports\research_result_analysis_acml_full_20260626_102640.md is the current detailed Chinese research memo.
- reports\research_result_analysis_latest.md is the stable alias for the latest detailed research memo.
- Remaining paper-readiness gaps: real few-shot training, ablations, robustness, gold semantic labels, detection-height latency, FP16 or runnable INT8 latency, and missing fig1/fig2/fig6/fig7.

Baseline seed aggregation and bootstrap CI:
conda run -n atl_lidar --no-capture-output python -u scripts\43_baseline_bootstrap_ci.py --config configs\paths.yaml --run-prefix acml_full_20260626_102640 --bootstrap 1000

Baseline/CI outputs:
- runs\acml_full_20260626_102640_rule_seed0 through seed4
- runs\acml_full_20260626_102640_classical_rf_seed0 through seed4
- reports\tables\table2_bootstrap_ci.csv
- reports\framework_comparison_acml_full_20260626_102640.md
- reports\tables\table2_main_results.csv now has 45 rows with bootstrap 95CI strings.

Latest framework comparison:
- Ours semantic-motion is competitive but does not exceed ATL CNN1D by mean balanced accuracy in the current full result.
- ATL CNN1D: alarm recall 0.800, false alarm 0.010, balanced accuracy 0.895, AUPRC 0.947.
- Ours semantic-motion: alarm recall 0.800, false alarm 0.015, balanced accuracy 0.892, AUPRC 0.918.
- Ours beats ATL TCN, ATL Transformer, FROG SSL variants, rule baseline, and Classical RF by mean balanced accuracy.

Detailed research memo:
- reports\research_result_analysis_acml_full_20260626_102640.md
- reports\research_result_analysis_latest.md
- The memo is a Chinese downstream-research document covering data audit, split reliability, main result interpretation, bootstrap CI caveats, deployment results, claim boundaries, limitations, and next-step priorities.

Watch current full-run progress in another PowerShell window:
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\watch_full_progress.ps1

Next-phase safety study setup:
- .agent\AGENT_MEMORY_NEXT.md
- configs\risk_policy.yaml
- configs\acml_next_smoke.yaml
- configs\acml_next_full.yaml

Phase J0 freeze existing run:
conda run -n atl_lidar --no-capture-output python -u scripts\59_freeze_existing_run.py --config configs\paths.yaml --run-prefix acml_full_20260626_102640

Phase J0 outputs:
- reports\existing_run_audit_acml_full_20260626_102640.md
- processed\existing_run_files_acml_full_20260626_102640.csv
- Latest verification: 45 matching run directories, 505 inventory files, 0 missing required checks, 0 missing predictions.csv.

Phase J1 height decoder audit smoke:
conda run -n atl_lidar --no-capture-output python -u scripts\60_probe_replay_encoding.py --config configs\paths.yaml --limit-events 3
conda run -n atl_lidar --no-capture-output python -u scripts\61_validate_height_decoder.py --config configs\paths.yaml --limit-events 3

Phase J1 outputs:
- reports\height_decoder_audit.md
- processed\replay_file_inventory.csv
- processed\atl_heights_v2.csv
- reports\height_decoder_validation.md
- Latest smoke result: 3047 parsed rows, csharp_container_height_mm constant 2600, hoist_counter_be dynamic but unvalidated, height_source=unresolved, height_valid_for_latency=no.
- Until manual/vendor calibration exists, downstream key-height sampling must use normalized progress fallback.

Phase J1 full non-training commands for manual execution:
conda run -n atl_lidar --no-capture-output python -u scripts\60_probe_replay_encoding.py --config configs\paths.yaml
conda run -n atl_lidar --no-capture-output python -u scripts\61_validate_height_decoder.py --config configs\paths.yaml

Phase J4 operating curve and exact risk:
conda run -n atl_lidar --no-capture-output python -u scripts\67_threshold_operating_curve.py --config configs\paths.yaml --risk-config configs\risk_policy.yaml --run-prefix acml_full_20260626_102640
conda run -n atl_lidar --no-capture-output python -u scripts\68_exact_risk_report.py --config configs\paths.yaml --risk-config configs\risk_policy.yaml --run-prefix acml_full_20260626_102640

Phase J4 outputs:
- reports\tables\table_operating_curve.csv
- reports\tables\table_recall1_operating_points.csv
- reports\tables\table_operating_curve_auprc.csv
- reports\operating_curve_summary.md
- reports\tables\table_exact_risk_bounds.csv
- reports\exact_risk_report.md
- paper\figures\recall_false_alarm_curve.png
- paper\figures\recall_false_alarm_curve.pdf
- Latest verification: 45 prediction runs, 45045 operating-curve rows, 135 exact-risk rows.
- Exact risk conclusion: current development splits cannot certify 0.001 field miss/false-alarm risk; 95% zero-failure certification requires about 2995 independent zero-failure samples.

Phase J5 layered safety fusion smoke:
conda run -n atl_lidar --no-capture-output python -u scripts\69_train_fusion_safety_decision.py --config configs\paths.yaml --risk-config configs\risk_policy.yaml --run-prefix acml_full_20260626_102640 --smoke
conda run -n atl_lidar --no-capture-output python -u scripts\70_eval_fusion_safety_decision.py --config configs\paths.yaml --risk-config configs\risk_policy.yaml --fusion-run runs\safety_fusion_smoke

Phase J5 outputs:
- runs\safety_fusion_smoke\fusion_config.json
- runs\safety_fusion_smoke\thresholds.csv
- runs\safety_fusion_smoke\calibration_metrics.csv
- runs\safety_fusion_smoke\test_decisions.csv
- runs\safety_fusion_smoke\test_metrics.csv
- reports\tables\table_safety_fusion_metrics.csv
- reports\safety_fusion_report.md
- Latest smoke verification: seed0 only, 8 policies, 344 decision rows, 8 metric rows.
- Best seed0 smoke policies by safety priority include cnn1d_only and cnn1d_or_semantic_motion with notification_recall=1.000 and false_notification_rate=0.000.
- Height quality is recorded but not hard-gated because current height is globally unresolved; detection-height latency remains unavailable.

Phase J2 event-length leakage and keyframe fallback:
conda run -n atl_lidar --no-capture-output python -u scripts\62_audit_event_length_leakage.py --config configs\paths.yaml --run-prefix acml_full_20260626_102640
conda run -n atl_lidar --no-capture-output python -u scripts\63_resample_keyframes.py --config configs\paths.yaml --height-file processed\atl_heights_v2.csv --limit-events 8

Phase J2 outputs:
- reports\event_length_leakage_audit.md
- reports\tables\table_event_length_leakage.csv
- processed\atl_keyframe_tensors\*.npz
- processed\atl_keyframe_index.csv
- reports\keyframe_resampling_report.md
- Latest leakage result: frames_only mean recall=0.867, mean FAR=0.070, mean BA=0.898, mean AUPRC=0.697 across 5 seeds.
- Latest keyframe smoke result: 8 events, 8 tensors, each tensor shape (5,720), all selection_mode=normalized_progress because height_source is unresolved.

Phase J3 pseudo semantic labels and gold-label subset:
conda run -n atl_lidar --no-capture-output python -u scripts\64_make_pseudo_semantic_labels.py --config configs\paths.yaml --index processed\atl_keyframe_index.csv --limit-events 8
conda run -n atl_lidar --no-capture-output python -u scripts\65_make_gold_label_subset.py --config configs\paths.yaml --index processed\atl_keyframe_index.csv --limit-alarm 13 --limit-safe 20
conda run -n atl_lidar --no-capture-output python -u scripts\66_validate_pseudo_labels.py --config configs\paths.yaml --pseudo labels\pseudo_labels.jsonl

Phase J3 outputs:
- labels\pseudo_labels.jsonl
- reports\pseudo_label_summary.md
- labels\gold_label_tasks.jsonl
- reports\gold_label_task_summary.md
- reports\tables\table_pseudo_label_quality.csv
- reports\pseudo_label_quality.md
- reports\semantic_label_research_analysis.md
- Latest result: 8 events, 40 keyframes, 28800 pseudo beam labels, 40 gold-label tasks.
- Pseudo labels are weak heuristic labels only; completed gold labels=0, so current validation is coverage/confidence only.
- Label distribution: container=10947, chassis=6282, wheel=26, ground=5200, gap=326, noise=1648, unknown=4371.

Latest full J2/J3 keyframe and semantic-label update:
conda run -n atl_lidar --no-capture-output python -u scripts\63_resample_keyframes.py --config configs\paths.yaml --height-file processed\atl_heights_v2.csv
conda run -n atl_lidar --no-capture-output python -u scripts\64_make_pseudo_semantic_labels.py --config configs\paths.yaml --index processed\atl_keyframe_index.csv
conda run -n atl_lidar --no-capture-output python -u scripts\65_make_gold_label_subset.py --config configs\paths.yaml --index processed\atl_keyframe_index.csv --limit-alarm 13 --limit-safe 50
conda run -n atl_lidar --no-capture-output python -u scripts\66_validate_pseudo_labels.py --config configs\paths.yaml --pseudo labels\pseudo_labels.jsonl
conda run -n atl_lidar --no-capture-output python -u scripts\88_make_label_bias_correction_report.py --config configs\paths.yaml --run-prefix acml_full_20260626_102640

Latest full J2/J3 outputs:
- processed\atl_keyframe_index.csv now covers 213 events: alarm=13, safe=200.
- processed\atl_keyframe_tensors contains 213 npz tensors.
- All keyframes use normalized_progress because physical height remains unresolved.
- Full pseudo labels: 766800 beam-level rows.
- Full pseudo label distribution: container=293691, chassis=170131, wheel=1004, ground=138392, gap=9651, noise=28544, unknown=125387.
- Full gold semantic task subset: 63 events, 315 tasks; event composition alarm=13, safe=50.
- Completed semantic gold tasks remain 0.
- reports\label_annotation_bias_correction_audit.md clarifies that event-level alarm/safe labels already exist; semantic gold labels are the missing label type.

Label-scope rule for future work:
- "Event-level alarm/safe labels" are the supervised class labels from data/port_atl/anonymized_events\alarm and data/port_atl/anonymized_events\safe.
- "Semantic gold labels" refer only to beam/span labels for container/chassis/wheel/ground/gap/noise/unknown.
- Existing event-level main results are not invalidated by missing semantic gold labels, but must still be interpreted with event-length leakage and small alarm-test-count caveats.

ProviderA + Label Studio semantic annotation bridge:
conda run -n atl_lidar --no-capture-output python -u scripts\89_prepare_label_studio_semantic_tasks.py --config configs\paths.yaml --gold labels\gold_label_tasks.jsonl --pseudo labels\pseudo_labels.jsonl --prelabels labels\provider_a_semantic_prelables.jsonl --out-dir labels\label_studio_semantic
conda run -n atl_lidar --no-capture-output python -u scripts\90_provider_a_semantic_prelabeled_spans.py --config configs\paths.yaml --gold labels\gold_label_tasks.jsonl --pseudo labels\pseudo_labels.jsonl --out labels\provider_a_semantic_prelables.jsonl

ProviderA optional API smoke, with key set only in the current shell:
$env:PROVIDER_API_KEY = '<your_provider_a_api_key>'
conda run -n atl_lidar --no-capture-output python -u scripts\90_provider_a_semantic_prelabeled_spans.py --config configs\paths.yaml --gold labels\gold_label_tasks.jsonl --pseudo labels\pseudo_labels.jsonl --out labels\provider_a_semantic_prelables_api_smoke.jsonl --limit-tasks 5 --use-api --model provider_a-v4-pro

Start Label Studio for semantic annotation:
cmd /c scripts\run_label_studio_semantic.cmd

Label Studio generated artifacts:
- labels\label_studio_semantic\label_studio_tasks.json
- labels\label_studio_semantic\label_config.xml
- labels\label_studio_semantic\profiles\*.csv
- labels\label_studio_semantic\images\*.png
- labels\provider_a_semantic_prelables.jsonl
- reports\provider_a_label_studio_semantic_annotation_plan.md

After Label Studio export:
conda run -n atl_lidar --no-capture-output python -u scripts\91_import_label_studio_semantic_export.py --config configs\paths.yaml --export labels\label_studio_semantic\label_studio_export.json --out labels\gold_label_tasks_completed.jsonl
conda run -n atl_lidar --no-capture-output python -u scripts\66_validate_pseudo_labels.py --config configs\paths.yaml --pseudo labels\pseudo_labels.jsonl --gold labels\gold_label_tasks_completed.jsonl

ProviderA + ProviderB redundant auto-silver semantic labeling:
- Do not write API keys to files. Set them only in the current shell.
- ProviderA env var: PROVIDER_API_KEY
- ProviderB env var: PROVIDER_API_KEY, or fallback PROVIDER_API_KEY

API smoke:
conda run -n atl_lidar --no-capture-output python -u scripts\92_llm_semantic_ensemble_autolabel.py --config configs\paths.yaml --gold labels\gold_label_tasks.jsonl --pseudo labels\pseudo_labels.jsonl --out labels\semantic_silver_auto_labels_api_smoke.jsonl --raw-dir labels\llm_semantic_raw_api_smoke --providers provider_a provider_b --limit-tasks 3 --min-agreement 2 --provider_a-model provider_a-v4-pro --provider_b-model provider_b3.7-plus
- If Windows certificate loading raises ssl.SSLError, the script now defaults to certifi. Explicit fallback:
conda run -n atl_lidar --no-capture-output python -c "import certifi; print(certifi.where())"
conda run -n atl_lidar --no-capture-output python -u scripts\92_llm_semantic_ensemble_autolabel.py --config configs\paths.yaml --gold labels\gold_label_tasks.jsonl --pseudo labels\pseudo_labels.jsonl --out labels\semantic_silver_auto_labels_api_smoke.jsonl --raw-dir labels\llm_semantic_raw_api_smoke --providers provider_a provider_b --limit-tasks 3 --min-agreement 2 --provider_a-model provider_a-v4-pro --provider_b-model provider_b3.7-plus --cafile D:\Anaconda\envs\atl_lidar\lib\site-packages\certifi\cacert.pem
- Use --ssl-no-verify only as a temporary diagnostic fallback, not for final reported results.

Full auto-silver:
cmd /c scripts\run_llm_semantic_ensemble_autolabel.cmd

Resume and ProviderB fallback notes:
- labels\semantic_silver_auto_labels.jsonl may be resumed safely because the command includes --resume.
- The full semantic task count is 315, not 213, because it is 63 selected events times 5 keyframes.
- ProviderB fallback order defaults to provider_b3.7-plus, provider_b3.6-plus, provider_b-max.
- The script switches ProviderB models automatically on quota/access/model errors such as 429, quota exceeded, forbidden, or model not found.
- Transient transport failures such as TimeoutError, SSL EOF, and IncompleteRead are caught as provider failures and retried by --max-retries before the task is written.
- To remove already-written ProviderB failed rows before resume:
cmd /c scripts\prepare_llm_semantic_retry_failed_provider_b.cmd
- A dry-run check is available:
cmd /c scripts\prepare_llm_semantic_retry_failed_provider_b.cmd --dry-run
- If ProviderB transport failures remain frequent, run:
cmd /c scripts\run_llm_semantic_ensemble_autolabel.cmd --timeout-sec 150 --max-retries 3 --sleep-sec 0.5
- To force ProviderB model fallback after any ProviderB error, run:
cmd /c scripts\run_llm_semantic_ensemble_autolabel.cmd --provider_b-fallback-on-any-error

Write auto-silver labels into Label Studio export-like JSON:
conda run -n atl_lidar --no-capture-output python -u scripts\93_make_label_studio_auto_export.py --tasks labels\label_studio_semantic\label_studio_tasks.json --silver labels\semantic_silver_auto_labels.jsonl --out labels\label_studio_semantic_auto_export.json
conda run -n atl_lidar --no-capture-output python -u scripts\91_import_label_studio_semantic_export.py --config configs\paths.yaml --export labels\label_studio_semantic_auto_export.json --out labels\gold_label_tasks_auto_silver.jsonl

Auto-silver consistency check:
conda run -n atl_lidar --no-capture-output python -u scripts\66_validate_pseudo_labels.py --config configs\paths.yaml --pseudo labels\pseudo_labels.jsonl --gold labels\gold_label_tasks_auto_silver.jsonl

Important: labels\gold_label_tasks_auto_silver.jsonl uses the existing gold_labels field for compatibility, but scientifically it is auto-silver, not human gold.

Post-label next-phase smoke:
cmd /c scripts\run_acml_next_post_label_smoke.cmd

Post-label next-phase full manual command:
cmd /c scripts\run_acml_next_post_label_full.cmd

Post-label outputs:
- reports\semantic_silver_label_audit.md
- reports\tables\table_semantic_silver_label_audit.csv
- reports\pseudo_label_quality.md
- processed\synthetic_counterfactuals_smoke\manifest.csv
- reports\synthetic_data_audit.md
- reports\tables\table_synthetic_data_audit.csv
- reports\fewshot_alarm_report.md
- reports\semantic_motion_ablation_report.md
- reports\leave_one_alarm_audit.md
- reports\robustness_report.md
- labels\hard_negative_candidates.csv
- reports\hard_negative_report.md
- reports\deployment_backend_report.md
- reports\tables\table_next_evidence_status.csv
- reports\data_card_atl.md
- reports\paper_claim_checklist.md
- paper\figures\semantic_auto_silver_distribution.png
- paper\figures\ablation_balanced_accuracy.png
- paper\figures\deployment_backend_latency.png

Post-label conclusions:
- Auto-silver semantic labels are complete at task level: 315/315 unique tasks.
- They are not human gold labels.
- Pseudo-vs-auto-silver agreement is available, but must not be called pseudo-vs-human-gold accuracy.
- Physics counterfactual tensors are training-only artifacts.
- Few-shot and true leave-one-alarm-out retraining are protocol-ready but not yet real retraining evidence.
- Current ablation evidence still supports CNN1D as strongest mean BA/AUPRC and semantic-motion as competitive/interpretable.

Human-confirmed semantic gold update:
cmd /c scripts\confirm_semantic_gold_from_review.cmd

Human-confirmed semantic gold outputs:
- labels\gold_label_tasks_human_confirmed.jsonl
- reports\semantic_human_confirmed_gold_report.md
- reports\pseudo_label_quality.md
- reports\next_research_plan_human_confirmed_semantics.md

Human-confirmed semantic gold conclusions:
- The semantic subset can now be treated as LLM-assisted, human-confirmed beam-level semantic gold.
- Provenance remains important: ProviderA+ProviderB prelabeling followed by full human confirmation.
- The confirmed subset covers 63 events and 315 keyframes, not every frame from all 213 events.
- Next priority is semantic gold deep audit, beam-level semantic head training/evaluation, and semantic-aware ATL multi-task smoke.

K1/K2 semantic gold and beam-head smoke:
cmd /c scripts\run_semantic_beam_head_smoke.cmd

K1/K2 full manual command:
cmd /c scripts\run_semantic_beam_head_full.cmd

Optional Transformer architecture smoke:
cmd /c scripts\run_semantic_beam_head_transformer_smoke.cmd

K1/K2 outputs:
- scripts\97_audit_semantic_gold_quality.py
- scripts\98_train_semantic_beam_head.py
- scripts\99_eval_semantic_beam_head.py
- scripts\run_semantic_beam_head_smoke.cmd
- scripts\run_semantic_beam_head_full.cmd
- reports\semantic_gold_quality_deep_audit.md
- reports\tables\table_semantic_gold_confusion.csv
- reports\tables\table_semantic_gold_metrics.csv
- reports\tables\table_semantic_gold_boundary.csv
- runs\semantic_beam_head_smoke\best.pt
- reports\semantic_beam_head_train_report.md
- reports\semantic_beam_head_eval_report.md
- reports\semantic_beam_head_phase_summary.md

K1/K2 conclusions:
- Pseudo-vs-human-confirmed semantic gold: accuracy=0.9859, macro F1=0.9854, mean IoU=0.9715.
- Beam-head smoke is functional with event-level split and position channel.
- Beam-head smoke test metrics are preliminary: accuracy=0.4635, macro F1=0.1796, mean IoU=0.1310.
- Do not claim final semantic segmentation performance until full semantic-head training is run.

K2 full completed:
- User ran: cmd /c scripts\run_semantic_beam_head_full.cmd
- Full beam-head run directory: runs\semantic_beam_head_full
- Full beam-head test metrics: accuracy=0.9353, macro F1=0.6742, mean IoU=0.6137.
- Strong classes: container, chassis, ground, noise, unknown.
- Weak rare classes: wheel and gap. Do not claim all-class semantic segmentation is solved.

K3 semantic-aware ATL multi-task smoke:
cmd /c scripts\run_semantic_multitask_atl_smoke.cmd

K3 semantic-aware ATL full manual command:
cmd /c scripts\run_semantic_multitask_atl_full.cmd

K3 outputs:
- scripts\100_train_semantic_multitask_atl.py
- scripts\101_eval_semantic_multitask_atl.py
- scripts\102_compare_semantic_multitask_atl.py
- scripts\run_semantic_multitask_atl_smoke.cmd
- scripts\run_semantic_multitask_atl_full.cmd
- runs\semantic_multitask_atl_event_only_smoke
- runs\semantic_multitask_atl_aux_smoke
- reports\semantic_multitask_atl_smoke_comparison.md
- reports\tables\table_semantic_multitask_atl_smoke_comparison.csv
- reports\tables\table_semantic_multitask_atl_smoke_comparison_semantic.csv
- reports\semantic_k2k3_full_and_smoke_report.md

K3 smoke conclusions:
- Event-only CNN smoke all-test metrics: recall=0.6667, FAR=0.4500, BA=0.6083, AUROC=0.6500, AUPRC=0.1357.
- Semantic-aux CNN smoke all-test metrics at threshold 0.5: recall=1.0000, FAR=0.9000, BA=0.5500, AUROC=0.9667, AUPRC=0.8095.
- Semantic-aux smoke has strong ranking signal but poor default-threshold false alarm behavior.
- Correct next step is full paired run, then validation-threshold calibration and safety fusion analysis.
- Do not claim semantic multi-task outperforms ATL CNN1D until calibrated full evidence supports it.

K3 full completed:
- User ran: cmd /c scripts\run_semantic_multitask_atl_full.cmd
- Event-only full run: runs\semantic_multitask_atl_event_only_full
- Semantic-aux full run: runs\semantic_multitask_atl_aux_full
- Event-only full test metrics: recall=1.0000, FAR=0.0250, BA=0.9875, AUPRC=1.0000.
- Semantic-aux full test metrics: recall=1.0000, FAR=0.0000, BA=1.0000, AUPRC=1.0000.
- Semantic-aux full beam metrics on 55 test keyframes: accuracy=0.9061, macro F1=0.5971, mean IoU=0.5331.
- Scope warning: seed0 fixed-keyframe test has only 3 alarm events and 40 safe events.

K3 validation-threshold safety calibration:
cmd /c scripts\run_semantic_multitask_safety_calibration.cmd

K3 calibration outputs:
- scripts\103_calibrate_semantic_multitask_safety.py
- scripts\run_semantic_multitask_safety_calibration.cmd
- reports\semantic_multitask_safety_calibration_report.md
- reports\semantic_k3_full_calibrated_safety_analysis.md
- reports\tables\table_semantic_multitask_thresholds.csv
- reports\tables\table_semantic_multitask_calibrated_policies.csv

K3 calibration conclusions:
- Event-only validation scores are not separable: min alarm=0.897598, max safe=0.989184.
- Semantic-aux validation scores are separable: min alarm=0.970370, max safe=0.505643, margin threshold=0.738006.
- Recommended safety-fusion candidate: semantic_confirm_event05_aux_margin.
- Several policies have 0/3 misses and 0/40 false alarms on seed0 test, but exact 95% upper bounds remain wide: miss upper=0.631597, FAR upper=0.072158.
- Zero-failure samples needed for a 0.001 risk target at 95% confidence: about 2995.
- Do not use K3 seed0 as field certification.

K4 semantic multi-seed stability full manual command:
cmd /c scripts\run_semantic_multitask_atl_multiseed.cmd

K4 multi-seed outputs after manual run:
- scripts\104_compare_semantic_multitask_multiseed.py
- scripts\run_semantic_multitask_atl_multiseed.cmd
- reports\semantic_multitask_atl_multiseed_summary.md
- reports\tables\table_semantic_multitask_atl_multiseed.csv
- reports\tables\table_semantic_multitask_atl_multiseed_summary.csv

K4 multi-seed completed:
- User ran: cmd /c scripts\run_semantic_multitask_atl_multiseed.cmd
- Completed runs: semantic_multitask_atl_event_only_seed0-4 and semantic_multitask_atl_aux_seed0-4.
- Event-only default05 mean metrics: recall=1.0000, FAR=0.0200, BA=0.9900, AUPRC=0.9833.
- Semantic-aux default05 mean metrics: recall=1.0000, FAR=0.0150, BA=0.9925, AUPRC=0.9833, semantic macro F1=0.5074.
- Semantic-confirm event05+aux-margin mean metrics: recall=0.8667, FAR=0.0100, BA=0.9283.
- K4 pooled development bounds:
  - event-only default05: 0/15 misses, 4/200 false alarms, miss upper95=0.181036, FAR upper95=0.045180.
  - semantic-aux default05: 0/15 misses, 3/200 false alarms, miss upper95=0.181036, FAR upper95=0.038310.
  - semantic-confirm margin: 2/15 misses, 2/200 false alarms, miss upper95=0.363442, FAR upper95=0.031143.
- Interpretation: semantic-aux default05 is the more stable event-level candidate; semantic-confirm margin is too strict for notification and should only be a secondary confirmation/stop/review signal.

K4 audit outputs:
- scripts\105_audit_semantic_multitask_multiseed.py
- reports\semantic_multitask_k4_stability_audit.md
- reports\semantic_k4_multiseed_and_k5_loao_plan.md
- reports\tables\table_semantic_multitask_k4_risk_bounds.csv
- reports\tables\table_semantic_multitask_k4_failures.csv
- reports\tables\table_semantic_multitask_k4_thresholds.csv

K5 LOAO smoke:
cmd /c scripts\run_semantic_multitask_atl_loao_smoke.cmd

K5 LOAO full manual command:
cmd /c scripts\run_semantic_multitask_atl_loao_full.cmd

K5 LOAO outputs after full:
- scripts\106_make_semantic_loao_splits.py
- scripts\107_compare_semantic_loao.py
- scripts\run_semantic_multitask_atl_loao_smoke.cmd
- scripts\run_semantic_multitask_atl_loao_full.cmd
- processed\splits\semantic_loao\loao_index.csv
- reports\semantic_multitask_loao_summary.md
- reports\tables\table_semantic_multitask_loao.csv
- reports\tables\table_semantic_multitask_loao_summary.csv

K5 LOAO full completed:
- User ran: cmd /c scripts\run_semantic_multitask_atl_loao_full.cmd
- event_only_default05: 11/13 alarms detected, 9/520 false alarms, recall=0.846154, FAR=0.017308, BA=0.914423.
- semantic_aux_default05: 12/13 alarms detected, 9/520 false alarms, recall=0.923077, FAR=0.017308, BA=0.952885.
- semantic_confirm_event05_aux_margin: 10/13 alarms detected, 4/520 false alarms, recall=0.769231, FAR=0.007692, BA=0.880769.
- Interpretation: semantic-aux rescues one held-out alarm relative to event-only, but does not solve all held-out alarms. Semantic-confirm margin is too strict for notification.

K5/K6 hard-case audit:
cmd /c scripts\run_semantic_loao_hard_case_audit.cmd

K5/K6 hard-case outputs:
- scripts\108_audit_semantic_loao_hard_cases.py
- scripts\run_semantic_loao_hard_case_audit.cmd
- reports\semantic_loao_hard_case_audit.md
- reports\semantic_k5_loao_full_analysis.md
- reports\tables\table_semantic_loao_hard_events.csv
- reports\tables\table_semantic_loao_hard_failures.csv
- reports\tables\table_semantic_loao_hard_semantics.csv
- reports\tables\table_semantic_loao_aux_threshold_curve.csv
- labels\semantic_loao_hard_case_review_candidates.csv

Hard-case findings:
- P0 hard alarm: alarm:portatl_alarm_0001. It is missed by both event-only and semantic-aux under LOAO; semantic_aux_score=0.080591.
- Positive-control rescued alarm: alarm:portatl_alarm_0012. It is missed by event-only but rescued by semantic-aux; semantic_aux_score=0.845169.
- Repeated semantic-aux hard negatives: safe:portatl_safe_0197, safe:portatl_safe_0198, safe:portatl_safe_0199.
- Threshold lowering is not a clean fix: semantic-aux threshold 0.5 gives 12/13 alarms and 9/520 false alarms; threshold 0.080591 gives 13/13 alarms but 25/520 false alarms.

K6 hard-case profile package:
cmd /c scripts\run_semantic_k6_hard_case_profile_package.cmd

K6 outputs:
- scripts\109_make_semantic_loao_hard_case_profile_package.py
- scripts\run_semantic_k6_hard_case_profile_package.cmd
- reports\semantic_k6_hard_case_profile_package.md
- reports\tables\table_semantic_k6_hard_case_profiles.csv
- reports\tables\table_semantic_k6_reference_profiles.csv
- reports\figures\semantic_k6_hard_cases\*.png

K6 initial interpretation:
- P0 alarm alarm:portatl_alarm_0001 has profile_mean z=-0.858 and beam_abs_grad_mean z=-1.418 relative to alarm events, supporting a safe-like representation hypothesis.
- P1 alarm alarm:portatl_alarm_0012 has profile_mean z=1.064 and is a positive-control case for semantic-aux rescue.
- Next research should compare P0/P1 cases against normal detected alarms and normal rejected safe events before designing hard-case-aware training.
- Claim boundary remains unchanged: no field-level 0.001 certification, no all-alarm solution, no full all-frame semantic segmentation claim, and no Transformer-best claim.

K6 hard-case control comparison:
cmd /c scripts\run_semantic_k6_hard_case_control_comparison.cmd

K6 control comparison outputs:
- scripts\110_compare_semantic_loao_hard_cases_to_controls.py
- scripts\run_semantic_k6_hard_case_control_comparison.cmd
- reports\semantic_k6_hard_case_control_comparison.md
- reports\tables\table_semantic_k6_all_event_profile_loao.csv
- reports\tables\table_semantic_k6_hard_case_nearest_controls.csv
- reports\tables\table_semantic_k6_hard_case_control_summary.csv

K6 control comparison findings:
- P0 alarm alarm:portatl_alarm_0001 has nearest normally detected alarm control alarm:portatl_alarm_0002 with distance=0.7657.
- P0 semantic-aux score is 0.080591, while the nearest normal alarm control semantic-aux score is 0.873288.
- P0 is not isolated in aggregate profile/semantic-ratio space; the error likely involves subtler keyframe dynamics or training/representation instability.
- Repeated hard-safe false alarms have close normal-safe controls with low semantic scores, so hard negatives should be treated as robustness/calibration cases, not assumed label errors.

K7 hard-case weighted robustness setup:
cmd /c scripts\run_semantic_multitask_atl_loao_hard_weight_smoke.cmd

K7 implemented outputs:
- scripts\111_make_semantic_hard_case_event_weights.py
- scripts\run_semantic_hard_case_event_weights.cmd
- scripts\run_semantic_multitask_atl_loao_hard_weight_smoke.cmd
- scripts\run_semantic_multitask_atl_loao_hard_weight_full.cmd
- processed\splits\semantic_hard_case_event_weights.csv
- reports\semantic_k7_hard_case_event_weight_plan.md
- reports\semantic_k6_k7_control_and_hard_weight_plan.md

K7 code change:
- scripts\100_train_semantic_multitask_atl.py now supports --event-weight-table and applies weights only to train rows in the current split.

K7 smoke completed:
- User/agent ran: cmd /c scripts\run_semantic_multitask_atl_loao_hard_weight_smoke.cmd
- Fold 00 smoke verified event weighting, training, val/test eval, and aggregation.
- Weighted semantic-aux smoke used 5 weighted train events.
- Smoke used 2 epochs and 30 max steps, so its metrics are pipeline checks only, not performance evidence.

K7 full manual command:
cmd /c scripts\run_semantic_multitask_atl_loao_hard_weight_full.cmd

K7 full decision rule:
- Useful only if it recovers P0 alarm:portatl_alarm_0001 or improves beyond 12/13 held-out alarms without materially increasing false alarms beyond the K5 semantic-aux baseline of 9/520.
- Reject or redesign if false alarms rise substantially or P0 remains missed.

K7 full completed and rejected:
- User ran: cmd /c scripts\run_semantic_multitask_atl_loao_hard_weight_full.cmd
- All 13 hard-weight semantic-aux LOAO run dirs exist: semantic_multitask_atl_aux_loao_hard_weight_00 through _12.
- K7 hard_weight semantic_aux_default05: 9/13 alarms detected, 6/520 false alarms, recall=0.692308, FAR=0.011538, BA=0.840385.
- K7 hard_weight semantic_confirm_event05_aux_margin: 7/13 alarms detected, 3/520 false alarms, recall=0.538462, FAR=0.005769, BA=0.766346.
- K7 fails the acceptance criterion because P0 is still missed and three additional alarms become missed.
- K7 newly missed alarms include alarm:portatl_alarm_0002, alarm:portatl_alarm_0004, and alarm:portatl_alarm_0013.
- K7 threshold lowering is not clean: threshold 0.1 gives 12/13 alarms but 32/520 false alarms; threshold 0.078349 gives 13/13 alarms but 34/520 false alarms.

K8 hard-weight fusion analysis:
cmd /c scripts\run_semantic_k8_hard_weight_fusion_analysis.cmd

K8 outputs:
- scripts\112_compare_semantic_loao_hard_weight_fusion.py
- scripts\run_semantic_k8_hard_weight_fusion_analysis.cmd
- reports\semantic_k8_hard_weight_fusion_analysis.md
- reports\tables\table_semantic_k8_hard_weight_fusion_detail.csv
- reports\tables\table_semantic_k8_hard_weight_fusion_summary.csv

K8 finding:
- K7 hard-weight should not replace K5 semantic-aux, but it can be an exploratory low-threshold secondary veto.
- Candidate rule: K5 semantic_aux_score >= 0.5 AND K7 hard_weight_semantic_score >= 0.1.
- Result: 12/13 alarms detected, 7/520 false alarms, recall=0.923077, FAR=0.013462, BA=0.954808.
- This still misses P0 alarm:portatl_alarm_0001, so it is not an all-alarm solution and is not deployment evidence.

K9 P0 architecture diagnostic smoke:
cmd /c scripts\run_semantic_p0_arch_diagnostic_smoke.cmd

K9 implemented outputs:
- scripts\113_compare_semantic_p0_arch_diagnostic.py
- scripts\run_semantic_p0_arch_diagnostic_smoke.cmd
- scripts\run_semantic_p0_arch_diagnostic_full.cmd
- reports\semantic_k9_p0_arch_diagnostic_smoke.md
- reports\tables\table_semantic_k9_p0_arch_diagnostic_smoke.csv
- reports\semantic_k7_k8_k9_post_hard_weight_analysis.md

K9 smoke result:
- Pipeline works for P0 fold00 CNN/TCN/Transformer semantic-aux training and evaluation.
- Smoke metrics are not performance evidence because the run uses 2 epochs and max_steps=30.
- Transformer/PyTorch flash-attention warnings are non-fatal runtime capability warnings.

K9 full manual command:
cmd /c scripts\run_semantic_p0_arch_diagnostic_full.cmd

K9 decision rule:
- If TCN or Transformer raises P0 above 0.5 without a large fold00 false-alarm increase, expand to full LOAO architecture comparison.
- If all architectures miss P0, move to feature/keyframe representation changes rather than stronger weighting.
- Do not claim Transformer-best from P0-only evidence.

K9 full completed:
- User ran: cmd /c scripts\run_semantic_p0_arch_diagnostic_full.cmd
- Full artifacts exist:
  - runs\semantic_multitask_atl_aux_p0_diag_cnn
  - runs\semantic_multitask_atl_aux_p0_diag_tcn
  - runs\semantic_multitask_atl_aux_p0_diag_transformer
  - reports\semantic_k9_p0_arch_diagnostic.md
  - reports\tables\table_semantic_k9_p0_arch_diagnostic.csv
- K9 results on P0 fold00:
  - K5 CNN baseline P0 score=0.080591, detected=no, false alarms=1/40.
  - K7 hard-weight CNN P0 score=0.078349, detected=no, false alarms=1/40.
  - K9 CNN P0 score=0.225960, detected=no, false alarms=1/40.
  - K9 TCN P0 score=0.014260, detected=no, false alarms=1/40.
  - K9 Transformer P0 score=0.144163, detected=no, false alarms=1/40.
- Decision: do not expand to full LOAO architecture comparison yet. Temporal encoder choice alone does not recover P0.

K10 saliency-keyframe representation:
cmd /c scripts\run_semantic_p0_saliency_keyframe_smoke.cmd

K10 implemented outputs:
- scripts\114_make_saliency_keyframes.py
- scripts\run_semantic_p0_saliency_keyframe_smoke.cmd
- scripts\run_semantic_p0_saliency_keyframe_full.cmd
- processed\atl_keyframe_index_saliency.csv
- processed\atl_keyframe_tensors_saliency\*.npz
- reports\keyframe_saliency_resampling_report.md
- reports\semantic_k10_p0_saliency_keyframe_smoke.md
- reports\tables\table_semantic_k10_p0_saliency_keyframe_smoke.csv
- reports\semantic_k9_k10_p0_representation_analysis.md

K10 saliency method:
- Keep input shape 5 x 720.
- Split each event into five normalized-progress bins.
- In each bin, select the frame with maximum label-free saliency from frame-to-frame change and beam-gradient strength.
- Raw data are not modified; outputs are processed tensors only.

K10 P0 selection:
- Original normalized-progress keyframes: 0;309;618;928;1237.
- Saliency-binmax keyframes: 56;223;726;1069;1105.
- This supports the hypothesis that fixed progress keyframes may miss transient high-information frames in P0.

K10 smoke result:
- Smoke ran successfully for CNN/TCN/Transformer fold00.
- Smoke metrics are not performance evidence because the run uses 2 epochs and max_steps=30.

K10 full manual command:
cmd /c scripts\run_semantic_p0_saliency_keyframe_full.cmd

K10 decision rule:
- If saliency keyframes recover P0 without a large fold00 false-alarm increase, expand to full LOAO saliency-keyframe evaluation.
- If saliency keyframes still miss P0, move to richer event-level features or more than 5 keyframes.
- Do not claim all-alarm solution from P0-only evidence.

K10 full completed and reviewed:
- User ran: cmd /c scripts\run_semantic_p0_saliency_keyframe_full.cmd
- Verified full outputs:
  - runs\semantic_multitask_atl_aux_p0_saliency_cnn
  - runs\semantic_multitask_atl_aux_p0_saliency_tcn
  - runs\semantic_multitask_atl_aux_p0_saliency_transformer
  - reports\semantic_k10_p0_saliency_keyframe_full.md
  - reports\tables\table_semantic_k10_p0_saliency_keyframe_full.csv
- P0 fold00 results:
  - fixed K5 CNN baseline: P0 score=0.080591, detected=no, false alarms=1/40.
  - saliency CNN: P0 score=0.219193, detected=no, false alarms=0/40.
  - saliency TCN: P0 score=0.970039, detected=yes, false alarms=1/40.
  - saliency Transformer: P0 score=0.110231, detected=no, false alarms=2/40.
- Interpretation: saliency-keyframe TCN recovered P0 in the fold00 diagnostic, but this is not yet a full LOAO result or deployment claim.
- Maintenance: scripts\113_compare_semantic_p0_arch_diagnostic.py supports --title; K10 wrappers pass K10 report titles.

Next-phase guide-gap summary:
- reports\atl_acml_next_phase_progress_gap_summary_20260629.md
- Main conclusion: fixed-keyframe K5 semantic-aux remains the strongest full LOAO semantic result at 12/13 alarms and 9/520 false alarms; K10 saliency TCN should be validated by full saliency-keyframe LOAO before being used as a main result.

Recommended next manual phase:
- K11 saliency-keyframe LOAO validation.
- Smoke first, then provide a complete ASCII cmd full script for user execution.
- Minimum model: semantic-aux TCN using processed\atl_keyframe_index_saliency.csv.
- Acceptance criterion: recover P0 in full LOAO without materially exceeding K5 semantic-aux false alarms of 9/520.

K11-K18 setup:
- configs\k11_k18_paths.yaml
- configs\k11_smoke.yaml
- configs\k11_full.yaml
- configs\k12_k18_full.yaml
- src\atl_lidar_next\common.py
- reports\k11_replay_live_domain_gap_protocol.md
- reports\k11_k18_phase_setup_report.md

K11 scripts:
- scripts\80_make_loao_splits_saliency.py
- scripts\81_train_saliency_loao.py
- scripts\82_eval_loao_summary.py
- scripts\run_k11_smoke.cmd
- scripts\run_k11_full.cmd

K11 smoke:
cmd /c scripts\run_k11_smoke.cmd

K11 smoke completed:
- User/agent ran: cmd /c scripts\run_k11_smoke.cmd
- Smoke generated 2 LOAO folds for seed0 and trained semantic-aux TCN with 1 epoch and max_steps=20.
- Smoke outputs:
  - processed\splits\k11_saliency_loao_seed0.json
  - processed\splits\k11_saliency_loao_index.csv
  - runs\k11_saliency_loao_tcn_seed0_fold00
  - runs\k11_saliency_loao_tcn_seed0_fold01
  - reports\k11_saliency_loao_report.md
  - reports\tables\table_k11_saliency_loao_summary.csv
  - reports\tables\table_k11_alarm_by_alarm.csv
  - reports\tables\table_k11_threshold_curve.csv
- Smoke result: tcn seed0 folds=2, alarm detected=2/2, false alarms=20/20, P0 detected=yes.
- Boundary: smoke metrics are pipeline checks only; false alarms are all safe samples because the model is under-trained.

K11 full manual command:
cmd /c scripts\run_k11_full.cmd

K11 full notes:
- Full script logs stages under logs\k11_*.log.
- It runs saliency LOAO splits for seeds 0,1,2; TCN seeds 0,1,2; CNN seed0 control; and summary aggregation.
- Do not claim online field-log equivalence from K11 because companion ATL memory shows raw replay and live `new test:` logs may differ frame by frame.

K11 full reviewed:
- User ran: cmd /c scripts\run_k11_full.cmd
- Summary: reports\tables\table_k11_saliency_loao_summary.csv
- Report: reports\k11_saliency_loao_report.md
- Result:
  - cnn seed0: 12/13 alarms, 28/520 false alarms, P0 detected yes.
  - tcn seed0: 12/13 alarms, 15/520 false alarms, P0 detected no.
  - tcn seed1: 11/13 alarms, 19/520 false alarms, P0 detected no.
  - tcn seed2: 10/13 alarms, 16/520 false alarms, P0 detected no.
- Decision: K11 is not successful; continue to K12 keyframe representation ablation.

K12 keyframe ablation:
- Train/eval now supports variable keyframe counts through --expected-keyframes.
- K12 variants are generated from processed\atl_tensors and do not modify raw data.
- Scripts:
  - scripts\115_make_k12_keyframe_ablation_indices.py
  - scripts\116_run_k12_keyframe_ablation.py
  - scripts\117_eval_k12_keyframe_ablation.py
  - scripts\run_k12_keyframe_ablation_smoke.cmd
  - scripts\run_k12_keyframe_ablation_full.cmd
- Smoke completed:
cmd /c scripts\run_k12_keyframe_ablation_smoke.cmd
- Smoke boundary: one fold and max_steps=20 only; all variants false-alarmed 10/10 safe samples, so smoke scores are not performance evidence.
- K12 report:
  - reports\k12_keyframe_ablation_index_report.md
  - reports\k12_keyframe_ablation_report.md
  - reports\k11_to_k12_phase_transition_report.md

K12 full manual command:
cmd /c scripts\run_k12_keyframe_ablation_full.cmd

K12 full expected outputs:
- reports\tables\table_k12_keyframe_ablation_summary.csv
- reports\tables\table_k12_p0_scores.csv
- reports\tables\table_k12_threshold_curve.csv
- reports\k12_keyframe_ablation_report.md

K12 decision rule:
- If no TCN variant recovers P0, proceed to K13 semantic negative controls plus K14 pooling/threshold diagnostics.
- If P0 is recovered but false alarms are high, proceed to K14 layered safety and hard-negative threshold review.
- If P0 is recovered with false alarms near or below K5 semantic-aux 9/520, run multiseed confirmation and then K13/K14/K15 closure.

K12 full reviewed:
- User ran: cmd /c scripts\run_k12_keyframe_ablation_full.cmd
- Full result:
  - fixed_k5: 10/13 alarms, 25/520 false alarms, P0 no.
  - uniform_k5: 11/13 alarms, 17/520 false alarms, P0 no.
  - saliency_k5: 10/13 alarms, 16/520 false alarms, P0 no.
  - saliency_k8: 13/13 alarms, 18/520 false alarms, P0 yes.
  - saliency_window_k12: 10/13 alarms, 12/520 false alarms, P0 yes.
- Decision: K12 is a representation success and policy semi-success. The primary candidate is saliency_k8 because it is the only 13/13 + P0 full-LOAO TCN variant.
- Do not treat saliency_window_k12 as the main candidate because it misses 3 alarms.

K14 risk-control policy:
- Script: scripts\118_k14_risk_control_policy.py
- Smoke: scripts\run_k14_risk_control_smoke.cmd
- Full: scripts\run_k14_risk_control_full.cmd
- Smoke completed:
cmd /c scripts\run_k14_risk_control_smoke.cmd
- K14 smoke on saliency_k8:
  - default 0.5: 13/13 alarms, 18/520 false alarms.
  - recall1 threshold 0.911110818: 13/13 alarms, 13/520 false notifications.
  - K5 false-stop threshold 0.971397400: 11/13 alarms, 9/520 false stops.
  - layered notify 0.911110818 and stop 0.971397400: notify 13/13 with 13/520 false notifications; stop 11/13 with 9/520 false stops; unknown band contains 2 alarms and 4 safes.
- K14 threshold precision note: use high-precision thresholds from the tables; 6-decimal rounding can flip boundary scores.

K14 full manual command:
cmd /c scripts\run_k14_risk_control_full.cmd

K14 full expected outputs:
- reports\tables\table_k14_operating_curve.csv
- reports\tables\table_k14_recall1_thresholds.csv
- reports\tables\table_k14_layered_policy.csv
- reports\k14_risk_control_report.md
- paper\figures\fig_k14_recall_far_curve.png
- paper\figures\fig_k14_policy_tradeoff.png

K14 full reviewed:
- User ran: cmd /c scripts\run_k14_risk_control_full.cmd
- saliency_k8 remains the primary candidate:
  - recall1 threshold 0.911110818 gives 13/13 alarms and 13/520 false notifications.
  - default 0.5 gives 13/13 alarms and 18/520 false alarms.
  - K5 false-stop threshold 0.971397400 gives 11/13 alarms and 9/520 false stops.
  - layered notify 0.911110818 and stop 0.971397400 gives notify 13/13 with 13/520 and stop 11/13 with 9/520; unknown band contains 2 alarms and 4 safes.
- Boundary: K14 is a development operating-policy analysis, not field certification.

K13 semantic auxiliary ablation:
- Rationale: saliency_k8 success must be checked against semantic auxiliary negative controls.
- Important alignment finding:
  - Human-confirmed semantic labels are normalized-progress keyframe labels.
  - saliency_k8 alignment audit: 315 rows with gold, 19 exact matches, 29 within-one-frame matches, exact rate 0.060317.
  - Therefore K13 should not claim object-level semantic causality unless full negative controls support it and the alignment limitation is disclosed.
- Scripts:
  - scripts\119_make_k13_semantic_ablation_assets.py
  - scripts\120_run_k13_semantic_aux_ablation.py
  - scripts\121_eval_k13_semantic_aux_ablation.py
  - scripts\run_k13_semantic_aux_ablation_smoke.cmd
  - scripts\run_k13_semantic_aux_ablation_full.cmd
- Smoke completed:
cmd /c scripts\run_k13_semantic_aux_ablation_smoke.cmd
- Smoke outputs:
  - labels\k13_gold_label_tasks_shuffled_event_seed0.jsonl
  - reports\k13_semantic_alignment_audit.md
  - reports\k13_semantic_aux_ablation_report_smoke.md
  - reports\tables\table_k13_semantic_alignment.csv
  - reports\tables\table_k13_semantic_aux_ablation_summary_smoke.csv
  - reports\tables\table_k13_semantic_aux_negative_control_smoke.csv

K13 full manual command:
cmd /c scripts\run_k13_semantic_aux_ablation_full.cmd

K13 full expected outputs:
- reports\tables\table_k13_semantic_aux_ablation_summary.csv
- reports\tables\table_k13_semantic_aux_alarm_by_alarm.csv
- reports\tables\table_k13_semantic_aux_negative_control.csv
- reports\tables\table_k13_semantic_aux_threshold_curve.csv
- reports\k13_semantic_aux_ablation_report.md

K13 full reviewed:
- User ran: cmd /c scripts\run_k13_semantic_aux_ablation_full.cmd
- Result:
  - event_only: 13/13 alarms, 31/520 false alarms, P0 detected.
  - human_semantic_aux: 11/13 alarms, 18/520 false alarms, P0 missed.
  - shuffled_semantic_aux: 12/13 alarms, 20/520 false alarms, P0 missed.
- Decision:
  - Do not claim current semantic auxiliary labels cause the saliency_k8 improvement.
  - Main claim should be saliency-guided k=8 keyframe representation and risk-controlled policy.
  - Semantic labels remain interpretability/audit evidence, but aligned saliency-frame semantic labels would be needed for causal semantic claims.

K15 robustness and hard-negative audit:
- Script: scripts\122_k15_robustness_hard_negative.py
- Smoke: scripts\run_k15_robustness_hard_negative_smoke.cmd
- Full: scripts\run_k15_robustness_hard_negative_full.cmd
- This K15 implementation performs true tensor perturbation re-inference through saved LOAO checkpoints.
- Smoke completed:
cmd /c scripts\run_k15_robustness_hard_negative_smoke.cmd
- Smoke outputs:
  - reports\tables\table_k15_robustness_smoke.csv
  - reports\tables\table_k15_hard_negative_top_safe_smoke.csv
  - reports\tables\table_k15_p0_nearest_neighbors_smoke.csv
  - reports\k15_robustness_hard_negative_report_smoke.md
  - paper\figures\fig_k15_robustness_curve_smoke.png
  - paper\figures\fig_k15_hard_negative_examples_smoke.png
- Smoke hard-negative pointer:
  - safe:portatl_safe_0197 scored 0.988746 in fold00 and is near P0 in saliency_k8 keyframe space.

K15 full manual command:
cmd /c scripts\run_k15_robustness_hard_negative_full.cmd

K15 full expected outputs:
- reports\tables\table_k15_robustness.csv
- reports\tables\table_k15_hard_negative_top_safe.csv
- reports\tables\table_k15_p0_nearest_neighbors.csv
- reports\k15_robustness_hard_negative_report.md
- paper\figures\fig_k15_robustness_curve.png
- paper\figures\fig_k15_hard_negative_examples.png

K15 full reviewed:
- User ran: cmd /c scripts\run_k15_robustness_hard_negative_full.cmd
- Key result:
  - recall1 threshold 0.911110818: baseline P0 3/3 and all-alarm recall under no perturbation.
  - k5_false_stop threshold 0.971397400: lower false-stop policy but P0 0/3 under baseline.
  - frame dropout, beam dropout, and range noise stress tests expose fragility; do not claim perturbation robustness.
  - hard negative priority: safe:portatl_safe_0197.
- K14-on-K13 closure:
  - event_only recall1: 13/13 alarms, 20/520 false alarms.
  - current semantic aux labels are not causal evidence for saliency_k8.

K16 few-shot supplementary validation:
- Scripts:
  - scripts\123_make_k16_fewshot_splits.py
  - scripts\124_run_k16_fewshot.py
  - scripts\125_eval_k16_fewshot.py
  - scripts\run_k16_fewshot_smoke.cmd
  - scripts\run_k16_fewshot_full.cmd
- Configs:
  - configs\k16_smoke.yaml
  - configs\k16_full.yaml
- Smoke completed:
cmd /c scripts\run_k16_fewshot_smoke.cmd
- Smoke outputs:
  - reports\k16_fewshot_report_smoke.md
  - reports\tables\table_k16_fewshot_summary_smoke.csv
  - reports\tables\table_k16_fewshot_by_seed_smoke.csv
  - paper\figures\fig_k16_fewshot_recall_smoke.png
- Smoke metrics are pipeline-only; full is required for research interpretation.

K16 full manual command:
cmd /c scripts\run_k16_fewshot_full.cmd

K16 full expected outputs:
- reports\k16_fewshot_report.md
- reports\tables\table_k16_fewshot_summary.csv
- reports\tables\table_k16_fewshot_by_seed.csv
- reports\tables\table_k16_fewshot_alarm_by_alarm.csv
- reports\tables\table_k16_fewshot_threshold_curve.csv
- paper\figures\fig_k16_fewshot_recall.png

K16 full reviewed:
- User ran: cmd /c scripts\run_k16_fewshot_full.cmd
- Result at threshold 0.5:
  - shot5: 14/21 alarms, 3/120 false alarms.
  - shot7: 9/15 alarms, 1/120 false alarms.
  - shot10: 4/6 alarms, 2/120 false alarms.
  - shot12: 2/3 alarms, 2/120 false alarms.
- Added:
  - reports\tables\table_k16_fewshot_recall1_operating_points.csv
- Interpretation:
  - K16 is supplementary scarce-label evidence.
  - Default-threshold recall is unstable and not monotonic.
  - Do not replace K12/K14 full LOAO with K16.

K17 deployment reporting:
- Scripts:
  - scripts\126_k17_deployment_report.py
  - scripts\run_k17_deployment_smoke.cmd
  - scripts\run_k17_deployment_full.cmd
- Representative source run:
  - runs\k12_keyframe_ablation_saliency_k8_tcn_seed0_fold00
- Deployment artifact dir:
  - runs\k11_best
- Smoke completed:
cmd /c scripts\run_k17_deployment_smoke.cmd
- Smoke outputs:
  - reports\k17_deployment_report_smoke.md
  - reports\tables\table_k17_deployment_saliency_tcn_smoke.csv
  - reports\k17_deployment_benchmark_raw_smoke.json
  - paper\figures\fig_k17_latency_boxplot_smoke.png
  - runs\k11_best\model.onnx
  - runs\k11_best\model_int8_qlinear.onnx
- Boundary:
  - ONNX FP32 latency and size can be reported only from measured rows.
  - FP16 unsupported if onnxconverter_common is missing.
  - INT8 speed can be claimed only if QLinear full benchmark remains measured; otherwise report artifact size/error only.

K17 full manual command:
cmd /c scripts\run_k17_deployment_full.cmd

K17 full expected outputs:
- reports\k17_deployment_report.md
- reports\tables\table_k17_deployment_saliency_tcn.csv
- reports\k17_deployment_benchmark_raw.json
- paper\figures\fig_k17_latency_boxplot.png
- runs\k11_best\model.onnx
- runs\k11_best\model_int8_qlinear.onnx

K17 full reviewed:
- User ran: cmd /c scripts\run_k17_deployment_full.cmd
- Results:
  - PyTorch FP32 measured: p50 6.278750 ms, p95 6.875795 ms.
  - ONNX FP32 measured: p50 1.685750 ms, p95 4.425370 ms, speedup 3.724603.
  - FP16 unsupported because onnxconverter_common is missing.
  - ONNX INT8 QLinear measured: p50 1.470550 ms, p95 2.131970 ms, speedup 4.269661.
- Boundary:
  - K17 supports artifact latency/size only; it is not replay/live equivalence.

K18 ACML evidence package:
- Scripts:
  - scripts\88_make_k11_k18_acml_package.py
  - scripts\run_k18_acml_package_smoke.cmd
  - scripts\run_k18_acml_package_full.cmd
- Completed:
cmd /c scripts\run_k18_acml_package_smoke.cmd
cmd /c scripts\run_k18_acml_package_full.cmd
- Outputs:
  - reports\k11_k18_acml_evidence_package.md
  - reports\k17_full_review_and_k18_evidence_package_report.md
  - reports\tables\table_k18_evidence_manifest.csv
  - reports\tables\table_k18_claim_checklist.csv
  - reports\tables\table_k18_figure_manifest.csv
  - reports\tables\table1_dataset_updated.csv
  - reports\tables\table2_original_full_run_context.csv
  - reports\tables\table3_k11_saliency_loao_main.csv
  - reports\tables\table4_k12_keyframe_ablation.csv
  - reports\tables\table5_k13_semantic_aux_ablation.csv
  - reports\tables\table6_k14_risk_operating_policy.csv
  - reports\tables\table7_k15_robustness.csv
  - reports\tables\table8_k16_fewshot.csv
  - reports\tables\table9_k17_deployment.csv
  - paper\tables\table1_dataset_updated.tex through table10_claim_checklist.tex
  - paper\figures\fig1_system_overview.pdf through fig9_k17_deployment_latency.pdf

Current final research position:
- Supported: saliency_k8 recovers P0 under full LOAO; K14 gives a development operating policy; ONNX FP32 and INT8 QLinear artifact latency are measured.
- Supplementary: K16 few-shot, semantic labels as audit/interpretability.
- Not supported: semantic causality, perturbation robustness, field 0.001 risk, replay/live equivalence, FP16 speedup.

ACML GitHub open-source release package:
conda run -n atl_lidar --no-capture-output python -u scripts\135_prepare_acml_github_release.py --release-name acml_github_open_source_20260701 --include-frog --force

Open-source package outputs:
- release\acml_github_open_source_20260701
- release\acml_github_open_source_20260701.zip
- release\acml_github_open_source_20260701\README.md
- release\acml_github_open_source_20260701\DATASET_CARD.md
- release\acml_github_open_source_20260701\OPEN_SOURCE_MANIFEST.csv
- release\acml_github_open_source_20260701\reports\release_privacy_scan.csv

Private mapping, not for GitHub:
- release\_private\acml_github_open_source_20260701\original_name_mapping_private_do_not_release.csv

Latest release verification:
- Port dataset in public package: 13 anonymized alarm events and 200 anonymized safe events.
- FROG public data in public package: 2 h5 files.
- Built-in privacy scan findings: 0.
- External rg scan found no PortATL_, PortATL20, local_workspace, Classification, PROVIDER_API_KEY, PROVIDER_API_KEY, or PROVIDER_API_KEY.
- Zip integrity test: bad_file=None, file_count=4990, has_private_mapping=False.
- Zip size: about 295.93 MB.

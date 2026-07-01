@echo off
setlocal
cd /d <REPO_ROOT>
if not exist logs mkdir logs

call conda run -n atl_lidar --no-capture-output python -m py_compile scripts\next_phase_utils.py scripts\95_audit_semantic_silver_labels.py scripts\71_generate_physics_counterfactuals.py scripts\72_audit_synthetic_data.py scripts\75_run_fewshot_alarm.py scripts\76_run_semantic_motion_ablation.py scripts\77_run_leave_one_alarm_out.py scripts\78_run_robustness_eval.py scripts\79_mine_hard_negatives.py scripts\83_benchmark_deployment_backends.py scripts\84_make_next_tables.py scripts\85_make_next_figures.py scripts\86_make_data_card.py scripts\87_make_paper_claim_checklist.py
if errorlevel 1 exit /b 1

call conda run -n atl_lidar --no-capture-output python -u scripts\95_audit_semantic_silver_labels.py --config configs\paths.yaml
if errorlevel 1 exit /b 1
call conda run -n atl_lidar --no-capture-output python -u scripts\71_generate_physics_counterfactuals.py --config configs\paths.yaml --index processed\atl_keyframe_index.csv --pseudo labels\pseudo_labels.jsonl --out processed\synthetic_counterfactuals_smoke --limit-events 8 --variants-per-event 1
if errorlevel 1 exit /b 1
call conda run -n atl_lidar --no-capture-output python -u scripts\72_audit_synthetic_data.py --config configs\paths.yaml --synthetic processed\synthetic_counterfactuals_smoke
if errorlevel 1 exit /b 1
call conda run -n atl_lidar --no-capture-output python -u scripts\75_run_fewshot_alarm.py --config configs\paths.yaml --shots 5 10 --seeds 0 --epochs 1 --max-steps 20 --run-name fewshot_smoke
if errorlevel 1 exit /b 1
call conda run -n atl_lidar --no-capture-output python -u scripts\76_run_semantic_motion_ablation.py --config configs\paths.yaml --seeds 0 --epochs 1 --max-steps 20 --run-name ablation_smoke
if errorlevel 1 exit /b 1
call conda run -n atl_lidar --no-capture-output python -u scripts\77_run_leave_one_alarm_out.py --config configs\paths.yaml --run-prefix acml_full_20260626_102640 --limit-folds 2 --epochs 1 --max-steps 20 --run-name loao_smoke
if errorlevel 1 exit /b 1
call conda run -n atl_lidar --no-capture-output python -u scripts\78_run_robustness_eval.py --config configs\paths.yaml --run-prefix acml_full_20260626_102640 --limit-events 20
if errorlevel 1 exit /b 1
call conda run -n atl_lidar --no-capture-output python -u scripts\79_mine_hard_negatives.py --config configs\paths.yaml --run-prefix acml_full_20260626_102640 --top-k 20
if errorlevel 1 exit /b 1
call conda run -n atl_lidar --no-capture-output python -u scripts\83_benchmark_deployment_backends.py --config configs\paths.yaml --run-prefix acml_full_20260626_102640 --select-one --repeats 50 --batch-size 1
if errorlevel 1 exit /b 1
call conda run -n atl_lidar --no-capture-output python -u scripts\84_make_next_tables.py --config configs\paths.yaml --run-prefix acml_full_20260626_102640
if errorlevel 1 exit /b 1
call conda run -n atl_lidar --no-capture-output python -u scripts\85_make_next_figures.py --config configs\paths.yaml --run-prefix acml_full_20260626_102640
if errorlevel 1 exit /b 1
call conda run -n atl_lidar --no-capture-output python -u scripts\86_make_data_card.py --config configs\paths.yaml
if errorlevel 1 exit /b 1
call conda run -n atl_lidar --no-capture-output python -u scripts\87_make_paper_claim_checklist.py --config configs\paths.yaml
if errorlevel 1 exit /b 1
call conda run -n atl_lidar --no-capture-output python -u scripts\84_make_next_tables.py --config configs\paths.yaml --run-prefix acml_full_20260626_102640
if errorlevel 1 exit /b 1

echo ACML next post-label smoke passed.
endlocal

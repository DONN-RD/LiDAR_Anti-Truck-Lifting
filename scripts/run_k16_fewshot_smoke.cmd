@echo off
setlocal
cd /d <REPO_ROOT>
if not exist logs mkdir logs

echo ==== K16 smoke py_compile ====
call conda run -n atl_lidar --no-capture-output python -m py_compile src\atl_lidar_next\common.py scripts\81_train_saliency_loao.py scripts\100_train_semantic_multitask_atl.py scripts\101_eval_semantic_multitask_atl.py scripts\123_make_k16_fewshot_splits.py scripts\124_run_k16_fewshot.py scripts\125_eval_k16_fewshot.py
if errorlevel 1 exit /b 1

echo ==== K16 smoke splits ====
call conda run -n atl_lidar --no-capture-output python -u scripts\123_make_k16_fewshot_splits.py --paths configs\k11_k18_paths.yaml --config configs\k16_smoke.yaml --index processed\ablation_indices\atl_keyframe_index_saliency_k8.csv
if errorlevel 1 exit /b 1

echo ==== K16 smoke train/eval ====
call conda run -n atl_lidar --no-capture-output python -u scripts\124_run_k16_fewshot.py --paths configs\k11_k18_paths.yaml --config configs\k16_smoke.yaml --split-json processed\splits\k16_fewshot_saliency_k8_seed0.json --keyframe-index processed\ablation_indices\atl_keyframe_index_saliency_k8.csv --expected-keyframes 8
if errorlevel 1 exit /b 1

echo ==== K16 smoke summary ====
call conda run -n atl_lidar --no-capture-output python -u scripts\125_eval_k16_fewshot.py --paths configs\k11_k18_paths.yaml --run-prefix k16_fewshot --keyframe-variant saliency_k8 --model tcn --tag _smoke
if errorlevel 1 exit /b 1

echo K16 smoke passed.
echo Report: reports\k16_fewshot_report_smoke.md
echo Summary: reports\tables\table_k16_fewshot_summary_smoke.csv
endlocal

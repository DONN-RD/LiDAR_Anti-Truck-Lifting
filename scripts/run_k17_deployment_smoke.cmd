@echo off
setlocal
cd /d <REPO_ROOT>
if not exist logs mkdir logs

echo ==== K17 smoke py_compile ====
call conda run -n atl_lidar --no-capture-output python -m py_compile src\atl_lidar_next\common.py scripts\100_train_semantic_multitask_atl.py scripts\126_k17_deployment_report.py
if errorlevel 1 exit /b 1

echo ==== K17 smoke export and benchmark ====
call conda run -n atl_lidar --no-capture-output python -u scripts\126_k17_deployment_report.py --paths configs\k11_k18_paths.yaml --run-dir runs\k12_keyframe_ablation_saliency_k8_tcn_seed0_fold00 --out-dir runs\k11_best --repeats 10 --batch-size 1 --calibration-samples 2 --tag _smoke
if errorlevel 1 exit /b 1

echo K17 smoke passed.
echo Report: reports\k17_deployment_report_smoke.md
echo Summary: reports\tables\table_k17_deployment_saliency_tcn_smoke.csv
endlocal

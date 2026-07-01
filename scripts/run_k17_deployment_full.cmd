@echo off
setlocal
cd /d <REPO_ROOT>
if not exist logs mkdir logs

echo [%date% %time%] K17 full py_compile
call conda run -n atl_lidar --no-capture-output python -m py_compile src\atl_lidar_next\common.py scripts\100_train_semantic_multitask_atl.py scripts\126_k17_deployment_report.py > logs\k17_00_py_compile.log 2>&1
if errorlevel 1 (
  type logs\k17_00_py_compile.log
  exit /b 1
)

echo [%date% %time%] K17 full export and benchmark
call conda run -n atl_lidar --no-capture-output python -u scripts\126_k17_deployment_report.py --paths configs\k11_k18_paths.yaml --run-dir runs\k12_keyframe_ablation_saliency_k8_tcn_seed0_fold00 --out-dir runs\k11_best --repeats 1000 --batch-size 1 --calibration-samples 16 > logs\k17_01_deployment_full.log 2>&1
if errorlevel 1 (
  type logs\k17_01_deployment_full.log
  exit /b 1
)

echo [%date% %time%] K17 full finished.
echo Report: reports\k17_deployment_report.md
echo Summary: reports\tables\table_k17_deployment_saliency_tcn.csv
echo Raw: reports\k17_deployment_benchmark_raw.json
endlocal

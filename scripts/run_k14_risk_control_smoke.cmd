@echo off
setlocal
cd /d <REPO_ROOT>
if not exist logs mkdir logs

echo ==== K14 smoke py_compile ====
call conda run -n atl_lidar --no-capture-output python -m py_compile src\atl_lidar_next\common.py scripts\118_k14_risk_control_policy.py
if errorlevel 1 exit /b 1

echo ==== K14 smoke risk control on saliency_k8 ====
call conda run -n atl_lidar --no-capture-output python -u scripts\118_k14_risk_control_policy.py --paths configs\k11_k18_paths.yaml --run-prefix k12_keyframe_ablation --variants saliency_k8 --model tcn --seed 0 --baseline-false-alarms 9 --tag _smoke
if errorlevel 1 exit /b 1

echo K14 smoke passed.
echo Report: reports\k14_risk_control_report_smoke.md
echo Policy table: reports\tables\table_k14_layered_policy_smoke.csv
endlocal

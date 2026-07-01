@echo off
setlocal
cd /d <REPO_ROOT>
if not exist logs mkdir logs

echo [%date% %time%] K14 full py_compile
call conda run -n atl_lidar --no-capture-output python -m py_compile src\atl_lidar_next\common.py scripts\118_k14_risk_control_policy.py > logs\k14_00_py_compile.log 2>&1
if errorlevel 1 (
  type logs\k14_00_py_compile.log
  exit /b 1
)

echo [%date% %time%] K14 full risk operating policy
call conda run -n atl_lidar --no-capture-output python -u scripts\118_k14_risk_control_policy.py --paths configs\k11_k18_paths.yaml --run-prefix k12_keyframe_ablation --variants fixed_k5,uniform_k5,saliency_k5,saliency_k8,saliency_window_k12 --model tcn --seed 0 --baseline-false-alarms 9 > logs\k14_01_risk_control_full.log 2>&1
if errorlevel 1 (
  type logs\k14_01_risk_control_full.log
  exit /b 1
)

echo [%date% %time%] K14 full finished.
echo Report: reports\k14_risk_control_report.md
echo Operating curve: reports\tables\table_k14_operating_curve.csv
echo Recall1 thresholds: reports\tables\table_k14_recall1_thresholds.csv
echo Layered policy: reports\tables\table_k14_layered_policy.csv
endlocal

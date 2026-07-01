@echo off
setlocal
cd /d <REPO_ROOT>
if not exist logs mkdir logs

echo [%date% %time%] K11 full py_compile
call conda run -n atl_lidar --no-capture-output python -m py_compile src\atl_lidar_next\common.py scripts\80_make_loao_splits_saliency.py scripts\81_train_saliency_loao.py scripts\82_eval_loao_summary.py > logs\k11_00_py_compile.log 2>&1
if errorlevel 1 (
  type logs\k11_00_py_compile.log
  exit /b 1
)

echo [%date% %time%] K11 full split generation
call conda run -n atl_lidar --no-capture-output python -u scripts\80_make_loao_splits_saliency.py --paths configs\k11_k18_paths.yaml --config configs\k11_full.yaml > logs\k11_01_splits_full.log 2>&1
if errorlevel 1 (
  type logs\k11_01_splits_full.log
  exit /b 1
)

echo [%date% %time%] K11 full TCN seed0
call conda run -n atl_lidar --no-capture-output python -u scripts\81_train_saliency_loao.py --paths configs\k11_k18_paths.yaml --config configs\k11_full.yaml --split-json processed\splits\k11_saliency_loao_seed0.json --model tcn > logs\k11_02_tcn_seed0_full.log 2>&1
if errorlevel 1 (
  type logs\k11_02_tcn_seed0_full.log
  exit /b 1
)

echo [%date% %time%] K11 full TCN seed1
call conda run -n atl_lidar --no-capture-output python -u scripts\81_train_saliency_loao.py --paths configs\k11_k18_paths.yaml --config configs\k11_full.yaml --split-json processed\splits\k11_saliency_loao_seed1.json --model tcn > logs\k11_03_tcn_seed1_full.log 2>&1
if errorlevel 1 (
  type logs\k11_03_tcn_seed1_full.log
  exit /b 1
)

echo [%date% %time%] K11 full TCN seed2
call conda run -n atl_lidar --no-capture-output python -u scripts\81_train_saliency_loao.py --paths configs\k11_k18_paths.yaml --config configs\k11_full.yaml --split-json processed\splits\k11_saliency_loao_seed2.json --model tcn > logs\k11_04_tcn_seed2_full.log 2>&1
if errorlevel 1 (
  type logs\k11_04_tcn_seed2_full.log
  exit /b 1
)

echo [%date% %time%] K11 full CNN seed0 control
call conda run -n atl_lidar --no-capture-output python -u scripts\81_train_saliency_loao.py --paths configs\k11_k18_paths.yaml --config configs\k11_full.yaml --split-json processed\splits\k11_saliency_loao_seed0.json --model cnn > logs\k11_05_cnn_seed0_full.log 2>&1
if errorlevel 1 (
  type logs\k11_05_cnn_seed0_full.log
  exit /b 1
)

echo [%date% %time%] K11 full summary
call conda run -n atl_lidar --no-capture-output python -u scripts\82_eval_loao_summary.py --paths configs\k11_k18_paths.yaml > logs\k11_06_summary_full.log 2>&1
if errorlevel 1 (
  type logs\k11_06_summary_full.log
  exit /b 1
)

echo [%date% %time%] K11 full finished.
echo Summary: reports\tables\table_k11_saliency_loao_summary.csv
echo Report: reports\k11_saliency_loao_report.md
endlocal

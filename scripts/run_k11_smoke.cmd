@echo off
setlocal
cd /d <REPO_ROOT>
if not exist logs mkdir logs

echo ==== K11 smoke py_compile ====
call conda run -n atl_lidar --no-capture-output python -m py_compile src\atl_lidar_next\common.py scripts\80_make_loao_splits_saliency.py scripts\81_train_saliency_loao.py scripts\82_eval_loao_summary.py
if errorlevel 1 exit /b 1

echo ==== K11 smoke splits ====
call conda run -n atl_lidar --no-capture-output python -u scripts\80_make_loao_splits_saliency.py --paths configs\k11_k18_paths.yaml --config configs\k11_smoke.yaml
if errorlevel 1 exit /b 1

echo ==== K11 smoke train/eval TCN ====
call conda run -n atl_lidar --no-capture-output python -u scripts\81_train_saliency_loao.py --paths configs\k11_k18_paths.yaml --config configs\k11_smoke.yaml --split-json processed\splits\k11_saliency_loao_seed0.json --model tcn
if errorlevel 1 exit /b 1

echo ==== K11 smoke summary ====
call conda run -n atl_lidar --no-capture-output python -u scripts\82_eval_loao_summary.py --paths configs\k11_k18_paths.yaml
if errorlevel 1 exit /b 1

echo K11 smoke passed.
endlocal

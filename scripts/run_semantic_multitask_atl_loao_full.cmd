@echo off
setlocal
cd /d <REPO_ROOT>
if not exist logs mkdir logs

call conda run -n atl_lidar --no-capture-output python -m py_compile scripts\100_train_semantic_multitask_atl.py scripts\101_eval_semantic_multitask_atl.py scripts\106_make_semantic_loao_splits.py scripts\107_compare_semantic_loao.py
if errorlevel 1 exit /b 1

call conda run -n atl_lidar --no-capture-output python -u scripts\106_make_semantic_loao_splits.py --out-dir processed\splits\semantic_loao
if errorlevel 1 exit /b 1

for %%L in (00 01 02 03 04 05 06 07 08 09 10 11 12) do (
  echo ==== LOAO %%L event-only ====
  call conda run -n atl_lidar --no-capture-output python -u scripts\100_train_semantic_multitask_atl.py --run-name semantic_multitask_atl_event_only_loao_%%L --mode event_only --model cnn --seed 0 --split processed\splits\semantic_loao\loao_%%L_split.csv --epochs 50 --batch-size 16 --num-workers 0
  if errorlevel 1 exit /b 1

  call conda run -n atl_lidar --no-capture-output python -u scripts\101_eval_semantic_multitask_atl.py --run-dir runs\semantic_multitask_atl_event_only_loao_%%L --split val --batch-size 32
  if errorlevel 1 exit /b 1

  call conda run -n atl_lidar --no-capture-output python -u scripts\101_eval_semantic_multitask_atl.py --run-dir runs\semantic_multitask_atl_event_only_loao_%%L --split test --batch-size 32
  if errorlevel 1 exit /b 1

  echo ==== LOAO %%L semantic-aux ====
  call conda run -n atl_lidar --no-capture-output python -u scripts\100_train_semantic_multitask_atl.py --run-name semantic_multitask_atl_aux_loao_%%L --mode semantic_aux --model cnn --seed 0 --split processed\splits\semantic_loao\loao_%%L_split.csv --epochs 50 --batch-size 16 --semantic-loss-weight 0.2 --num-workers 0
  if errorlevel 1 exit /b 1

  call conda run -n atl_lidar --no-capture-output python -u scripts\101_eval_semantic_multitask_atl.py --run-dir runs\semantic_multitask_atl_aux_loao_%%L --split val --batch-size 32
  if errorlevel 1 exit /b 1

  call conda run -n atl_lidar --no-capture-output python -u scripts\101_eval_semantic_multitask_atl.py --run-dir runs\semantic_multitask_atl_aux_loao_%%L --split test --batch-size 32
  if errorlevel 1 exit /b 1
)

call conda run -n atl_lidar --no-capture-output python -u scripts\107_compare_semantic_loao.py --loao-index processed\splits\semantic_loao\loao_index.csv
if errorlevel 1 exit /b 1

echo Semantic multi-task ATL LOAO full finished.
endlocal

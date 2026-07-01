@echo off
setlocal
cd /d <REPO_ROOT>
if not exist logs mkdir logs

call conda run -n atl_lidar --no-capture-output python -m py_compile scripts\100_train_semantic_multitask_atl.py scripts\101_eval_semantic_multitask_atl.py scripts\104_compare_semantic_multitask_multiseed.py
if errorlevel 1 exit /b 1

for %%S in (0 1 2 3 4) do (
  echo ==== Semantic multi-task seed %%S event-only ====
  call conda run -n atl_lidar --no-capture-output python -u scripts\100_train_semantic_multitask_atl.py --run-name semantic_multitask_atl_event_only_seed%%S --mode event_only --model cnn --seed %%S --split processed\splits\seed%%S_split.csv --epochs 50 --batch-size 16 --num-workers 0
  if errorlevel 1 exit /b 1

  call conda run -n atl_lidar --no-capture-output python -u scripts\101_eval_semantic_multitask_atl.py --run-dir runs\semantic_multitask_atl_event_only_seed%%S --split val --batch-size 32
  if errorlevel 1 exit /b 1

  call conda run -n atl_lidar --no-capture-output python -u scripts\101_eval_semantic_multitask_atl.py --run-dir runs\semantic_multitask_atl_event_only_seed%%S --split test --batch-size 32
  if errorlevel 1 exit /b 1

  echo ==== Semantic multi-task seed %%S semantic-aux ====
  call conda run -n atl_lidar --no-capture-output python -u scripts\100_train_semantic_multitask_atl.py --run-name semantic_multitask_atl_aux_seed%%S --mode semantic_aux --model cnn --seed %%S --split processed\splits\seed%%S_split.csv --epochs 50 --batch-size 16 --semantic-loss-weight 0.2 --num-workers 0
  if errorlevel 1 exit /b 1

  call conda run -n atl_lidar --no-capture-output python -u scripts\101_eval_semantic_multitask_atl.py --run-dir runs\semantic_multitask_atl_aux_seed%%S --split val --batch-size 32
  if errorlevel 1 exit /b 1

  call conda run -n atl_lidar --no-capture-output python -u scripts\101_eval_semantic_multitask_atl.py --run-dir runs\semantic_multitask_atl_aux_seed%%S --split test --batch-size 32
  if errorlevel 1 exit /b 1
)

call conda run -n atl_lidar --no-capture-output python -u scripts\104_compare_semantic_multitask_multiseed.py --seeds 0 1 2 3 4
if errorlevel 1 exit /b 1

echo Semantic multi-task ATL multi-seed full finished.
endlocal

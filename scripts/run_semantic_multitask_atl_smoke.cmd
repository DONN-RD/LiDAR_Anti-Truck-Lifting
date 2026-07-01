@echo off
setlocal
cd /d <REPO_ROOT>
if not exist logs mkdir logs

call conda run -n atl_lidar --no-capture-output python -m py_compile scripts\100_train_semantic_multitask_atl.py scripts\101_eval_semantic_multitask_atl.py scripts\102_compare_semantic_multitask_atl.py
if errorlevel 1 exit /b 1

call conda run -n atl_lidar --no-capture-output python -u scripts\100_train_semantic_multitask_atl.py --run-name semantic_multitask_atl_event_only_smoke --mode event_only --model cnn --seed 0 --epochs 3 --max-steps 60 --batch-size 16 --limit-train-events-per-class 12 --num-workers 0
if errorlevel 1 exit /b 1

call conda run -n atl_lidar --no-capture-output python -u scripts\101_eval_semantic_multitask_atl.py --run-dir runs\semantic_multitask_atl_event_only_smoke --split test --batch-size 32
if errorlevel 1 exit /b 1

call conda run -n atl_lidar --no-capture-output python -u scripts\100_train_semantic_multitask_atl.py --run-name semantic_multitask_atl_aux_smoke --mode semantic_aux --model cnn --seed 0 --epochs 3 --max-steps 60 --batch-size 16 --limit-train-events-per-class 12 --semantic-loss-weight 0.2 --num-workers 0
if errorlevel 1 exit /b 1

call conda run -n atl_lidar --no-capture-output python -u scripts\101_eval_semantic_multitask_atl.py --run-dir runs\semantic_multitask_atl_aux_smoke --split test --batch-size 32
if errorlevel 1 exit /b 1

call conda run -n atl_lidar --no-capture-output python -u scripts\102_compare_semantic_multitask_atl.py --run-dirs runs\semantic_multitask_atl_event_only_smoke runs\semantic_multitask_atl_aux_smoke --out reports\semantic_multitask_atl_smoke_comparison.md --table reports\tables\table_semantic_multitask_atl_smoke_comparison.csv
if errorlevel 1 exit /b 1

echo Semantic multi-task ATL smoke finished.
endlocal

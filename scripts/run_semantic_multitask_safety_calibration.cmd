@echo off
setlocal
cd /d <REPO_ROOT>
if not exist logs mkdir logs

call conda run -n atl_lidar --no-capture-output python -m py_compile scripts\100_train_semantic_multitask_atl.py scripts\101_eval_semantic_multitask_atl.py scripts\102_compare_semantic_multitask_atl.py scripts\103_calibrate_semantic_multitask_safety.py
if errorlevel 1 exit /b 1

call conda run -n atl_lidar --no-capture-output python -u scripts\101_eval_semantic_multitask_atl.py --run-dir runs\semantic_multitask_atl_event_only_full --split val --batch-size 32
if errorlevel 1 exit /b 1

call conda run -n atl_lidar --no-capture-output python -u scripts\101_eval_semantic_multitask_atl.py --run-dir runs\semantic_multitask_atl_event_only_full --split test --batch-size 32
if errorlevel 1 exit /b 1

call conda run -n atl_lidar --no-capture-output python -u scripts\101_eval_semantic_multitask_atl.py --run-dir runs\semantic_multitask_atl_aux_full --split val --batch-size 32
if errorlevel 1 exit /b 1

call conda run -n atl_lidar --no-capture-output python -u scripts\101_eval_semantic_multitask_atl.py --run-dir runs\semantic_multitask_atl_aux_full --split test --batch-size 32
if errorlevel 1 exit /b 1

call conda run -n atl_lidar --no-capture-output python -u scripts\102_compare_semantic_multitask_atl.py --run-dirs runs\semantic_multitask_atl_event_only_full runs\semantic_multitask_atl_aux_full --out reports\semantic_multitask_atl_full_comparison.md --table reports\tables\table_semantic_multitask_atl_full_comparison.csv
if errorlevel 1 exit /b 1

call conda run -n atl_lidar --no-capture-output python -u scripts\103_calibrate_semantic_multitask_safety.py --event-run runs\semantic_multitask_atl_event_only_full --semantic-run runs\semantic_multitask_atl_aux_full
if errorlevel 1 exit /b 1

echo Semantic multi-task safety calibration finished.
endlocal

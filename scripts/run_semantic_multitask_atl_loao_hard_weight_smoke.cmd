@echo off
setlocal
cd /d <REPO_ROOT>
if not exist logs mkdir logs

call conda run -n atl_lidar --no-capture-output python -m py_compile scripts\100_train_semantic_multitask_atl.py scripts\101_eval_semantic_multitask_atl.py scripts\106_make_semantic_loao_splits.py scripts\107_compare_semantic_loao.py scripts\108_audit_semantic_loao_hard_cases.py scripts\111_make_semantic_hard_case_event_weights.py
if errorlevel 1 exit /b 1

call conda run -n atl_lidar --no-capture-output python -u scripts\111_make_semantic_hard_case_event_weights.py
if errorlevel 1 exit /b 1

call conda run -n atl_lidar --no-capture-output python -u scripts\106_make_semantic_loao_splits.py --out-dir processed\splits\semantic_loao_hard_weight_smoke --limit-loao 1
if errorlevel 1 exit /b 1

call conda run -n atl_lidar --no-capture-output python -u scripts\100_train_semantic_multitask_atl.py --run-name semantic_multitask_atl_event_only_loao_hard_weight_smoke_00 --mode event_only --model cnn --seed 0 --split processed\splits\semantic_loao_hard_weight_smoke\loao_00_split.csv --epochs 2 --max-steps 30 --batch-size 16 --num-workers 0
if errorlevel 1 exit /b 1

call conda run -n atl_lidar --no-capture-output python -u scripts\101_eval_semantic_multitask_atl.py --run-dir runs\semantic_multitask_atl_event_only_loao_hard_weight_smoke_00 --split val --batch-size 32
if errorlevel 1 exit /b 1

call conda run -n atl_lidar --no-capture-output python -u scripts\101_eval_semantic_multitask_atl.py --run-dir runs\semantic_multitask_atl_event_only_loao_hard_weight_smoke_00 --split test --batch-size 32
if errorlevel 1 exit /b 1

call conda run -n atl_lidar --no-capture-output python -u scripts\100_train_semantic_multitask_atl.py --run-name semantic_multitask_atl_aux_loao_hard_weight_smoke_00 --mode semantic_aux --model cnn --seed 0 --split processed\splits\semantic_loao_hard_weight_smoke\loao_00_split.csv --epochs 2 --max-steps 30 --batch-size 16 --semantic-loss-weight 0.2 --event-weight-table processed\splits\semantic_hard_case_event_weights.csv --num-workers 0
if errorlevel 1 exit /b 1

call conda run -n atl_lidar --no-capture-output python -u scripts\101_eval_semantic_multitask_atl.py --run-dir runs\semantic_multitask_atl_aux_loao_hard_weight_smoke_00 --split val --batch-size 32
if errorlevel 1 exit /b 1

call conda run -n atl_lidar --no-capture-output python -u scripts\101_eval_semantic_multitask_atl.py --run-dir runs\semantic_multitask_atl_aux_loao_hard_weight_smoke_00 --split test --batch-size 32
if errorlevel 1 exit /b 1

call conda run -n atl_lidar --no-capture-output python -u scripts\107_compare_semantic_loao.py --loao-index processed\splits\semantic_loao_hard_weight_smoke\loao_index.csv --event-template runs\semantic_multitask_atl_event_only_loao_hard_weight_smoke_{loao_id} --semantic-template runs\semantic_multitask_atl_aux_loao_hard_weight_smoke_{loao_id} --out reports\semantic_multitask_loao_hard_weight_smoke_summary.md --table reports\tables\table_semantic_multitask_loao_hard_weight_smoke.csv --summary-table reports\tables\table_semantic_multitask_loao_hard_weight_smoke_summary.csv
if errorlevel 1 exit /b 1

echo Semantic multi-task ATL LOAO hard-weight smoke finished.
endlocal

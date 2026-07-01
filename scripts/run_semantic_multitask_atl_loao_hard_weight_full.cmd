@echo off
setlocal
cd /d <REPO_ROOT>
if not exist logs mkdir logs

call conda run -n atl_lidar --no-capture-output python -m py_compile scripts\100_train_semantic_multitask_atl.py scripts\101_eval_semantic_multitask_atl.py scripts\106_make_semantic_loao_splits.py scripts\107_compare_semantic_loao.py scripts\108_audit_semantic_loao_hard_cases.py scripts\111_make_semantic_hard_case_event_weights.py
if errorlevel 1 exit /b 1

call conda run -n atl_lidar --no-capture-output python -u scripts\111_make_semantic_hard_case_event_weights.py
if errorlevel 1 exit /b 1

call conda run -n atl_lidar --no-capture-output python -u scripts\106_make_semantic_loao_splits.py --out-dir processed\splits\semantic_loao
if errorlevel 1 exit /b 1

for %%L in (00 01 02 03 04 05 06 07 08 09 10 11 12) do (
  echo ==== LOAO %%L hard-weight semantic-aux ====
  call conda run -n atl_lidar --no-capture-output python -u scripts\100_train_semantic_multitask_atl.py --run-name semantic_multitask_atl_aux_loao_hard_weight_%%L --mode semantic_aux --model cnn --seed 0 --split processed\splits\semantic_loao\loao_%%L_split.csv --epochs 50 --batch-size 16 --semantic-loss-weight 0.2 --event-weight-table processed\splits\semantic_hard_case_event_weights.csv --num-workers 0
  if errorlevel 1 exit /b 1

  call conda run -n atl_lidar --no-capture-output python -u scripts\101_eval_semantic_multitask_atl.py --run-dir runs\semantic_multitask_atl_aux_loao_hard_weight_%%L --split val --batch-size 32
  if errorlevel 1 exit /b 1

  call conda run -n atl_lidar --no-capture-output python -u scripts\101_eval_semantic_multitask_atl.py --run-dir runs\semantic_multitask_atl_aux_loao_hard_weight_%%L --split test --batch-size 32
  if errorlevel 1 exit /b 1
)

call conda run -n atl_lidar --no-capture-output python -u scripts\107_compare_semantic_loao.py --loao-index processed\splits\semantic_loao\loao_index.csv --event-template runs\semantic_multitask_atl_event_only_loao_{loao_id} --semantic-template runs\semantic_multitask_atl_aux_loao_hard_weight_{loao_id} --out reports\semantic_multitask_loao_hard_weight_summary.md --table reports\tables\table_semantic_multitask_loao_hard_weight.csv --summary-table reports\tables\table_semantic_multitask_loao_hard_weight_summary.csv
if errorlevel 1 exit /b 1

call conda run -n atl_lidar --no-capture-output python -u scripts\108_audit_semantic_loao_hard_cases.py --semantic-template runs\semantic_multitask_atl_aux_loao_hard_weight_{loao_id} --out reports\semantic_loao_hard_weight_hard_case_audit.md --event-table reports\tables\table_semantic_loao_hard_weight_hard_events.csv --failure-table reports\tables\table_semantic_loao_hard_weight_hard_failures.csv --semantic-table reports\tables\table_semantic_loao_hard_weight_hard_semantics.csv --review-table labels\semantic_loao_hard_weight_review_candidates.csv --threshold-table reports\tables\table_semantic_loao_hard_weight_aux_threshold_curve.csv
if errorlevel 1 exit /b 1

echo Semantic multi-task ATL LOAO hard-weight full finished.
endlocal

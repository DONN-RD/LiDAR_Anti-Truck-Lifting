@echo off
setlocal
cd /d <REPO_ROOT>
if not exist logs mkdir logs

call conda run -n atl_lidar --no-capture-output python -m py_compile scripts\97_audit_semantic_gold_quality.py scripts\98_train_semantic_beam_head.py scripts\99_eval_semantic_beam_head.py scripts\scripts98_support.py
if errorlevel 1 exit /b 1

call conda run -n atl_lidar --no-capture-output python -u scripts\97_audit_semantic_gold_quality.py --gold labels\gold_label_tasks_human_confirmed.jsonl --pseudo labels\pseudo_labels.jsonl
if errorlevel 1 exit /b 1

call conda run -n atl_lidar --no-capture-output python -u scripts\98_train_semantic_beam_head.py --gold labels\gold_label_tasks_human_confirmed.jsonl --index processed\atl_keyframe_index.csv --run-name semantic_beam_head_smoke --model cnn --seed 0 --epochs 3 --batch-size 8 --limit-events 20 --max-steps 24 --num-workers 0
if errorlevel 1 exit /b 1

call conda run -n atl_lidar --no-capture-output python -u scripts\99_eval_semantic_beam_head.py --run-dir runs\semantic_beam_head_smoke --gold labels\gold_label_tasks_human_confirmed.jsonl --index processed\atl_keyframe_index.csv --split test --batch-size 16
if errorlevel 1 exit /b 1

echo Semantic beam head smoke passed.
endlocal

@echo off
setlocal
cd /d <REPO_ROOT>
if not exist logs mkdir logs

call conda run -n atl_lidar --no-capture-output python -m py_compile scripts\98_train_semantic_beam_head.py scripts\99_eval_semantic_beam_head.py scripts\scripts98_support.py
if errorlevel 1 exit /b 1

call conda run -n atl_lidar --no-capture-output python -u scripts\98_train_semantic_beam_head.py --gold labels\gold_label_tasks_human_confirmed.jsonl --index processed\atl_keyframe_index.csv --run-name semantic_beam_head_transformer_smoke --model transformer --seed 0 --epochs 2 --batch-size 4 --hidden 32 --limit-events 12 --max-steps 4 --num-workers 0 --device cpu
if errorlevel 1 exit /b 1

call conda run -n atl_lidar --no-capture-output python -u scripts\99_eval_semantic_beam_head.py --run-dir runs\semantic_beam_head_transformer_smoke --gold labels\gold_label_tasks_human_confirmed.jsonl --index processed\atl_keyframe_index.csv --split test --batch-size 8 --device cpu --out-report reports\semantic_beam_head_transformer_eval_report.md
if errorlevel 1 exit /b 1

echo Semantic beam head transformer smoke passed.
endlocal

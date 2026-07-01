@echo off
setlocal
cd /d <REPO_ROOT>

call conda run -n atl_lidar --no-capture-output python -u scripts\96_promote_human_confirmed_semantic_labels.py --input labels\gold_label_tasks_auto_silver.jsonl --out labels\gold_label_tasks_human_confirmed.jsonl --review-note user_confirmed_all_semantic_tasks --reviewer project_user
if errorlevel 1 exit /b 1

call conda run -n atl_lidar --no-capture-output python -u scripts\66_validate_pseudo_labels.py --config configs\paths.yaml --pseudo labels\pseudo_labels.jsonl --gold labels\gold_label_tasks_human_confirmed.jsonl
if errorlevel 1 exit /b 1

echo Human-confirmed semantic gold labels prepared.
endlocal

@echo off
setlocal
cd /d <REPO_ROOT>
if not exist logs mkdir logs

echo ==== K13 smoke py_compile ====
call conda run -n atl_lidar --no-capture-output python -m py_compile src\atl_lidar_next\common.py scripts\81_train_saliency_loao.py scripts\119_make_k13_semantic_ablation_assets.py scripts\120_run_k13_semantic_aux_ablation.py scripts\121_eval_k13_semantic_aux_ablation.py
if errorlevel 1 exit /b 1

echo ==== K13 smoke assets ====
call conda run -n atl_lidar --no-capture-output python -u scripts\119_make_k13_semantic_ablation_assets.py --paths configs\k11_k18_paths.yaml --keyframe-index processed\ablation_indices\atl_keyframe_index_saliency_k8.csv --variant saliency_k8 --seed 0 --out-shuffled labels\k13_gold_label_tasks_shuffled_event_seed0.jsonl
if errorlevel 1 exit /b 1

echo ==== K13 smoke LOAO splits ====
call conda run -n atl_lidar --no-capture-output python -u scripts\80_make_loao_splits_saliency.py --paths configs\k11_k18_paths.yaml --config configs\k11_smoke.yaml
if errorlevel 1 exit /b 1

echo ==== K13 smoke train/eval ====
call conda run -n atl_lidar --no-capture-output python -u scripts\120_run_k13_semantic_aux_ablation.py --paths configs\k11_k18_paths.yaml --config configs\k13_smoke.yaml --manifest processed\ablation_indices\k12_keyframe_ablation_manifest.csv --split-json processed\splits\k11_saliency_loao_seed0.json --keyframe-variant saliency_k8 --model tcn --variants event_only,human_semantic_aux,shuffled_semantic_aux
if errorlevel 1 exit /b 1

echo ==== K13 smoke summary ====
call conda run -n atl_lidar --no-capture-output python -u scripts\121_eval_k13_semantic_aux_ablation.py --paths configs\k11_k18_paths.yaml --keyframe-variant saliency_k8 --model tcn --seed 0 --tag _smoke
if errorlevel 1 exit /b 1

echo K13 smoke passed.
echo Report: reports\k13_semantic_aux_ablation_report_smoke.md
echo Summary: reports\tables\table_k13_semantic_aux_ablation_summary_smoke.csv
endlocal

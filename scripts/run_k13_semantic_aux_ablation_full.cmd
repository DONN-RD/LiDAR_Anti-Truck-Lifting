@echo off
setlocal
cd /d <REPO_ROOT>
if not exist logs mkdir logs

echo [%date% %time%] K13 full py_compile
call conda run -n atl_lidar --no-capture-output python -m py_compile src\atl_lidar_next\common.py scripts\81_train_saliency_loao.py scripts\119_make_k13_semantic_ablation_assets.py scripts\120_run_k13_semantic_aux_ablation.py scripts\121_eval_k13_semantic_aux_ablation.py > logs\k13_00_py_compile.log 2>&1
if errorlevel 1 (
  type logs\k13_00_py_compile.log
  exit /b 1
)

echo [%date% %time%] K13 full assets
call conda run -n atl_lidar --no-capture-output python -u scripts\119_make_k13_semantic_ablation_assets.py --paths configs\k11_k18_paths.yaml --keyframe-index processed\ablation_indices\atl_keyframe_index_saliency_k8.csv --variant saliency_k8 --seed 0 --out-shuffled labels\k13_gold_label_tasks_shuffled_event_seed0.jsonl > logs\k13_01_assets_full.log 2>&1
if errorlevel 1 (
  type logs\k13_01_assets_full.log
  exit /b 1
)

echo [%date% %time%] K13 full LOAO splits
call conda run -n atl_lidar --no-capture-output python -u scripts\80_make_loao_splits_saliency.py --paths configs\k11_k18_paths.yaml --config configs\k11_full.yaml > logs\k13_02_splits_full.log 2>&1
if errorlevel 1 (
  type logs\k13_02_splits_full.log
  exit /b 1
)

echo [%date% %time%] K13 full train/eval semantic variants
call conda run -n atl_lidar --no-capture-output python -u scripts\120_run_k13_semantic_aux_ablation.py --paths configs\k11_k18_paths.yaml --config configs\k13_full.yaml --manifest processed\ablation_indices\k12_keyframe_ablation_manifest.csv --split-json processed\splits\k11_saliency_loao_seed0.json --keyframe-variant saliency_k8 --model tcn --variants event_only,human_semantic_aux,shuffled_semantic_aux > logs\k13_03_train_eval_full.log 2>&1
if errorlevel 1 (
  type logs\k13_03_train_eval_full.log
  exit /b 1
)

echo [%date% %time%] K13 full summary
call conda run -n atl_lidar --no-capture-output python -u scripts\121_eval_k13_semantic_aux_ablation.py --paths configs\k11_k18_paths.yaml --keyframe-variant saliency_k8 --model tcn --seed 0 > logs\k13_04_summary_full.log 2>&1
if errorlevel 1 (
  type logs\k13_04_summary_full.log
  exit /b 1
)

echo [%date% %time%] K13 full finished.
echo Report: reports\k13_semantic_aux_ablation_report.md
echo Summary: reports\tables\table_k13_semantic_aux_ablation_summary.csv
echo Negative controls: reports\tables\table_k13_semantic_aux_negative_control.csv
echo Alignment audit: reports\k13_semantic_alignment_audit.md
endlocal

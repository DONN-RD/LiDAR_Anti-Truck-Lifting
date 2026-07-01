@echo off
setlocal
cd /d <REPO_ROOT>
if not exist logs mkdir logs

echo [%date% %time%] K12 full py_compile
call conda run -n atl_lidar --no-capture-output python -m py_compile src\atl_lidar_next\common.py scripts\100_train_semantic_multitask_atl.py scripts\101_eval_semantic_multitask_atl.py scripts\80_make_loao_splits_saliency.py scripts\81_train_saliency_loao.py scripts\115_make_k12_keyframe_ablation_indices.py scripts\116_run_k12_keyframe_ablation.py scripts\117_eval_k12_keyframe_ablation.py > logs\k12_00_py_compile.log 2>&1
if errorlevel 1 (
  type logs\k12_00_py_compile.log
  exit /b 1
)

echo [%date% %time%] K12 full index generation
call conda run -n atl_lidar --no-capture-output python -u scripts\115_make_k12_keyframe_ablation_indices.py --paths configs\k11_k18_paths.yaml --config configs\k12_k18_full.yaml > logs\k12_01_indices_full.log 2>&1
if errorlevel 1 (
  type logs\k12_01_indices_full.log
  exit /b 1
)

echo [%date% %time%] K12 full LOAO splits
call conda run -n atl_lidar --no-capture-output python -u scripts\80_make_loao_splits_saliency.py --paths configs\k11_k18_paths.yaml --config configs\k11_full.yaml > logs\k12_02_splits_full.log 2>&1
if errorlevel 1 (
  type logs\k12_02_splits_full.log
  exit /b 1
)

echo [%date% %time%] K12 full TCN seed0 variants
call conda run -n atl_lidar --no-capture-output python -u scripts\116_run_k12_keyframe_ablation.py --paths configs\k11_k18_paths.yaml --config configs\k12_k18_full.yaml --manifest processed\ablation_indices\k12_keyframe_ablation_manifest.csv --split-json processed\splits\k11_saliency_loao_seed0.json --model tcn --variants fixed_k5,uniform_k5,saliency_k5,saliency_k8,saliency_window_k12 > logs\k12_03_tcn_seed0_variants_full.log 2>&1
if errorlevel 1 (
  type logs\k12_03_tcn_seed0_variants_full.log
  exit /b 1
)

echo [%date% %time%] K12 full summary
call conda run -n atl_lidar --no-capture-output python -u scripts\117_eval_k12_keyframe_ablation.py --paths configs\k11_k18_paths.yaml --manifest processed\ablation_indices\k12_keyframe_ablation_manifest.csv > logs\k12_04_summary_full.log 2>&1
if errorlevel 1 (
  type logs\k12_04_summary_full.log
  exit /b 1
)

echo [%date% %time%] K12 full finished.
echo Summary: reports\tables\table_k12_keyframe_ablation_summary.csv
echo P0 scores: reports\tables\table_k12_p0_scores.csv
echo Report: reports\k12_keyframe_ablation_report.md
endlocal

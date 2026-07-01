@echo off
setlocal
cd /d <REPO_ROOT>
if not exist logs mkdir logs

echo ==== K12 smoke py_compile ====
call conda run -n atl_lidar --no-capture-output python -m py_compile src\atl_lidar_next\common.py scripts\100_train_semantic_multitask_atl.py scripts\101_eval_semantic_multitask_atl.py scripts\80_make_loao_splits_saliency.py scripts\81_train_saliency_loao.py scripts\115_make_k12_keyframe_ablation_indices.py scripts\116_run_k12_keyframe_ablation.py scripts\117_eval_k12_keyframe_ablation.py
if errorlevel 1 exit /b 1

echo ==== K12 smoke index generation ====
call conda run -n atl_lidar --no-capture-output python -u scripts\115_make_k12_keyframe_ablation_indices.py --paths configs\k11_k18_paths.yaml --config configs\k12_smoke.yaml
if errorlevel 1 exit /b 1

echo ==== K12 smoke LOAO splits ====
call conda run -n atl_lidar --no-capture-output python -u scripts\80_make_loao_splits_saliency.py --paths configs\k11_k18_paths.yaml --config configs\k11_smoke.yaml
if errorlevel 1 exit /b 1

echo ==== K12 smoke train/eval variants ====
call conda run -n atl_lidar --no-capture-output python -u scripts\116_run_k12_keyframe_ablation.py --paths configs\k11_k18_paths.yaml --config configs\k12_smoke.yaml --manifest processed\ablation_indices\k12_keyframe_ablation_manifest.csv --split-json processed\splits\k11_saliency_loao_seed0.json --model tcn
if errorlevel 1 exit /b 1

echo ==== K12 smoke summary ====
call conda run -n atl_lidar --no-capture-output python -u scripts\117_eval_k12_keyframe_ablation.py --paths configs\k11_k18_paths.yaml --manifest processed\ablation_indices\k12_keyframe_ablation_manifest.csv
if errorlevel 1 exit /b 1

echo K12 smoke passed.
echo Summary: reports\tables\table_k12_keyframe_ablation_summary.csv
echo Report: reports\k12_keyframe_ablation_report.md
endlocal

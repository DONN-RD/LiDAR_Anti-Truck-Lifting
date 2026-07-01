@echo off
setlocal
cd /d <REPO_ROOT>
if not exist logs mkdir logs

echo ==== K15 smoke py_compile ====
call conda run -n atl_lidar --no-capture-output python -m py_compile src\atl_lidar_next\common.py scripts\100_train_semantic_multitask_atl.py scripts\122_k15_robustness_hard_negative.py
if errorlevel 1 exit /b 1

echo ==== K15 smoke robustness and hard negatives ====
call conda run -n atl_lidar --no-capture-output python -u scripts\122_k15_robustness_hard_negative.py --paths configs\k11_k18_paths.yaml --run-prefix k12_keyframe_ablation_saliency_k8 --policy-table reports\tables\table_k14_layered_policy.csv --keyframe-index processed\ablation_indices\atl_keyframe_index_saliency_k8.csv --variant saliency_k8 --model tcn --seed 0 --fold-limit 1 --range-noise-std 0.0,0.03 --beam-dropout-rate 0.0,0.10 --frame-dropout-rate 0.0,0.10 --trials 1 --tag _smoke
if errorlevel 1 exit /b 1

echo K15 smoke passed.
echo Report: reports\k15_robustness_hard_negative_report_smoke.md
echo Robustness: reports\tables\table_k15_robustness_smoke.csv
endlocal

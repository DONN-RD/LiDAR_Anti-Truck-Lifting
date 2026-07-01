@echo off
setlocal
cd /d <REPO_ROOT>
if not exist logs mkdir logs

echo [%date% %time%] K15 full py_compile
call conda run -n atl_lidar --no-capture-output python -m py_compile src\atl_lidar_next\common.py scripts\100_train_semantic_multitask_atl.py scripts\122_k15_robustness_hard_negative.py > logs\k15_00_py_compile.log 2>&1
if errorlevel 1 (
  type logs\k15_00_py_compile.log
  exit /b 1
)

echo [%date% %time%] K15 full robustness and hard negatives
call conda run -n atl_lidar --no-capture-output python -u scripts\122_k15_robustness_hard_negative.py --paths configs\k11_k18_paths.yaml --run-prefix k12_keyframe_ablation_saliency_k8 --policy-table reports\tables\table_k14_layered_policy.csv --keyframe-index processed\ablation_indices\atl_keyframe_index_saliency_k8.csv --variant saliency_k8 --model tcn --seed 0 --range-noise-std 0.0,0.01,0.03,0.05 --beam-dropout-rate 0.0,0.05,0.10,0.20 --frame-dropout-rate 0.0,0.10,0.20 --trials 3 > logs\k15_01_robustness_full.log 2>&1
if errorlevel 1 (
  type logs\k15_01_robustness_full.log
  exit /b 1
)

echo [%date% %time%] K15 full finished.
echo Report: reports\k15_robustness_hard_negative_report.md
echo Robustness: reports\tables\table_k15_robustness.csv
echo Top safe: reports\tables\table_k15_hard_negative_top_safe.csv
echo P0 neighbors: reports\tables\table_k15_p0_nearest_neighbors.csv
endlocal

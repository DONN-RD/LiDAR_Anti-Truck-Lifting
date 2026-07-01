@echo off
setlocal
cd /d <REPO_ROOT>
if not exist logs mkdir logs

echo [%date% %time%] K16 full py_compile
call conda run -n atl_lidar --no-capture-output python -m py_compile src\atl_lidar_next\common.py scripts\81_train_saliency_loao.py scripts\100_train_semantic_multitask_atl.py scripts\101_eval_semantic_multitask_atl.py scripts\123_make_k16_fewshot_splits.py scripts\124_run_k16_fewshot.py scripts\125_eval_k16_fewshot.py > logs\k16_00_py_compile.log 2>&1
if errorlevel 1 (
  type logs\k16_00_py_compile.log
  exit /b 1
)

echo [%date% %time%] K16 full splits
call conda run -n atl_lidar --no-capture-output python -u scripts\123_make_k16_fewshot_splits.py --paths configs\k11_k18_paths.yaml --config configs\k16_full.yaml --index processed\ablation_indices\atl_keyframe_index_saliency_k8.csv > logs\k16_01_splits_full.log 2>&1
if errorlevel 1 (
  type logs\k16_01_splits_full.log
  exit /b 1
)

echo [%date% %time%] K16 full seed0 train/eval
call conda run -n atl_lidar --no-capture-output python -u scripts\124_run_k16_fewshot.py --paths configs\k11_k18_paths.yaml --config configs\k16_full.yaml --split-json processed\splits\k16_fewshot_saliency_k8_seed0.json --keyframe-index processed\ablation_indices\atl_keyframe_index_saliency_k8.csv --expected-keyframes 8 > logs\k16_02_train_eval_seed0_full.log 2>&1
if errorlevel 1 (
  type logs\k16_02_train_eval_seed0_full.log
  exit /b 1
)

echo [%date% %time%] K16 full seed1 train/eval
call conda run -n atl_lidar --no-capture-output python -u scripts\124_run_k16_fewshot.py --paths configs\k11_k18_paths.yaml --config configs\k16_full.yaml --split-json processed\splits\k16_fewshot_saliency_k8_seed1.json --keyframe-index processed\ablation_indices\atl_keyframe_index_saliency_k8.csv --expected-keyframes 8 > logs\k16_03_train_eval_seed1_full.log 2>&1
if errorlevel 1 (
  type logs\k16_03_train_eval_seed1_full.log
  exit /b 1
)

echo [%date% %time%] K16 full seed2 train/eval
call conda run -n atl_lidar --no-capture-output python -u scripts\124_run_k16_fewshot.py --paths configs\k11_k18_paths.yaml --config configs\k16_full.yaml --split-json processed\splits\k16_fewshot_saliency_k8_seed2.json --keyframe-index processed\ablation_indices\atl_keyframe_index_saliency_k8.csv --expected-keyframes 8 > logs\k16_04_train_eval_seed2_full.log 2>&1
if errorlevel 1 (
  type logs\k16_04_train_eval_seed2_full.log
  exit /b 1
)

echo [%date% %time%] K16 full summary
call conda run -n atl_lidar --no-capture-output python -u scripts\125_eval_k16_fewshot.py --paths configs\k11_k18_paths.yaml --run-prefix k16_fewshot --keyframe-variant saliency_k8 --model tcn > logs\k16_05_summary_full.log 2>&1
if errorlevel 1 (
  type logs\k16_05_summary_full.log
  exit /b 1
)

echo [%date% %time%] K16 full finished.
echo Report: reports\k16_fewshot_report.md
echo Summary: reports\tables\table_k16_fewshot_summary.csv
echo By seed: reports\tables\table_k16_fewshot_by_seed.csv
echo Alarm detail: reports\tables\table_k16_fewshot_alarm_by_alarm.csv
endlocal

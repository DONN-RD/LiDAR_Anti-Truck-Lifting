@echo off
setlocal
cd /d <REPO_ROOT>
if not exist logs mkdir logs

call conda run -n atl_lidar --no-capture-output python -m py_compile scripts\100_train_semantic_multitask_atl.py scripts\101_eval_semantic_multitask_atl.py scripts\106_make_semantic_loao_splits.py scripts\113_compare_semantic_p0_arch_diagnostic.py scripts\114_make_saliency_keyframes.py
if errorlevel 1 exit /b 1

call conda run -n atl_lidar --no-capture-output python -u scripts\114_make_saliency_keyframes.py
if errorlevel 1 exit /b 1

call conda run -n atl_lidar --no-capture-output python -u scripts\106_make_semantic_loao_splits.py --out-dir processed\splits\semantic_p0_saliency --limit-loao 1
if errorlevel 1 exit /b 1

for %%M in (cnn tcn transformer) do (
  echo ==== P0 saliency full %%M ====
  call conda run -n atl_lidar --no-capture-output python -u scripts\100_train_semantic_multitask_atl.py --run-name semantic_multitask_atl_aux_p0_saliency_%%M --mode semantic_aux --model %%M --seed 0 --split processed\splits\semantic_p0_saliency\loao_00_split.csv --index processed\atl_keyframe_index_saliency.csv --epochs 50 --batch-size 16 --semantic-loss-weight 0.2 --num-workers 0
  if errorlevel 1 exit /b 1

  call conda run -n atl_lidar --no-capture-output python -u scripts\101_eval_semantic_multitask_atl.py --run-dir runs\semantic_multitask_atl_aux_p0_saliency_%%M --split val --batch-size 32
  if errorlevel 1 exit /b 1

  call conda run -n atl_lidar --no-capture-output python -u scripts\101_eval_semantic_multitask_atl.py --run-dir runs\semantic_multitask_atl_aux_p0_saliency_%%M --split test --batch-size 32
  if errorlevel 1 exit /b 1
)

call conda run -n atl_lidar --no-capture-output python -u scripts\113_compare_semantic_p0_arch_diagnostic.py --title "K10 P0 Saliency-Keyframe Diagnostic Full" --run-dir runs\semantic_multitask_atl_aux_loao_00 --run-dir runs\semantic_multitask_atl_aux_p0_diag_cnn --run-dir runs\semantic_multitask_atl_aux_p0_diag_tcn --run-dir runs\semantic_multitask_atl_aux_p0_diag_transformer --run-dir runs\semantic_multitask_atl_aux_p0_saliency_cnn --run-dir runs\semantic_multitask_atl_aux_p0_saliency_tcn --run-dir runs\semantic_multitask_atl_aux_p0_saliency_transformer --out reports\semantic_k10_p0_saliency_keyframe_full.md --table reports\tables\table_semantic_k10_p0_saliency_keyframe_full.csv
if errorlevel 1 exit /b 1

echo Semantic P0 saliency keyframe full finished.
endlocal

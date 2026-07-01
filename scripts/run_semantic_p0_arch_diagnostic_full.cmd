@echo off
setlocal
cd /d <REPO_ROOT>
if not exist logs mkdir logs

call conda run -n atl_lidar --no-capture-output python -m py_compile scripts\100_train_semantic_multitask_atl.py scripts\101_eval_semantic_multitask_atl.py scripts\106_make_semantic_loao_splits.py scripts\113_compare_semantic_p0_arch_diagnostic.py
if errorlevel 1 exit /b 1

call conda run -n atl_lidar --no-capture-output python -u scripts\106_make_semantic_loao_splits.py --out-dir processed\splits\semantic_p0_arch --limit-loao 1
if errorlevel 1 exit /b 1

for %%M in (cnn tcn transformer) do (
  echo ==== P0 arch full %%M ====
  call conda run -n atl_lidar --no-capture-output python -u scripts\100_train_semantic_multitask_atl.py --run-name semantic_multitask_atl_aux_p0_diag_%%M --mode semantic_aux --model %%M --seed 0 --split processed\splits\semantic_p0_arch\loao_00_split.csv --epochs 50 --batch-size 16 --semantic-loss-weight 0.2 --num-workers 0
  if errorlevel 1 exit /b 1

  call conda run -n atl_lidar --no-capture-output python -u scripts\101_eval_semantic_multitask_atl.py --run-dir runs\semantic_multitask_atl_aux_p0_diag_%%M --split val --batch-size 32
  if errorlevel 1 exit /b 1

  call conda run -n atl_lidar --no-capture-output python -u scripts\101_eval_semantic_multitask_atl.py --run-dir runs\semantic_multitask_atl_aux_p0_diag_%%M --split test --batch-size 32
  if errorlevel 1 exit /b 1
)

call conda run -n atl_lidar --no-capture-output python -u scripts\113_compare_semantic_p0_arch_diagnostic.py
if errorlevel 1 exit /b 1

echo Semantic P0 architecture diagnostic full finished.
endlocal

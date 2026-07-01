@echo off
setlocal
cd /d "%~dp0\.."

conda run -n atl_lidar --no-capture-output python -m py_compile scripts\112_compare_semantic_loao_hard_weight_fusion.py
if errorlevel 1 exit /b %errorlevel%

conda run -n atl_lidar --no-capture-output python -u scripts\112_compare_semantic_loao_hard_weight_fusion.py %*
if errorlevel 1 exit /b %errorlevel%

echo Semantic K8 hard-weight fusion analysis finished.

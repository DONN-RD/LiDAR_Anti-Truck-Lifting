@echo off
setlocal
cd /d "%~dp0\.."

conda run -n atl_lidar --no-capture-output python -u scripts\110_compare_semantic_loao_hard_cases_to_controls.py %*
if errorlevel 1 exit /b %errorlevel%

echo Semantic K6 hard-case control comparison finished.

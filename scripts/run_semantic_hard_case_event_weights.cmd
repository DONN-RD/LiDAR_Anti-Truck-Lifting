@echo off
setlocal
cd /d "%~dp0\.."

conda run -n atl_lidar --no-capture-output python -u scripts\111_make_semantic_hard_case_event_weights.py %*
if errorlevel 1 exit /b %errorlevel%

echo Semantic hard-case event weights finished.

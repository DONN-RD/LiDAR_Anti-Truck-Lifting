@echo off
setlocal
cd /d "%~dp0\.."

conda run -n atl_lidar --no-capture-output python -u scripts\109_make_semantic_loao_hard_case_profile_package.py %*
if errorlevel 1 exit /b %errorlevel%

echo Semantic K6 hard-case profile package finished.

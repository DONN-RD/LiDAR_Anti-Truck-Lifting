@echo off
setlocal
cd /d <REPO_ROOT>
if not exist logs mkdir logs

call conda run -n atl_lidar --no-capture-output python -m py_compile scripts\108_audit_semantic_loao_hard_cases.py
if errorlevel 1 exit /b 1

call conda run -n atl_lidar --no-capture-output python -u scripts\108_audit_semantic_loao_hard_cases.py
if errorlevel 1 exit /b 1

echo Semantic LOAO hard-case audit finished.
endlocal

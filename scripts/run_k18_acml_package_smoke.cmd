@echo off
setlocal
cd /d <REPO_ROOT>
if not exist logs mkdir logs

echo ==== K18 smoke py_compile ====
call conda run -n atl_lidar --no-capture-output python -m py_compile src\atl_lidar_next\common.py scripts\88_make_k11_k18_acml_package.py
if errorlevel 1 exit /b 1

echo ==== K18 smoke package ====
call conda run -n atl_lidar --no-capture-output python -u scripts\88_make_k11_k18_acml_package.py --paths configs\k11_k18_paths.yaml --smoke
if errorlevel 1 exit /b 1

echo K18 smoke passed.
echo Report: reports\k11_k18_acml_evidence_package.md
echo Manifest: reports\tables\table_k18_evidence_manifest.csv
endlocal

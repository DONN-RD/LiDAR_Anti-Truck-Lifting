@echo off
setlocal
cd /d <REPO_ROOT>
if not exist logs mkdir logs

echo [%date% %time%] K18 full py_compile
call conda run -n atl_lidar --no-capture-output python -m py_compile src\atl_lidar_next\common.py scripts\88_make_k11_k18_acml_package.py > logs\k18_00_py_compile.log 2>&1
if errorlevel 1 (
  type logs\k18_00_py_compile.log
  exit /b 1
)

echo [%date% %time%] K18 full package
call conda run -n atl_lidar --no-capture-output python -u scripts\88_make_k11_k18_acml_package.py --paths configs\k11_k18_paths.yaml > logs\k18_01_package_full.log 2>&1
if errorlevel 1 (
  type logs\k18_01_package_full.log
  exit /b 1
)

echo [%date% %time%] K18 full finished.
echo Report: reports\k11_k18_acml_evidence_package.md
echo Manifest: reports\tables\table_k18_evidence_manifest.csv
echo Claims: reports\tables\table_k18_claim_checklist.csv
endlocal

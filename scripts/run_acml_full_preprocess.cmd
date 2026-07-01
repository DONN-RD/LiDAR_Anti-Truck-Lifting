@echo off
setlocal
cd /d <REPO_ROOT>

set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
set CUDA_VISIBLE_DEVICES=0

set CONDA_BAT=D:\Users\Admin\anaconda3\Library\bin\conda.bat
if not exist "%CONDA_BAT%" (
  for /f "delims=" %%I in ('where conda.bat 2^>nul') do (
    set "CONDA_BAT=%%I"
    goto :found_conda
  )
)
:found_conda

if not exist "%CONDA_BAT%" (
  echo Could not find conda.bat. Please check Anaconda installation.
  exit /b 1
)

echo Using conda: %CONDA_BAT%
call "%CONDA_BAT%" run -n atl_lidar --no-capture-output python -u scripts\run_acml_full_runner.py --start-at manifest --stop-after label_tasks %*
set RUN_EXIT=%ERRORLEVEL%
if "%RUN_EXIT%"=="0" (
  echo ACML full preprocessing command completed successfully.
) else (
  echo ACML full preprocessing command failed with exit code %RUN_EXIT%.
)
exit /b %RUN_EXIT%

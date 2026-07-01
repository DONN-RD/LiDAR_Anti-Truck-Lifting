@echo off
setlocal
cd /d <REPO_ROOT>
set LABEL_STUDIO_LOCAL_FILES_SERVING_ENABLED=true
set LABEL_STUDIO_LOCAL_FILES_DOCUMENT_ROOT=<REPO_ROOT>\labels
echo LABEL_STUDIO_LOCAL_FILES_DOCUMENT_ROOT=%LABEL_STUDIO_LOCAL_FILES_DOCUMENT_ROOT%
echo Open http://localhost:8080 after Label Studio starts.
conda run -n hit_env --no-capture-output label-studio start --port 8080
endlocal

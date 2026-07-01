$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath '<REPO_ROOT>'
. .\.agent\env.ps1
New-Item -ItemType Directory -Force -Path 'logs' | Out-Null

cmd /c "conda run -n atl_lidar --no-capture-output python -u scripts\00_env_check.py --config configs\paths.yaml > logs\00_env_check.log 2>&1"
if ($LASTEXITCODE -ne 0) { throw '00_env_check failed' }

cmd /c "conda run -n atl_lidar --no-capture-output python -u scripts\01_make_manifest.py --config configs\paths.yaml --limit-files 200 > logs\01_manifest_smoke.log 2>&1"
if ($LASTEXITCODE -ne 0) { throw '01_make_manifest smoke failed' }

cmd /c "conda run -n atl_lidar --no-capture-output python -u scripts\02_probe_replay.py --config configs\paths.yaml > logs\02_replay_probe.log 2>&1"
if ($LASTEXITCODE -ne 0) { throw '02_probe_replay failed' }

cmd /c "conda run -n atl_lidar --no-capture-output python -u scripts\03_decode_heights.py --config configs\paths.yaml --manifest processed\atl_manifest.csv --limit-events 5 > logs\03_decode_heights_smoke.log 2>&1"
if ($LASTEXITCODE -ne 0) { throw '03_decode_heights smoke failed' }

cmd /c "conda run -n atl_lidar --no-capture-output python -u scripts\04_preprocess_atl.py --config configs\paths.yaml --limit-events 8 > logs\04_preprocess_atl_smoke.log 2>&1"
if ($LASTEXITCODE -ne 0) { throw '04_preprocess_atl smoke failed' }

cmd /c "conda run -n atl_lidar --no-capture-output python -u scripts\05_preprocess_frog.py --config configs\paths.yaml --limit-scans 2048 > logs\05_preprocess_frog_smoke.log 2>&1"
if ($LASTEXITCODE -ne 0) { throw '05_preprocess_frog smoke failed' }

cmd /c "conda run -n atl_lidar --no-capture-output python -u scripts\06_make_splits.py --config configs\paths.yaml --seed-list 0 > logs\06_make_splits_smoke.log 2>&1"
if ($LASTEXITCODE -ne 0) { throw '06_make_splits smoke failed' }

cmd /c "conda run -n atl_lidar --no-capture-output python -u scripts\07_export_label_tasks.py --config configs\paths.yaml --limit-events 20 --key-heights-mm 0 300 500 650 800 > logs\07_label_tasks_smoke.log 2>&1"
if ($LASTEXITCODE -ne 0) { throw '07_export_label_tasks smoke failed' }

cmd /c "conda run -n atl_lidar --no-capture-output python -u scripts\10_eval_rule_baseline.py --config configs\paths.yaml --split processed\splits\seed0_smoke.json > logs\10_rule_baseline_smoke.log 2>&1"
if ($LASTEXITCODE -ne 0) { throw '10_eval_rule_baseline smoke failed' }

cmd /c "conda run -n atl_lidar --no-capture-output python -u scripts\11_train_classical_baseline.py --config configs\paths.yaml --split processed\splits\seed0_smoke.json > logs\11_classical_baseline_smoke.log 2>&1"
if ($LASTEXITCODE -ne 0) { throw '11_train_classical_baseline smoke failed' }

cmd /c "conda run -n atl_lidar --no-capture-output python -u scripts\20_pretrain_frog_ssl.py --config configs\paths.yaml --seed 0 --limit-scans 2048 --epochs 1 --max-steps 20 --batch-size 8 --run-name frog_ssl_smoke > logs\20_frog_ssl_smoke.log 2>&1"
if ($LASTEXITCODE -ne 0) { throw '20_pretrain_frog_ssl smoke failed' }

cmd /c "conda run -n atl_lidar --no-capture-output python -u scripts\30_train_atl.py --config configs\paths.yaml --model cnn_tcn --seed 0 --epochs 1 --max-steps 20 --batch-size 8 --limit-events-per-class 4 --run-name atl_cnn_tcn_smoke > logs\30_train_atl_smoke.log 2>&1"
if ($LASTEXITCODE -ne 0) { throw '30_train_atl smoke failed' }

cmd /c "conda run -n atl_lidar --no-capture-output python -u scripts\31_eval_atl.py --config configs\paths.yaml --run-dir runs\atl_cnn_tcn_smoke > logs\31_eval_atl_smoke.log 2>&1"
if ($LASTEXITCODE -ne 0) { throw '31_eval_atl smoke failed' }

cmd /c "conda run -n atl_lidar --no-capture-output python -u scripts\40_run_acml_matrix.py --paths configs\paths.yaml --config configs\acml_smoke.yaml --run-name acml_smoke > logs\40_acml_matrix_smoke.log 2>&1"
if ($LASTEXITCODE -ne 0) { throw '40_run_acml_matrix smoke failed' }

cmd /c "conda run -n atl_lidar --no-capture-output python -u scripts\41_make_acml_tables.py --paths configs\paths.yaml --run-root runs --out reports\tables > logs\41_tables_smoke.log 2>&1"
if ($LASTEXITCODE -ne 0) { throw '41_make_acml_tables smoke failed' }

cmd /c "conda run -n atl_lidar --no-capture-output python -u scripts\42_make_acml_figures.py --paths configs\paths.yaml --run-root runs --out paper\figures > logs\42_figures_smoke.log 2>&1"
if ($LASTEXITCODE -ne 0) { throw '42_make_acml_figures smoke failed' }

Write-Host 'ACML smoke run passed.'

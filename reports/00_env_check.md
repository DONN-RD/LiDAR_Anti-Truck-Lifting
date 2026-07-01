# ATL ACML Environment Check

- Generated at: 2026-06-26T00:26:26
- Working directory: `<REPO_ROOT>`
- Config: `configs\paths.yaml`
- Platform: `Windows-10-10.0.26100-SP0`
- Conda env: `atl_lidar`

## Required Paths

| Key | Path | Exists |
| --- | --- | --- |
| root | <REPO_ROOT> | yes |
| atl_class_dir | <REPO_ROOT>/data/port_atl/anonymized_events | yes |
| atl_alarm_dir | <REPO_ROOT>/data/port_atl/anonymized_events/alarm | yes |
| atl_safe_dir | <REPO_ROOT>/data/port_atl/anonymized_events/safe | yes |
| frog_dir | <REPO_ROOT>/data_2/frog | yes |
| replay_dir | <REPO_ROOT>/Atl_Replay | yes |
| processed_dir | <REPO_ROOT>/processed | yes |
| runs_dir | <REPO_ROOT>/runs | yes |
| reports_dir | <REPO_ROOT>/reports | yes |
| labels_dir | <REPO_ROOT>/labels | yes |

## File Extensions

### ATL alarm

- `.txt`: 13

### ATL safe

- `.log`: 193
- `.txt`: 7

### FROG

- `.h5`: 2

## Packages

| Package | Installed | Version | Extra |
| --- | --- | --- | --- |
| python | yes | 3.10.20 \| packaged by conda-forge \| (main, Mar  5 2026, 16:36:49) [MSC v.1944 64 bit (AMD64)] | CPython |
| torch | yes | 2.4.0+cu121 | cuda_available=True; device=NVIDIA RTX A3000 12GB Laptop GPU |
| numpy | yes | 1.26.4 |  |
| pandas | yes | 2.3.3 |  |
| sklearn | yes | 1.7.2 |  |
| matplotlib | yes | 3.10.9 |  |
| onnxruntime | yes | 1.23.2 |  |

## Atl_Replay Executables

- `Atl_Replay\bin\Debug\net8.0-windows\Atl_Replay.exe`

## Result

- Status: PASS
- All required paths exist.

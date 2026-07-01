# Port ATL LiDAR

Open-source code and data package for anti-truck-lifting detection with single-line vertical LiDAR.

The project provides a complete offline workflow for port event data: raw log parsing, event manifest creation, tensor preprocessing, train/test splitting, baseline evaluation, saliency-guided keyframe selection, model training, robustness checks, and ONNX export for deployment.

## What Is Included

- `src/`: Python modules for data loading, feature extraction, model definitions, metrics, decision logic, and deployment helpers.
- `scripts/`: command-line scripts for preprocessing, training, evaluation, ablation studies, robustness checks, deployment export, and figure/table generation.
- `configs/`: release-relative configuration files. `configs/paths.yaml` points to the anonymized dataset in this package.
- `data/port_atl/anonymized_events/`: anonymized port LiDAR event files.
- `data/port_atl/manifest.csv`: anonymized data manifest with labels, paths, sizes, and SHA-256 checksums.
- `data/frog/`: public FROG LiDAR data is included under `data/frog/`.
- `processed/`: lightweight manifests, split files, and keyframe indices. Large generated tensor caches are not bundled and can be regenerated.
- `labels/`: semantic label task files and review candidate lists used by the auxiliary analysis pipeline.
- `reports/`: experiment summaries, CSV tables, and reproducibility records.
- `paper/`: reusable figures, tables, and plotting source data.
- `runs/`: saved metrics, predictions, configs, and selected ONNX deployment artifacts. Large PyTorch checkpoints are not bundled.

## Dataset

The bundled port dataset contains 213 anonymized events:

- 13 alarm events
- 200 safe events

All original file names were replaced with stable anonymous names such as:

- `portatl_alarm_0001.txt`
- `portatl_safe_0001.log`

The public manifest is available at:

```text
data/port_atl/manifest.csv
```

The raw event contents are not geometrically altered by the renaming process.

## Environment

The code was developed with Python 3.10. A typical setup is:

```powershell
conda create -n atl_lidar python=3.10
conda activate atl_lidar
pip install -r requirements.txt
```

GPU acceleration is useful for training, but the preprocessing and many evaluation scripts can run on CPU.

## Quick Start

From the repository root:

```powershell
python scripts/01_make_manifest.py --config configs/paths.yaml
python scripts/04_preprocess_atl.py --config configs/paths.yaml
python scripts/114_make_saliency_keyframes.py --config configs/paths.yaml
```

Run a short pipeline check:

```powershell
cmd /c scripts/run_k12_keyframe_ablation_smoke.cmd
```

Smoke runs are intentionally small and are meant to check that the environment and file paths work.

## Training And Evaluation

Common entry points:

```powershell
python scripts/30_train_atl.py --help
python scripts/31_eval_atl.py --help
python scripts/100_train_semantic_multitask_atl.py --help
python scripts/101_eval_semantic_multitask_atl.py --help
```

The main event-level workflow uses anonymized event splits under:

```text
processed/splits/
```

Saliency-keyframe experiments can be launched through the provided `.cmd` wrappers, for example:

```powershell
cmd /c scripts/run_k12_keyframe_ablation_smoke.cmd
cmd /c scripts/run_k14_risk_control_smoke.cmd
cmd /c scripts/run_k17_deployment_smoke.cmd
```

Full training commands are also included, but they can take much longer and should be run only after smoke checks pass.

## Deployment Artifacts

Selected ONNX artifacts are included under:

```text
runs/k11_best/
```

This folder contains:

- `model.onnx`
- `model_int8_qlinear.onnx`
- export metadata

Benchmark scripts are available in:

```text
scripts/126_k17_deployment_report.py
scripts/run_k17_deployment_smoke.cmd
scripts/run_k17_deployment_full.cmd
```

## Regenerating Derived Files

Large derived tensor caches and PyTorch checkpoints are not included to keep the package manageable. They can be regenerated from the anonymized event files using the preprocessing and training scripts.

Useful commands:

```powershell
python scripts/01_make_manifest.py --config configs/paths.yaml
python scripts/04_preprocess_atl.py --config configs/paths.yaml
python scripts/63_resample_keyframes.py --config configs/paths.yaml
python scripts/114_make_saliency_keyframes.py --config configs/paths.yaml
```

## Notes

- The package is designed for offline algorithm development and reproducible evaluation on the bundled anonymized data.
- Keep event-level splits when training and testing; do not randomly split frames from the same event across train and test sets.
- The original-to-anonymous file-name mapping is intentionally not included in this public package.
- Add a project license before publishing this repository publicly.

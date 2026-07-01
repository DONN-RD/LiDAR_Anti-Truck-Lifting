"""Run the ACML smoke/full experiment matrix dispatcher."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Dict, List

import yaml


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run ACML experiment matrix from a YAML config.")
    parser.add_argument("--paths", default="configs/paths.yaml", help="Path config YAML.")
    parser.add_argument("--config", required=True, help="Experiment matrix YAML.")
    parser.add_argument("--run-name", required=True, help="Matrix run name.")
    return parser.parse_args()


def load_yaml(path: Path) -> Dict[str, object]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def run_command(name: str, command: List[str], log_path: Path) -> Dict[str, object]:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    print(f"[matrix] running {name}", flush=True)
    with log_path.open("w", encoding="utf-8") as log:
        log.write("COMMAND: " + " ".join(command) + "\n\nOUTPUT:\n")
        log.flush()
        process = subprocess.Popen(
            command,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            bufsize=1,
        )
        assert process.stdout is not None
        for line in process.stdout:
            print(line, end="", flush=True)
            log.write(line)
            log.flush()
        returncode = process.wait()
        log.write(f"\nRETURN_CODE: {returncode}\n")
    if returncode != 0:
        raise RuntimeError(f"{name} failed with exit code {returncode}; see {log_path}")
    print(f"[matrix] finished {name}", flush=True)
    return {"name": name, "command": command, "log": str(log_path), "returncode": returncode}


def ensure_full_ps1(root: Path) -> Path:
    script_path = root / "scripts" / "run_acml_full.ps1"
    if script_path.exists():
        return script_path
    content = """$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath '<REPO_ROOT>'
. .\\.agent\\env.ps1
New-Item -ItemType Directory -Force -Path 'logs' | Out-Null
cmd /c "conda run -n atl_lidar --no-capture-output python -u scripts\\40_run_acml_matrix.py --paths configs\\paths.yaml --config configs\\acml_full.yaml --run-name acml_full > logs\\40_acml_matrix_full.log 2>&1"
if ($LASTEXITCODE -ne 0) { throw '40_run_acml_matrix full failed' }
cmd /c "conda run -n atl_lidar --no-capture-output python -u scripts\\50_export_onnx.py --config configs\\paths.yaml --select-best --run-root runs > logs\\50_export_onnx_full.log 2>&1"
if ($LASTEXITCODE -ne 0) { throw '50_export_onnx full failed' }
cmd /c "conda run -n atl_lidar --no-capture-output python -u scripts\\51_quantize_onnx.py --config configs\\paths.yaml --run-root runs --method int8_ptq > logs\\51_quantize_onnx_full.log 2>&1"
if ($LASTEXITCODE -ne 0) { throw '51_quantize_onnx full failed' }
cmd /c "conda run -n atl_lidar --no-capture-output python -u scripts\\52_benchmark_edge.py --config configs\\paths.yaml --run-root runs --repeats 1000 --batch-size 1 > logs\\52_benchmark_edge_full.log 2>&1"
if ($LASTEXITCODE -ne 0) { throw '52_benchmark_edge full failed' }
cmd /c "conda run -n atl_lidar --no-capture-output python -u scripts\\41_make_acml_tables.py --paths configs\\paths.yaml --run-root runs --out reports\\tables > logs\\41_tables_full.log 2>&1"
if ($LASTEXITCODE -ne 0) { throw '41_make_acml_tables full failed' }
cmd /c "conda run -n atl_lidar --no-capture-output python -u scripts\\42_make_acml_figures.py --paths configs\\paths.yaml --run-root runs --out paper\\figures > logs\\42_figures_full.log 2>&1"
if ($LASTEXITCODE -ne 0) { throw '42_make_acml_figures full failed' }
Write-Host 'ACML full run finished.'
"""
    script_path.write_text(content, encoding="ascii")
    return script_path


def split_for_seed(root: Path, seed: int, mode: str) -> Path:
    split_dir = root / "processed" / "splits"
    if mode == "smoke":
        return split_dir / "seed0_smoke.json"
    seed_split = split_dir / f"seed{seed}_split.csv"
    if seed_split.exists():
        return seed_split
    raise FileNotFoundError(
        f"Missing full split for seed {seed}: {seed_split}. "
        "Run scripts\\run_acml_full_preprocess.cmd before the full matrix."
    )


def main() -> int:
    args = parse_args()
    paths = load_yaml(Path(args.paths))
    config = load_yaml(Path(args.config))
    root = Path(paths["root"])
    logs_dir = root / "logs"
    seed_list = config.get("seed_list", [0])
    mode = str(config.get("mode", "smoke"))
    required_models = [
        "rule",
        "classical_rf",
        "cnn1d",
        "cnn_tcn",
        "cnn_transformer",
        "frog_ssl_cnn1d",
        "frog_ssl_cnn_tcn",
        "frog_ssl_cnn_transformer",
        "ours_sem_motion",
    ]
    models = list(dict.fromkeys([*required_models, *config.get("models", [])]))
    train_cfg = config.get("train", {})
    limits = config.get("limits", {})
    batch_size = int(train_cfg.get("batch_size", 8))
    atl_epochs = int(train_cfg.get("atl_epochs", 1))
    max_steps = limits.get("max_steps", 20)
    limit_events_per_class = limits.get("atl_events_per_class", 4)

    records: List[Dict[str, object]] = []
    for seed in seed_list:
        split_path = split_for_seed(root, int(seed), mode)
        for model in models:
            if model == "rule":
                records.append(
                    run_command(
                        f"{model}_seed{seed}",
                        [
                            sys.executable,
                            "scripts/10_eval_rule_baseline.py",
                            "--config",
                            args.paths,
                            "--split",
                            str(split_path),
                        ],
                        logs_dir / f"40_{args.run_name}_{model}_seed{seed}.log",
                    )
                )
                continue
            if model == "classical_rf":
                records.append(
                    run_command(
                        f"{model}_seed{seed}",
                        [
                            sys.executable,
                            "scripts/11_train_classical_baseline.py",
                            "--config",
                            args.paths,
                            "--split",
                            str(split_path),
                            "--seed",
                            str(seed),
                        ],
                        logs_dir / f"40_{args.run_name}_{model}_seed{seed}.log",
                    )
                )
                continue

            run_name = f"{args.run_name}_{model}_seed{seed}"
            train_cmd = [
                sys.executable,
                "scripts/30_train_atl.py",
                "--config",
                args.paths,
                "--split",
                str(split_path),
                "--model",
                model,
                "--seed",
                str(seed),
                "--epochs",
                str(atl_epochs),
                "--batch-size",
                str(batch_size),
                "--run-name",
                run_name,
            ]
            if max_steps is not None:
                train_cmd.extend(["--max-steps", str(max_steps)])
            if limit_events_per_class is not None:
                train_cmd.extend(["--limit-events-per-class", str(limit_events_per_class)])
            if model.startswith("frog_ssl"):
                pretrained = root / "runs" / "frog_ssl_smoke" / "best.pt"
                if pretrained.exists():
                    train_cmd.extend(["--pretrained", str(pretrained)])
            records.append(
                run_command(
                    f"{model}_train_seed{seed}",
                    train_cmd,
                    logs_dir / f"40_{args.run_name}_{model}_train_seed{seed}.log",
                )
            )
            records.append(
                run_command(
                    f"{model}_eval_seed{seed}",
                    [
                        sys.executable,
                        "scripts/31_eval_atl.py",
                        "--config",
                        args.paths,
                        "--run-dir",
                        str(root / "runs" / run_name),
                    ],
                    logs_dir / f"40_{args.run_name}_{model}_eval_seed{seed}.log",
                )
            )

    summary_path = root / "runs" / f"{args.run_name}_matrix.json"
    summary_path.write_text(json.dumps({"run_name": args.run_name, "records": records}, indent=2) + "\n", encoding="utf-8")
    full_ps1 = ""
    if mode == "smoke":
        full_ps1 = str(ensure_full_ps1(root))
    print(f"Wrote matrix summary: {summary_path}")
    if full_ps1:
        print(f"Wrote full-run script (not executed): {full_ps1}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

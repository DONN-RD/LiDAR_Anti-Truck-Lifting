"""ASCII-safe full ACML runner.

This runner is intended to be launched once inside the atl_lidar conda env.
It then calls project Python scripts through sys.executable, avoiding repeated
PowerShell/conda handshakes.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import subprocess
import sys
import traceback
from pathlib import Path
from typing import Dict, List, Tuple


STAGES = [
    "manifest",
    "decode",
    "preprocess_atl",
    "preprocess_frog",
    "splits",
    "label_tasks",
    "matrix",
    "export",
    "quantize",
    "benchmark",
    "tables",
    "figures",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run or resume the full ACML pipeline.")
    parser.add_argument("--paths", default="configs/paths.yaml", help="Path config YAML.")
    parser.add_argument("--matrix-config", default="configs/acml_full.yaml", help="Full matrix YAML.")
    parser.add_argument("--run-name", default=None, help="Full run prefix. Default: timestamped acml_full_<tag>.")
    parser.add_argument("--resume-latest", action="store_true", help="Resume from the newest runs/*_matrix.json.")
    parser.add_argument("--start-at", choices=STAGES, default=None, help="First stage to run.")
    parser.add_argument("--stop-after", choices=STAGES, default=None, help="Stop after this stage.")
    parser.add_argument("--repeats", type=int, default=1000, help="Edge benchmark repeats.")
    parser.add_argument("--batch-size", type=int, default=1, help="Edge benchmark batch size.")
    parser.add_argument("--dry-run", action="store_true", help="Print commands without executing.")
    return parser.parse_args()


def timestamp() -> str:
    return dt.datetime.now().strftime("%Y%m%d_%H%M%S")


def log_stamp() -> str:
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def latest_matrix_run(root: Path) -> str:
    candidates = sorted((root / "runs").glob("*_matrix.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not candidates:
        raise FileNotFoundError("No runs/*_matrix.json file found for resume.")
    payload = json.loads(candidates[0].read_text(encoding="utf-8"))
    return str(payload["run_name"])


def stage_commands(run_name: str, repeats: int, batch_size: int, paths: str, matrix_config: str) -> List[Tuple[str, List[str]]]:
    python = sys.executable
    return [
        (
            "manifest",
            [
                python,
                "-u",
                "scripts/01_make_manifest.py",
                "--config",
                paths,
            ],
        ),
        (
            "decode",
            [
                python,
                "-u",
                "scripts/03_decode_heights.py",
                "--config",
                paths,
                "--manifest",
                "processed/atl_manifest.csv",
            ],
        ),
        (
            "preprocess_atl",
            [
                python,
                "-u",
                "scripts/04_preprocess_atl.py",
                "--config",
                paths,
            ],
        ),
        (
            "preprocess_frog",
            [
                python,
                "-u",
                "scripts/05_preprocess_frog.py",
                "--config",
                paths,
            ],
        ),
        (
            "splits",
            [
                python,
                "-u",
                "scripts/06_make_splits.py",
                "--config",
                paths,
                "--seed-list",
                "0",
                "1",
                "2",
                "3",
                "4",
            ],
        ),
        (
            "label_tasks",
            [
                python,
                "-u",
                "scripts/07_export_label_tasks.py",
                "--config",
                paths,
                "--key-heights-mm",
                "0",
                "300",
                "500",
                "650",
                "800",
            ],
        ),
        (
            "matrix",
            [
                python,
                "-u",
                "scripts/40_run_acml_matrix.py",
                "--paths",
                paths,
                "--config",
                matrix_config,
                "--run-name",
                run_name,
            ],
        ),
        (
            "export",
            [
                python,
                "-u",
                "scripts/50_export_onnx.py",
                "--config",
                paths,
                "--select-best",
                "--run-root",
                "runs",
                "--run-prefix",
                run_name,
            ],
        ),
        (
            "quantize",
            [
                python,
                "-u",
                "scripts/51_quantize_onnx.py",
                "--config",
                paths,
                "--run-root",
                "runs",
                "--run-prefix",
                run_name,
                "--method",
                "int8_ptq",
            ],
        ),
        (
            "benchmark",
            [
                python,
                "-u",
                "scripts/52_benchmark_edge.py",
                "--config",
                paths,
                "--run-root",
                "runs",
                "--run-prefix",
                run_name,
                "--repeats",
                str(repeats),
                "--batch-size",
                str(batch_size),
            ],
        ),
        (
            "tables",
            [
                python,
                "-u",
                "scripts/41_make_acml_tables.py",
                "--paths",
                paths,
                "--run-root",
                "runs",
                "--out",
                "reports/tables",
                "--run-prefix",
                run_name,
            ],
        ),
        (
            "figures",
            [
                python,
                "-u",
                "scripts/42_make_acml_figures.py",
                "--paths",
                paths,
                "--run-root",
                "runs",
                "--out",
                "paper/figures",
            ],
        ),
    ]


def stage_slice(commands: List[Tuple[str, List[str]]], start_at: str, stop_after: str | None) -> List[Tuple[str, List[str]]]:
    start = STAGES.index(start_at)
    stop = STAGES.index(stop_after) if stop_after else len(STAGES) - 1
    if stop < start:
        raise ValueError("--stop-after must be the same as or later than --start-at.")
    wanted = set(STAGES[start : stop + 1])
    return [(name, command) for name, command in commands if name in wanted]


def run_stage(index: int, total: int, name: str, command: List[str], log_path: Path, dry_run: bool) -> None:
    print(f"[{log_stamp()}] START {index}/{total} - {name}", flush=True)
    print(f"[{log_stamp()}] LOG   {log_path}", flush=True)
    print(f"[{log_stamp()}] CMD   {' '.join(command)}", flush=True)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("w", encoding="utf-8") as log:
        log.write(f"START: {log_stamp()}\n")
        log.write(f"STEP: {name}\n")
        log.write("COMMAND: " + " ".join(command) + "\n\n")
        log.flush()
        if dry_run:
            log.write("DRY_RUN: true\nEXIT_CODE: 0\n")
            print(f"[{log_stamp()}] DRY-RUN {index}/{total} - {name}", flush=True)
            return
        process = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        assert process.stdout is not None
        for line in process.stdout:
            print(line, end="", flush=True)
            log.write(line)
            log.flush()
        returncode = process.wait()
        log.write(f"\nEND: {log_stamp()}\nEXIT_CODE: {returncode}\n")
        log.flush()
    if returncode != 0:
        raise RuntimeError(f"Stage {name} failed with exit code {returncode}; see {log_path}")
    print(f"[{log_stamp()}] DONE  {index}/{total} - {name}", flush=True)


def write_status(path: Path, payload: Dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = dict(payload)
    payload["updated_at"] = log_stamp()
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    args = parse_args()
    root = Path.cwd()
    if args.resume_latest:
        run_name = args.run_name or latest_matrix_run(root)
        start_at = args.start_at or "export"
    else:
        run_name = args.run_name or f"acml_full_{timestamp()}"
        start_at = args.start_at or "manifest"
    log_tag = run_name.replace("acml_full_", "", 1)
    log_dir = root / "logs" / f"full_{log_tag}"
    status_path = log_dir / ("RUN_STATUS_DRY_RUN.json" if args.dry_run else "RUN_STATUS.json")
    commands = stage_slice(
        stage_commands(run_name, args.repeats, args.batch_size, args.paths, args.matrix_config),
        start_at,
        args.stop_after,
    )
    print(f"[{log_stamp()}] ACML full runner started.", flush=True)
    print(f"[{log_stamp()}] RUN_NAME {run_name}", flush=True)
    print(f"[{log_stamp()}] LOG_DIR  {log_dir}", flush=True)
    write_status(
        status_path,
        {
            "status": "running",
            "run_name": run_name,
            "log_dir": str(log_dir),
            "start_at": start_at,
            "stop_after": args.stop_after,
            "stages": [name for name, _command in commands],
            "repeats": args.repeats,
            "batch_size": args.batch_size,
            "dry_run": args.dry_run,
        },
    )
    try:
        for idx, (name, command) in enumerate(commands, start=1):
            write_status(
                status_path,
                {
                    "status": "running",
                    "run_name": run_name,
                    "log_dir": str(log_dir),
                    "current_stage": name,
                    "stage_index": idx,
                    "stage_total": len(commands),
                    "repeats": args.repeats,
                    "batch_size": args.batch_size,
                    "dry_run": args.dry_run,
                },
            )
            log_path = log_dir / f"{STAGES.index(name) + 1:02d}_{name}.log"
            run_stage(idx, len(commands), name, command, log_path, args.dry_run)
        write_status(
            status_path,
            {
                "status": "complete",
                "run_name": run_name,
                "log_dir": str(log_dir),
                "stages": [name for name, _command in commands],
                "repeats": args.repeats,
                "batch_size": args.batch_size,
                "dry_run": args.dry_run,
            },
        )
        print(f"[{log_stamp()}] ACML full runner finished successfully.", flush=True)
        print(f"[{log_stamp()}] STATUS {status_path}", flush=True)
        return 0
    except Exception as exc:
        write_status(
            status_path,
            {
                "status": "failed",
                "run_name": run_name,
                "log_dir": str(log_dir),
                "error_type": type(exc).__name__,
                "error": str(exc),
                "traceback": traceback.format_exc(),
                "repeats": args.repeats,
                "batch_size": args.batch_size,
                "dry_run": args.dry_run,
            },
        )
        print(f"[{log_stamp()}] ACML full runner failed: {type(exc).__name__}: {exc}", flush=True)
        print(f"[{log_stamp()}] STATUS {status_path}", flush=True)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

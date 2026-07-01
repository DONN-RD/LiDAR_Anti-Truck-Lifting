"""Freeze and audit the existing full ACML run without modifying run outputs."""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path
from typing import Dict, Iterable, List, Optional


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Audit an existing ACML full run and write a reproducible file index."
    )
    parser.add_argument("--config", default="configs/paths.yaml", help="Path to paths.yaml.")
    parser.add_argument(
        "--run-prefix",
        required=True,
        help="Run prefix to freeze, for example acml_full_20260626_102640.",
    )
    return parser.parse_args()


def load_simple_yaml(path: Path) -> Dict[str, str]:
    data: Dict[str, str] = {}
    for line_no, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            raise ValueError(f"Invalid config line {line_no}: {raw_line}")
        key, value = line.split(":", 1)
        value = value.strip()
        if (value.startswith('"') and value.endswith('"')) or (
            value.startswith("'") and value.endswith("'")
        ):
            value = value[1:-1]
        data[key.strip()] = value
    return data


def rel(path: Path, root: Path) -> str:
    try:
        return str(path.resolve().relative_to(root.resolve()))
    except ValueError:
        return str(path)


def sha1_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha1()
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(chunk_size)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def status_row(name: str, path: Path, required: bool = True) -> Dict[str, object]:
    exists = path.exists()
    return {
        "name": name,
        "path": path,
        "required": required,
        "exists": exists,
        "size_bytes": path.stat().st_size if exists and path.is_file() else "",
        "mtime_iso": dt.datetime.fromtimestamp(path.stat().st_mtime).isoformat(timespec="seconds")
        if exists
        else "",
    }


def run_log_dir(root: Path, run_prefix: str) -> Path:
    stem = run_prefix
    if stem.startswith("acml_full_"):
        stem = stem[len("acml_full_") :]
    return root / "logs" / f"full_{stem}"


def iter_inventory_files(paths: Dict[str, str], run_prefix: str) -> List[Path]:
    root = Path(paths["root"])
    runs_dir = Path(paths["runs_dir"])
    reports_dir = Path(paths["reports_dir"])
    processed_dir = Path(paths["processed_dir"])
    logs_dir = root / "logs"

    files: List[Path] = []

    matrix_file = runs_dir / f"{run_prefix}_matrix.json"
    if matrix_file.exists():
        files.append(matrix_file)

    for run_dir in sorted(runs_dir.glob(f"{run_prefix}*")):
        if run_dir.is_dir():
            files.extend(sorted(path for path in run_dir.rglob("*") if path.is_file()))

    for pattern in [
        "tables/table1_dataset.csv",
        "tables/table2_main_results.csv",
        "tables/table2_bootstrap_ci.csv",
        "tables/table5_deployment.csv",
        f"existing_run_audit_{run_prefix}.md",
        f"framework_comparison_{run_prefix}.md",
        f"result_analysis_{run_prefix}.md",
        f"research_result_analysis_{run_prefix}.md",
    ]:
        path = reports_dir / pattern
        if path.exists():
            files.append(path)

    for pattern in [
        "atl_manifest.csv",
        "atl_index.csv",
        "frog_index.csv",
        "atl_heights.csv",
    ]:
        path = processed_dir / pattern
        if path.exists():
            files.append(path)

    log_dir = run_log_dir(root, run_prefix)
    if log_dir.exists():
        files.extend(sorted(path for path in log_dir.rglob("*") if path.is_file()))

    unique: Dict[str, Path] = {}
    for path in files:
        unique[str(path.resolve()).lower()] = path
    return sorted(unique.values(), key=lambda p: str(p).lower())


def write_inventory(path: Path, root: Path, files: List[Path], run_prefix: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "run_prefix",
        "rel_path",
        "abs_path",
        "suffix",
        "size_bytes",
        "mtime_iso",
        "sha1",
    ]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for file_path in files:
            stat = file_path.stat()
            writer.writerow(
                {
                    "run_prefix": run_prefix,
                    "rel_path": rel(file_path, root),
                    "abs_path": str(file_path.resolve()),
                    "suffix": file_path.suffix.lower(),
                    "size_bytes": stat.st_size,
                    "mtime_iso": dt.datetime.fromtimestamp(stat.st_mtime).isoformat(
                        timespec="seconds"
                    ),
                    "sha1": sha1_file(file_path),
                }
            )


def table(headers: Iterable[str], rows: Iterable[Iterable[object]]) -> str:
    def clean(value: object) -> str:
        return str(value).replace("\n", " ").replace("|", "\\|")

    header_list = list(headers)
    lines = [
        "| " + " | ".join(header_list) + " |",
        "| " + " | ".join(["---"] * len(header_list)) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(clean(cell) for cell in row) + " |")
    return "\n".join(lines)


def load_json_if_exists(path: Path) -> Optional[Dict[str, object]]:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def build_report(
    run_prefix: str,
    root: Path,
    check_rows: List[Dict[str, object]],
    run_dirs: List[Path],
    inventory_path: Path,
    inventory_files: List[Path],
    run_status: Optional[Dict[str, object]],
) -> str:
    prediction_rows = []
    missing_predictions = 0
    for run_dir in run_dirs:
        prediction_path = run_dir / "predictions.csv"
        exists = prediction_path.exists()
        if not exists:
            missing_predictions += 1
        prediction_rows.append((run_dir.name, "yes" if exists else "no"))

    status = "PASS"
    if any(row["required"] and not row["exists"] for row in check_rows) or missing_predictions:
        status = "CHECK"

    status_lines = []
    if run_status:
        for key in ["status", "run_name", "updated_at"]:
            if key in run_status:
                status_lines.append(f"- {key}: `{run_status[key]}`")
        completed = run_status.get("completed_stages")
        if isinstance(completed, list):
            status_lines.append(f"- completed_stages: {len(completed)}")
    else:
        status_lines.append("- RUN_STATUS JSON was not available or could not be parsed.")

    return "\n".join(
        [
            "# Existing Full Run Audit",
            "",
            f"- Generated at: {dt.datetime.now().isoformat(timespec='seconds')}",
            f"- Run prefix: `{run_prefix}`",
            f"- Root: `{root}`",
            f"- Status: `{status}`",
            "",
            "## Required Outputs",
            "",
            table(
                ["Name", "Required", "Exists", "Path", "Size bytes"],
                [
                    (
                        row["name"],
                        "yes" if row["required"] else "no",
                        "yes" if row["exists"] else "no",
                        rel(Path(row["path"]), root),
                        row["size_bytes"],
                    )
                    for row in check_rows
                ],
            ),
            "",
            "## RUN_STATUS",
            "",
            "\n".join(status_lines),
            "",
            "## Run Directories",
            "",
            table(
                ["Metric", "Value"],
                [
                    ("Matching run directories", len(run_dirs)),
                    ("Missing predictions.csv", missing_predictions),
                    ("Inventory files", len(inventory_files)),
                    ("Inventory CSV", rel(inventory_path, root)),
                ],
            ),
            "",
            "## Prediction File Coverage",
            "",
            table(["Run directory", "predictions.csv"], prediction_rows),
            "",
            "## Notes",
            "",
            "- This phase is read-only for logs, runs, reports, and raw data.",
            "- The generated inventory records file paths, sizes, mtimes, and SHA1 hashes.",
            "- The inventory can be used as a reproducibility index for downstream safety-study phases.",
        ]
    ) + "\n"


def main() -> int:
    args = parse_args()
    paths = load_simple_yaml(Path(args.config))
    root = Path(paths["root"]).resolve()
    reports_dir = Path(paths["reports_dir"])
    processed_dir = Path(paths["processed_dir"])
    runs_dir = Path(paths["runs_dir"])

    log_status_path = run_log_dir(root, args.run_prefix) / "RUN_STATUS.json"
    required = [
        status_row("RUN_STATUS.json", log_status_path, required=False),
        status_row("table1_dataset.csv", reports_dir / "tables" / "table1_dataset.csv"),
        status_row("table2_main_results.csv", reports_dir / "tables" / "table2_main_results.csv"),
        status_row("table5_deployment.csv", reports_dir / "tables" / "table5_deployment.csv"),
        status_row("matrix.json", runs_dir / f"{args.run_prefix}_matrix.json"),
    ]

    run_dirs = sorted(path for path in runs_dir.glob(f"{args.run_prefix}*") if path.is_dir())
    required.append(
        {
            "name": "matching run directories",
            "path": runs_dir / f"{args.run_prefix}*",
            "required": True,
            "exists": bool(run_dirs),
            "size_bytes": len(run_dirs),
            "mtime_iso": "",
        }
    )

    inventory_files = iter_inventory_files(paths, args.run_prefix)
    inventory_path = processed_dir / f"existing_run_files_{args.run_prefix}.csv"
    write_inventory(inventory_path, root, inventory_files, args.run_prefix)

    report_path = reports_dir / f"existing_run_audit_{args.run_prefix}.md"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report = build_report(
        args.run_prefix,
        root,
        required,
        run_dirs,
        inventory_path,
        inventory_files,
        load_json_if_exists(log_status_path),
    )
    report_path.write_text(report, encoding="utf-8")

    missing_required = [row for row in required if row["required"] and not row["exists"]]
    missing_predictions = [run_dir for run_dir in run_dirs if not (run_dir / "predictions.csv").exists()]
    print(f"Wrote {report_path}")
    print(f"Wrote {inventory_path}")
    print(f"Matching run directories: {len(run_dirs)}")
    print(f"Inventory files: {len(inventory_files)}")
    print(f"Missing required checks: {len(missing_required)}")
    print(f"Missing predictions.csv: {len(missing_predictions)}")
    return 1 if missing_required or missing_predictions else 0


if __name__ == "__main__":
    sys.exit(main())

"""Environment and path audit for the ATL LiDAR ACML project."""

from __future__ import annotations

import argparse
import datetime as dt
import importlib
import os
import platform
import sys
from collections import Counter
from pathlib import Path
from typing import Dict, Iterable, List, Tuple


REQUIRED_PATH_KEYS = [
    "root",
    "atl_class_dir",
    "atl_alarm_dir",
    "atl_safe_dir",
    "frog_dir",
    "replay_dir",
    "processed_dir",
    "runs_dir",
    "reports_dir",
    "labels_dir",
]

PACKAGE_IMPORTS = [
    ("python", None),
    ("torch", "torch"),
    ("numpy", "numpy"),
    ("pandas", "pandas"),
    ("sklearn", "sklearn"),
    ("matplotlib", "matplotlib"),
    ("onnxruntime", "onnxruntime"),
]

EXECUTABLE_SUFFIXES = {".exe", ".bat", ".cmd", ".ps1", ".com"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Check ATL ACML experiment paths, package versions, CUDA, and replay executables."
    )
    parser.add_argument(
        "--config",
        default="configs/paths.yaml",
        help="Path to paths.yaml. Default: configs/paths.yaml",
    )
    parser.add_argument(
        "--report",
        default=None,
        help="Optional report path. Default: <reports_dir>/00_env_check.md",
    )
    return parser.parse_args()


def load_simple_yaml(path: Path) -> Dict[str, str]:
    """Load the simple key: value paths YAML used by this project."""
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


def ensure_output_dirs(paths: Dict[str, str]) -> None:
    for key in ["reports_dir", "processed_dir", "runs_dir", "labels_dir"]:
        if key in paths:
            Path(paths[key]).mkdir(parents=True, exist_ok=True)


def path_status(paths: Dict[str, str]) -> List[Tuple[str, str, bool]]:
    rows: List[Tuple[str, str, bool]] = []
    for key in REQUIRED_PATH_KEYS:
        raw_path = paths.get(key, "")
        exists = bool(raw_path) and Path(raw_path).exists()
        rows.append((key, raw_path, exists))
    return rows


def extension_counts(root: Path) -> Counter:
    counts: Counter = Counter()
    if not root.exists():
        return counts
    for item in root.rglob("*"):
        if item.is_file():
            suffix = item.suffix.lower() or "<no_ext>"
            counts[suffix] += 1
    return counts


def format_counts(counts: Counter, limit: int = 20) -> str:
    if not counts:
        return "- No files found."
    lines = []
    for suffix, count in counts.most_common(limit):
        lines.append(f"- `{suffix}`: {count}")
    remaining = len(counts) - min(len(counts), limit)
    if remaining > 0:
        lines.append(f"- ... {remaining} more extensions")
    return "\n".join(lines)


def package_status() -> List[Dict[str, str]]:
    rows: List[Dict[str, str]] = []
    for label, module_name in PACKAGE_IMPORTS:
        if module_name is None:
            rows.append(
                {
                    "name": label,
                    "installed": "yes",
                    "version": sys.version.replace("\n", " "),
                    "extra": platform.python_implementation(),
                }
            )
            continue
        try:
            module = importlib.import_module(module_name)
            version = getattr(module, "__version__", "unknown")
            extra = ""
            if module_name == "torch":
                cuda_available = getattr(module.cuda, "is_available")()
                device_name = "cpu"
                if cuda_available:
                    try:
                        device_name = module.cuda.get_device_name(0)
                    except Exception as exc:  # pragma: no cover - diagnostic only
                        device_name = f"cuda device query failed: {exc}"
                extra = f"cuda_available={cuda_available}; device={device_name}"
            rows.append(
                {
                    "name": label,
                    "installed": "yes",
                    "version": str(version),
                    "extra": extra,
                }
            )
        except Exception as exc:
            rows.append(
                {
                    "name": label,
                    "installed": "no",
                    "version": "",
                    "extra": f"{type(exc).__name__}: {exc}",
                }
            )
    return rows


def find_replay_executables(replay_dir: Path, limit: int = 100) -> List[Path]:
    if not replay_dir.exists():
        return []
    found: List[Path] = []
    for item in replay_dir.rglob("*"):
        if item.is_file() and item.suffix.lower() in EXECUTABLE_SUFFIXES:
            found.append(item)
            if len(found) >= limit:
                break
    return found


def rel(path: Path, root: Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def table(headers: Iterable[str], rows: Iterable[Iterable[str]]) -> str:
    def clean(cell: object) -> str:
        return str(cell).replace("\n", " ").replace("|", "\\|")

    header_list = list(headers)
    lines = [
        "| " + " | ".join(header_list) + " |",
        "| " + " | ".join(["---"] * len(header_list)) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(clean(cell) for cell in row) + " |")
    return "\n".join(lines)


def build_report(paths: Dict[str, str], config_path: Path) -> Tuple[str, bool]:
    root = Path(paths.get("root", ".")).resolve()
    status_rows = path_status(paths)
    missing = [(key, raw_path) for key, raw_path, exists in status_rows if not exists]
    package_rows = package_status()
    replay_dir = Path(paths.get("replay_dir", ""))
    executables = find_replay_executables(replay_dir)

    lines = [
        "# ATL ACML Environment Check",
        "",
        f"- Generated at: {dt.datetime.now().isoformat(timespec='seconds')}",
        f"- Working directory: `{Path.cwd()}`",
        f"- Config: `{config_path}`",
        f"- Platform: `{platform.platform()}`",
        f"- Conda env: `{os.environ.get('CONDA_DEFAULT_ENV', '<unknown>')}`",
        "",
        "## Required Paths",
        "",
        table(
            ["Key", "Path", "Exists"],
            [(key, raw_path, "yes" if exists else "no") for key, raw_path, exists in status_rows],
        ),
        "",
        "## File Extensions",
        "",
        "### ATL alarm",
        "",
        format_counts(extension_counts(Path(paths.get("atl_alarm_dir", "")))),
        "",
        "### ATL safe",
        "",
        format_counts(extension_counts(Path(paths.get("atl_safe_dir", "")))),
        "",
        "### FROG",
        "",
        format_counts(extension_counts(Path(paths.get("frog_dir", "")))),
        "",
        "## Packages",
        "",
        table(
            ["Package", "Installed", "Version", "Extra"],
            [(row["name"], row["installed"], row["version"], row["extra"]) for row in package_rows],
        ),
        "",
        "## Atl_Replay Executables",
        "",
    ]
    if executables:
        lines.extend(f"- `{rel(path, root)}`" for path in executables)
    else:
        lines.append("- No executable-like files found under replay_dir.")

    lines.extend(
        [
            "",
            "## Result",
            "",
            "- Status: " + ("FAIL" if missing else "PASS"),
        ]
    )
    if missing:
        lines.append("- Missing required paths:")
        lines.extend(f"  - `{key}`: `{raw_path}`" for key, raw_path in missing)
    else:
        lines.append("- All required paths exist.")

    return "\n".join(lines) + "\n", not missing


def main() -> int:
    args = parse_args()
    config_path = Path(args.config)
    if not config_path.exists():
        print(f"ERROR: config not found: {config_path}", file=sys.stderr)
        return 2

    paths = load_simple_yaml(config_path)
    ensure_output_dirs(paths)
    report_text, ok = build_report(paths, config_path)
    report_path = Path(args.report) if args.report else Path(paths["reports_dir"]) / "00_env_check.md"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(report_text, encoding="utf-8")

    print(f"Wrote report: {report_path}")
    print("Status:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

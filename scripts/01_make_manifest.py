"""Build conservative ATL and FROG manifests for the ACML experiment."""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple


ATL_COLUMNS = [
    "dataset",
    "path",
    "rel_path",
    "class_label",
    "label_id",
    "file_ext",
    "file_size_bytes",
    "mtime_iso",
    "event_id",
    "event_boundary_source",
    "boundary_confidence",
    "sample_id",
    "possible_sequence_id",
    "possible_timestamp",
    "timestamp_source",
    "sha1_path",
]

FROG_COLUMNS = [
    "dataset",
    "path",
    "rel_path",
    "file_ext",
    "file_size_bytes",
    "mtime_iso",
    "sample_id",
    "possible_sequence_id",
    "possible_timestamp",
    "timestamp_source",
    "split_hint",
    "sha1_path",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Scan ATL alarm/safe files and FROG files into reproducible manifests."
    )
    parser.add_argument(
        "--config",
        default="configs/paths.yaml",
        help="Path to paths.yaml. Default: configs/paths.yaml",
    )
    parser.add_argument(
        "--limit-files",
        type=int,
        default=None,
        help="Optional smoke cap per source directory. Raw data are never modified.",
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


def iter_files(root: Path, limit: Optional[int]) -> List[Path]:
    if not root.exists():
        return []
    files = sorted((item for item in root.rglob("*") if item.is_file()), key=lambda p: str(p).lower())
    if limit is not None:
        return files[:limit]
    return files


def iso_mtime(path: Path) -> str:
    return dt.datetime.fromtimestamp(path.stat().st_mtime).isoformat(timespec="seconds")


def sha1_text(text: str, length: int = 12) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:length]


def safe_rel(path: Path, root: Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def parse_possible_timestamp(stem: str) -> Tuple[str, str, str]:
    lidar_match = re.search(r"PortATL_(\d{8})_(\d{6})", stem, flags=re.IGNORECASE)
    if lidar_match:
        raw = "".join(lidar_match.groups())
        timestamp = dt.datetime.strptime(raw, "%Y%m%d%H%M%S").isoformat(timespec="seconds")
        return raw, timestamp, "PortATL_YYYYMMDD_HHMMSS"

    alt_match = re.search(r"Alt(\d{12})", stem, flags=re.IGNORECASE)
    if alt_match:
        raw = alt_match.group(1)
        timestamp = dt.datetime.strptime(raw, "%Y%m%d%H%M").isoformat(timespec="seconds")
        return raw, timestamp, "AltYYYYMMDDHHMM"

    compact_match = re.search(r"(\d{8})[_-]?(\d{6})", stem)
    if compact_match:
        raw = "".join(compact_match.groups())
        timestamp = dt.datetime.strptime(raw, "%Y%m%d%H%M%S").isoformat(timespec="seconds")
        return raw, timestamp, "YYYYMMDDHHMMSS"

    return "", "", ""


def event_from_path(path: Path, class_root: Path, class_label: str) -> Tuple[str, str, str]:
    rel_path = path.relative_to(class_root)
    if len(rel_path.parts) == 1:
        event_core = path.stem
        return f"{class_label}:{event_core}", "single_file_in_class_dir", "medium"
    parent_core = str(rel_path.parent).replace("\\", "/")
    return f"{class_label}:{parent_core}", "nested_parent_directory", "medium"


def build_atl_rows(paths: Dict[str, str], limit: Optional[int]) -> List[Dict[str, str]]:
    root = Path(paths["atl_class_dir"])
    rows: List[Dict[str, str]] = []
    for class_label, label_id, key in [("alarm", "1", "atl_alarm_dir"), ("safe", "0", "atl_safe_dir")]:
        class_root = Path(paths[key])
        for path in iter_files(class_root, limit):
            sequence_id, timestamp, timestamp_source = parse_possible_timestamp(path.stem)
            event_id, boundary_source, boundary_confidence = event_from_path(
                path, class_root, class_label
            )
            rows.append(
                {
                    "dataset": "atl",
                    "path": str(path.resolve()),
                    "rel_path": safe_rel(path, root),
                    "class_label": class_label,
                    "label_id": label_id,
                    "file_ext": path.suffix.lower() or "<no_ext>",
                    "file_size_bytes": str(path.stat().st_size),
                    "mtime_iso": iso_mtime(path),
                    "event_id": event_id,
                    "event_boundary_source": boundary_source,
                    "boundary_confidence": boundary_confidence,
                    "sample_id": path.stem,
                    "possible_sequence_id": sequence_id,
                    "possible_timestamp": timestamp,
                    "timestamp_source": timestamp_source,
                    "sha1_path": sha1_text(str(path.resolve()).lower()),
                }
            )
    return rows


def split_hint_from_name(stem: str) -> str:
    lowered = stem.lower()
    hints = []
    for token in ["train", "val", "test"]:
        if token in lowered:
            hints.append(token)
    return "+".join(hints)


def build_frog_rows(paths: Dict[str, str], limit: Optional[int]) -> List[Dict[str, str]]:
    root = Path(paths["frog_dir"])
    rows: List[Dict[str, str]] = []
    for path in iter_files(root, limit):
        sequence_id, timestamp, timestamp_source = parse_possible_timestamp(path.stem)
        rows.append(
            {
                "dataset": "frog",
                "path": str(path.resolve()),
                "rel_path": safe_rel(path, root),
                "file_ext": path.suffix.lower() or "<no_ext>",
                "file_size_bytes": str(path.stat().st_size),
                "mtime_iso": iso_mtime(path),
                "sample_id": path.stem,
                "possible_sequence_id": sequence_id,
                "possible_timestamp": timestamp,
                "timestamp_source": timestamp_source,
                "split_hint": split_hint_from_name(path.stem),
                "sha1_path": sha1_text(str(path.resolve()).lower()),
            }
        )
    return rows


def write_csv(path: Path, rows: List[Dict[str, str]], columns: Iterable[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(columns))
        writer.writeheader()
        writer.writerows(rows)


def count_by(rows: List[Dict[str, str]], column: str) -> Counter:
    return Counter(row[column] for row in rows)


def table(headers: Iterable[str], rows: Iterable[Iterable[object]]) -> str:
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


def counter_table(counter: Counter, key_name: str, count_name: str) -> str:
    if not counter:
        return "- No rows."
    return table([key_name, count_name], counter.most_common())


def class_imbalance(rows: List[Dict[str, str]]) -> Tuple[int, int, str]:
    counts = count_by(rows, "class_label")
    alarm = counts.get("alarm", 0)
    safe = counts.get("safe", 0)
    if alarm == 0:
        ratio = "undefined"
    else:
        ratio = f"{safe / alarm:.3f}"
    return alarm, safe, ratio


def duplicate_event_ids(rows: List[Dict[str, str]]) -> Dict[str, int]:
    grouped: Dict[str, int] = defaultdict(int)
    for row in rows:
        grouped[row["event_id"]] += 1
    return {key: value for key, value in grouped.items() if value > 1}


def build_report(
    atl_rows: List[Dict[str, str]],
    frog_rows: List[Dict[str, str]],
    limit: Optional[int],
    atl_manifest: Path,
    frog_manifest: Path,
) -> str:
    alarm, safe, safe_alarm_ratio = class_imbalance(atl_rows)
    dup_events = duplicate_event_ids(atl_rows)
    boundary_counts = count_by(atl_rows, "event_boundary_source")
    total_atl_bytes = sum(int(row["file_size_bytes"]) for row in atl_rows)
    total_frog_bytes = sum(int(row["file_size_bytes"]) for row in frog_rows)

    warnings = []
    if limit is not None:
        warnings.append(f"Smoke mode used --limit-files {limit} per source directory.")
    if dup_events:
        warnings.append(
            "Some event_id values cover multiple files; final split logic is deferred to Phase D."
        )
    warnings.append("No train/val/test split is written in Phase B; Phase D owns event-level splits.")

    lines = [
        "# ATL/FROG Data Audit",
        "",
        f"- Generated at: {dt.datetime.now().isoformat(timespec='seconds')}",
        f"- ATL manifest: `{atl_manifest}`",
        f"- FROG manifest: `{frog_manifest}`",
        f"- Limit files: `{limit if limit is not None else 'none'}`",
        "",
        "## ATL Summary",
        "",
        table(
            ["Metric", "Value"],
            [
                ("ATL files", len(atl_rows)),
                ("Alarm files/events", alarm),
                ("Safe files/events", safe),
                ("Safe/alarm ratio", safe_alarm_ratio),
                ("Total bytes", total_atl_bytes),
                ("Unique event_id", len({row["event_id"] for row in atl_rows})),
            ],
        ),
        "",
        "## ATL Classes",
        "",
        counter_table(count_by(atl_rows, "class_label"), "Class", "Files"),
        "",
        "## ATL Extensions",
        "",
        counter_table(count_by(atl_rows, "file_ext"), "Extension", "Files"),
        "",
        "## ATL Event Boundary Heuristic",
        "",
        counter_table(boundary_counts, "Boundary source", "Files"),
        "",
        "## FROG Summary",
        "",
        table(
            ["Metric", "Value"],
            [
                ("FROG files", len(frog_rows)),
                ("Total bytes", total_frog_bytes),
                ("Split hints", ", ".join(sorted(set(row["split_hint"] for row in frog_rows if row["split_hint"]))) or "none"),
            ],
        ),
        "",
        "## FROG Extensions",
        "",
        counter_table(count_by(frog_rows, "file_ext"), "Extension", "Files"),
        "",
        "## Warnings And Decisions",
        "",
    ]
    lines.extend(f"- {warning}" for warning in warnings)
    if not dup_events:
        lines.append("- No duplicate ATL event_id values were observed in this scan.")
    lines.append("- Raw data were not modified.")
    return "\n".join(lines) + "\n"


def main() -> int:
    args = parse_args()
    config_path = Path(args.config)
    if not config_path.exists():
        print(f"ERROR: config not found: {config_path}", file=sys.stderr)
        return 2

    paths = load_simple_yaml(config_path)
    processed_dir = Path(paths["processed_dir"])
    reports_dir = Path(paths["reports_dir"])
    processed_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)

    atl_rows = build_atl_rows(paths, args.limit_files)
    frog_rows = build_frog_rows(paths, args.limit_files)

    atl_manifest = processed_dir / "atl_manifest.csv"
    frog_manifest = processed_dir / "frog_manifest.csv"
    report_path = reports_dir / "01_data_audit.md"

    write_csv(atl_manifest, atl_rows, ATL_COLUMNS)
    write_csv(frog_manifest, frog_rows, FROG_COLUMNS)
    report_path.write_text(
        build_report(atl_rows, frog_rows, args.limit_files, atl_manifest, frog_manifest),
        encoding="utf-8",
    )

    alarm, safe, ratio = class_imbalance(atl_rows)
    print(f"Wrote ATL manifest: {atl_manifest} rows={len(atl_rows)}")
    print(f"Wrote FROG manifest: {frog_manifest} rows={len(frog_rows)}")
    print(f"Wrote report: {report_path}")
    print(f"Class counts: alarm={alarm} safe={safe} safe_alarm_ratio={ratio}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

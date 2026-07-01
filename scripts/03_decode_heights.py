"""Decode hoist/container heights from ATL replay logs."""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import sys
from collections import Counter
from pathlib import Path
from typing import Dict, Iterable, List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from atl_lidar.io.replay_adapter import decode_replay_file, load_exported_height_csv


OUTPUT_COLUMNS = [
    "event_id",
    "class_label",
    "source_path",
    "frame_idx",
    "time_of_day",
    "timestamp",
    "hoist_height_mm",
    "status",
    "angle",
    "distance",
    "trolley_counter",
    "hoist_counter",
    "truck_type_raw",
    "container_size_raw",
    "box_weight_kg",
    "operation_mode_raw",
    "point_count",
    "parse_ok",
    "error",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Decode ATL hoist heights from replay text/log files.")
    parser.add_argument("--config", default="configs/paths.yaml", help="Path to paths.yaml.")
    parser.add_argument("--manifest", default="processed/atl_manifest.csv", help="ATL manifest CSV.")
    parser.add_argument("--limit-events", type=int, default=None, help="Optional event limit for smoke runs.")
    parser.add_argument(
        "--exported-height-csv",
        default=None,
        help="Optional manual GUI-exported CSV to normalize into processed/atl_heights.csv.",
    )
    parser.add_argument("--out", default=None, help="Output CSV path. Default: processed/atl_heights.csv.")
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


def read_manifest(path: Path) -> List[Dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def select_events(rows: List[Dict[str, str]], limit_events: Optional[int]) -> List[Dict[str, str]]:
    selected: List[Dict[str, str]] = []
    seen = set()
    for row in rows:
        event_id = row["event_id"]
        if event_id not in seen:
            if limit_events is not None and len(seen) >= limit_events:
                break
            seen.add(event_id)
        if event_id in seen:
            selected.append(row)
    return selected


def normalize_manual_rows(rows: List[Dict[str, str]]) -> List[Dict[str, str]]:
    normalized: List[Dict[str, str]] = []
    for row in rows:
        height = row.get("hoist_height_mm") or row.get("height_mm") or row.get("container_height_mm") or ""
        normalized.append(
            {
                "event_id": row.get("event_id", ""),
                "class_label": row.get("class_label", ""),
                "source_path": row.get("source_path", ""),
                "frame_idx": row.get("frame_idx", ""),
                "time_of_day": row.get("time_of_day", ""),
                "timestamp": row.get("timestamp", ""),
                "hoist_height_mm": height,
                "status": row.get("status", ""),
                "angle": row.get("angle", ""),
                "distance": row.get("distance", ""),
                "trolley_counter": row.get("trolley_counter", ""),
                "hoist_counter": row.get("hoist_counter", ""),
                "truck_type_raw": row.get("truck_type_raw", ""),
                "container_size_raw": row.get("container_size_raw", ""),
                "box_weight_kg": row.get("box_weight_kg", ""),
                "operation_mode_raw": row.get("operation_mode_raw", ""),
                "point_count": row.get("point_count", ""),
                "parse_ok": "manual",
                "error": "",
            }
        )
    return normalized


def decode_manifest_rows(rows: List[Dict[str, str]]) -> List[Dict[str, str]]:
    decoded: List[Dict[str, str]] = []
    for manifest_row in rows:
        path = Path(manifest_row["path"])
        event_id = manifest_row["event_id"]
        class_label = manifest_row["class_label"]
        base_timestamp = manifest_row.get("possible_timestamp") or ""
        try:
            for frame in decode_replay_file(path, base_date=base_timestamp[:10] if base_timestamp else None):
                decoded.append(
                    {
                        "event_id": event_id,
                        "class_label": class_label,
                        "source_path": str(path),
                        "frame_idx": str(frame.frame_idx),
                        "time_of_day": frame.time_of_day,
                        "timestamp": frame.timestamp,
                        "hoist_height_mm": str(frame.hoist_height_mm),
                        "status": str(frame.status),
                        "angle": f"{frame.angle:g}",
                        "distance": str(frame.distance),
                        "trolley_counter": str(frame.trolley_counter),
                        "hoist_counter": str(frame.hoist_counter),
                        "truck_type_raw": str(frame.truck_type_raw),
                        "container_size_raw": str(frame.container_size_raw),
                        "box_weight_kg": str(frame.box_weight_kg),
                        "operation_mode_raw": str(frame.operation_mode_raw),
                        "point_count": str(frame.point_count),
                        "parse_ok": "yes",
                        "error": "",
                    }
                )
        except Exception as exc:
            decoded.append(
                {
                    "event_id": event_id,
                    "class_label": class_label,
                    "source_path": str(path),
                    "frame_idx": "",
                    "time_of_day": "",
                    "timestamp": "",
                    "hoist_height_mm": "",
                    "status": "",
                    "angle": "",
                    "distance": "",
                    "trolley_counter": "",
                    "hoist_counter": "",
                    "truck_type_raw": "",
                    "container_size_raw": "",
                    "box_weight_kg": "",
                    "operation_mode_raw": "",
                    "point_count": "",
                    "parse_ok": "no",
                    "error": f"{type(exc).__name__}: {exc}",
                }
            )
    return decoded


def write_csv(path: Path, rows: List[Dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=OUTPUT_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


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


def build_report(
    output_path: Path,
    rows: List[Dict[str, str]],
    selected_events: int,
    manual: bool,
    limit_events: Optional[int],
) -> str:
    parse_counts = Counter(row["parse_ok"] for row in rows)
    event_count = len({row["event_id"] for row in rows if row["event_id"]})
    heights = [int(row["hoist_height_mm"]) for row in rows if row.get("hoist_height_mm", "").isdigit()]
    height_summary = "none"
    if heights:
        height_summary = f"min={min(heights)} max={max(heights)} frames={len(heights)}"

    return "\n".join(
        [
            "# ATL Height Decode",
            "",
            f"- Generated at: {dt.datetime.now().isoformat(timespec='seconds')}",
            f"- Output: `{output_path}`",
            f"- Manual CSV mode: `{manual}`",
            f"- Limit events: `{limit_events if limit_events is not None else 'none'}`",
            "",
            "## Summary",
            "",
            table(
                ["Metric", "Value"],
                [
                    ("Selected manifest events", selected_events),
                    ("Output rows", len(rows)),
                    ("Events in output", event_count),
                    ("Parse status counts", dict(parse_counts)),
                    ("Height summary", height_summary),
                ],
            ),
            "",
            "## Notes",
            "",
            "- Height decoding follows Atl_Replay frmMain.cs formula: data[1] + (data[0] << 8).",
            "- Timestamp uses the raw line time-of-day and the manifest date when available.",
            "- Raw replay files were read only and not modified.",
        ]
    ) + "\n"


def main() -> int:
    args = parse_args()
    paths = load_simple_yaml(Path(args.config))
    output_path = Path(args.out) if args.out else Path(paths["processed_dir"]) / "atl_heights.csv"
    report_path = Path(paths["reports_dir"]) / "03_decode_heights.md"

    if args.exported_height_csv:
        manual_rows = load_exported_height_csv(Path(args.exported_height_csv))
        decoded_rows = normalize_manual_rows(manual_rows)
        selected_events = len({row["event_id"] for row in decoded_rows if row["event_id"]})
        manual = True
    else:
        manifest_rows = read_manifest(Path(args.manifest))
        selected_rows = select_events(manifest_rows, args.limit_events)
        selected_events = len({row["event_id"] for row in selected_rows})
        decoded_rows = decode_manifest_rows(selected_rows)
        manual = False

    write_csv(output_path, decoded_rows)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        build_report(output_path, decoded_rows, selected_events, manual, args.limit_events),
        encoding="utf-8",
    )

    parsed = sum(1 for row in decoded_rows if row["parse_ok"] in {"yes", "manual"})
    failed = sum(1 for row in decoded_rows if row["parse_ok"] == "no")
    print(f"Wrote heights: {output_path} rows={len(decoded_rows)} parsed={parsed} failed={failed}")
    print(f"Wrote report: {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

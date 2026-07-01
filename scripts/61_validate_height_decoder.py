"""Validate ATL replay height decoding and candidate PLC fields."""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import sys
from collections import defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from atl_lidar.io.replay_height_decoder import (
    candidate_summary,
    decode_replay_file_height_candidates,
    monotonic_fraction,
)


CANDIDATE_COLUMNS = [
    "csharp_container_height_mm",
    "csharp_container_height_le",
    "trolley_counter_be",
    "trolley_counter_le",
    "hoist_counter_be",
    "hoist_counter_le",
    "box_weight_be",
    "box_weight_le",
]

OUTPUT_COLUMNS = [
    "event_id",
    "class_label",
    "source_path",
    "frame_idx",
    "time_of_day",
    "timestamp",
    "status",
    "angle",
    "distance",
    "point_count",
    "plc_bytes_hex",
    "csharp_container_height_mm",
    "csharp_container_height_le",
    "trolley_counter_be",
    "trolley_counter_le",
    "hoist_counter_be",
    "hoist_counter_le",
    "box_weight_be",
    "box_weight_le",
    "rtg_no",
    "truck_type_raw",
    "container_size_raw",
    "operation_mode_raw",
    "height_mm_v2",
    "height_source",
    "height_quality",
    "height_valid_for_latency",
    "normalized_progress",
    "parse_ok",
    "error",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Decode and validate ATL replay height candidates."
    )
    parser.add_argument("--config", default="configs/paths.yaml", help="Path to paths.yaml.")
    parser.add_argument("--manifest", default="processed/atl_manifest.csv", help="ATL manifest CSV.")
    parser.add_argument("--limit-events", type=int, default=None, help="Optional event limit.")
    parser.add_argument(
        "--manual-comparison-file",
        default="processed/manual_replay_height_points.csv",
        help="Optional manual height CSV with event_id, frame_idx, and height column.",
    )
    parser.add_argument(
        "--manual-export-csv",
        default=None,
        help="Optional full manual height export CSV to compare against automatic fields.",
    )
    parser.add_argument(
        "--out",
        default=None,
        help="Output CSV path. Default: processed/atl_heights_v2.csv.",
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


def read_csv(path: Path) -> List[Dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def select_event_rows(rows: List[Dict[str, str]], limit_events: Optional[int]) -> List[Dict[str, str]]:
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


def choose_height_source(decoded_rows: List[Dict[str, object]]) -> Tuple[str, str, str]:
    csharp_values = [
        row["csharp_container_height_mm"]
        for row in decoded_rows
        if row.get("parse_ok") == "yes" and row.get("csharp_container_height_mm") != ""
    ]
    csharp_summary = candidate_summary([float(value) for value in csharp_values])
    if int(csharp_summary["unique"]) > 1:
        return "csharp_container_height_mm", "validated_from_replay_source", "yes"
    return "unresolved", "fallback_progress", "no"


def load_manual_points(path: Path) -> Dict[Tuple[str, int], float]:
    if not path.exists():
        return {}
    rows = read_csv(path)
    points: Dict[Tuple[str, int], float] = {}
    for row in rows:
        event_id = row.get("event_id", "")
        frame_raw = row.get("frame_idx", "")
        height_raw = (
            row.get("height_mm")
            or row.get("hoist_height_mm")
            or row.get("container_height_mm")
            or row.get("height")
            or ""
        )
        if not event_id or not frame_raw or not height_raw:
            continue
        try:
            points[(event_id, int(float(frame_raw)))] = float(height_raw)
        except ValueError:
            continue
    return points


def decode_manifest_rows(rows: List[Dict[str, str]]) -> List[Dict[str, object]]:
    decoded: List[Dict[str, object]] = []
    for manifest_row in rows:
        path = Path(manifest_row["path"])
        event_id = manifest_row["event_id"]
        base_timestamp = manifest_row.get("possible_timestamp") or ""
        class_label = manifest_row["class_label"]
        try:
            for frame in decode_replay_file_height_candidates(
                path, base_date=base_timestamp[:10] if base_timestamp else None
            ):
                decoded.append(
                    {
                        "event_id": event_id,
                        "class_label": class_label,
                        "source_path": str(path),
                        "frame_idx": frame.frame_idx,
                        "time_of_day": frame.time_of_day,
                        "timestamp": frame.timestamp,
                        "status": frame.status,
                        "angle": f"{frame.angle:g}",
                        "distance": frame.distance,
                        "point_count": frame.point_count,
                        "plc_bytes_hex": frame.plc_bytes_hex,
                        "csharp_container_height_mm": frame.csharp_container_height_mm,
                        "csharp_container_height_le": frame.csharp_container_height_le,
                        "trolley_counter_be": frame.trolley_counter_be,
                        "trolley_counter_le": frame.trolley_counter_le,
                        "hoist_counter_be": frame.hoist_counter_be,
                        "hoist_counter_le": frame.hoist_counter_le,
                        "box_weight_be": frame.box_weight_be,
                        "box_weight_le": frame.box_weight_le,
                        "rtg_no": frame.rtg_no,
                        "truck_type_raw": frame.truck_type_raw,
                        "container_size_raw": frame.container_size_raw,
                        "operation_mode_raw": frame.operation_mode_raw,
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
                    "status": "",
                    "angle": "",
                    "distance": "",
                    "point_count": "",
                    "plc_bytes_hex": "",
                    "csharp_container_height_mm": "",
                    "csharp_container_height_le": "",
                    "trolley_counter_be": "",
                    "trolley_counter_le": "",
                    "hoist_counter_be": "",
                    "hoist_counter_le": "",
                    "box_weight_be": "",
                    "box_weight_le": "",
                    "rtg_no": "",
                    "truck_type_raw": "",
                    "container_size_raw": "",
                    "operation_mode_raw": "",
                    "parse_ok": "no",
                    "error": f"{type(exc).__name__}: {exc}",
                }
            )
    return decoded


def add_height_selection(decoded_rows: List[Dict[str, object]]) -> Tuple[str, str, str]:
    source, quality, valid_for_latency = choose_height_source(decoded_rows)
    event_counts: Dict[str, int] = defaultdict(int)
    for row in decoded_rows:
        if row.get("parse_ok") == "yes":
            event_counts[str(row["event_id"])] += 1
    event_seen: Dict[str, int] = defaultdict(int)
    for row in decoded_rows:
        if row.get("parse_ok") != "yes":
            row["height_mm_v2"] = ""
            row["height_source"] = source
            row["height_quality"] = "parse_failed"
            row["height_valid_for_latency"] = "no"
            row["normalized_progress"] = ""
            continue
        event_id = str(row["event_id"])
        idx = event_seen[event_id]
        event_seen[event_id] += 1
        denom = max(1, event_counts[event_id] - 1)
        row["normalized_progress"] = f"{idx / denom:.6f}"
        if source == "unresolved":
            row["height_mm_v2"] = ""
        else:
            row["height_mm_v2"] = row.get(source, "")
        row["height_source"] = source
        row["height_quality"] = quality
        row["height_valid_for_latency"] = valid_for_latency
    return source, quality, valid_for_latency


def write_rows(path: Path, rows: List[Dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=OUTPUT_COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key, "") for key in OUTPUT_COLUMNS})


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


def summaries_by_candidate(rows: List[Dict[str, object]]) -> List[Tuple[str, Dict[str, object]]]:
    summaries: List[Tuple[str, Dict[str, object]]] = []
    good_rows = [row for row in rows if row.get("parse_ok") == "yes"]
    for col in CANDIDATE_COLUMNS:
        values = []
        for row in good_rows:
            raw = row.get(col, "")
            if raw == "":
                continue
            try:
                values.append(float(raw))
            except (TypeError, ValueError):
                continue
        summaries.append((col, candidate_summary(values)))
    return summaries


def event_summaries(rows: List[Dict[str, object]]) -> List[Tuple[object, ...]]:
    grouped: Dict[str, List[Dict[str, object]]] = defaultdict(list)
    for row in rows:
        if row.get("parse_ok") == "yes":
            grouped[str(row["event_id"])].append(row)
    out: List[Tuple[object, ...]] = []
    for event_id, event_rows in sorted(grouped.items()):
        csharp = [float(row["csharp_container_height_mm"]) for row in event_rows]
        hoist = [float(row["hoist_counter_be"]) for row in event_rows]
        out.append(
            (
                event_id,
                event_rows[0].get("class_label", ""),
                len(event_rows),
                min(csharp),
                max(csharp),
                len(set(csharp)),
                min(hoist),
                max(hoist),
                len(set(hoist)),
                f"{monotonic_fraction(hoist):.3f}",
            )
        )
    return out


def manual_comparison_summary(
    rows: List[Dict[str, object]], manual_points: Dict[Tuple[str, int], float]
) -> List[Tuple[str, object]]:
    if not manual_points:
        return [("Manual comparison points", 0), ("Manual comparison status", "not_available")]
    lookup = {
        (str(row["event_id"]), int(row["frame_idx"])): row
        for row in rows
        if row.get("parse_ok") == "yes"
    }
    errors = []
    matched = 0
    for key, manual_height in manual_points.items():
        row = lookup.get(key)
        if not row:
            continue
        matched += 1
        raw = row.get("csharp_container_height_mm", "")
        try:
            errors.append(abs(float(raw) - float(manual_height)))
        except (TypeError, ValueError):
            continue
    if not errors:
        return [
            ("Manual comparison points", len(manual_points)),
            ("Matched points", matched),
            ("Manual comparison status", "no_numeric_matches"),
        ]
    return [
        ("Manual comparison points", len(manual_points)),
        ("Matched points", matched),
        ("Mean abs error vs csharp height", f"{sum(errors) / len(errors):.3f}"),
        ("Max abs error vs csharp height", f"{max(errors):.3f}"),
    ]


def build_report(
    output_path: Path,
    rows: List[Dict[str, object]],
    selected_events: int,
    source: str,
    quality: str,
    valid_for_latency: str,
    manual_points: Dict[Tuple[str, int], float],
) -> str:
    good_rows = [row for row in rows if row.get("parse_ok") == "yes"]
    parse_failures = len(rows) - len(good_rows)
    candidate_rows = []
    suspicious = []
    for name, summary in summaries_by_candidate(rows):
        unique = int(summary["unique"])
        if unique <= 1:
            suspicious.append(name)
        candidate_rows.append(
            (
                name,
                summary["count"],
                summary["min"],
                summary["max"],
                unique,
                summary["range"],
                f"{float(summary['monotonic_fraction']):.3f}",
            )
        )

    missing_height = sum(1 for row in rows if row.get("height_mm_v2", "") == "")
    missing_ratio = missing_height / len(rows) if rows else 1.0
    notes = [
        "- Automatic replay height is valid only if the source-labeled height field varies.",
        "- Current validation keeps dynamic counters separate from physical millimeter height.",
        "- If `height_source` is unresolved, downstream key-height sampling should use normalized progress fallback.",
        "- Raw ATL files and Atl_Replay files were read only.",
    ]
    if source == "unresolved":
        notes.append(
            "- The C# labeled height field is constant in the selected events; no validated physical height was recovered."
        )
        notes.append(
            "- `hoist_counter_be` is dynamic and may be useful, but it needs manual/vendor calibration before being treated as height."
        )

    manual_checklist = [
        "1. Open the same ATL event in Atl_Replay.",
        "2. Record event_id, frame_idx, displayed height, trolley counter, and hoist counter for 10-20 frames.",
        "3. Include early, middle, and late frames for each checked event.",
        "4. Save as processed/manual_replay_height_points.csv with columns event_id,frame_idx,height_mm.",
        "5. Re-run scripts/61_validate_height_decoder.py with the same command.",
    ]

    return "\n".join(
        [
            "# ATL Height Decoder Validation",
            "",
            f"- Generated at: {dt.datetime.now().isoformat(timespec='seconds')}",
            f"- Output: `{output_path}`",
            f"- Selected events: {selected_events}",
            f"- Parsed rows: {len(good_rows)}",
            f"- Parse failures: {parse_failures}",
            f"- Height source: `{source}`",
            f"- Height quality: `{quality}`",
            f"- Valid for detection-height latency: `{valid_for_latency}`",
            f"- Missing height_mm_v2 ratio: {missing_ratio:.3f}",
            "",
            "## Candidate Field Summary",
            "",
            table(
                ["Candidate", "Count", "Min", "Max", "Unique", "Range", "Monotonic fraction"],
                candidate_rows,
            ),
            "",
            "## Suspicious Constant Fields",
            "",
            "\n".join(f"- `{name}`" for name in suspicious) if suspicious else "- none",
            "",
            "## Event Summary",
            "",
            table(
                [
                    "Event",
                    "Class",
                    "Frames",
                    "CSharp height min",
                    "CSharp height max",
                    "CSharp height unique",
                    "Hoist counter min",
                    "Hoist counter max",
                    "Hoist counter unique",
                    "Hoist monotonic fraction",
                ],
                event_summaries(rows),
            ),
            "",
            "## Manual Comparison",
            "",
            table(["Metric", "Value"], manual_comparison_summary(rows, manual_points)),
            "",
            "## Manual Export Checklist",
            "",
            "\n".join(manual_checklist),
            "",
            "## Notes",
            "",
            "\n".join(notes),
        ]
    ) + "\n"


def main() -> int:
    args = parse_args()
    paths = load_simple_yaml(Path(args.config))
    processed_dir = Path(paths["processed_dir"])
    reports_dir = Path(paths["reports_dir"])
    output_path = Path(args.out) if args.out else processed_dir / "atl_heights_v2.csv"

    manifest_rows = read_csv(Path(args.manifest))
    selected_rows = select_event_rows(manifest_rows, args.limit_events)
    decoded_rows = decode_manifest_rows(selected_rows)
    source, quality, valid_for_latency = add_height_selection(decoded_rows)

    manual_path = Path(args.manual_export_csv) if args.manual_export_csv else Path(args.manual_comparison_file)
    manual_points = load_manual_points(manual_path)

    write_rows(output_path, decoded_rows)
    report_path = reports_dir / "height_decoder_validation.md"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        build_report(
            output_path,
            decoded_rows,
            len({row["event_id"] for row in selected_rows}),
            source,
            quality,
            valid_for_latency,
            manual_points,
        ),
        encoding="utf-8",
    )

    good_rows = [row for row in decoded_rows if row.get("parse_ok") == "yes"]
    print(f"Wrote {output_path}")
    print(f"Wrote {report_path}")
    print(f"Selected events: {len({row['event_id'] for row in selected_rows})}")
    print(f"Parsed rows: {len(good_rows)}")
    print(f"Height source: {source}")
    print(f"Height quality: {quality}")
    print(f"Valid for latency: {valid_for_latency}")
    return 0 if good_rows else 1


if __name__ == "__main__":
    sys.exit(main())

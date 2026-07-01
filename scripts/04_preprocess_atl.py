"""Preprocess ATL replay files into event-level 1D tensors."""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import sys
from collections import defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from atl_lidar.io.replay_adapter import parse_replay_line


ANGLE_BINS = list(range(0, 18000, 25))
MAX_RANGE_M = 61.0
INDEX_COLUMNS = [
    "event_id",
    "class_label",
    "label_id",
    "source_path",
    "tensor_path",
    "frames",
    "num_bins",
    "height_min_mm",
    "height_max_mm",
    "height_source",
    "parse_errors",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Convert ATL logs to normalized 1D tensor npz files.")
    parser.add_argument("--config", default="configs/paths.yaml", help="Path to paths.yaml.")
    parser.add_argument("--manifest", default="processed/atl_manifest.csv", help="ATL manifest CSV.")
    parser.add_argument("--heights", default="processed/atl_heights.csv", help="Optional height CSV.")
    parser.add_argument("--limit-events", type=int, default=None, help="Balanced event limit for smoke runs.")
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


def event_slug(event_id: str) -> str:
    digest = hashlib.sha1(event_id.encode("utf-8")).hexdigest()[:10]
    safe = "".join(ch if ch.isalnum() else "_" for ch in event_id)[:80]
    return f"{safe}_{digest}"


def select_balanced_events(rows: List[Dict[str, str]], limit_events: Optional[int]) -> List[Dict[str, str]]:
    by_class: Dict[str, List[Dict[str, str]]] = defaultdict(list)
    seen = set()
    for row in rows:
        event_id = row["event_id"]
        if event_id in seen:
            continue
        seen.add(event_id)
        by_class[row["class_label"]].append(row)
    if limit_events is None:
        return [row for class_rows in by_class.values() for row in class_rows]

    classes = sorted(by_class)
    selected: List[Dict[str, str]] = []
    cursor = 0
    while len(selected) < limit_events and any(by_class.values()):
        class_label = classes[cursor % len(classes)]
        if by_class[class_label]:
            selected.append(by_class[class_label].pop(0))
        cursor += 1
        if cursor > limit_events * max(1, len(classes)) * 4:
            break
    return selected


def load_height_map(path: Path) -> Dict[Tuple[str, int], int]:
    mapping: Dict[Tuple[str, int], int] = {}
    if not path.exists():
        return mapping
    for row in read_csv(path):
        if row.get("parse_ok") not in {"yes", "manual"}:
            continue
        try:
            mapping[(row["event_id"], int(row["frame_idx"]))] = int(float(row["hoist_height_mm"]))
        except (KeyError, TypeError, ValueError):
            continue
    return mapping


def frame_to_vector(distances: Dict[int, int]) -> np.ndarray:
    vector = np.zeros(len(ANGLE_BINS), dtype=np.float32)
    for idx, angle in enumerate(ANGLE_BINS):
        distance_mm = distances.get(angle, 0)
        if distance_mm > 0:
            vector[idx] = min(MAX_RANGE_M, distance_mm / 1000.0) / MAX_RANGE_M
    return vector


def decode_event(row: Dict[str, str], height_map: Dict[Tuple[str, int], int]) -> Tuple[np.ndarray, np.ndarray, np.ndarray, int, str]:
    vectors: List[np.ndarray] = []
    heights: List[int] = []
    timestamps: List[str] = []
    parse_errors = 0
    event_id = row["event_id"]
    base_timestamp = row.get("possible_timestamp") or ""
    base_date = base_timestamp[:10] if base_timestamp else None
    source_path = Path(row["path"])

    with source_path.open("r", encoding="utf-8", errors="replace") as handle:
        for frame_idx, line in enumerate(handle):
            if not line.strip():
                continue
            try:
                frame = parse_replay_line(line.rstrip("\r\n"), frame_idx, base_date=base_date)
            except Exception:
                parse_errors += 1
                continue
            vectors.append(frame_to_vector(frame.distances))
            heights.append(height_map.get((event_id, frame_idx), frame.hoist_height_mm))
            timestamps.append(frame.timestamp or frame.time_of_day)

    if vectors:
        x = np.stack(vectors, axis=0).astype(np.float32)
    else:
        x = np.zeros((0, len(ANGLE_BINS)), dtype=np.float32)
    height_source = "atl_heights_csv+replay" if any((event_id, i) in height_map for i in range(len(heights))) else "replay"
    return x, np.asarray(heights, dtype=np.int32), np.asarray(timestamps), parse_errors, height_source


def write_index(path: Path, rows: List[Dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=INDEX_COLUMNS)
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


def build_report(index_rows: List[Dict[str, str]], limit_events: Optional[int], out_dir: Path) -> str:
    class_counts: Dict[str, int] = defaultdict(int)
    frames = 0
    parse_errors = 0
    for row in index_rows:
        class_counts[row["class_label"]] += 1
        frames += int(row["frames"])
        parse_errors += int(row["parse_errors"])
    return "\n".join(
        [
            "# ATL Preprocess",
            "",
            f"- Generated at: {dt.datetime.now().isoformat(timespec='seconds')}",
            f"- Output dir: `{out_dir}`",
            f"- Limit events: `{limit_events if limit_events is not None else 'none'}`",
            "",
            "## Summary",
            "",
            table(
                ["Metric", "Value"],
                [
                    ("Events", len(index_rows)),
                    ("Frames", frames),
                    ("Class counts", dict(class_counts)),
                    ("Tensor bins", len(ANGLE_BINS)),
                    ("Parse errors", parse_errors),
                    ("Range normalization", f"meters clipped to {MAX_RANGE_M}m then divided by {MAX_RANGE_M}"),
                ],
            ),
            "",
            "## Notes",
            "",
            "- Each ATL raw file is treated as one candidate event from the Phase B manifest.",
            "- Tensors are event-level arrays with shape [frames, 720].",
            "- Raw data were read only and not modified.",
        ]
    ) + "\n"


def main() -> int:
    args = parse_args()
    paths = load_simple_yaml(Path(args.config))
    processed_dir = Path(paths["processed_dir"])
    out_dir = processed_dir / "atl_tensors"
    out_dir.mkdir(parents=True, exist_ok=True)

    manifest_rows = read_csv(Path(args.manifest))
    selected_rows = select_balanced_events(manifest_rows, args.limit_events)
    height_map = load_height_map(Path(args.heights))

    index_rows: List[Dict[str, str]] = []
    for row in selected_rows:
        x, heights, timestamps, parse_errors, height_source = decode_event(row, height_map)
        tensor_path = out_dir / f"{event_slug(row['event_id'])}.npz"
        np.savez_compressed(
            tensor_path,
            x=x,
            heights_mm=heights,
            timestamps=timestamps,
            event_id=row["event_id"],
            class_label=row["class_label"],
            label_id=int(row["label_id"]),
            angle_bins=np.asarray(ANGLE_BINS, dtype=np.int32),
        )
        index_rows.append(
            {
                "event_id": row["event_id"],
                "class_label": row["class_label"],
                "label_id": row["label_id"],
                "source_path": row["path"],
                "tensor_path": str(tensor_path),
                "frames": str(x.shape[0]),
                "num_bins": str(x.shape[1] if x.ndim == 2 else len(ANGLE_BINS)),
                "height_min_mm": str(int(heights.min())) if heights.size else "",
                "height_max_mm": str(int(heights.max())) if heights.size else "",
                "height_source": height_source,
                "parse_errors": str(parse_errors),
            }
        )

    index_path = processed_dir / "atl_index.csv"
    write_index(index_path, index_rows)
    report_path = Path(paths["reports_dir"]) / "04_preprocess_atl.md"
    report_path.write_text(build_report(index_rows, args.limit_events, out_dir), encoding="utf-8")

    total_frames = sum(int(row["frames"]) for row in index_rows)
    print(f"Wrote ATL tensors: {out_dir} events={len(index_rows)} frames={total_frames}")
    print(f"Wrote ATL index: {index_path}")
    print(f"Wrote report: {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

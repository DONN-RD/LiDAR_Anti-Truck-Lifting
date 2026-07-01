"""Build fixed-keyframe ATL tensors using validated heights or progress fallback."""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import sys
from pathlib import Path
from typing import Dict, Iterable, List, Optional

import numpy as np


TARGET_HEIGHTS_MM = [0, 300, 500, 650, 800]
TARGET_PROGRESS = [0.0, 0.25, 0.5, 0.75, 1.0]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Resample ATL events into fixed keyframe tensors.")
    parser.add_argument("--config", default="configs/paths.yaml", help="Path to paths.yaml.")
    parser.add_argument("--height-file", default="processed/atl_heights_v2.csv", help="Height v2 CSV.")
    parser.add_argument("--limit-events", type=int, default=None, help="Optional balanced event limit.")
    return parser.parse_args()


def load_simple_yaml(path: Path) -> Dict[str, str]:
    data: Dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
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


def write_csv(path: Path, rows: List[Dict[str, object]], fields: Iterable[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(fields))
        writer.writeheader()
        writer.writerows(rows)


def balanced_select(rows: List[Dict[str, str]], limit_events: Optional[int]) -> List[Dict[str, str]]:
    if limit_events is None or len(rows) <= limit_events:
        return rows
    by_class: Dict[str, List[Dict[str, str]]] = {}
    for row in rows:
        by_class.setdefault(row["class_label"], []).append(row)
    selected: List[Dict[str, str]] = []
    labels = sorted(by_class)
    cursor = {label: 0 for label in labels}
    while len(selected) < limit_events and any(cursor[label] < len(by_class[label]) for label in labels):
        for label in labels:
            if len(selected) >= limit_events:
                break
            if cursor[label] < len(by_class[label]):
                selected.append(by_class[label][cursor[label]])
                cursor[label] += 1
    return selected


def height_lookup(path: Path) -> Dict[str, List[Dict[str, str]]]:
    if not path.exists():
        return {}
    grouped: Dict[str, List[Dict[str, str]]] = {}
    for row in read_csv(path):
        grouped.setdefault(row.get("event_id", ""), []).append(row)
    return grouped


def valid_height_rows(rows: List[Dict[str, str]]) -> bool:
    if not rows:
        return False
    if any(row.get("height_valid_for_latency") != "yes" for row in rows):
        return False
    return any(row.get("height_mm_v2", "") not in {"", "nan", "NaN"} for row in rows)


def select_indices_by_height(height_rows: List[Dict[str, str]], frame_count: int) -> List[int]:
    frame_heights = []
    for row in height_rows:
        try:
            frame_idx = int(float(row.get("frame_idx", "")))
            height = float(row.get("height_mm_v2", ""))
        except ValueError:
            continue
        if 0 <= frame_idx < frame_count:
            frame_heights.append((frame_idx, height))
    if not frame_heights:
        return select_indices_by_progress(frame_count)
    indices = []
    for target in TARGET_HEIGHTS_MM:
        frame_idx, _ = min(frame_heights, key=lambda item: abs(item[1] - target))
        indices.append(int(frame_idx))
    return indices


def select_indices_by_progress(frame_count: int) -> List[int]:
    if frame_count <= 1:
        return [0 for _ in TARGET_PROGRESS]
    return [int(round(progress * (frame_count - 1))) for progress in TARGET_PROGRESS]


def sanitize_event_id(event_id: str) -> str:
    digest = hashlib.sha1(event_id.encode("utf-8")).hexdigest()[:10]
    safe = "".join(ch if ch.isalnum() else "_" for ch in event_id)[:80]
    return f"{safe}_{digest}"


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


def build_report(rows: List[Dict[str, object]], output_dir: Path, index_path: Path) -> str:
    modes: Dict[str, int] = {}
    for row in rows:
        modes[str(row["selection_mode"])] = modes.get(str(row["selection_mode"]), 0) + 1
    return "\n".join(
        [
            "# ATL Keyframe Resampling",
            "",
            f"- Generated at: {dt.datetime.now().isoformat(timespec='seconds')}",
            f"- Output dir: `{output_dir}`",
            f"- Index: `{index_path}`",
            f"- Events: {len(rows)}",
            f"- Keyframes per event: {len(TARGET_PROGRESS)}",
            "",
            "## Selection Modes",
            "",
            table(["Mode", "Events"], sorted(modes.items())),
            "",
            "## Notes",
            "",
            "- Valid height rows select nearest frames at 0, 300, 500, 650, and 800 mm.",
            "- If height is unresolved, selection uses normalized progress 0, 25, 50, 75, and 100 percent.",
            "- This script writes new processed tensors and does not modify raw data or original ATL tensors.",
        ]
    ) + "\n"


def main() -> int:
    args = parse_args()
    paths = load_simple_yaml(Path(args.config))
    processed_dir = Path(paths["processed_dir"])
    reports_dir = Path(paths["reports_dir"])
    index_rows = read_csv(processed_dir / "atl_index.csv")
    selected = balanced_select(index_rows, args.limit_events)
    heights = height_lookup(Path(args.height_file))
    output_dir = processed_dir / "atl_keyframe_tensors"
    output_dir.mkdir(parents=True, exist_ok=True)

    output_rows: List[Dict[str, object]] = []
    for row in selected:
        event_id = row["event_id"]
        with np.load(row["tensor_path"], allow_pickle=True) as data:
            x = np.asarray(data["x"], dtype=np.float32)
            original_heights = (
                np.asarray(data["heights_mm"], dtype=np.float32)
                if "heights_mm" in data
                else np.full((x.shape[0],), np.nan, dtype=np.float32)
            )
        frame_count = int(x.shape[0])
        event_height_rows = heights.get(event_id, [])
        if valid_height_rows(event_height_rows):
            indices = select_indices_by_height(event_height_rows, frame_count)
            mode = "height_mm"
            targets = np.asarray(TARGET_HEIGHTS_MM, dtype=np.float32)
        else:
            indices = select_indices_by_progress(frame_count)
            mode = "normalized_progress"
            targets = np.asarray(TARGET_PROGRESS, dtype=np.float32)
        indices = [min(max(0, idx), max(0, frame_count - 1)) for idx in indices]
        key_x = x[indices, :] if frame_count else np.zeros((len(indices), 720), dtype=np.float32)
        key_heights = (
            original_heights[indices]
            if len(original_heights) >= frame_count and frame_count
            else np.full((len(indices),), np.nan, dtype=np.float32)
        )
        out_path = output_dir / f"{sanitize_event_id(event_id)}.npz"
        np.savez_compressed(
            out_path,
            x=key_x.astype(np.float32),
            source_frame_indices=np.asarray(indices, dtype=np.int32),
            target_values=targets,
            heights_mm=key_heights.astype(np.float32),
            event_id=np.asarray(event_id),
            class_label=np.asarray(row["class_label"]),
            label_id=np.asarray(int(row["label_id"]), dtype=np.int32),
            selection_mode=np.asarray(mode),
        )
        output_rows.append(
            {
                "event_id": event_id,
                "class_label": row["class_label"],
                "label_id": row["label_id"],
                "source_tensor_path": row["tensor_path"],
                "keyframe_tensor_path": str(out_path),
                "source_frames": frame_count,
                "keyframes": len(indices),
                "num_bins": int(key_x.shape[1]) if key_x.ndim == 2 else 0,
                "selection_mode": mode,
                "source_frame_indices": ";".join(str(idx) for idx in indices),
                "target_values": ";".join(f"{float(value):.3f}" for value in targets),
                "height_valid_for_latency": "yes" if mode == "height_mm" else "no",
            }
        )

    index_path = processed_dir / "atl_keyframe_index.csv"
    fields = [
        "event_id",
        "class_label",
        "label_id",
        "source_tensor_path",
        "keyframe_tensor_path",
        "source_frames",
        "keyframes",
        "num_bins",
        "selection_mode",
        "source_frame_indices",
        "target_values",
        "height_valid_for_latency",
    ]
    write_csv(index_path, output_rows, fields)
    report_path = reports_dir / "keyframe_resampling_report.md"
    report_path.write_text(build_report(output_rows, output_dir, index_path), encoding="utf-8")
    print(f"Wrote {index_path}")
    print(f"Wrote {report_path}")
    print(f"Events: {len(output_rows)}")
    print(f"Keyframes per event: {len(TARGET_PROGRESS)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

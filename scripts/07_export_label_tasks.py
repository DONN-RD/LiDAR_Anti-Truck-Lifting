"""Export manual point-span labeling tasks for selected ATL key frames."""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
from pathlib import Path
from typing import Dict, Iterable, List, Tuple

import numpy as np


LABEL_CLASSES = ["container", "chassis", "wheel", "ground", "noise", "unknown"]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export ATL key-frame label tasks as JSONL.")
    parser.add_argument("--config", default="configs/paths.yaml", help="Path to paths.yaml.")
    parser.add_argument("--index", default="processed/atl_index.csv", help="ATL index CSV.")
    parser.add_argument("--limit-events", type=int, default=None, help="Optional event cap.")
    parser.add_argument(
        "--key-heights-mm",
        type=int,
        nargs="+",
        default=[0, 300, 500, 650, 800],
        help="Target height values in mm.",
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


def select_events(rows: List[Dict[str, str]], limit_events: int | None) -> List[Dict[str, str]]:
    if limit_events is None:
        return rows
    return rows[:limit_events]


def choose_frame(heights: np.ndarray, target_height: int, frame_count: int) -> Tuple[int, str, int | None]:
    if frame_count <= 0:
        return 0, "empty_event", None
    if heights.size:
        diffs = np.abs(heights.astype(np.int64) - int(target_height))
        idx = int(np.argmin(diffs))
        return idx, "nearest_height", int(heights[idx])
    if target_height == 0:
        return 0, "fallback_start", None
    return min(frame_count - 1, frame_count // 2), "fallback_mid", None


def build_task(row: Dict[str, str], target_height: int, task_idx: int) -> Dict[str, object]:
    tensor_path = Path(row["tensor_path"])
    with np.load(tensor_path, allow_pickle=True) as data:
        x = data["x"]
        heights = data["heights_mm"] if "heights_mm" in data else np.asarray([], dtype=np.int32)
        angle_bins = data["angle_bins"] if "angle_bins" in data else np.arange(x.shape[1], dtype=np.int32)
    frame_idx, reason, actual_height = choose_frame(heights, target_height, int(x.shape[0]))
    abs_error = abs(actual_height - target_height) if actual_height is not None else None
    return {
        "task_id": f"atl_label_{task_idx:06d}",
        "event_id": row["event_id"],
        "class_label": row["class_label"],
        "source_path": row["source_path"],
        "tensor_path": row["tensor_path"],
        "frame_idx": frame_idx,
        "target_height_mm": target_height,
        "actual_height_mm": actual_height,
        "abs_height_error_mm": abs_error,
        "selection_reason": reason,
        "num_bins": int(x.shape[1]) if x.ndim == 2 else 0,
        "angle_bin_unit": "hundredth_degree",
        "angle_bins": [int(angle_bins[0]), int(angle_bins[1]), int(angle_bins[-1])] if len(angle_bins) >= 2 else [],
        "label_schema": {
            "type": "point_span",
            "classes": LABEL_CLASSES,
            "fields": ["angle_bin_start", "angle_bin_end", "class_name", "confidence", "notes"],
        },
        "labels": [],
    }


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


def main() -> int:
    args = parse_args()
    paths = load_simple_yaml(Path(args.config))
    labels_dir = Path(paths["labels_dir"])
    labels_dir.mkdir(parents=True, exist_ok=True)

    rows = select_events(read_csv(Path(args.index)), args.limit_events)
    tasks: List[Dict[str, object]] = []
    for row in rows:
        for target_height in args.key_heights_mm:
            tasks.append(build_task(row, target_height, len(tasks)))

    output_path = labels_dir / "label_tasks.jsonl"
    with output_path.open("w", encoding="utf-8") as handle:
        for task in tasks:
            handle.write(json.dumps(task, ensure_ascii=True) + "\n")

    exact_or_near = sum(
        1 for task in tasks if task["abs_height_error_mm"] is not None and int(task["abs_height_error_mm"]) <= 50
    )
    report_path = Path(paths["reports_dir"]) / "07_label_tasks.md"
    report = "\n".join(
        [
            "# ATL Label Task Export",
            "",
            f"- Generated at: {dt.datetime.now().isoformat(timespec='seconds')}",
            f"- Output: `{output_path}`",
            f"- Limit events: `{args.limit_events if args.limit_events is not None else 'none'}`",
            f"- Key heights: `{args.key_heights_mm}`",
            "",
            "## Summary",
            "",
            table(
                ["Metric", "Value"],
                [
                    ("Events", len(rows)),
                    ("Tasks", len(tasks)),
                    ("Tasks within 50 mm of target", exact_or_near),
                    ("Classes", ", ".join(LABEL_CLASSES)),
                ],
            ),
            "",
            "## Notes",
            "",
            "- Tasks reference tensor_path and frame_idx; labels are intentionally empty for manual annotation.",
            "- If no close key height exists, the nearest available height frame is selected and abs_height_error_mm records the mismatch.",
            "- No point-level semantic labels are claimed or synthesized.",
        ]
    ) + "\n"
    report_path.write_text(report, encoding="utf-8")

    print(f"Wrote label tasks: {output_path} tasks={len(tasks)}")
    print(f"Wrote report: {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

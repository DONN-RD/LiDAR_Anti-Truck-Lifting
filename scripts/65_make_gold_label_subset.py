"""Export a small gold-label task subset for ATL keyframes."""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Dict, Iterable, List

import numpy as np


LABEL_SET = ["container", "chassis", "wheel", "ground", "gap", "noise", "unknown"]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create gold-label task subset for ATL keyframes.")
    parser.add_argument("--config", default="configs/paths.yaml", help="Path to paths.yaml.")
    parser.add_argument("--index", default="processed/atl_keyframe_index.csv", help="Keyframe index CSV.")
    parser.add_argument("--limit-alarm", type=int, default=13, help="Maximum alarm events.")
    parser.add_argument("--limit-safe", type=int, default=20, help="Maximum safe events.")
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


def read_predictions(path: Path) -> Dict[str, float]:
    if not path.exists():
        return {}
    out: Dict[str, float] = {}
    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            try:
                out[row["event_id"]] = max(out.get(row["event_id"], 0.0), float(row.get("score", 0.0)))
            except ValueError:
                pass
    return out


def hard_safe_scores(paths: Dict[str, str]) -> Dict[str, float]:
    runs_dir = Path(paths["runs_dir"])
    prefix = "acml_full_20260626_102640"
    score_maps = [
        read_predictions(runs_dir / f"{prefix}_cnn1d_seed0" / "predictions.csv"),
        read_predictions(runs_dir / f"{prefix}_ours_sem_motion_seed0" / "predictions.csv"),
        read_predictions(runs_dir / f"{prefix}_rule_seed0" / "predictions.csv"),
    ]
    out: Dict[str, float] = {}
    for mapping in score_maps:
        for event_id, score in mapping.items():
            out[event_id] = max(out.get(event_id, 0.0), score)
    return out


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


def write_jsonl(path: Path, rows: Iterable[Dict[str, object]]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
            count += 1
    return count


def select_events(index_rows: List[Dict[str, str]], paths: Dict[str, str], limit_alarm: int, limit_safe: int) -> List[Dict[str, str]]:
    alarm_rows = [row for row in index_rows if row["class_label"] == "alarm"][:limit_alarm]
    safe_rows = [row for row in index_rows if row["class_label"] == "safe"]
    scores = hard_safe_scores(paths)
    safe_rows = sorted(
        safe_rows,
        key=lambda row: (scores.get(row["event_id"], 0.0), float(row.get("source_frames", 0))),
        reverse=True,
    )[:limit_safe]
    return alarm_rows + safe_rows


def build_tasks(selected_rows: List[Dict[str, str]]) -> List[Dict[str, object]]:
    tasks: List[Dict[str, object]] = []
    for row in selected_rows:
        with np.load(row["keyframe_tensor_path"], allow_pickle=True) as data:
            x = np.asarray(data["x"], dtype=np.float32)
            source_indices = np.asarray(data["source_frame_indices"], dtype=np.int32)
            targets = np.asarray(data["target_values"], dtype=np.float32)
        for keyframe_idx in range(x.shape[0]):
            ranges = (x[keyframe_idx] * 61.0).astype(float)
            sample_beams = [
                {
                    "beam_idx": int(idx),
                    "range_m": round(float(ranges[idx]), 4),
                }
                for idx in np.linspace(0, x.shape[1] - 1, num=24, dtype=int)
            ]
            tasks.append(
                {
                    "task_id": f"{row['event_id']}::kf{keyframe_idx}",
                    "event_id": row["event_id"],
                    "class_label": row["class_label"],
                    "label_id": int(row["label_id"]),
                    "keyframe_idx": keyframe_idx,
                    "source_frame_idx": int(source_indices[keyframe_idx]),
                    "selection_mode": row["selection_mode"],
                    "target_value": round(float(targets[keyframe_idx]), 6),
                    "keyframe_tensor_path": row["keyframe_tensor_path"],
                    "label_set": LABEL_SET,
                    "beam_count": int(x.shape[1]),
                    "sample_beams": sample_beams,
                    "annotation_schema": {
                        "type": "beam_ranges_or_spans",
                        "labels": LABEL_SET,
                        "instructions": "Annotate beam spans or individual beam_idx values. Leave uncertain areas as unknown.",
                    },
                    "completed": False,
                    "gold_labels": [],
                }
            )
    return tasks


def build_report(output_path: Path, selected_rows: List[Dict[str, str]], tasks: List[Dict[str, object]]) -> str:
    counts = Counter(row["class_label"] for row in selected_rows)
    mode_counts = Counter(row["selection_mode"] for row in selected_rows)
    return "\n".join(
        [
            "# Gold Label Task Summary",
            "",
            f"- Generated at: {dt.datetime.now().isoformat(timespec='seconds')}",
            f"- Output: `{output_path}`",
            f"- Events: {len(selected_rows)}",
            f"- Tasks: {len(tasks)}",
            f"- Label set: `{', '.join(LABEL_SET)}`",
            "",
            "## Event Counts",
            "",
            table(["Class", "Events"], sorted(counts.items())),
            "",
            "## Selection Modes",
            "",
            table(["Mode", "Events"], sorted(mode_counts.items())),
            "",
            "## Notes",
            "",
            "- Event-level alarm/safe labels are already manually determined by folder placement.",
            "- Gold label tasks here mean beam/span-level semantic annotation tasks for container/chassis/wheel/ground/gap/noise/unknown.",
            "- Alarm events are included first where available.",
            "- Safe events are ranked by existing seed0 model/rule scores as hard-safe candidates.",
            "- Current tasks use normalized progress frames because height remains unresolved.",
            "- Human gold labels are empty until manually completed.",
        ]
    ) + "\n"


def main() -> int:
    args = parse_args()
    paths = load_simple_yaml(Path(args.config))
    index_rows = read_csv(Path(args.index))
    selected_rows = select_events(index_rows, paths, args.limit_alarm, args.limit_safe)
    tasks = build_tasks(selected_rows)
    output_path = Path(paths["labels_dir"]) / "gold_label_tasks.jsonl"
    count = write_jsonl(output_path, tasks)
    report_path = Path(paths["reports_dir"]) / "gold_label_task_summary.md"
    report_path.write_text(build_report(output_path, selected_rows, tasks), encoding="utf-8")
    print(f"Wrote {output_path}")
    print(f"Wrote {report_path}")
    print(f"Selected events: {len(selected_rows)}")
    print(f"Gold label tasks: {count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

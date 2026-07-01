"""Generate weak beam-level semantic pseudo labels for ATL keyframes."""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

import numpy as np


MAX_RANGE_M = 61.0
LABELS = ["container", "chassis", "wheel", "ground", "gap", "noise", "unknown"]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create weak semantic pseudo labels for ATL keyframes.")
    parser.add_argument("--config", default="configs/paths.yaml", help="Path to paths.yaml.")
    parser.add_argument("--index", default="processed/atl_keyframe_index.csv", help="Keyframe index CSV.")
    parser.add_argument("--limit-events", type=int, default=None, help="Optional event limit.")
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


def select_rows(rows: List[Dict[str, str]], limit_events: Optional[int]) -> List[Dict[str, str]]:
    if limit_events is None:
        return rows
    return rows[:limit_events]


def local_discontinuity(range_m: np.ndarray) -> np.ndarray:
    left = np.r_[range_m[0], range_m[:-1]]
    right = np.r_[range_m[1:], range_m[-1]]
    return np.maximum(np.abs(range_m - left), np.abs(range_m - right))


def label_beam(range_m: np.ndarray, beam_idx: int, frame_idx: int) -> Tuple[str, float, str]:
    value = float(range_m[beam_idx])
    valid = np.isfinite(value) and value > 0.05 and value < MAX_RANGE_M
    if not valid:
        return "noise", 0.95, "invalid_or_zero_range"

    disc = local_discontinuity(range_m)
    disc_value = float(disc[beam_idx])
    pos = beam_idx / max(1, len(range_m) - 1)
    valid_values = range_m[(range_m > 0.05) & np.isfinite(range_m)]
    median_range = float(np.median(valid_values)) if valid_values.size else value
    near_median = abs(value - median_range)

    if disc_value >= 1.25:
        confidence = min(0.95, 0.60 + disc_value / 8.0)
        return "gap", confidence, "large_adjacent_range_discontinuity"
    if 0.64 <= pos <= 0.90 and 0.55 <= disc_value < 1.25:
        confidence = min(0.80, 0.45 + disc_value / 4.0)
        return "wheel", confidence, "lower_profile_curvature"
    if 0.18 <= pos <= 0.64 and near_median <= 1.5 and disc_value < 0.55:
        return "container", 0.62, "central_smooth_profile"
    if 0.58 <= pos <= 0.88 and disc_value < 0.75:
        return "chassis", 0.55, "lower_mid_smooth_profile"
    if pos < 0.10 or pos > 0.92:
        return "ground", 0.48, "outer_beam_profile"
    return "unknown", 0.35, "weak_rule_no_confident_match"


def write_jsonl(path: Path, rows: Iterable[Dict[str, object]]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
            count += 1
    return count


def generate_labels(index_rows: List[Dict[str, str]]) -> Tuple[List[Dict[str, object]], Counter, Dict[str, Counter]]:
    output: List[Dict[str, object]] = []
    label_counts: Counter = Counter()
    event_counts: Dict[str, Counter] = defaultdict(Counter)
    for index_row in index_rows:
        tensor_path = Path(index_row["keyframe_tensor_path"])
        source_indices = [int(value) for value in index_row["source_frame_indices"].split(";") if value]
        target_values = [float(value) for value in index_row["target_values"].split(";") if value]
        with np.load(tensor_path, allow_pickle=True) as data:
            x = np.asarray(data["x"], dtype=np.float32)
        for keyframe_idx in range(x.shape[0]):
            range_m = x[keyframe_idx] * MAX_RANGE_M
            source_frame_idx = source_indices[keyframe_idx] if keyframe_idx < len(source_indices) else keyframe_idx
            target_value = target_values[keyframe_idx] if keyframe_idx < len(target_values) else keyframe_idx
            for beam_idx in range(x.shape[1]):
                pseudo_label, confidence, rule_source = label_beam(range_m, beam_idx, keyframe_idx)
                label_counts[pseudo_label] += 1
                event_counts[index_row["event_id"]][pseudo_label] += 1
                output.append(
                    {
                        "event_id": index_row["event_id"],
                        "class_label": index_row["class_label"],
                        "label_id": int(index_row["label_id"]),
                        "keyframe_tensor_path": index_row["keyframe_tensor_path"],
                        "keyframe_idx": keyframe_idx,
                        "source_frame_idx": int(source_frame_idx),
                        "selection_mode": index_row["selection_mode"],
                        "target_value": float(target_value),
                        "beam_idx": beam_idx,
                        "range_m": round(float(range_m[beam_idx]), 6),
                        "pseudo_label": pseudo_label,
                        "confidence": round(float(confidence), 6),
                        "rule_source": rule_source,
                        "provenance": "weak_profile_rule_v1",
                    }
                )
    return output, label_counts, event_counts


def build_report(
    index_path: Path,
    output_path: Path,
    index_rows: List[Dict[str, str]],
    pseudo_rows: List[Dict[str, object]],
    label_counts: Counter,
    event_counts: Dict[str, Counter],
) -> str:
    confidences = [float(row["confidence"]) for row in pseudo_rows]
    total = len(pseudo_rows)
    label_rows = [
        (
            label,
            label_counts.get(label, 0),
            f"{label_counts.get(label, 0) / total:.3f}" if total else "0.000",
        )
        for label in LABELS
    ]
    event_rows = []
    for event_id, counts in sorted(event_counts.items()):
        event_rows.append((event_id, sum(counts.values()), dict(counts)))
    return "\n".join(
        [
            "# Pseudo Semantic Label Summary",
            "",
            f"- Generated at: {dt.datetime.now().isoformat(timespec='seconds')}",
            f"- Index: `{index_path}`",
            f"- Output: `{output_path}`",
            f"- Events: {len(index_rows)}",
            f"- Beam labels: {total}",
            f"- Mean confidence: {sum(confidences) / len(confidences):.3f}" if confidences else "- Mean confidence: n/a",
            "",
            "## Label Distribution",
            "",
            table(["Label", "Count", "Fraction"], label_rows),
            "",
            "## Event Coverage",
            "",
            table(["Event", "Beam labels", "Counts"], event_rows),
            "",
            "## Rule Boundary",
            "",
            "- Event-level alarm/safe labels are already provided by the folder-level manual annotation and are preserved as class_label.",
            "- Pseudo labels here are additional beam-level semantic labels, not replacements for the alarm/safe event labels.",
            "- These labels are weak pseudo labels from profile heuristics, not human-verified semantic labels.",
            "- Rules use range validity, local discontinuity, beam position, and smoothness only.",
            "- Use reports/pseudo_label_quality.md after gold labels are available before making strong semantic claims.",
        ]
    ) + "\n"


def main() -> int:
    args = parse_args()
    paths = load_simple_yaml(Path(args.config))
    index_path = Path(args.index)
    labels_dir = Path(paths["labels_dir"])
    reports_dir = Path(paths["reports_dir"])
    index_rows = select_rows(read_csv(index_path), args.limit_events)
    pseudo_rows, label_counts, event_counts = generate_labels(index_rows)
    output_path = labels_dir / "pseudo_labels.jsonl"
    count = write_jsonl(output_path, pseudo_rows)
    report_path = reports_dir / "pseudo_label_summary.md"
    report_path.write_text(
        build_report(index_path, output_path, index_rows, pseudo_rows, label_counts, event_counts),
        encoding="utf-8",
    )
    print(f"Wrote {output_path}")
    print(f"Wrote {report_path}")
    print(f"Events: {len(index_rows)}")
    print(f"Pseudo labels: {count}")
    print("Label counts: " + ", ".join(f"{k}={label_counts.get(k, 0)}" for k in LABELS))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

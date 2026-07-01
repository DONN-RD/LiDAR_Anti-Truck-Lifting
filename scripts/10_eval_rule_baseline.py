"""Evaluate an interpretable engineering-style rule baseline."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Dict, Iterable, List

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from atl_lidar.eval_metrics import compute_binary_metrics, metrics_table_row
from atl_lidar.features import frame_rule_scores, load_event_tensor, load_split_rows


TABLE_COLUMNS = [
    "method",
    "threshold",
    "alarm_recall",
    "safe_false_alarm_rate",
    "balanced_accuracy",
    "f1",
    "auroc",
    "auprc",
    "detection_height_latency_mm",
    "tp",
    "fp",
    "tn",
    "fn",
]

PRED_COLUMNS = [
    "event_id",
    "split",
    "class_label",
    "label_id",
    "score",
    "prediction",
    "threshold",
    "detection_frame_idx",
    "detection_height_mm",
    "detection_height_latency_mm",
    "tensor_path",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate the ATL engineering-style rule baseline.")
    parser.add_argument("--config", default="configs/paths.yaml", help="Path to paths.yaml.")
    parser.add_argument("--split", required=True, help="Split CSV or JSON file.")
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


def write_csv(path: Path, rows: List[Dict[str, str]], columns: Iterable[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(columns))
        writer.writeheader()
        writer.writerows(rows)


def event_rule_summary(row: Dict[str, str]) -> Dict[str, object]:
    x, heights = load_event_tensor(row["tensor_path"])
    frame_scores = frame_rule_scores(x, heights)
    score = float(np.max(frame_scores)) if frame_scores.size else 0.0
    return {
        "row": row,
        "score": score,
        "frame_scores": frame_scores,
        "heights": heights,
    }


def calibrate_threshold(summaries: List[Dict[str, object]]) -> float:
    safe_scores = [
        float(item["score"])
        for item in summaries
        if item["row"]["split"] == "train" and item["row"]["class_label"] == "safe"
    ]
    if safe_scores:
        return min(1.0, max(safe_scores) + 1e-6)
    train_scores = [float(item["score"]) for item in summaries if item["row"]["split"] == "train"]
    return float(np.median(train_scores)) if train_scores else 0.5


def detection_values(item: Dict[str, object], threshold: float, pred: int) -> tuple[str, str, str]:
    if pred != 1:
        return "", "", ""
    frame_scores = item["frame_scores"]
    heights = item["heights"]
    if not len(frame_scores):
        return "", "", ""
    indices = np.flatnonzero(frame_scores >= threshold)
    if not len(indices):
        return "", "", ""
    idx = int(indices[0])
    if len(heights) == len(frame_scores) and len(heights):
        detection_height = float(heights[idx])
        latency = detection_height - float(np.min(heights))
        return str(idx), f"{detection_height:.3f}", f"{latency:.3f}"
    return str(idx), "", ""


def main() -> int:
    args = parse_args()
    paths = load_simple_yaml(Path(args.config))
    rows = load_split_rows(Path(args.split))
    summaries = [event_rule_summary(row) for row in rows]
    threshold = calibrate_threshold(summaries)

    prediction_rows: List[Dict[str, str]] = []
    latency_values: List[float] = []
    for item in summaries:
        row = item["row"]
        score = float(item["score"])
        pred = int(score >= threshold)
        frame_idx, detection_height, latency = detection_values(item, threshold, pred)
        if row["class_label"] == "alarm" and pred == 1 and latency:
            latency_values.append(float(latency))
        prediction_rows.append(
            {
                "event_id": row["event_id"],
                "split": row["split"],
                "class_label": row["class_label"],
                "label_id": row["label_id"],
                "score": f"{score:.6f}",
                "prediction": str(pred),
                "threshold": f"{threshold:.6f}",
                "detection_frame_idx": frame_idx,
                "detection_height_mm": detection_height,
                "detection_height_latency_mm": latency,
                "tensor_path": row["tensor_path"],
            }
        )

    eval_rows = [row for row in prediction_rows if row["split"] == "test"] or prediction_rows
    metrics = compute_binary_metrics(
        [int(row["label_id"]) for row in eval_rows],
        [float(row["score"]) for row in eval_rows],
        threshold,
    )
    table_row = metrics_table_row("Rule baseline", metrics, latency_values)

    run_dir = Path(paths["runs_dir"]) / "baseline_rule"
    run_dir.mkdir(parents=True, exist_ok=True)
    pred_path = run_dir / "predictions.csv"
    write_csv(pred_path, prediction_rows, PRED_COLUMNS)
    (run_dir / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")

    table_path = Path(paths["reports_dir"]) / "tables" / "table_rule_baseline.csv"
    write_csv(table_path, [table_row], TABLE_COLUMNS)
    report_path = Path(paths["reports_dir"]) / "10_rule_baseline.md"
    report_path.write_text(
        "\n".join(
            [
                "# Rule Baseline",
                "",
                f"- Split: `{args.split}`",
                f"- Predictions: `{pred_path}`",
                f"- Table: `{table_path}`",
                f"- Threshold: `{threshold:.6f}`",
                "",
                "## Rule Signals",
                "",
                "- start/detection state: event score is max frame rule score after thresholding.",
                "- hoist height window: frames with decoded height 0..3000 mm receive full rule weight.",
                "- gap c: max adjacent scan range discontinuity.",
                "- side distance: left/right side range imbalance.",
                "- side slope: central scan local slope.",
                "- tank-container fallback: high discontinuity and side evidence contribute through the same score.",
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    print(f"Wrote predictions: {pred_path}")
    print(f"Wrote table: {table_path}")
    print(f"Wrote report: {report_path}")
    print(f"Test alarm_recall={table_row['alarm_recall']} safe_false_alarm_rate={table_row['safe_false_alarm_rate']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

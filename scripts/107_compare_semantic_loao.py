"""Aggregate semantic multi-task leave-one-alarm-out results."""

from __future__ import annotations

import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path
from typing import Dict, Iterable, List

from next_phase_utils import read_csv, write_csv, write_text


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Compare semantic ATL LOAO runs.")
    parser.add_argument("--loao-index", default="processed/splits/semantic_loao/loao_index.csv")
    parser.add_argument("--event-template", default="runs/semantic_multitask_atl_event_only_loao_{loao_id}")
    parser.add_argument("--semantic-template", default="runs/semantic_multitask_atl_aux_loao_{loao_id}")
    parser.add_argument("--confidence", type=float, default=0.95)
    parser.add_argument("--risk-target", type=float, default=0.001)
    parser.add_argument("--out", default="reports/semantic_multitask_loao_summary.md")
    parser.add_argument("--table", default="reports/tables/table_semantic_multitask_loao.csv")
    parser.add_argument("--summary-table", default="reports/tables/table_semantic_multitask_loao_summary.csv")
    return parser.parse_args()


def read_pred(path: Path) -> List[Dict[str, object]]:
    if not path.exists():
        return []
    rows: List[Dict[str, object]] = []
    with path.open("r", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            rows.append(
                {
                    "event_id": row["event_id"],
                    "class_label": row["class_label"],
                    "label_id": int(float(row["label_id"])),
                    "score": float(row["score"]),
                    "has_semantics": str(row.get("has_semantics", "")).lower() == "true",
                }
            )
    return rows


def read_json(path: Path) -> Dict[str, object]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def join_rows(event_rows: List[Dict[str, object]], sem_rows: List[Dict[str, object]]) -> List[Dict[str, object]]:
    sem = {str(row["event_id"]): row for row in sem_rows}
    out: List[Dict[str, object]] = []
    for event in event_rows:
        event_id = str(event["event_id"])
        if event_id not in sem:
            continue
        out.append(
            {
                "event_id": event_id,
                "class_label": event["class_label"],
                "label_id": int(event["label_id"]),
                "event_score": float(event["score"]),
                "semantic_score": float(sem[event_id]["score"]),
            }
        )
    return out


def exact_upper_bound(k: int, n: int, confidence: float) -> float:
    if n <= 0:
        return 1.0
    if k >= n:
        return 1.0
    alpha = 1.0 - confidence
    if k == 0:
        return 1.0 - alpha ** (1.0 / n)
    low = 0.0
    high = 1.0
    for _ in range(80):
        mid = (low + high) / 2.0
        cdf = 0.0
        for idx in range(k + 1):
            cdf += math.comb(n, idx) * (mid**idx) * ((1.0 - mid) ** (n - idx))
        if cdf > alpha:
            low = mid
        else:
            high = mid
    return high


def zero_failure_required_n(target_rate: float, confidence: float) -> int:
    alpha = 1.0 - confidence
    return math.ceil(math.log(alpha) / math.log(1.0 - target_rate))


def semantic_margin_threshold(rows: List[Dict[str, object]]) -> Dict[str, object]:
    alarms = [float(row["semantic_score"]) for row in rows if int(row["label_id"]) == 1]
    safes = [float(row["semantic_score"]) for row in rows if int(row["label_id"]) == 0]
    min_alarm = min(alarms) if alarms else 1.0
    max_safe = max(safes) if safes else 0.0
    separable = max_safe < min_alarm
    threshold = (min_alarm + max_safe) / 2.0 if separable else min_alarm
    return {
        "min_val_alarm_semantic_score": min_alarm,
        "max_val_safe_semantic_score": max_safe,
        "semantic_val_separable": "yes" if separable else "no",
        "semantic_margin_threshold": threshold,
    }


def confusion(rows: List[Dict[str, object]], decisions: List[int]) -> Dict[str, object]:
    tp = fp = tn = fn = 0
    for row, pred in zip(rows, decisions):
        label = int(row["label_id"])
        if label == 1 and pred == 1:
            tp += 1
        elif label == 1 and pred == 0:
            fn += 1
        elif label == 0 and pred == 1:
            fp += 1
        else:
            tn += 1
    n_alarm = tp + fn
    n_safe = tn + fp
    recall = tp / n_alarm if n_alarm else 0.0
    far = fp / n_safe if n_safe else 0.0
    tnr = tn / n_safe if n_safe else 0.0
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    return {
        "n_alarm": n_alarm,
        "n_safe": n_safe,
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "alarm_recall": recall,
        "safe_false_alarm_rate": far,
        "balanced_accuracy": 0.5 * (recall + tnr),
        "f1": f1,
    }


def fmt(value: object) -> str:
    if value == "" or value is None:
        return ""
    if isinstance(value, str):
        return value
    return f"{float(value):.6f}"


def markdown_table(headers: List[str], rows: Iterable[Iterable[object]]) -> str:
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(str(item) for item in row) + " |")
    return "\n".join(lines)


def main() -> int:
    args = parse_args()
    loao_rows = read_csv(Path(args.loao_index))
    if not loao_rows:
        raise RuntimeError(f"No LOAO index rows in {args.loao_index}")
    detail_rows: List[Dict[str, object]] = []
    totals: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for item in loao_rows:
        loao_id = str(item["loao_id"])
        event_dir = Path(args.event_template.format(loao_id=loao_id))
        sem_dir = Path(args.semantic_template.format(loao_id=loao_id))
        event_test = read_pred(event_dir / "test_predictions.csv")
        sem_test = read_pred(sem_dir / "test_predictions.csv")
        event_val = read_pred(event_dir / "val_predictions.csv")
        sem_val = read_pred(sem_dir / "val_predictions.csv")
        test_rows = join_rows(event_test, sem_test)
        val_rows = join_rows(event_val, sem_val)
        threshold_info = semantic_margin_threshold(val_rows)
        threshold = float(threshold_info["semantic_margin_threshold"])
        sem_metrics = read_json(sem_dir / "test_metrics.json").get("semantic_metrics", {})
        policies = {
            "event_only_default05": [1 if row["event_score"] >= 0.5 else 0 for row in test_rows],
            "semantic_aux_default05": [1 if row["semantic_score"] >= 0.5 else 0 for row in test_rows],
            "semantic_confirm_event05_aux_margin": [
                1 if row["event_score"] >= 0.5 and row["semantic_score"] >= threshold else 0 for row in test_rows
            ],
        }
        for policy, decisions in policies.items():
            metrics = confusion(test_rows, decisions)
            for key in ["n_alarm", "n_safe", "tp", "fp", "tn", "fn"]:
                totals[policy][key] += int(metrics[key])
            heldout = [row for row, decision in zip(test_rows, decisions) if int(row["label_id"]) == 1]
            heldout_row = heldout[0] if heldout else {}
            detail_rows.append(
                {
                    "loao_id": loao_id,
                    "heldout_alarm": item.get("heldout_alarm", ""),
                    "policy": policy,
                    "event_score": fmt(heldout_row.get("event_score", "")),
                    "semantic_score": fmt(heldout_row.get("semantic_score", "")),
                    "semantic_margin_threshold": fmt(threshold),
                    "alarm_detected": "yes" if metrics["fn"] == 0 else "no",
                    "false_alarms": metrics["fp"],
                    "test_safe": metrics["n_safe"],
                    "alarm_recall": fmt(metrics["alarm_recall"]),
                    "safe_false_alarm_rate": fmt(metrics["safe_false_alarm_rate"]),
                    "balanced_accuracy": fmt(metrics["balanced_accuracy"]),
                    "semantic_macro_f1": fmt(sem_metrics.get("macro_f1", "")) if policy == "semantic_aux_default05" else "",
                    "semantic_mean_iou": fmt(sem_metrics.get("mean_iou", "")) if policy == "semantic_aux_default05" else "",
                    **{key: fmt(value) for key, value in threshold_info.items()},
                }
            )
    summary_rows: List[Dict[str, object]] = []
    for policy, total in sorted(totals.items()):
        n_alarm = int(total["n_alarm"])
        n_safe = int(total["n_safe"])
        fn = int(total["fn"])
        fp = int(total["fp"])
        recall = int(total["tp"]) / n_alarm if n_alarm else 0.0
        far = fp / n_safe if n_safe else 0.0
        tnr = int(total["tn"]) / n_safe if n_safe else 0.0
        summary_rows.append(
            {
                "policy": policy,
                "loao_runs": len(loao_rows),
                "alarm_detected": f"{int(total['tp'])}/{n_alarm}",
                "false_alarms": f"{fp}/{n_safe}",
                "alarm_recall": fmt(recall),
                "safe_false_alarm_rate": fmt(far),
                "balanced_accuracy": fmt(0.5 * (recall + tnr)),
                "miss_upper95": fmt(exact_upper_bound(fn, n_alarm, args.confidence)),
                "false_alarm_upper95": fmt(exact_upper_bound(fp, n_safe, args.confidence)),
                "miss_target_certified": "yes" if exact_upper_bound(fn, n_alarm, args.confidence) <= args.risk_target else "no",
                "far_target_certified": "yes" if exact_upper_bound(fp, n_safe, args.confidence) <= args.risk_target else "no",
            }
        )
    detail_fields = [
        "loao_id",
        "heldout_alarm",
        "policy",
        "event_score",
        "semantic_score",
        "semantic_margin_threshold",
        "alarm_detected",
        "false_alarms",
        "test_safe",
        "alarm_recall",
        "safe_false_alarm_rate",
        "balanced_accuracy",
        "semantic_macro_f1",
        "semantic_mean_iou",
        "min_val_alarm_semantic_score",
        "max_val_safe_semantic_score",
        "semantic_val_separable",
    ]
    write_csv(Path(args.table), detail_rows, detail_fields)
    write_csv(
        Path(args.summary_table),
        summary_rows,
        [
            "policy",
            "loao_runs",
            "alarm_detected",
            "false_alarms",
            "alarm_recall",
            "safe_false_alarm_rate",
            "balanced_accuracy",
            "miss_upper95",
            "false_alarm_upper95",
            "miss_target_certified",
            "far_target_certified",
        ],
    )
    required_n = zero_failure_required_n(args.risk_target, args.confidence)
    report = "\n".join(
        [
            "# Semantic Multi-task LOAO Summary",
            "",
            "## Summary",
            "",
            markdown_table(
                [
                    "policy",
                    "alarm detected",
                    "false alarms",
                    "recall",
                    "FAR",
                    "BA",
                    "miss upper95",
                    "FAR upper95",
                ],
                [
                    [
                        row["policy"],
                        row["alarm_detected"],
                        row["false_alarms"],
                        row["alarm_recall"],
                        row["safe_false_alarm_rate"],
                        row["balanced_accuracy"],
                        row["miss_upper95"],
                        row["false_alarm_upper95"],
                    ]
                    for row in summary_rows
                ],
            ),
            "",
            "## Boundary",
            "",
            f"- Zero-failure samples required for risk target {args.risk_target} at {args.confidence:.2f} confidence: {required_n}.",
            "- LOAO is a stronger alarm coverage protocol than random seed splits, but it is still development evidence.",
            "- Semantic confirmation should not be used as the only notification gate unless it detects every held-out alarm.",
            "",
        ]
    )
    write_text(Path(args.out), report)
    print(f"Wrote {args.table}")
    print(f"Wrote {args.summary_table}")
    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
